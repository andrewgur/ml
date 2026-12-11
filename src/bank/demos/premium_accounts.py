from decimal import Decimal
from bank.accounts.bank_account import Currency
from bank.common.exceptions import InvalidOperationError
from bank.accounts.premium_account import PremiumAccount

def test_premium_accounts() -> None:
    first_account = PremiumAccount(
        "Натали",
        Currency.RUB,
        withdrawal_limit = Decimal("1000.00"),
        overdraft_limit = Decimal("500.00"),
        fixed_commission = Decimal("10.00"),
    )
    second_account = PremiumAccount(
        "Андрей",
        Currency.EUR,
        withdrawal_limit = Decimal("5000.00"),
        overdraft_limit = Decimal("1000.00"),
        fixed_commission = Decimal("20.00"),
    )

    first_account.deposit(Decimal("200.00"))
    first_account.withdraw(Decimal("300.00"))

    second_account.deposit(Decimal("1000.00"))
    second_account.withdraw(Decimal("600.00"))
    try:
        second_account.withdraw(Decimal("6000.00"))
    except InvalidOperationError as error:
        print("лимит снятия ок", error)
    else:
        raise AssertionError("превышен лимит снятия")

    assert first_account._balance == Decimal("-110.00")
    assert second_account._balance == Decimal("380.00")

    print("премиум 1", first_account)
    print("премиум 2", second_account)
