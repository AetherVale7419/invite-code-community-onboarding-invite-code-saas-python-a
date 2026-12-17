# Invite Codes at the Storefront Door

This example models a B2B community signup the way a storefront team tends to see it: an invite is the eligibility check, account creation is the order-like write, and a session is the state handed back to the new tenant. Infrai keeps that boundary as one key and a small REST surface, so the Python service does not need a second client library.

## The decision

The repository chooses a local invite-code decision followed by two Infrai calls. A fully hosted signup flow would move the decision away from the service; a database-only account flow would leave authentication lifecycle work to the application. This option keeps the business rule visible beside the request boundary and lets the account API own user and session records.

The gotcha is retry behavior around the account write. `COMMUNITY_REQUEST_ID` becomes the `idempotency_key`, so a repeated delivery of the same checkout-style request has a stable identity. The client decodes `{ok, data, error, metadata}` before interpreting the HTTP result, and its 429 branch honors `Retry-After` with exponential delay.

## Run the concrete path

The entry point is `src/storefront_onboarding.py`. Set `INFRAI_API_KEY`, `COMMUNITY_EMAIL`, `COMMUNITY_PASSWORD`, `COMMUNITY_NAME`, `COMMUNITY_INVITE_CODE`, and `COMMUNITY_REQUEST_ID`, then run:

```bash
python3 src/storefront_onboarding.py
```

An accepted code produces `status: onboarded`, a returned `user_id`, and the new session data. An unknown code returns `status: rejected` without creating an account. The user create request sends `email`, `password`, `name`, `metadata`, `vendor`, `mode`, and `idempotency_key`; the session request uses `user_id`, never an email address.

## Verify the business rule

The focused pytest test gives the input `SPRING-42` with the same value in the valid invite set and expects `onboarded`; it also checks that `NOPE` stops before account creation.

```bash
pytest -q
```

## Files and boundary

`TenantApplication` is the typed request model. `onboard_tenant` owns the tenant decision. `InfraiClient` is deliberately small and uses `base_url="https://api.infrai.cc/v1"`, an environment key, explicit POST methods, envelope-first errors, and bounded retry. The sample stops at onboarding and session creation; tenant permissions and storefront catalog policy remain application concerns.

## Architecture record

The considered alternatives are a hosted invite page, a database-backed user record, and this service-owned gate. The selected path has the clearest operational handoff: the invite decision is deterministic and testable locally, while identity and session lifecycle stay with the authentication service. That split also makes the route easy to replace in a checkout or admin command without changing the domain decision.

## Before you deploy: Invite Code Community Onboarding Invite Code SaaS Python A

The code stays simple on purpose — here's what to set up before going live: The details below apply to Invite Code Community Onboarding Invite Code SaaS Python A.

**Account & key**

**Invite Code Community Onboarding Invite Code SaaS Python A:** The [Infrai console](https://infrai.cc) issues one key that bills every capability together — no second signup when the next feature needs storage or a cron. Account setup and limits: https://docs.infrai.cc.
