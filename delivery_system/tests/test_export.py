import os
import json
import pytest
from data_export import get_connection
from data_export import (
    export_customers_to_json,
    export_orders_to_json,
    export_all_to_json,
    import_customers_from_json,
    import_orders_from_json,
)

def test_export_customers_basic(tmp_path):
    file = tmp_path / "customers.json"
    result = export_customers_to_json(str(file))

    assert result is True
    assert file.exists()


def test_export_customers_pretty(tmp_path):
    file = tmp_path / "customers.json"
    result = export_customers_to_json(str(file), pretty=True)

    assert result is True
    assert file.exists()


def test_export_customers_create_dir(tmp_path):
    file = tmp_path / "subdir" / "customers.json"
    result = export_customers_to_json(str(file))

    assert result is True
    assert file.exists()


def test_export_customers_error(monkeypatch):
    def bad_conn():
        raise Exception("DB error")
    monkeypatch.setattr("data_export.get_connection", bad_conn)

    result = export_customers_to_json("customers.json")
    assert result is False


def test_export_orders_basic(tmp_path):
    file = tmp_path / "orders.json"
    result = export_orders_to_json(str(file))

    assert result is True
    assert file.exists()


def test_export_orders_pretty(tmp_path):
    file = tmp_path / "orders.json"
    result = export_orders_to_json(str(file), pretty=True)

    assert result is True
    assert file.exists()


def test_export_orders_error(monkeypatch):
    def bad_conn():
        raise Exception("DB fail")

    monkeypatch.setattr("data_export.get_connection", bad_conn)

    result = export_orders_to_json("orders.json")
    assert result is False

def test_export_all(tmp_path):
    result = export_all_to_json(str(tmp_path), pretty=True)
    assert result is True


def test_export_all_error(monkeypatch):

    def bad(*args, **kwargs):
        raise Exception("fail")

    monkeypatch.setattr("data_export.export_customers_to_json", bad)

    result = export_all_to_json("export_dir")
    assert result is False


def test_import_customers_missing_file():
    result = import_customers_from_json("no_file.json")
    assert result == {}


def test_import_customers_bad_json(tmp_path):
    file = tmp_path / "bad.json"
    file.write_text("{ broken json")

    result = import_customers_from_json(str(file))
    assert result == {}


def test_import_customers_empty(tmp_path):
    file = tmp_path / "empty.json"
    file.write_text("[]")

    result = import_customers_from_json(str(file))
    assert isinstance(result, dict)


def test_import_customers_invalid_data(tmp_path):
    file = tmp_path / "customers.json"
    file.write_text(json.dumps([{"id": 1}]))

    result = import_customers_from_json(str(file))
    assert isinstance(result, dict)


def test_import_orders_missing_file():
    result = import_orders_from_json("no_file.json")
    assert result is None


def test_import_orders_bad_json(tmp_path):
    file = tmp_path / "bad.json"
    file.write_text("{ broken")

    result = import_orders_from_json(str(file))
    assert result is None


def test_import_orders_no_customer(tmp_path):
    file = tmp_path / "orders.json"

    data = [
        {
            "id": 1,
            "customer_id": None,
            "order_date": "2025-01-01",
            "status": "новый",
            "items": []
        }
    ]

    file.write_text(json.dumps(data))

    result = import_orders_from_json(str(file))
    assert result is None