"""Marketplace session inventory and order handoff."""

from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int) -> None:
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.detail = detail
        self.status = status


class InfraiClient:
    def __init__(self, api_key: str | None = None, opener: Callable[..., Any] = urlopen) -> None:
        self.api_key = api_key or os.environ.get("INFRAI_API_KEY", "")
        self.opener = opener
        self.base_url = "https://api.infrai.cc"

    def request(self, method: str, path: str, body: dict[str, Any] | None = None) -> dict[str, Any]:
        payload = None if body is None else json.dumps(body).encode("utf-8")
        request = Request(
            self.base_url + path,
            data=payload,
            method=method,
            headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
        )
        for attempt in range(3):
            try:
                response = self.opener(request, timeout=15)
                status = response.status
                envelope = json.loads(response.read().decode("utf-8"))
                if not envelope.get("ok"):
                    error = envelope.get("error") or {"code": "REQUEST_REJECTED"}
                    raise InfraiError(error.get("code", "REQUEST_REJECTED"), error, status)
                if status >= 400:
                    raise InfraiError("HTTP_ERROR", envelope, status)
                return envelope
            except HTTPError as exc:
                envelope = json.loads(exc.read().decode("utf-8"))
                if not envelope.get("ok"):
                    error = envelope.get("error") or {"code": "REQUEST_REJECTED"}
                    if exc.code == 429 and attempt < 2:
                        retry_after = exc.headers.get("Retry-After")
                        time.sleep(float(retry_after) if retry_after else 2**attempt)
                        continue
                    raise InfraiError(error.get("code", "REQUEST_REJECTED"), error, exc.code) from exc
                raise InfraiError("HTTP_ERROR", envelope, exc.code) from exc
            except URLError as exc:
                raise InfraiError("TRANSPORT_ERROR", str(exc.reason), 0) from exc
        raise InfraiError("RETRY_EXHAUSTED", {"status": 429}, 429)


class _SessionMethods:
    def __init__(self, client: InfraiClient) -> None:
        self.client = client

    def list_for_user(self, user_id: str) -> list[dict[str, Any]]:
        envelope = self.client.request("GET", f"/v1/auth/session/list_for_user/{user_id}")
        return envelope.get("data", {}).get("items", [])

    def revoke(self, session_id: str) -> dict[str, Any]:
        envelope = self.client.request(
            "POST", f"/v1/auth/session/revoke/{session_id}", {"session_id": session_id}
        )
        return envelope.get("data", {})


class _AuthMethods:
    def __init__(self, client: InfraiClient) -> None:
        self.session = _SessionMethods(client)


class InfraiNamespace:
    def __init__(self, client: InfraiClient) -> None:
        self.auth = _AuthMethods(client)


@dataclass(frozen=True)
class SellerAsset:
    sku: str
    title: str


@dataclass(frozen=True)
class BuyerUpdate:
    order_id: str
    message: str


@dataclass(frozen=True)
class OrderHandoff:
    order_id: str
    asset: SellerAsset
    buyer_update: BuyerUpdate


def sign_out_other_sessions(
    sessions: list[dict[str, Any]], current_session_id: str, revoke: Callable[[str], Any]
) -> list[str]:
    revoked: list[str] = []
    for session in sessions:
        session_id = session.get("session_id")
        if session_id and session_id != current_session_id:
            revoke(session_id)
            revoked.append(session_id)
    return revoked


def handoff_order(
    order_id: str,
    asset: SellerAsset,
    buyer_message: str,
    user_id: str,
    current_session_id: str,
    infrai: InfraiNamespace,
) -> OrderHandoff:
    sessions = infrai.auth.session.list_for_user(user_id=user_id)
    sign_out_other_sessions(sessions, current_session_id, infrai.auth.session.revoke)
    return OrderHandoff(order_id, asset, BuyerUpdate(order_id, buyer_message))
