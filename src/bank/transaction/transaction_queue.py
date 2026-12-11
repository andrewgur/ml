from datetime import datetime, timezone
from typing import List, Optional

from bank.common.validators import validate_time
from bank.transaction.transaction import Transaction

class TransactionQueue:
    def __init__(self) -> None:
        self._items: List[dict] = []

    @staticmethod
    def _validate_priority(priority: int) -> None:
        if type(priority) is not int:
            raise TypeError("priority должен быть целым числом")

    def _find_item(self, transaction: Transaction) -> dict:
        if not isinstance(transaction, Transaction):
            raise TypeError("transaction должен быть Transaction")
        for item in self._items:
            if item["transaction"] is transaction:
                return item
        raise ValueError("транзакция не найдена в очереди")

    def add_transaction(
        self,
        transaction: Transaction,
        priority: int = 0,
        execute_at: Optional[datetime] = None,
    ) -> None:
        if not isinstance(transaction, Transaction):
            raise TypeError("transaction должен быть Transaction")
        self._validate_priority(priority)
        if execute_at is None:
            execute_at = datetime.now(timezone.utc)
        validate_time(execute_at)

        if transaction.status not in {"pending", "failed"}:
            raise ValueError("транзакцию нельзя добавить")
        for item in self._items:
            if item["transaction"].transaction_id == transaction.transaction_id:
                raise ValueError("транзакция уже в очереди")

        transaction.set_status("pending")
        self._items.append({
            "transaction": transaction,
            "priority": priority,
            "execute_at": execute_at,
        })

    def get_next_transaction(self, now: datetime) -> Optional[Transaction]:
        validate_time(now)
        next_item = None

        for item in self._items:
            if item["transaction"].status != "pending":
                continue
            if item["execute_at"] > now:
                continue
            if next_item is None or item["priority"] > next_item["priority"]:
                next_item = item

        if next_item is None:
            return None

        transaction = next_item["transaction"]
        transaction.set_status("processing")
        self._items.remove(next_item)
        return transaction

    def cancel_transaction(self, transaction: Transaction) -> None:
        item = self._find_item(transaction)
        transaction.set_status("cancelled")
        self._items.remove(item)

    def change_priority(self, transaction: Transaction, priority: int) -> None:
        self._validate_priority(priority)
        item = self._find_item(transaction)
        item["priority"] = priority

    def reschedule_transaction(
        self,
        transaction: Transaction,
        execute_at: datetime,
    ) -> None:
        validate_time(execute_at)
        item = self._find_item(transaction)
        item["execute_at"] = execute_at

    def get_transactions(self) -> List[Transaction]:
        transactions = []
        for item in self._items:
            transactions.append(item["transaction"])
        return transactions
