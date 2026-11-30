from decimal import Decimal
from enum import Enum
from uuid import uuid4, UUID
from bank.abstract_account import AbstractAccount
from bank.abstract_account import AccountStatus
from bank.exceptions import AccountClosedError, AccountFrozenError, InsufficientFundsError, InvalidOperationError

class Currency(str, Enum):
    RUB = "RUB"
    USD = "USD"
    EUR = "EUR"
    KZT = "KZT"
    CNY = "CNY"

class BankAccount(AbstractAccount):
    def __init__(self, owner: str, currency: Currency, account_id: UUID = uuid4()) -> None:
        super().__init__(owner)
        self.owner = owner
        self.currency = currency
        self.account_id = account_id

        if not self.account_id:
            self.account_id = uuid4()

        if not isinstance(owner, str):
            raise ValueError("Владелец - не пустая строка")

        if not isinstance(currency, Currency):
            raise ValueError("Валюта отсутствует")

    def __str__(self) -> str:
        return str(self.get_account_info())

    @property
    def status(self) -> AccountStatus:
        return self._status

    @status.setter
    def status(self, value: AccountStatus):
        if not isinstance(value, AccountStatus):
            raise TypeError("статус должен быть значением типа AccountStatus")
        self._status = value

    def _validate_active_status(self) -> None:
        if not self.status:
            raise ValueError("Статус отсутствует")
        
        if self.status is AccountStatus.CLOSED:
            raise AccountClosedError()
        
        if self.status is AccountStatus.FROZEN:
            raise AccountFrozenError()
        
        if self.status is not AccountStatus.ACTIVE:
            raise ValueError("Статус должен быть активный") 
        
    @staticmethod
    def _validate_amount(amount) -> None:
        if not isinstance(amount, Decimal):
            raise TypeError("amount должен быть значением типа Decimal")

    def deposit(self, amount: Decimal) -> None:
        self._validate_active_status()
        self._validate_amount(amount)
        if amount <= 0:
            raise InvalidOperationError()
        self._balance += amount

    def withdraw(self, amount: Decimal) -> None:
        self._validate_active_status()
        if self._balance <= 0:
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
        
