import os
import json
import traceback
from database import get_connection
from models import Customer, Order
from logger_config import logger


def _ensure_dir(path):
    directory = os.path.dirname(path)
    if directory and not os.path.exists(directory):
        os.makedirs(directory)


def _safe_json_load(filepath):
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return None


def export_customers_to_json(output_path="customers.json", pretty=False):
    try:
        con = get_connection()
        cursor = con.cursor()

        cursor.execute("SELECT * FROM customers")
        rows = cursor.fetchall()
        columns = [c[0] for c in cursor.description]

        customers = [dict(zip(columns, r)) for r in rows]

        _ensure_dir(output_path)

        with open(output_path, "w", encoding="utf-8") as f:
            if pretty:
                json.dump(customers, f, ensure_ascii=False, indent=4)
            else:
                json.dump(customers, f, ensure_ascii=False)

        con.close()
        return True

    except Exception as e:
        logger.error(str(e) + "\n" + traceback.format_exc())
        return False


def export_orders_to_json(output_path="orders.json", pretty=False):
    try:
        con = get_connection()
        cursor = con.cursor()

        cursor.execute("SELECT * FROM orders")
        rows = cursor.fetchall()
        columns = [c[0] for c in cursor.description]

        orders = [dict(zip(columns, r)) for r in rows]

        for order in orders:
            cursor.execute(
                "SELECT product_name, quantity, price FROM order_items WHERE order_id=?",
                (order["id"],)
            )
            items = cursor.fetchall()

            order["items"] = [
                {
                    "product_name": i[0],
                    "quantity": i[1],
                    "price": i[2]
                }
                for i in items
            ]

        _ensure_dir(output_path)

        with open(output_path, "w", encoding="utf-8") as f:
            if pretty:
                json.dump(orders, f, ensure_ascii=False, indent=4)
            else:
                json.dump(orders, f, ensure_ascii=False)

        con.close()
        return True

    except Exception as e:
        logger.error(str(e) + "\n" + traceback.format_exc())
        return False


def export_all_to_json(output_dir="export", pretty=False):
    try:
        os.makedirs(output_dir, exist_ok=True)

        customers_path = os.path.join(output_dir, "customers.json")
        orders_path = os.path.join(output_dir, "orders.json")

        ok1 = export_customers_to_json(customers_path, pretty)
        ok2 = export_orders_to_json(orders_path, pretty)

        return ok1 and ok2

    except Exception as e:
        logger.error(str(e) + "\n" + traceback.format_exc())
        return False


def import_all_from_json(backup_dir):
    import_orders_from_json(
        os.path.join(backup_dir, "orders.json")
    )
    import_customers_from_json(
        os.path.join(backup_dir, "customers.json")
    )


def import_all_from_single_file(filepath):
    data = _safe_json_load(filepath)
    if not data:
        return

    customers_map = {}

    for c in data.get("customers", []):
        customer = Customer(
            name=c.get("name"),
            phone=c.get("phone"),
            address=c.get("address", "")
        )
        customer.save()

    for o in data.get("orders", []):
        import_orders_from_json(filepath, customers_map)

def import_customers_from_json(filepath):
    data = _safe_json_load(filepath)
    if data is None:
        return {}

    customers_map = {}
    existing = Customer.get_all()

    def find(name, phone):
        for c in existing:
            if c.name == name and c.phone == phone:
                return c
        return None

    for item in data:
        try:
            name = item.get("name")
            phone = item.get("phone")
            address = item.get("address", "")

            if not name or not phone:
                continue

            customer = find(name, phone)

            if customer:
                if address and customer.address != address:
                    customer.address = address
                    customer.save()
            else:
                customer = Customer(name=name, phone=phone, address=address)
                customer.save()
                existing.append(customer)

            old_id = item.get("id")
            if old_id:
                customers_map[old_id] = customer.id

        except Exception:
            continue

    return customers_map


def import_orders_from_json(filepath, customers_map=None):
    data = _safe_json_load(filepath)
    if not data:
        return None

    imported = 0

    for item in data:
        try:
            customer_id = item.get("customer_id")

            if customers_map and customer_id in customers_map:
                customer_id = customers_map[customer_id]

            if not customer_id:
                continue

            if not Customer.get_by_id(customer_id):
                continue

            order = Order(
                customer_id=customer_id,
                order_date=item.get("order_date", ""),
                status=item.get("status", "новый")
            )

            order.save()

            for it in item.get("items", []) or []:
                try:
                    name = it.get("product_name")
                    if not name:
                        continue

                    order.add_item(
                        name,
                        int(it.get("quantity", 0)),
                        float(it.get("price", 0))
                    )
                except:
                    continue

            order.save()
            imported += 1

        except Exception:
            continue

    return imported