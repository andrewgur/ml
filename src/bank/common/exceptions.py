class AccountError(Exception):
    pass

class AccountFrozenError(AccountError):
    def __init__(self, message = "Аккаунт заморожен"):
        super().__init__(message)

class AccountClosedError(AccountError):
    def __init__(self, message = "Аккаунт закрыт"):
        super().__init__(message)

class InvalidOperationError(AccountError):
    def __init__(self, message = "Недопустимая операция"):
        super().__init__(message)

class InsufficientFundsError(AccountError): 
    def __init__(self, message = "Недостаточно средств"):
        super().__init__(message)
