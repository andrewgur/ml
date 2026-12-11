from typing import Dict, List, Optional
from decimal import Decimal
from bank.accounts.abstract_account import AccountStatus
from bank.accounts.bank_account import BankAccount, Currency
from bank.client.client import Client
from bank.common.exceptions import InvalidOperationError
from bank.common.validators import validate_non_empty_string
from bank.security.audit_log import AuditLog, LogLevel
from bank.security.risk_analyzer import RiskAnalyzer
from bank.transaction.transaction import Transaction

class Bank:
    def __init__(
        self,
        risk_analyzer: Optional[RiskAnalyzer] = None,
        audit_log: Optional[AuditLog] = None,
    ) -> None:
        if risk_analyzer is not None and not isinstance(risk_analyzer, RiskAnalyzer):
            raise TypeError("risk_analyzer должен быть RiskAnalyzer")
        if audit_log is not None and not isinstance(audit_log, AuditLog):
            raise TypeError("audit_log должен быть AuditLog")
        self.risk_analyzer = risk_analyzer
        self.audit_log = audit_log if audit_log is not None else AuditLog()
        self.clients: Dict[str, Client] = {}
        self.accounts: Dict[str, BankAccount] = {}
        self.secrets: Dict[str, str] = {}
        self.failed_login_attempts: Dict[str, int] = {}
        self.blocked_clients: Dict[str, bool] = {}
        self.bad_actions: List[str] = []

    def log_transaction(
        self, transaction: Transaction, level: LogLevel, message: str
    ) -> None:
        client_id = None
        for client in self.clients.values():
            if transaction.sender.account_id in client.account_numbers:
                client_id = client.client_id
                break
        self.audit_log.add_entry(level, message, client_id, transaction.transaction_id)

    def check_transaction_risk(self, transaction: Transaction) -> None:
        self._validate_registered_account(transaction.sender)
        if self.risk_analyzer is None:
            raise InvalidOperationError("анализатор риска не настроен")

        result = self.risk_analyzer.analyze_transaction(transaction)
        self.risk_analyzer.record_transaction(transaction)
        level = LogLevel.INFO
        if result["risk_level"] == "medium":
            level = LogLevel.WARNING
        elif result["risk_level"] == "high":
            level = LogLevel.CRITICAL

        message = "риск " + result["risk_level"]
        if result["reasons"]:
            message += ": " + ", ".join(result["reasons"])
        self.log_transaction(transaction, level, message)
        if result["risk_level"] == "high":
            self.bad_actions.append(message)
            raise InvalidOperationError("перевод заблокирован: " + message)

    def _validate_registered_client(self, client: Client) -> None:
        if not isinstance(client, Client):
            raise TypeError("client должен быть объектом Client")

        client_id = validate_non_empty_string(client.client_id, "client_id")
        registered_client = self.clients.get(client_id) 

        if registered_client is None:
            raise ValueError("клиент не найден")

        if registered_client is not client:
            raise ValueError("некорректный объект")

    def _validate_registered_account(self, account: BankAccount) -> None:
        if not isinstance(account, BankAccount):
            raise TypeError("account должен быть объектом BankAccount")

        account_id = validate_non_empty_string(account.account_id, "account_id")
        registered_account = self.accounts.get(account_id) 

        if registered_account is None:
            raise ValueError("аккаунт не найден")

        if registered_account is not account:
            raise ValueError("некорректный объект")

    def add_client(self, client: Client, secret: str) -> None:
        if not isinstance(client, Client):
            raise TypeError("client должен быть объектом Client")

        client_id = validate_non_empty_string(client.client_id, "client_id")
        secret = validate_non_empty_string(secret, "secret")

        if client_id in self.clients:
            raise ValueError("клиент уже существует")

        self.clients[client_id] = client
        self.secrets[client_id] = secret
        self.failed_login_attempts[client_id] = 0
        self.blocked_clients[client_id] = False

    def open_account(self, client: Client, account: BankAccount) -> None:
        BankAccount._validate_operation_time()
        self._validate_registered_client(client)
        if self.blocked_clients[client.client_id]:
            raise InvalidOperationError("клиент заблокирован")

        if not isinstance(account, BankAccount):
            raise TypeError("account должен быть объектом BankAccount")

        account_id = validate_non_empty_string(account.account_id, "account_id")

        if account_id in self.accounts:
            raise ValueError("аккаунт уже открыт")

        if account.owner.strip() != client.full_name:
            raise ValueError("владелец счета не совпадает с клиентом")
        if account.status is AccountStatus.CLOSED:
            raise InvalidOperationError("счет уже закрыт")

        client.add_account_number(account_id)
        self.accounts[account_id] = account

    def close_account(self, account: BankAccount) -> None:
        if not isinstance(account, BankAccount):
            raise TypeError("account должен быть объектом BankAccount")
        
        BankAccount._validate_operation_time()
        self._validate_registered_account(account)

        if account.status is AccountStatus.CLOSED:
            raise InvalidOperationError("счет уже закрыт")
        if account.get_account_info()["balance"] != 0:
            raise InvalidOperationError("перед закрытием баланс должен быть нулевым")
        if any(account.get_account_info().get("portfolio", {}).values()):
            raise InvalidOperationError("перед закрытием портфель должен быть пустым")

        account.status = AccountStatus.CLOSED

    def freeze_account(self, account: BankAccount) -> None:
        if not isinstance(account, BankAccount):
            raise TypeError("account должен быть объектом BankAccount")
        
        BankAccount._validate_operation_time()
        self._validate_registered_account(account)

        if account.status is AccountStatus.CLOSED:
            raise InvalidOperationError("закрытый счет нельзя заморозить")
        if account.status is AccountStatus.FROZEN:
            raise InvalidOperationError("счет уже заморожен")

        account.status = AccountStatus.FROZEN

    def unfreeze_account(self, account: BankAccount) -> None:
        BankAccount._validate_operation_time()
        self._validate_registered_account(account)

        if account.status is not AccountStatus.FROZEN:
            raise InvalidOperationError("счет должен быть замороженным")

        account.status = AccountStatus.ACTIVE

    def authenticate_client(self, client: Client, secret: str) -> bool:
        if not isinstance(client, Client):
            raise TypeError("client должен быть объектом Client")

        client_id = validate_non_empty_string(client.client_id, "client_id")
        if not isinstance(secret, str):
            raise TypeError("secret должен быть строкой")

        if self.clients.get(client_id) is not client:
            self.bad_actions.append("попытка входа незарегистрированного клиента")
            return False
        if self.blocked_clients[client_id]:
            self.bad_actions.append("попытка входа заблокированного клиента")
            return False
        if self.secrets[client_id] == secret:
            self.failed_login_attempts[client_id] = 0
            return True

        attempts = self.failed_login_attempts[client_id] + 1
        self.failed_login_attempts[client_id] = attempts
        self.bad_actions.append("неудачная попытка входа")

        if attempts >= 3:
            self.blocked_clients[client_id] = True
            client.status = "blocked"

        return False

    def search_accounts(
        self,
        client: Optional[Client] = None,
        status: Optional[AccountStatus] = None,
        currency: Optional[Currency] = None,
    ) -> List[BankAccount]:
        account_numbers = None

        if client is not None:
            self._validate_registered_client(client)
            account_numbers = set(client.account_numbers)
        if status is not None and not isinstance(status, AccountStatus):
            raise TypeError("status должен быть AccountStatus")
        if currency is not None and not isinstance(currency, Currency):
            raise TypeError("currency должен быть Currency")

        result = []
        for account_id, account in self.accounts.items():
            if account_numbers is not None and account_id not in account_numbers:
                continue
            if status is not None and account.status is not status:
                continue
            if currency is not None and account.currency is not currency:
                continue
            result.append(account)

        return result

    def get_total_balance(self) -> Dict[Currency, Decimal]:
        totals = {}
        for account in self.accounts.values():
            balance = account.get_account_info()["balance"]
            totals[account.currency] = totals.get(account.currency, Decimal("0.00")) + balance
        return totals

    def get_clients_ranking(self, currency: Currency) -> List[dict]:
        if not isinstance(currency, Currency):
            raise TypeError("currency должен быть Currency")

        ranking = []
        for client in self.clients.values():
            balance = Decimal("0.00")
            for account in self.search_accounts(client=client, currency = currency):
                balance += account.get_account_info()["balance"]
            ranking.append({"client": client, "balance": balance})

        ranking.sort(key = lambda item: item["balance"], reverse = True)
        return ranking
