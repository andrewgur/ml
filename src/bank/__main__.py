from .demos import (
    test_audit_and_risk,
    test_transactions,
    test_bank_system,
    test_bank_accounts,
    test_investment_accounts,
    test_premium_accounts,
    test_savings_accounts,
)


def main() -> None:
    test_bank_system()
    test_bank_accounts()
    test_savings_accounts()
    test_premium_accounts()
    test_investment_accounts()
    test_transactions()
    test_audit_and_risk()
    print("-------всё гуд----------")


if __name__ == "__main__":
    main()
