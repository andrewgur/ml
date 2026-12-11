from decimal import Decimal
from bank.accounts.bank_account import Currency
from bank.common.exceptions import InsufficientFundsError
from bank.accounts.savings_account import SavingsAccount

def test_savings_accounts() -> None:
    first_account = SavingsAccount(
        "Натали",
        Currency.RUB,
        min_balance = Decimal("500.00"),
        monthly_interest_rate = Decimal("0.01"),
    )
    second_account = SavingsAccount(
        "Андрей",
        Currency.USD,
        min_balance = Decimal("100.00"),
        monthly_interest_rate = Decimal("0.005"),
    )

    first_account.deposit(Decimal("2000.00"))
    first_account.withdraw(Decimal("1000.00"))
    interest = first_account.apply_monthly_interest()

    second_account.deposit(Decimal("500.00"))
    try:
        second_account.withdraw(Decimal("450.00"))
    except InsufficientFundsError as error:
        print("минимальный остаток", error)
    else:
        raise AssertionError("снятие нарушило мин остаток")

    assert first_account._balance == Decimal("1010.00")
    assert interest == Decimal("10.00")
    assert second_account._balance == Decimal("500.00")

    print("накопительный 1", first_account)
    print("накопительный 2", second_account)
