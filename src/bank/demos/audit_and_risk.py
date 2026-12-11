import json
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from bank.accounts.abstract_account import AccountStatus
from bank.security.audit_log import AuditLog, LogLevel
from bank.bank import Bank
from bank.accounts.bank_account import BankAccount, Currency
from bank.client.client import Client
from bank.security.risk_analyzer import RiskAnalyzer
from bank.transaction.transaction import Transaction
from bank.transaction.transaction_processor import TransactionProcessor
from bank.transaction.transaction_queue import TransactionQueue

def test_audit_and_risk() -> None:
    with TemporaryDirectory() as directory:
        log = AuditLog(str(Path(directory) / "audit.json"))
        analyzer = RiskAnalyzer(
            {Currency.RUB: Decimal("1000.00")},
            frequent_operations_limit = 3,
        )
        bank = Bank(risk_analyzer = analyzer, audit_log = log)
        queue = TransactionQueue()
        processor = TransactionProcessor(queue, {}, Decimal("0.01"), bank=bank)

        with patch("bank.accounts.bank_account.datetime") as account_clock:
            with patch("bank.transaction.transaction.datetime") as transaction_clock:
                start = datetime(2026, 12, 11, 9, tzinfo = timezone.utc)
                account_clock.now.return_value = start
                transaction_clock.now.return_value = start
                nataly = Client("Натали", "nataly", "active", [], {}, date(1990, 1, 1))
                andrey = Client("Андрей", "andrey", "active", [], {}, date(1990, 1, 1))
                bank.add_client(nataly, "nataly-secret")
                bank.add_client(andrey, "andrey-secret")
                sender = BankAccount("Натали", Currency.RUB)
                recipient = BankAccount("Андрей", Currency.RUB)
                new_recipient = BankAccount("Андрей", Currency.RUB)
                bank.open_account(nataly, sender)
                bank.open_account(andrey, recipient)
                bank.open_account(andrey, new_recipient)
                sender.deposit(Decimal("10000.00"))

                operations = [
                    ("100", recipient, 0),
                    ("100", recipient, 1),
                    ("1500", recipient, 2),
                    ("1500", new_recipient, 30),
                    ("100", new_recipient, 900),
                ]
                transactions = []
                for amount, target, minutes in operations:
                    now = start + timedelta(minutes = minutes)
                    account_clock.now.return_value = now
                    transaction_clock.now.return_value = now
                    transaction = Transaction("transfer", Decimal(amount), Currency.RUB, sender, target)
                    transactions.append(transaction)
                    queue.add_transaction(transaction, execute_at = now)
                    processor.process_queue(now)

                assert transactions[0].status == "completed"
                assert transactions[1].status == "completed"
                for transaction in transactions[2:]:
                    assert transaction.status == "rejected"
                assert sender.get_account_info()["balance"] == Decimal("9800.00")
                assert recipient.get_account_info()["balance"] == Decimal("200.00")
                assert new_recipient.get_account_info()["balance"] == 0
                assert queue.get_transactions() == []

                now = start + timedelta(days=1)
                account_clock.now.return_value = now
                transaction_clock.now.return_value = now
                recipient.status = AccountStatus.FROZEN
                failed = Transaction(
                    "transfer", Decimal("100"), Currency.RUB, sender, recipient
                )
                processor.process_transaction(failed)
                assert failed.status == "failed"

        suspicious = analyzer.get_suspicious_transactions()
        profile = analyzer.get_client_risk_profile(nataly)
        statistics = log.get_error_statistics()
        assert len(suspicious) == 4
        assert profile["counts"] == {"low": 2, "medium": 1, "high": 3}
        assert statistics["levels"] == {"error": 4, "critical": 3}
        assert len(log.filter_entries(level = LogLevel.CRITICAL, client_id = "nataly")) == 3

        log.save_to_file()
        saved = json.loads(Path(log.file_path).read_text(encoding="utf-8"))
        assert len(saved) == len(log.get_entries())
        print("подозрительные операции", suspicious)
        print("профиль клиента", profile)
        print("статистика ошибок", statistics)
        print("проверки аудита и риска прошли")
