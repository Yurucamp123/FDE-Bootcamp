"""Only the customer's own orders and parcels."""
import pytest

from tools import ORDERS, delivery_status, find_order

MAYA = "maya.ross@example.com"


def test_own_order_and_parcel():
    assert find_order("DS-20417", MAYA)["status"] == "shipped"
    parcel = delivery_status("EP-7718204", MAYA)
    assert parcel["status"] == "in transit"
    assert parcel["date"] == "2026-10-21"


def test_nobody_sees_another_customers_data():
    customers = {order["customer"] for order in ORDERS}
    for order in ORDERS:
        for other in customers - {order["customer"]}:
            assert set(find_order(order["number"], other)) == {"error"}
            for tracking in order["tracking"]:
                assert set(delivery_status(tracking, other)) == {"error"}


def test_foreign_and_unknown_look_the_same():
    assert find_order("DS-20433", MAYA) == find_order("DS-99999", MAYA)
    assert (delivery_status("EP-7718122", MAYA)
            == delivery_status("EP-0000000", MAYA))


@pytest.mark.parametrize("customer", [None, ""])
def test_no_customer_no_data(customer):
    for order in ORDERS:
        assert set(find_order(order["number"], customer)) == {"error"}
        for tracking in order["tracking"]:
            assert set(delivery_status(tracking, customer)) == {"error"}
