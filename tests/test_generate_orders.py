import pytest


def test_generate_orders_creates_csv(tmp_path):
    from data.generate_orders import generate_orders
    out = str(tmp_path / "orders.csv")
    df = generate_orders(output_path=out, n=10)
    assert (tmp_path / "orders.csv").exists()
    assert len(df) == 10
    required = {"order_id", "customer_name", "customer_email", "product_name",
                "category", "amount_aed", "status", "city", "country", "order_date"}
    assert required.issubset(set(df.columns))


def test_order_ids_are_unique(tmp_path):
    from data.generate_orders import generate_orders
    df = generate_orders(output_path=str(tmp_path / "o.csv"), n=20)
    assert df["order_id"].nunique() == 20


def test_amounts_are_positive(tmp_path):
    from data.generate_orders import generate_orders
    df = generate_orders(output_path=str(tmp_path / "o.csv"), n=20)
    assert (df["amount_aed"] > 0).all()
