from bank.abstract_account import AccountStatus

from . import main

from decimal import Decimal
from bank.bank_account import BankAccount, Currency
from bank.exceptions import AccountFrozenError

def main() -> None:
    active_account = BankAccount("Анна", currency = Currency.RUB)

    frozen_account = BankAccount("Иван", currency = Currency.USD)
    frozen_account.status = AccountStatus.FROZEN

    print("Активный счёт", active_account.get_account_info())
    print("Замороженный счёт", frozen_account.get_account_info())

    try:
        frozen_account.deposit(Decimal("100.00"))
    except AccountFrozenError as error:
        print("Пополнение запрещено", error)
    else:
        raise AssertionError("Пополнение замороженного счёта прошло")

    try:
        frozen_account.withdraw(Decimal("50.00"))
    except AccountFrozenError as error:
        print("Снятие запрещено.", error)
    else:
        raise AssertionError("Снятие с замороженного счёта прошло")

    active_account.deposit(Decimal("1000.00"))
    active_account.withdraw(Decimal("250.00"))

    info = active_account.get_account_info()
    assert Decimal(info["balance"]) == Decimal("750.00")
    assert Decimal(
        frozen_account.get_account_info()["balance"]
    ) == Decimal("0.00")

    print("После пополнения и снятия", info)
    print("Все проверки пройдены")


if __name__ == "__main__":
    main()
