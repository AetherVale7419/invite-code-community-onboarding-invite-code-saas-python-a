"""Invite-gated tenant onboarding for a B2B community."""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: dict[str, Any], status: int):
        super().__init__(code)
        self.code = code
        self.detail = detail
        self.status = status


class InfraiClient:
    def __init__(self, api_key: str | None = None, opener: Any = urllib.request.urlopen):
        self.api_key = api_key or os.environ["INFRAI_API_KEY"]
        self.opener = opener
        self.base_url="https://api.infrai.cc/v1"

    def _post(self, path: str, body: dict[str, Any]) -> dict[str, Any]:
        request = urllib.request.Request(
            self.base_url + path,
            data=json.dumps(body).encode("utf-8"),
            headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
            method="POST",
        )
        for attempt in range(3):
            try:
                response = self.opener(request)
                status = getattr(response, "status", 200)
                envelope = json.loads(response.read().decode("utf-8"))
                if not envelope.get("ok"):
                    error = envelope.get("error", {})
                    raise InfraiError(error.get("code", "REQUEST_REJECTED"), error, status)
                return envelope["data"]
            except urllib.error.HTTPError as exc:
                envelope = json.loads(exc.read().decode("utf-8"))
                if not envelope.get("ok"):
                    error = envelope.get("error", {})
                    if exc.code != 429 or attempt == 2:
                        raise InfraiError(error.get("code", "REQUEST_REJECTED"), error, exc.code) from exc
                    delay = int(exc.headers.get("Retry-After", "1"))
                    time.sleep(delay * (2**attempt))
                    continue
                return envelope["data"]
        raise RuntimeError("request retry budget exhausted")

    def create_user(self, email: str, password: str, name: str, invite_code: str, request_id: str) -> dict[str, Any]:
        return self._post("/auth/user/create", {
            "email": email,
            "password": password,
            "name": name,
            "metadata": {"invite_code": invite_code},
            "vendor": "storefront-community",
            "mode": "default_vendor",
            "idempotency_key": request_id,
        })

    def create_session(self, user_id: str) -> dict[str, Any]:
        return self._post("/auth/session/create", {
            "user_id": user_id,
            "method": "password",
            "mfa_factor": None,
            "require_mfa": False,
        })


@dataclass(frozen=True)
class TenantApplication:
    email: str
    password: str
    name: str
    invite_code: str
    request_id: str


def onboard_tenant(application: TenantApplication, client: InfraiClient, valid_invites: set[str]) -> dict[str, Any]:
    """Return the checkout-like state transition: accepted, then signed in."""
    if application.invite_code not in valid_invites:
        return {"status": "rejected", "reason": "invite_code_required"}
    user = client.create_user(application.email, application.password, application.name, application.invite_code, application.request_id)
    session = client.create_session(user["user_id"])
    return {"status": "onboarded", "user_id": user["user_id"], "session": session}


def main() -> None:
    application = TenantApplication(
        email=os.environ["COMMUNITY_EMAIL"],
        password=os.environ["COMMUNITY_PASSWORD"],
        name=os.environ["COMMUNITY_NAME"],
        invite_code=os.environ["COMMUNITY_INVITE_CODE"],
        request_id=os.environ["COMMUNITY_REQUEST_ID"],
    )
    result = onboard_tenant(application, InfraiClient(), {application.invite_code})
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
