from decimal import Decimal
from typing import Optional
from bank.accounts.bank_account import BankAccount, Currency
from bank.common.exceptions import InsufficientFundsError

class SavingsAccount(BankAccount):
    def __init__(
        self,
        owner: str,
        currency: Currency,
        min_balance: Decimal,
        monthly_interest_rate: Decimal,
        account_id: Optional[str] = None,
    ) -> None:
        self._validate_non_negative_decimal(min_balance, "min_balance")
        self._validate_non_negative_decimal(
            monthly_interest_rate,
            "monthly_interest_rate",
        )

        super().__init__(owner, currency, account_id)
        self.min_balance = min_balance
        self.monthly_interest_rate = monthly_interest_rate

    def withdraw(self, amount: Decimal) -> None:
        self._validate_active_status()
        self._validate_amount(amount)

        if self._balance - amount < self.min_balance:
            raise InsufficientFundsError(
                f"на счету должен остаться минимальный остаток "
                f"{self.min_balance:.2f} {self.currency.value}"
            )

        self._balance -= amount

    def apply_monthly_interest(self) -> Decimal:
        self._validate_active_status()
        interest = (self._balance * self.monthly_interest_rate).quantize(
            Decimal("0.01")
        )
        self._balance += interest
        return interest

    def get_account_info(self) -> dict:
        info = super().get_account_info()
        info["min_balance"] = self.min_balance
        info["monthly_interest_rate"] = self.monthly_interest_rate
        return info

    def __str__(self) -> str:
        return (
            f"{super().__str__()}, "
            f"мин остаток {self.min_balance} {self.currency.value}, "
            f"ставка {self.monthly_interest_rate}"
        )
