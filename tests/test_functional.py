from src.models import Bill, Parameters, TenantSettlement, ApartmentSettlement, Transfer
from src.manager import Manager


def test_settlement_due_between_tanants_and_apartment():
    manager = Manager(Parameters())

    settlement: ApartmentSettlement = manager.get_settlement('apart-polanka', 2025, 1)
    
    tenants_settlements: list[TenantSettlement] = manager.create_tenants_settlements(settlement)
    assert len(tenants_settlements) == 3

    total_due = sum([tenant_settlement.total_due_pln for tenant_settlement in tenants_settlements])
    assert total_due == settlement.total_due_pln

def test_debtors_calculation():
    manager = Manager(Parameters())

    debtors = manager.get_debtors('apart-polanka', 2025, 1)
    assert len(debtors) == 0

    debtors = manager.get_debtors('apart-polanka', 2025, 2)
    assert len(debtors) == 3


def test_tax_calculation():
    manager = Manager(Parameters())
    
    tax = manager.calculate_tax(2025, 1, 0.085)
    assert tax == 638 # 0.085 * 7500.0

    tax = manager.calculate_tax(2025, 2, 0.085)
    assert tax == 0

def test_deposits_calculation():
    manager = Manager(Parameters())
    
    deposit_balance = manager.check_deposits()
    assert deposit_balance == -8700.0 # no deposit in transfers

    manager.transfers.append(Transfer(
        tenant='tenant-1',
        date='2025-01-01',
        settlement_year=None,
        settlement_month=None,
        amount_pln=1000.0,
        type='deposit'
    ))

    deposit_balance = manager.check_deposits()
    assert deposit_balance == -7700.0 # 1000.0 deposit in transfers

def test_annual_balance_calculation():
    manager = Manager(Parameters())
    
    annual_balance = manager.get_annual_balance(2025)
    assert annual_balance == 6490.0 # 7500.0 in transfers minus 910.0 in bills

    manager.bills.append(Bill(
        apartment='apart-polanka',
        date_due='2025-02-15',
        settlement_year=2025,
        settlement_month=5,
        amount_pln=500.0,
        type='rent'
    ))

    manager.bills.append(Bill(
        apartment='apart-polanka',
        date_due='2025-02-15',
        settlement_year=2025,
        settlement_month=5,
        amount_pln=4500.0,
        type='renovation'
    ))

    annual_balance = manager.get_annual_balance(2025)
    assert annual_balance == 1490.0 # 7500.0 in transfers minus 910.0 in bills minus new bills 500.0 and 4500.0

def test_apartment_has_any_bills():
    manager = Manager(Parameters())
    
    has_bills = manager.has_any_bills('apart-polanka', 2025, 1)
    assert has_bills == True

    has_bills = manager.has_any_bills('apart-polanka', 2025, 3)
    assert has_bills == False


def test_functional_validate_transfer_extreme_values():
    """
    Wymagania funkcjonalne dla Managera (Opcja A - walidacja wartości skrajnych):
    1. Manager posiada konfigurowalne limity kwoty przelewu/zwrotu:
       - manager.min_transfer_amount (domyślnie np. -5000.0)
       - manager.max_transfer_amount (domyślnie np. 10000.0)
    2. Metoda manager.validate_transfers() sprawdza wszystkie przelewy w manager.transfers
       i zwraca listę przelewów (obiektów Transfer) wykraczających poza przedział
       [min_transfer_amount, max_transfer_amount].
    3. Gdy wszystkie przelewy mieszczą się w limitach, metoda zwraca pustą listę [].
    """
    manager = Manager(Parameters())
    manager.min_transfer_amount = -2000.0
    manager.max_transfer_amount = 5000.0

    base_transfer = manager.transfers[0]

    valid_transfer = base_transfer.model_copy(update={"amount_pln": 2500.0})
    valid_min_edge = base_transfer.model_copy(update={"amount_pln": -2000.0})
    valid_max_edge = base_transfer.model_copy(update={"amount_pln": 5000.0})
    too_low_transfer = base_transfer.model_copy(update={"amount_pln": -2500.0})
    too_high_transfer = base_transfer.model_copy(update={"amount_pln": 7500.0})

    manager.transfers = [valid_transfer, valid_min_edge, valid_max_edge]
    assert manager.validate_transfers() == []

    manager.transfers = [
        valid_transfer,
        too_low_transfer,
        valid_max_edge,
        too_high_transfer,
    ]
    invalid_transfers = manager.validate_transfers()

    assert len(invalid_transfers) == 2
    assert too_low_transfer in invalid_transfers
    assert too_high_transfer in invalid_transfers
    assert valid_transfer not in invalid_transfers