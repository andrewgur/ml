from datetime import datetime, timezone
from decimal import Decimal
from typing import Optional
from uuid import uuid4

from bank.common.validators import validate_decimal, validate_non_empty_string
from bank.accounts.bank_account import BankAccount, Currency

class Transaction:
    ALLOWED_STATUSES = {
        "pending", 
        "processing", 
        "completed", 
        "failed", 
        "rejected", 
        "cancelled"
    }
    transaction_id: str
    transaction_type: str
    amount: Decimal
    currency: Currency
    commission: Decimal
    sender: BankAccount
    recipient: BankAccount
    is_external: bool
    status: str
    rejection_reason: Optional[str]
    created_at: datetime
    updated_at: datetime
    processed_at: Optional[datetime]
    attempts: int

    def __init__(
        self,
        transaction_type: str,
        amount: Decimal,
        currency: Currency,
        sender: BankAccount,
        recipient: BankAccount,
        is_external: bool = False,
        transaction_id: Optional[str] = None,
    ) -> None:
        transaction_type = validate_non_empty_string(
            transaction_type, "transaction_type"
        )
        validate_decimal(amount)
    
        if not isinstance(currency, Currency):
            raise TypeError("currency должен быть Currency")
        
        if not isinstance(sender, BankAccount):
            raise TypeError("sender должен быть BankAccount")
        
        if not isinstance(recipient, BankAccount):
            raise TypeError("recipient должен быть BankAccount")

        if not isinstance(is_external, bool):
            raise TypeError("is_external должен быть bool")

        if transaction_id is None:
            transaction_id = uuid4().hex
        else:
            transaction_id = validate_non_empty_string(transaction_id, "transaction_id")

        self.transaction_id = transaction_id
        self.transaction_type = transaction_type
        self.amount = amount
        self.currency = currency
        self.sender = sender
        self.recipient = recipient
        self.is_external = is_external
        self.commission = Decimal("0.00")
        self.status = "pending"
        self.rejection_reason = None
        self.created_at = datetime.now(timezone.utc)
        self.updated_at = self.created_at
        self.processed_at = None
        self.attempts = 0
        
    def set_status(
        self,
        status: str,
        rejection_reason: Optional[str] = None,
    ) -> None:
        status = validate_non_empty_string(status, "status")
        if status not in self.ALLOWED_STATUSES:
            raise ValueError("недопустимый статус транзакции")

        if rejection_reason is not None:
            rejection_reason = validate_non_empty_string(rejection_reason, "rejection_reason")
            if status not in {"failed", "rejected", "cancelled"}:
                raise ValueError("причина отказа не подходит этому статусу")

        if self.status in {"completed", "rejected", "cancelled"}:
            raise ValueError("транзакция уже завершена")

        self.status = status
        self.rejection_reason = rejection_reason
        self.updated_at = datetime.now(timezone.utc)
        self.processed_at = None
        if status in {"completed", "failed", "rejected", "cancelled"}:
            self.processed_at = self.updated_at

    def get_transaction_info(self) -> dict:
        return dict(vars(self))
