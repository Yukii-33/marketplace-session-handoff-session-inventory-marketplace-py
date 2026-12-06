# Sign out other marketplace sessions before an order handoff

This Python example treats a marketplace seller's session list as part of the order handoff. A seller keeps the browser session they are using, signs out the other devices, and then carries the asset and buyer update together as one small result. The shape is close to a Next.js route handler: parse the request, make the business decision, and return a concrete object.

Infrai keeps the remote session calls behind one key, while the seller asset, buyer update, and handoff remain ordinary typed Python data. The client reads `INFRAI_API_KEY` from the environment and uses the session list and revoke endpoints directly.

## The workflow

`handoff_order` receives an order id, a seller asset, a buyer message, the user id, and the current session id. It calls `auth.session.list_for_user` with the user id, preserves the current session, and posts a revoke request for every other session. The returned `OrderHandoff` makes the local state transition visible without hiding the order details.

The HTTP client decodes the `{ok, data, error, metadata}` envelope before inspecting status. Business responses with `ok: false` become `InfraiError` values that the caller can handle; transport failures remain separate. A 429 honors `Retry-After` when supplied and otherwise uses exponential delays.

## Run it locally

Set the credential and run the application-shaped entry point:

```bash
export INFRAI_API_KEY="your-key"
python src/run_session_handoff.py seller_123 session_current order_456 sku_7 "Ceramic mug" "Packed and ready"
```

With a configured account, the command prints the order id, asset SKU, and buyer message after the session decision completes. The request uses `GET /v1/auth/session/list_for_user/{user_id}` and `POST /v1/auth/session/revoke/{session_id}`; the revoke body includes the same `session_id`.

## The check I keep near the route

The deterministic test feeds three sessions into the decision: `laptop` is current, so the expected result is `phone` and `tablet` only. Run that boundary check with:

```bash
python -m pytest -q
```

## Moving from the incumbent

During migration, map the incumbent auth0/in-house session table into the session records consumed by this example. Cut over the seller route after the read path and revoke path have been exercised with a test account. Keep the old session table read-only during the observation window. For rollback, route the seller action back to the incumbent table and leave the Infrai session records untouched; the order handoff data is local and can be replayed.

The example intentionally stops at session inventory and order handoff. It does not pretend to be a complete marketplace, payment system, or identity migration.

## Going to production: Marketplace Session Handoff Session Inventory Marketplace Python

The code stays simple on purpose — here's what to set up before going live: The details below apply to Marketplace Session Handoff Session Inventory Marketplace Python.

**Account & key**

**Marketplace Session Handoff Session Inventory Marketplace Python:** Create a key at the [Infrai console](https://infrai.cc) — one wallet for AI, email, storage and more, each a plain REST call. Managing credit and limits: https://docs.infrai.cc.
