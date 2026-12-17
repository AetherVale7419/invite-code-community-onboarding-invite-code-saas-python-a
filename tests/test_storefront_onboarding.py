import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))

from src.storefront_onboarding import TenantApplication, onboard_tenant


class FakeClient:
    def __init__(self):
        self.created = []

    def create_user(self, email, password, name, invite_code, request_id):
        self.created.append((email, invite_code, request_id))
        return {"user_id": "user_123"}

    def create_session(self, user_id):
        return {"session_id": "session_123"}


def test_valid_invite_moves_tenant_to_authenticated_state():
    client = FakeClient()
    application = TenantApplication("buyer@example.com", "secret", "Buyer", "SPRING-42", "checkout-42")

    result = onboard_tenant(application, client, {"SPRING-42"})

    assert result == {"status": "onboarded", "user_id": "user_123", "session": {"session_id": "session_123"}}
    assert client.created == [("buyer@example.com", "SPRING-42", "checkout-42")]


def test_unknown_invite_stops_before_account_creation():
    client = FakeClient()
    application = TenantApplication("buyer@example.com", "secret", "Buyer", "NOPE", "checkout-43")

    assert onboard_tenant(application, client, {"SPRING-42"}) == {"status": "rejected", "reason": "invite_code_required"}
    assert client.created == []
