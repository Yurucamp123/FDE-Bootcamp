"""Fast tests never reach Claude."""
import pytest
from anthropic.resources.messages import Messages


@pytest.fixture(autouse=True)
def no_claude(request, monkeypatch):
    """Fail any model call in a test that is not marked live."""
    if request.node.get_closest_marker("live"):
        return

    def blocked(*args, **kwargs):
        pytest.fail("a fast test called Claude")

    monkeypatch.setattr(Messages, "create", blocked)
    monkeypatch.setattr(Messages, "stream", blocked)
