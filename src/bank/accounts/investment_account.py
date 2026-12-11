from decimal import Decimal
from typing import Dict, Optional
from bank.accounts.bank_account import BankAccount, Currency
from bank.common.exceptions import InsufficientFundsError, InvalidOperationError

class InvestmentAccount(BankAccount):
    ALLOWED_ASSET_TYPES = frozenset({"stocks", "bonds", "etf"})

    def __init__(
        self,
        owner: str,
        currency: Currency,
        account_id: Optional[str] = None,
    ) -> None:
        super().__init__(owner, currency, account_id)
        self._portfolio = {}
        for asset_type in self.ALLOWED_ASSET_TYPES:
            self._portfolio[asset_type] = Decimal("0.00")

    @property
    def portfolio(self):
        return dict(self._portfolio)

    def withdraw(self, amount: Decimal) -> None:
        super().withdraw(amount)

    def get_account_info(self) -> dict:
        info = super().get_account_info()
        info["portfolio"] = self.portfolio
        return info

    def __str__(self) -> str:
        asset_descriptions = []

        for asset_type, amount in self._portfolio.items():
            description = f"{asset_type}: {amount}"
            asset_descriptions.append(description)

        assets = ", ".join(asset_descriptions)
        return f"{super().__str__()}, портфель ({assets})"

    @classmethod
    def _validate_asset_type(cls, asset_type: str) -> None:
        if asset_type not in cls.ALLOWED_ASSET_TYPES:
            raise InvalidOperationError("недопустимый тип актива")

    def invest(self, asset_type, amount: Decimal) -> None:
        self._validate_asset_type(asset_type)
        self._validate_active_status()
        self._validate_amount(amount)

        if amount > self._balance:
            raise InsufficientFundsError("недостаточно средств")

        self._balance -= amount
        self._portfolio[asset_type] += amount

    def project_yearly_growth(self, growth_rates: Dict) -> Decimal:
        if not isinstance(growth_rates, Dict):
           raise TypeError("growth_rates должен быть dict")

        for asset_type, rate in growth_rates.items():
            self._validate_asset_type(asset_type)
            self._validate_non_negative_decimal(rate, f"growth_rate[{asset_type}]")

        expected_growth = Decimal("0.00")

        for asset_type, inversted_amount in self._portfolio.items():
            if inversted_amount == 0:
                continue
            if asset_type not in growth_rates:
                raise InvalidOperationError(f"не указана ставка актива {asset_type}")
            expected_growth += inversted_amount * growth_rates[asset_type]

        return expected_growth
