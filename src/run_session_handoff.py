from session_handoff import InfraiClient, InfraiNamespace, SellerAsset, handoff_order


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser(description="Prepare an order handoff after session cleanup")
    parser.add_argument("user_id")
    parser.add_argument("current_session_id")
    parser.add_argument("order_id")
    parser.add_argument("sku")
    parser.add_argument("title")
    parser.add_argument("message")
    args = parser.parse_args()
    handoff = handoff_order(
        args.order_id,
        SellerAsset(args.sku, args.title),
        args.message,
        args.user_id,
        args.current_session_id,
        InfraiNamespace(InfraiClient()),
    )
    print(f"handoff {handoff.order_id}: {handoff.asset.sku} -> {handoff.buyer_update.message}")


if __name__ == "__main__":
    main()
