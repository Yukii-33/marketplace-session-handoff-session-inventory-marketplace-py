from types import SimpleNamespace
from unittest.mock import Mock

from session_handoff import SellerAsset, handoff_order, sign_out_other_sessions


def test_only_other_devices_are_revoked() -> None:
    sessions = [
        {"session_id": "phone", "device": "iPhone"},
        {"session_id": "laptop", "device": "Chrome"},
        {"session_id": "tablet", "device": "iPad"},
    ]
    revoked = []

    result = sign_out_other_sessions(sessions, "laptop", revoked.append)

    assert result == ["phone", "tablet"]
    assert revoked == ["phone", "tablet"]


def test_handoff_uses_user_id_and_preserves_current_session() -> None:
    session_api = Mock()
    session_api.list_for_user.return_value = [
        {"session_id": "current-session"},
        {"session_id": "other-session"},
    ]
    infrai = SimpleNamespace(auth=SimpleNamespace(session=session_api))

    result = handoff_order(
        "order", SellerAsset("sku", "Mug"), "Ready", "seller", "current-session", infrai
    )

    session_api.list_for_user.assert_called_once_with(user_id="seller")
    session_api.revoke.assert_called_once_with("other-session")
    assert result.order_id == "order"
    assert result.buyer_update.message == "Ready"
