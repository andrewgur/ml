from datetime import datetime, timezone
from decimal import Decimal
from unittest.mock import patch

from bank.accounts.bank_account import BankAccount, Currency
from bank.transaction.transaction import Transaction
from bank.transaction.transaction_processor import TransactionProcessor
from bank.transaction.transaction_queue import TransactionQueue

def test_transactions() -> None:
    with patch("bank.accounts.bank_account.datetime") as clock:
        clock.now.return_value = datetime(2026, 12, 8, 12)
        now = datetime.now(timezone.utc)
        sender = BankAccount("Натали", Currency.RUB)
        recipient = BankAccount("Андрей", Currency.USD)
        sender.deposit(Decimal("10000.00"))

        queue = TransactionQueue()
        processor = TransactionProcessor(
            queue = queue,
            exchange_rates = {(Currency.RUB, Currency.USD): Decimal("0.01")},
            external_commission_rate = Decimal("0.01"),
        )

        transactions = []
        for _ in range(10):
            transaction = Transaction(
                transaction_type = "transfer",
                amount = Decimal("100.00"),
                currency = Currency.RUB,
                sender = sender,
                recipient = recipient,
                is_external = True,
            )
            transactions.append(transaction)
            queue.add_transaction(transaction, execute_at=now)

        assert len(queue.get_transactions()) == 10
        processed = processor.process_queue(now)
        assert len(processed) == 10
        assert queue.get_transactions() == []
        assert processor.errors == []

        for transaction in transactions:
            assert transaction.status == "completed"
            assert transaction.commission == Decimal("1.00")
            assert transaction.attempts == 1
            assert transaction.processed_at is not None
            
            print(
                "транзакция", transaction.transaction_id,
                "статус", transaction.status,
                "сумма", transaction.amount, transaction.currency.value,
                "комиссия", transaction.commission,
            )

        assert sender.get_account_info()["balance"] == Decimal("8990.00")
        assert recipient.get_account_info()["balance"] == Decimal("10.00")
        print("баланс отправителя", sender.get_account_info()["balance"], "RUB")
        print("баланс получателя", recipient.get_account_info()["balance"], "USD")
        print("выполнено")
