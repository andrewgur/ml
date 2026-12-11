from decimal import Decimal
from enum import Enum
from typing import Optional
from uuid import uuid4
from datetime import datetime
from zoneinfo import ZoneInfo
from bank.accounts.abstract_account import AbstractAccount
from bank.accounts.abstract_account import AccountStatus
from bank.common.exceptions import AccountClosedError, AccountFrozenError, InsufficientFundsError, InvalidOperationError

class Currency(str, Enum):
    RUB = "RUB"
    USD = "USD"
    EUR = "EUR"
    KZT = "KZT"
    CNY = "CNY"

class BankAccount(AbstractAccount):
    def __init__(
        self,
        owner: str,
        currency: Currency,
        account_id: Optional[str] = None,
    ) -> None:
        super().__init__(owner)
        self.owner = owner
        self.currency = currency
        self.account_id = account_id or uuid4().hex[:8]

        if not isinstance(owner, str) or not owner.strip():
            raise ValueError("имя владельца должно быть непустой строкой")

        if not isinstance(currency, Currency):
            raise ValueError("Валюта отсутствует")

    def __str__(self) -> str:
        return (
            f"тип {type(self).__name__}, "
            f"владелец {self.owner}, "
            f"счёт *{self.account_id[-4:]}, статус {self.status.value}, "
            f"баланс {self._balance:.2f} {self.currency.value}"
        )

    @property
    def status(self) -> AccountStatus:
        return self._status

    @status.setter
    def status(self, value: AccountStatus):
        if not isinstance(value, AccountStatus):
            raise TypeError("статус должен быть значением типа AccountStatus")
        self._status = value

    def _validate_active_status(self) -> None:
        self._validate_operation_time()
        if not self.status:
            raise ValueError("Статус отсутствует")
        
        if self.status is AccountStatus.CLOSED:
            raise AccountClosedError()
        
        if self.status is AccountStatus.FROZEN:
            raise AccountFrozenError()
        
        if self.status is not AccountStatus.ACTIVE:
            raise ValueError("Статус должен быть активный") 
        
    @staticmethod
    def _validate_operation_time() -> None:
        now = datetime.now(ZoneInfo("Europe/Moscow"))
        if now.hour < 5:
            raise InvalidOperationError("операции запрещены с 00 до 05")

    @staticmethod
    def _validate_non_negative_decimal(
        value: Decimal,
        field_name: str,
    ) -> None:
        if not isinstance(value, Decimal):
            raise TypeError(f"{field_name} должен быть значением типа Decimal")
        if value < 0:
            raise InvalidOperationError(
                f"{field_name} не может быть отрицательным"
            )

    @classmethod
    def _validate_amount(cls, amount: Decimal) -> None:
        cls._validate_non_negative_decimal(amount, "amount")
        if amount == 0:
            raise InvalidOperationError("сумма должна быть больше нуля")

    def deposit(self, amount: Decimal) -> None:
        self._validate_active_status()
        self._validate_amount(amount)
        self._balance += amount

    def withdraw(self, amount: Decimal) -> None:
        self._validate_active_status()
        self._validate_amount(amount)
        if amount > self._balance:
            raise InsufficientFundsError()
        self._balance -= amount

    def get_account_info(self) -> dict:
        return {
            "owner": self.owner,
            "account_id": str(self.account_id)[-4:],
            "status": self.status,
            "balance": self._balance,
            "currency": self.currency
        }
        
