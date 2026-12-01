import json

from src.models import Bill, Parameters, TenantSettlement, ApartmentSettlement, Transfer, BlacklistedTenant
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


@pytest.fixture
def manager_with_blacklist(tmp_path):
    apartments_file = tmp_path / "apartments.json"
    tenants_file = tmp_path / "tenants.json"
    bills_file = tmp_path / "bills.json"
    transfers_file = tmp_path / "transfers.json"
    blacklist_file = tmp_path / "blacklist.json"

    apartments_file.write_text(json.dumps({}), encoding="utf-8")
    tenants_file.write_text(json.dumps({}), encoding="utf-8")
    bills_file.write_text(json.dumps([]), encoding="utf-8")
    transfers_file.write_text(json.dumps([]), encoding="utf-8")

    blacklist_data = [
        {
            "name": "Jan Kowalski",
            "reason": "Zaległości z płatnościami za 3 miesiące",
        },
        {
            "name": "Anna Nowak",
            "reason": "Zniszczenie mieszkania",
        },
    ]
    blacklist_file.write_text(json.dumps(blacklist_data, ensure_ascii=False), encoding="utf-8")

    parameters = Parameters(
        apartments_json_path=str(apartments_file),
        tenants_json_path=str(tenants_file),
        bills_json_path=str(bills_file),
        transfers_json_path=str(transfers_file),
        blacklist_json_path=str(blacklist_file),
    )
    return Manager(parameters)


def test_default_blacklist_file_is_loaded():
    manager = Manager(Parameters())

    assert isinstance(manager.blacklist, list)
    assert len(manager.blacklist) > 0
    for entry in manager.blacklist:
        assert isinstance(entry, BlacklistedTenant)
        assert isinstance(entry.name, str) and len(entry.name) > 0
        assert isinstance(entry.reason, str) and len(entry.reason) > 0


def test_is_tenant_blacklisted_returns_true_for_listed_tenant(manager_with_blacklist):
    assert manager_with_blacklist.is_tenant_blacklisted("Jan Kowalski") is True
    assert manager_with_blacklist.is_tenant_blacklisted("Anna Nowak") is True


def test_is_tenant_blacklisted_returns_false_for_clean_tenant(manager_with_blacklist):
    assert manager_with_blacklist.is_tenant_blacklisted("Jan Nowak") is False
    assert manager_with_blacklist.is_tenant_blacklisted("") is False


def test_empty_blacklist_returns_false(tmp_path):
    apartments_file = tmp_path / "apartments.json"
    tenants_file = tmp_path / "tenants.json"
    bills_file = tmp_path / "bills.json"
    transfers_file = tmp_path / "transfers.json"
    blacklist_file = tmp_path / "blacklist.json"

    apartments_file.write_text(json.dumps({}), encoding="utf-8")
    tenants_file.write_text(json.dumps({}), encoding="utf-8")
    bills_file.write_text(json.dumps([]), encoding="utf-8")
    transfers_file.write_text(json.dumps([]), encoding="utf-8")
    blacklist_file.write_text(json.dumps([]), encoding="utf-8")

    parameters = Parameters(
        apartments_json_path=str(apartments_file),
        tenants_json_path=str(tenants_file),
        bills_json_path=str(bills_file),
        transfers_json_path=str(transfers_file),
        blacklist_json_path=str(blacklist_file),
    )
    manager = Manager(parameters)

    assert manager.blacklist == []
    assert manager.is_tenant_blacklisted("Jan Kowalski") is False