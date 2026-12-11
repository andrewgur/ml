from datetime import timedelta
from decimal import Decimal
from typing import Dict, List
from zoneinfo import ZoneInfo

from bank.accounts.bank_account import Currency
from bank.client.client import Client
from bank.transaction.transaction import Transaction
from bank.common.validators import validate_decimal, validate_non_empty_string, validate_time

class RiskAnalyzer:
    history: List[Transaction]

    def __init__(
        self,
        large_amount_limits: Dict[Currency, Decimal],
        frequent_operations_limit: int = 5,
        time_window: timedelta = timedelta(minutes=10),
        timezone_name: str = "Europe/Moscow",
    ) -> None:
        if not isinstance(large_amount_limits, dict):
            raise TypeError("пороги сумм должны быть словарем")
        for currency, amount in large_amount_limits.items():
            if not isinstance(currency, Currency):
                raise TypeError("валюта должна быть Currency")
            validate_decimal(amount)
            if amount == 0:
                raise ValueError("порог суммы должен быть больше нуля")

        if type(frequent_operations_limit) is not int or frequent_operations_limit <= 0:
            raise ValueError("лимит операций должен быть целым числом больше нуля")
        if not isinstance(time_window, timedelta) or time_window <= timedelta(0):
            raise ValueError("период должен быть положительным timedelta")
        timezone_name = validate_non_empty_string(timezone_name, "timezone_name")

        self.timezone = ZoneInfo(timezone_name)
        self.large_amount_limits = dict(large_amount_limits)
        self.frequent_operations_limit = frequent_operations_limit
        self.time_window = time_window
        self.history = []
        self.assessments: Dict[str, dict] = {}

    @staticmethod
    def _validate_transaction(transaction: Transaction) -> None:
        if not isinstance(transaction, Transaction):
            raise TypeError("transaction должен быть Transaction")
        validate_time(transaction.created_at)

    def is_large_amount(self, transaction: Transaction) -> bool:
        self._validate_transaction(transaction)
        if transaction.currency not in self.large_amount_limits:
            raise ValueError("для валюты не задан порог суммы")
        return transaction.amount >= self.large_amount_limits[transaction.currency]

    def has_frequent_operations(self, transaction: Transaction) -> bool:
        self._validate_transaction(transaction)
        start_time = transaction.created_at - self.time_window
        transaction_ids = {transaction.transaction_id}

        for previous in self.history:
            if previous.sender.account_id != transaction.sender.account_id:
                continue
            if start_time <= previous.created_at <= transaction.created_at:
                transaction_ids.add(previous.transaction_id)

        return len(transaction_ids) >= self.frequent_operations_limit

    def is_new_recipient(self, transaction: Transaction) -> bool:
        self._validate_transaction(transaction)
        for previous in self.history:
            if previous.transaction_id == transaction.transaction_id:
                continue
            if previous.created_at >= transaction.created_at:
                continue
            if previous.status != "completed" or previous.transaction_type != "transfer":
                continue
            if previous.processed_at is None:
                continue
            if previous.processed_at > transaction.created_at:
                continue
            if previous.sender.account_id != transaction.sender.account_id:
                continue
            if previous.recipient.account_id == transaction.recipient.account_id:
                return False
        return True

    def is_night_operation(self, transaction: Transaction) -> bool:
        self._validate_transaction(transaction)
        local_time = transaction.created_at.astimezone(self.timezone)
        return local_time.hour < 5

    def analyze_transaction(self, transaction: Transaction) -> dict:
        reasons = []
        if self.is_large_amount(transaction):
            reasons.append("крупная сумма")
        if self.has_frequent_operations(transaction):
            reasons.append("частые операции")
        if self.is_new_recipient(transaction):
            reasons.append("новый получатель")
        if self.is_night_operation(transaction):
            reasons.append("операция ночью")

        risk_level = "low"
        if len(reasons) == 1:
            risk_level = "medium"
        elif len(reasons) >= 2:
            risk_level = "high"

        return {
            "transaction_id": transaction.transaction_id,
            "risk_level": risk_level,
            "reasons": reasons,
        }

    def record_transaction(self, transaction: Transaction) -> None:
        self._validate_transaction(transaction)
        for previous in self.history:
            if previous.transaction_id == transaction.transaction_id:
                return
        self.assessments[transaction.transaction_id] = self.analyze_transaction(transaction)
        self.history.append(transaction)

    def get_suspicious_transactions(self) -> List[dict]:
        results = []
        for transaction in self.history:
            result = self.assessments[transaction.transaction_id]
            if result["risk_level"] != "low":
                results.append({
                    "transaction_id": result["transaction_id"],
                    "risk_level": result["risk_level"],
                    "reasons": list(result["reasons"]),
                })
        return results

    def get_client_risk_profile(self, client: Client) -> dict:
        if not isinstance(client, Client):
            raise TypeError("client должен быть Client")

        counts = {"low": 0, "medium": 0, "high": 0}
        for transaction in self.history:
            if transaction.sender.account_id not in client.account_numbers:
                continue
            result = self.assessments[transaction.transaction_id]
            counts[result["risk_level"]] += 1

        risk_level = "low"
        if counts["high"] > 0:
            risk_level = "high"
        elif counts["medium"] > 0:
            risk_level = "medium"

        return {
            "client_id": client.client_id,
            "risk_level": risk_level,
            "counts": counts,
        }
