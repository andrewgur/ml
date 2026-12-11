from datetime import date, datetime
from decimal import Decimal
from unittest.mock import patch
from bank.accounts.abstract_account import AccountStatus
from bank.bank import Bank
from bank.accounts.bank_account import BankAccount, Currency
from bank.client.client import Client
from bank.common.exceptions import AccountFrozenError, InvalidOperationError

def test_bank_system() -> None:
    with patch("bank.accounts.bank_account.datetime") as clock:
        clock.now.return_value = datetime(2026, 12, 4, 12)
        bank = Bank()
        nataly = Client("Натали", "nataly", "active", [], {}, date(1990, 1, 1))
        andrew = Client("Андрей", "andrew", "active", [], {}, date(1995, 1, 1))
        bank.add_client(nataly, "nataly-secret")
        bank.add_client(andrew, "andrew-secret")
        first = BankAccount("Натали", Currency.RUB)
        second = BankAccount("Андрей", Currency.RUB)
        bank.open_account(nataly, first)
        bank.open_account(andrew, second)
        first.deposit(Decimal("1000.00"))
        second.deposit(Decimal("500.00"))
        assert bank.search_accounts(client = nataly) == [first]
        assert bank.authenticate_client(nataly, "nataly-secret")

        for attempt in range(3):
            assert not bank.authenticate_client(andrew, "wrong")
        assert bank.blocked_clients["andrew"]
        assert not bank.authenticate_client(andrew, "andrew-secret")

        bank.freeze_account(first)
        try:
            first.withdraw(Decimal("100.00"))
        except AccountFrozenError:
            print("замороженный счет защищен")
        else:
            raise AssertionError("снятие с замороженного счета прошло")
        bank.unfreeze_account(first)
        assert first.status is AccountStatus.ACTIVE
        assert bank.get_total_balance()[Currency.RUB] == Decimal("1500.00")
        assert bank.get_clients_ranking(Currency.RUB)[0]["client"] is nataly

        clock.now.return_value = datetime(2026, 12, 4, 0)
        try:
            first.deposit(Decimal("10.00"))
        except InvalidOperationError:
            print("ночные операции запрещены")
        else:
            raise AssertionError("ночная операция прошла")
        assert first.get_account_info()["balance"] == Decimal("1000.00")

        clock.now.return_value = datetime(2026, 12, 4, 5)
        first.withdraw(Decimal("1000.00"))
        bank.close_account(first)
        assert first.status is AccountStatus.CLOSED
        print("проверки системы банка прошли")
