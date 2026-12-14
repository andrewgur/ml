from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from unittest.mock import patch

from bank.accounts.bank_account import BankAccount, Currency
from bank.accounts.investment_account import InvestmentAccount
from bank.accounts.premium_account import PremiumAccount
from bank.accounts.savings_account import SavingsAccount
from bank.bank import Bank
from bank.client.client import Client
from bank.security.audit_log import AuditLog, LogLevel
from bank.security.risk_analyzer import RiskAnalyzer
from bank.transaction.transaction import Transaction
from bank.transaction.transaction_processor import TransactionProcessor
from bank.transaction.transaction_queue import TransactionQueue

def create_accounts(bank):
    accounts = {}
    names = ["Андрей", "Натали", "Кот", "Собака", "Олег"]
    for number, name in enumerate(names, start = 1):
        client = Client(name, f"client-{number}", "active", [], {}, date(1990, 1, 1))
        bank.add_client(client, f"demo-{number}")

        main_account = BankAccount(name, Currency.RUB)
        if name in ("Андрей", "Натали"):
            second_account = SavingsAccount(name, Currency.RUB, Decimal("100"), Decimal("0.01"))
        elif name in ("Кот", "Собака"):
            second_account = PremiumAccount(name, Currency.RUB)
        else:
            second_account = InvestmentAccount(name, Currency.RUB)

        for account in (main_account, second_account):
            bank.open_account(client, account)
            account.deposit(Decimal(1000 * number))
        accounts[name] = (main_account, second_account)
    return accounts


def simulate(bank, accounts, start, transaction_clock):
    queue = TransactionQueue()
    processor = TransactionProcessor(queue, {}, Decimal("0.01"), bank=bank)
    transactions = []
    routes = [
        ("Андрей", "Натали", "Кот"),
        ("Натали", "Кот", "Собака"),
        ("Кот", "Собака", "Олег"),
        ("Собака", "Олег", "Андрей"),
        ("Олег", "Андрей", "Натали"),
    ]

    now = start
    rounds = ["обычный"] * 6 + ["крупный", "самому себе"]
    for kind in rounds:
        transaction_clock.now.return_value = now
        for name, regular_name, new_name in routes:
            sender = accounts[name][0]
            recipient = accounts[regular_name][1]
            amount = Decimal("50")
            if kind == "крупный":
                recipient = accounts[new_name][1]
                amount = Decimal("600")
            elif kind == "самому себе":
                recipient = sender

            transaction = Transaction(
                "transfer", amount, Currency.RUB, sender, recipient,
                transaction_id=f"T{len(transactions) + 1:02}",
            )
            queue.add_transaction(transaction, execute_at=now)
            bank.log_transaction(transaction, LogLevel.INFO, "добавлен в очередь")
            transactions.append(transaction)

        for transaction in processor.process_queue(now):
            if transaction.status == "rejected":
                bank.log_transaction(transaction, LogLevel.WARNING, f"перевод отклонен:{transaction.rejection_reason}")
        now += timedelta(minutes = 15)
    return transactions

def print_client_history(bank, client, transactions):
    print(f"счета клиента {client.full_name}")
    for account in bank.search_accounts(client = client):
        print(account)

    print(f"история переводов клиента {client.full_name}")
    for tx in transactions:
        if tx.sender.account_id in client.account_numbers or tx.recipient.account_id in client.account_numbers:
            print(tx.transaction_id, tx.sender.owner, "→", tx.recipient.owner, tx.amount, tx.currency.value, tx.status, tx.rejection_reason or "")

def print_reports(bank, transactions):
    print("подозрительные операции")
    for item in bank.risk_analyzer.get_suspicious_transactions():
        print(item["transaction_id"], item["risk_level"], " и ".join(item["reasons"]))

    print("топ 3 клиентов по балансу в he,kz[]")
    for place, row in enumerate(bank.get_clients_ranking(Currency.RUB)[:3], start=1):
        print(place, row["client"].full_name, row["balance"], "RUB")

    completed = 0
    rejected = 0
    for transaction in transactions:
        if transaction.status == "completed":
            completed += 1
        elif transaction.status == "rejected":
            rejected += 1

    print(f"всего переводов {len(transactions)} выполнено {completed} "
          f"отклонено {rejected}")
    for currency, balance in bank.get_total_balance().items():
        print("общий баланс", balance, currency.value)


def main():
    log = AuditLog("logs/bank_simulation.json")
    bank = Bank(RiskAnalyzer({Currency.RUB: Decimal("500")}), log)
    start = datetime(2026, 12, 14, 9, tzinfo = timezone.utc)
    # дневное время
    with patch("bank.accounts.bank_account.datetime") as account_clock, \
         patch("bank.transaction.transaction.datetime") as transaction_clock:
        account_clock.now.return_value = start
        accounts = create_accounts(bank)
        transactions = simulate(bank, accounts, start, transaction_clock)

    print(f"клиентов {len(bank.clients)} счетов {len(bank.accounts)}")
    for entry in log.get_entries():
        print(entry["transaction_id"], entry["message"])
    print_client_history(bank, bank.clients["client-1"], transactions)
    print_reports(bank, transactions)
    log.save_to_file()
    print("журнал сохранен ", log.file_path)

if __name__ == "__main__":
    main()
