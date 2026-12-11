from decimal import Decimal
from bank.accounts.abstract_account import AccountStatus
from bank.accounts.bank_account import BankAccount, Currency
from bank.common.exceptions import AccountFrozenError

def test_bank_accounts() -> None:
    active_account = BankAccount("Натали", currency=Currency.RUB)

    frozen_account = BankAccount("Андрей", currency=Currency.USD)
    frozen_account.status = AccountStatus.FROZEN

    print("активный счет", active_account.get_account_info())
    print("замороженный счет", frozen_account.get_account_info())

    try:
        frozen_account.deposit(Decimal("100.00"))
    except AccountFrozenError as error:
        print("пополнение запрещено", error)
    else:
        raise AssertionError("пополнение замороженного счета прошло")

    try:
        frozen_account.withdraw(Decimal("50.00"))
    except AccountFrozenError as error:
        print("снятие запрещено", error)
    else:
        raise AssertionError("снятие с замороженного счета прошло")

    active_account.deposit(Decimal("1000.00"))
    active_account.withdraw(Decimal("250.00"))

    info = active_account.get_account_info()
    assert Decimal(info["balance"]) == Decimal("750.00")
    assert Decimal(
        frozen_account.get_account_info()["balance"]
    ) == Decimal("0.00")

    print("после пополнения и снятия", info)
