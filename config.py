"""Settings from the environment, or from .env."""
import os
from dataclasses import dataclass

from dotenv import load_dotenv

from tools import ORDERS

load_dotenv()

PLACEHOLDER = "[support contact, not set yet]"


@dataclass(frozen=True)
class Settings:
    customer: str
    contact: str


def load() -> Settings:
    """Read the settings now. Stop with a clear message if one is wrong."""
    customer = os.environ.get("TEST_CUSTOMER", "").strip()
    if not customer:
        raise RuntimeError(
            "TEST_CUSTOMER is not set: the email of one customer in "
            "data/orders.json. See .env.example.")
    if customer not in {order["customer"] for order in ORDERS}:
        raise RuntimeError(
            "TEST_CUSTOMER has no orders in data/orders.json.")
    contact = os.environ.get("SUPPORT_CONTACT", "").strip()
    return Settings(customer, contact or PLACEHOLDER)
