"""Settings from the environment, or from .env."""
import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()

PLACEHOLDER = "[support contact, not set yet]"


@dataclass(frozen=True)
class Settings:
    contact: str


def load() -> Settings:
    """Read the settings now."""
    contact = os.environ.get("SUPPORT_CONTACT", "").strip()
    return Settings(contact or PLACEHOLDER)
