from decimal import Decimal
from typing import Optional
from .bank_account import BankAccount, Currency
from .exceptions import InsufficientFundsError, InvalidOperationError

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
