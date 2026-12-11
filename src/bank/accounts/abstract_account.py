from abc import ABC, abstractmethod
from decimal import Decimal
from enum import Enum
from uuid import uuid4

class AccountStatus(Enum):
    ACTIVE = "активный"
    FROZEN = "замороженный"
    CLOSED = "закрытый"

class AbstractAccount(ABC):
    def __init__(self, owner: str) -> None:
        self.account_id = uuid4()
        self.owner = owner
        self._balance = Decimal("0.00")
        self.status = AccountStatus.ACTIVE

    @abstractmethod
    def deposit(self, amount: Decimal) -> None:
        raise NotImplemented("метод не имплементирован")

    @abstractmethod
    def withdraw(self, amount: Decimal) -> None:
        raise NotImplemented("метод не имплементирован")

    @abstractmethod
    def get_account_info(self):
        raise NotImplemented("метод не имплементирован")
