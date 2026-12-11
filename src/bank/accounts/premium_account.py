from decimal import Decimal
from typing import Optional
from bank.accounts.bank_account import BankAccount, Currency
from bank.common.exceptions import InsufficientFundsError, InvalidOperationError

class PremiumAccount(BankAccount):
    def __init__(
        self,
        owner: str,
        currency: Currency,
        withdrawal_limit: Decimal = Decimal("1000000.00"),
        overdraft_limit: Decimal = Decimal("100000.00"),
        fixed_commission: Decimal = Decimal("100.00"),
        account_id: Optional[str] = None,
    ) -> None:
        self._validate_amount(withdrawal_limit)
        self._validate_non_negative_decimal(
            overdraft_limit,
            "overdraft_limit",
        )
        self._validate_non_negative_decimal(
            fixed_commission,
            "fixed_commission",
        )

        super().__init__(owner, currency, account_id)
        self.withdrawal_limit = withdrawal_limit
        self.overdraft_limit = overdraft_limit
        self.fixed_commission = fixed_commission

    def withdraw(self, amount: Decimal) -> None:
        self._validate_active_status()
        self._validate_amount(amount)

        if amount > self.withdrawal_limit:
            raise InvalidOperationError(
                f"сумма превышает лимит снятия "
                f"{self.withdrawal_limit:.2f} {self.currency.value}"
            )

        total_debit = amount + self.fixed_commission
        available_funds = self._balance + self.overdraft_limit

        if total_debit > available_funds:
            raise InsufficientFundsError(
                "недостаточно средств с учётом овердрафта и комиссии"
            )

        self._balance -= total_debit

    def get_account_info(self) -> dict:
        info = super().get_account_info()
        info["withdrawal_limit"] = self.withdrawal_limit
        info["overdraft_limit"] = self.overdraft_limit
        info["fixed_commission"] = self.fixed_commission
        return info

    def __str__(self) -> str:
        return (
            f"{super().__str__()}, "
            f"лимит снятия {self.withdrawal_limit} {self.currency.value}, "
            f"овердрафт {self.overdraft_limit} {self.currency.value}, "
            f"комиссия {self.fixed_commission} {self.currency.value}"
        )
