from datetime import date
from typing import List
from bank.common.validators import validate_non_empty_string

class Client:
    def __init__(
        self,
        full_name: str,
        client_id: str,
        status: str,
        account_numbers: List[str],
        contacts: dict,
        birth_date: date,
    ) -> None:
        full_name = validate_non_empty_string(full_name, "full_name")
        client_id = validate_non_empty_string(client_id, "client_id")
        status = validate_non_empty_string(status, "status")

        if not isinstance(account_numbers, list):
            raise TypeError("account_numbers должен быть List")            

        if not isinstance(birth_date, date):
            raise TypeError("birth_date должен быть date")

        self.birth_date = birth_date

        if not isinstance(contacts, dict):
            raise TypeError("contacts должен быть dict")

        if not self.is_adult():
            raise ValueError("клиент должен быть совершеннолетним")

        self.account_numbers = []

        for account_number in account_numbers:
            self.add_account_number(account_number)

        self.full_name = full_name
        self.client_id = client_id
        self.status = status
        self.contacts = dict(contacts)

    def is_adult(self) -> bool:
        today = date.today()
        age = today.year - self.birth_date.year

        if(today.month, today.day) < (self.birth_date.month, self.birth_date.day):
            age -= 1

        return age >= 18

    def add_account_number(self, account_number: str) -> None:
        validate_non_empty_string(account_number, "account_number")
        account_number = account_number.strip()

        if account_number in self.account_numbers:
            raise ValueError("указанный счет уже есть")
        
        self.account_numbers.append(account_number)

    def remove_account_number(self, account_number: str) -> None:
        validate_non_empty_string(account_number, "account_number")
        account_number = account_number.strip()

        if account_number not in self.account_numbers:
            raise ValueError("не найдено номера счета")
        
        self.account_numbers.remove(account_number)
