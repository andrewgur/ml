from decimal import Decimal
from bank.accounts.bank_account import Currency
from bank.common.exceptions import InvalidOperationError
from bank.accounts.investment_account import InvestmentAccount

def test_investment_accounts() -> None:
    growth_rates = {
        "stocks": Decimal("0.10"),
        "bonds": Decimal("0.04"),
        "etf": Decimal("0.07"),
    }
    first_account = InvestmentAccount("Андрей", Currency.RUB)
    second_account = InvestmentAccount("Натали", Currency.USD)

    first_account.deposit(Decimal("10000.00"))
    first_account.invest("stocks", Decimal("5000.00"))
    first_account.invest("etf", Decimal("2000.00"))

    second_account.deposit(Decimal("8000.00"))
    second_account.invest("bonds", Decimal("4000.00"))
    second_account.invest("etf", Decimal("2000.00"))

    first_growth = first_account.project_yearly_growth(growth_rates)
    second_growth = second_account.project_yearly_growth(growth_rates)

    try:
        second_account.invest("random", Decimal("100.00"))
    except InvalidOperationError as error:
        print("актив проверен", error)
    else:
        raise AssertionError("недопустимый актив")

    assert first_growth == Decimal("640.0000")
    assert second_growth == Decimal("300.0000")
    assert first_account._balance == Decimal("3000.00")
    assert second_account._balance == Decimal("2000.00")

    print("инвестиционный счет 1", first_account.portfolio)
    print("ожидаемый прирост 1", first_growth)
    print("инвестиционный счет 2", second_account.portfolio)
    print("ожидаемый прирост 2", second_growth)
