from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Dict, List, Tuple, Optional
from bank.bank import Bank
from bank.security.audit_log import LogLevel
from bank.accounts.bank_account import BankAccount, Currency
from bank.accounts.premium_account import PremiumAccount
from bank.accounts.savings_account import SavingsAccount
from bank.common.exceptions import AccountFrozenError, InsufficientFundsError, AccountError
from bank.common.validators import validate_decimal, validate_time
from bank.transaction.transaction import Transaction
from bank.transaction.transaction_queue import TransactionQueue

class TransactionProcessor:
    def __init__(
        self,
        queue: TransactionQueue,
        exchange_rates: Dict[Tuple[Currency, Currency], Decimal],
        external_commission_rate: Decimal,
        max_retries: int = 3,
        retry_delay: timedelta = timedelta(minutes=1),
        bank: Optional[Bank] = None,
    ) -> None:
        if not isinstance(queue, TransactionQueue):
            raise TypeError("queue должен быть TransactionQueue")
        if not isinstance(exchange_rates, dict):
            raise TypeError("exchange_rates должен быть словарем")
        validate_decimal(external_commission_rate)
        if type(max_retries) is not int or max_retries < 0:
            raise ValueError("max_retries должен быть целым числом и бтльшн нуля")
        if not isinstance(retry_delay, timedelta) or retry_delay <= timedelta(0):
            raise ValueError("retry_delay должен быть положительным timedelta")

        if bank is not None and not isinstance(bank, Bank):
            raise TypeError("bank должен быть Bank")
        self.bank = bank
        self.queue = queue
        self.exchange_rates = dict(exchange_rates)
        self.external_commission_rate = external_commission_rate
        self.max_retries = max_retries
        self.retry_delay = retry_delay
        self.errors: List[dict] = []
        self._completed_ids = set()

    def validate_transaction(self, transaction: Transaction) -> None:
        if not isinstance(transaction, Transaction):
            raise TypeError("transaction должен быть Transaction")
        if not isinstance(transaction.currency, Currency):
            raise TypeError("currency должен быть Currency")
        validate_decimal(transaction.amount)
        if transaction.amount <= 0:
            raise ValueError("amount должнен быть больше нуля")
        if not isinstance(transaction.sender, BankAccount):
            raise TypeError("sender должен быть BankAccount")
        if not isinstance(transaction.recipient, BankAccount):
            raise TypeError("recipient должен быть BankAccount")
        if transaction.sender.account_id == transaction.recipient.account_id:
            raise ValueError("тот же счет")

        sender = transaction.sender
        sender._validate_active_status()
        transaction.recipient._validate_active_status()
        balance = sender.get_account_info()["balance"]
        if balance < 0 and not isinstance(sender, PremiumAccount):
            raise InsufficientFundsError("перевод при отрицательном балансе")

        commission = self.calculate_commission(transaction)
        debit = self.convert_currency(transaction.amount + commission, transaction.currency, sender.currency)
        credit = self.convert_currency(transaction.amount, transaction.currency, transaction.recipient.currency)
        if debit == 0 or credit == 0:
            raise ValueError("сумма после конвертации равна 0")

        available = balance
        if isinstance(sender, PremiumAccount):
            if debit > sender.withdrawal_limit:
                raise ValueError("превышен лимит")
            available += sender.overdraft_limit - sender.fixed_commission
        if isinstance(sender, SavingsAccount):
            available -= sender.min_balance
        if debit > available:
            raise InsufficientFundsError("недостаточно средств")

    def calculate_commission(self, transaction: Transaction) -> Decimal:
        validate_decimal(transaction.amount)
        if transaction.is_external:
            return (transaction.amount * self.external_commission_rate).quantize(
                Decimal("0.01")
            )
        return Decimal("0.00")

    def convert_currency(
        self,
        amount: Decimal,
        from_currency: Currency,
        to_currency: Currency,
    ) -> Decimal:
        validate_decimal(amount)
        if not isinstance(from_currency, Currency) or not isinstance(to_currency, Currency):
            raise TypeError("валюты должны быть Currency")
        if from_currency == to_currency:
            return amount.quantize(Decimal("0.01"))
        pair = (from_currency, to_currency)
        if pair not in self.exchange_rates:
            raise ValueError("нет курса")
        return (amount * self.exchange_rates[pair]).quantize(Decimal("0.01"))

    def process_transaction(self, transaction: Transaction) -> None:
        if not isinstance(transaction, Transaction):
            raise TypeError("transaction должен быть Transaction")
        if transaction.transaction_id in self._completed_ids:
            raise ValueError("транзакция уже выполнена")
        if transaction.status not in {"pending", "processing", "failed"}:
            raise ValueError("транзакцию с таким статусом нельзя выполнить")
        if transaction.attempts >= self.max_retries + 1:
            raise ValueError("попытки выполнения закончились")

        transaction.set_status("processing")
        transaction.attempts += 1
        try:
            if self.bank is not None:
                self.bank.check_transaction_risk(transaction)
            self.validate_transaction(transaction)
            commission = self.calculate_commission(transaction)
            debit = self.convert_currency(
                transaction.amount + commission,
                transaction.currency,
                transaction.sender.currency,
            )
            credit = self.convert_currency(
                transaction.amount,
                transaction.currency,
                transaction.recipient.currency,
            )
            sender_balance = transaction.sender._balance
            recipient_balance = transaction.recipient._balance
            try:
                transaction.sender.withdraw(debit)
                transaction.recipient.deposit(credit)
            except Exception:
                transaction.sender._balance = sender_balance
                transaction.recipient._balance = recipient_balance
                raise

            transaction.commission = commission
            transaction.set_status("completed")
            self._completed_ids.add(transaction.transaction_id)
        except (AccountFrozenError, InsufficientFundsError, TimeoutError, ConnectionError) as error:
            self.log_error(transaction, error)
            transaction.set_status("failed", str(error) or type(error).__name__)
        except (AccountError, ValueError, TypeError, ArithmeticError) as error:
            self.log_error(transaction, error)
            transaction.set_status("rejected", str(error) or type(error).__name__)
        except Exception as error:
            self.log_error(transaction, error)
            transaction.set_status("failed", str(error) or type(error).__name__)
            raise
        else:
            if self.bank is not None:
                self.bank.log_transaction(transaction, LogLevel.INFO, "перевод выполнен")

    def process_queue(self, now: datetime) -> List[Transaction]:
        validate_time(now)
        processed = []
        while True:
            transaction = self.queue.get_next_transaction(now)
            if transaction is None:
                break
            self.process_transaction(transaction)
            processed.append(transaction)
            if transaction.status == "failed":
                if transaction.attempts <= self.max_retries:
                    self.retry_transaction(transaction, now + self.retry_delay)
                else:
                    transaction.set_status("rejected", transaction.rejection_reason)
        return processed

    def retry_transaction(
        self,
        transaction: Transaction,
        execute_at: datetime,
    ) -> None:
        if not isinstance(transaction, Transaction):
            raise TypeError("transaction должен быть Transaction")
        validate_time(execute_at)
        if transaction.status != "failed":
            raise ValueError("повторить можно только неудачную транзакцию")
        if transaction.attempts > self.max_retries:
            raise ValueError("повторные попытки закончились")
        self.queue.add_transaction(transaction, execute_at = execute_at)

    def log_error(self, transaction: Transaction, error: Exception) -> None:
        self.errors.append({
            "transaction_id": transaction.transaction_id,
            "error": str(error) or type(error).__name__,
            "error_type": type(error).__name__,
            "attempt": transaction.attempts,
            "created_at": datetime.now(timezone.utc),
        })
        if self.bank is not None:
            self.bank.log_transaction(
                transaction, LogLevel.ERROR, str(error) or type(error).__name__
            )
