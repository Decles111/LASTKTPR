import sqlite3
from database import get_connection

class Customer:
    def __init__(self, id=None, name="", phone="", address=""):
        self.id = id
        self.name = name
        self.phone = phone
        self.address = address

    def __repr__(self):
        return f"Customer(id={self.id}, name='{self.name}')"


    def save(self):
        conn = get_connection()
        cursor = conn.cursor()
        if self.id is None:
            cursor.execute(
                "INSERT INTO customers (name, phone, address) VALUES (?, ?, ?)",
                (self.name, self.phone, self.address)
            )
            self.id = cursor.lastrowid
        else:
            cursor.execute(
                "UPDATE customers SET name=?, phone=?, address=? WHERE id=?",
                (self.name, self.phone, self.address, self.id)
            )
        conn.commit()
        conn.close()

    def delete(self):
        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("DELETE FROM customers WHERE id=?", (self.id,))
            conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False
        finally:
            conn.close()


    @staticmethod
    def get_all():
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT id, name, phone, address FROM customers ORDER BY name")
        rows = cursor.fetchall()
        conn.close()
        return [Customer(id=r[0], name=r[1], phone=r[2], address=r[3]) for r in rows]

    @staticmethod
    def get_by_id(customer_id):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT id, name, phone, address FROM customers WHERE id=?", (customer_id,))
        row = cursor.fetchone()
        conn.close()
        if row:
            return Customer(id=row[0], name=row[1], phone=row[2], address=row[3])
        return None

    @staticmethod
    def search(query):
        conn = get_connection()
        cursor = conn.cursor()
        q = f"%{query}%"
        cursor.execute(
            "SELECT id, name, phone, address FROM customers WHERE name LIKE ? OR phone LIKE ? OR address LIKE ? ORDER BY name",
            (q, q, q)
        )
        rows = cursor.fetchall()
        conn.close()
        return [Customer(id=r[0], name=r[1], phone=r[2], address=r[3]) for r in rows]


class OrderItem:
    def __init__(self, id=None, order_id=None, product_name="", quantity=1, price=0.0):
        self.id = id
        self.order_id = order_id
        self.product_name = product_name
        self.quantity = quantity
        self.price = price

    @property
    def subtotal(self):
        return self.quantity * self.price

    def __repr__(self):
        return f"OrderItem({self.product_name} x{self.quantity} = {self.subtotal})"

    @staticmethod
    def get_by_order(order_id):
        conn = sqlite3.connect("data/delivery.db")
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id, order_id, product_name, quantity, price FROM order_items WHERE order_id=?",
            (order_id,)
        )
        rows = cursor.fetchall()
        conn.close()
        return [OrderItem(id=r[0], order_id=r[1], product_name=r[2], quantity=r[3], price=r[4]) for r in rows]

class Order:
    STATUSES = ["новый", "в доставке", "выполнен", "отменён"]

    def __init__(self, id=None, customer_id=None, order_date="", status="новый", total=0.0):
        self.id = id
        self.customer_id = customer_id
        self.order_date = order_date
        self.status = status
        self.total = total
        self._items = []

    @property
    def items(self):
        if not self._items and self.id is not None:
            self._items = OrderItem.get_by_order(self.id)
        return self._items

    def add_item(self, product_name, quantity, price):
        item = OrderItem(order_id=self.id, product_name=product_name, quantity=quantity, price=price)
        self._items.append(item)
        self._recalc_total()
        return item

    def remove_item(self, index):
        if 0 <= index < len(self._items):
            del self._items[index]
            self._recalc_total()

    def _recalc_total(self):
        self.total = sum(item.subtotal for item in self._items)

    def __repr__(self):
        return f"Order(id={self.id}, date='{self.order_date}', status='{self.status}', total={self.total})"

    def save(self):
        conn = get_connection()
        cursor = conn.cursor()

        if self.id is None:
            cursor.execute(
                "INSERT INTO orders (customer_id, order_date, status, total) VALUES (?, ?, ?, ?)",
                (self.customer_id, self.order_date, self.status, self.total)
            )
            self.id = cursor.lastrowid
        else:
            cursor.execute(
                "UPDATE orders SET customer_id=?, order_date=?, status=?, total=? WHERE id=?",
                (self.customer_id, self.order_date, self.status, self.total, self.id)
            )
            cursor.execute("DELETE FROM order_items WHERE order_id=?", (self.id,))

        for item in self._items:
            item.order_id = self.id
            cursor.execute(
                "INSERT INTO order_items (order_id, product_name, quantity, price) VALUES (?, ?, ?, ?)",
                (self.id, item.product_name, item.quantity, item.price)
            )

        conn.commit()
        conn.close()

    def delete(self):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM order_items WHERE order_id=?", (self.id,))
        cursor.execute("DELETE FROM orders WHERE id=?", (self.id,))
        conn.commit()
        conn.close()

    @staticmethod
    def get_all(status=None, date_from=None, date_to=None):
        conn = get_connection()
        cursor = conn.cursor()

        query = "SELECT id, customer_id, order_date, status, total FROM orders WHERE 1=1"
        params = []

        if status:
            query += " AND status=?"
            params.append(status)
        if date_from:
            query += " AND order_date >= ?"
            params.append(date_from)
        if date_to:
            query += " AND order_date <= ?"
            params.append(date_to)

        query += " ORDER BY order_date DESC"

        cursor.execute(query, params)
        rows = cursor.fetchall()
        conn.close()

        orders = []
        for r in rows:
            order = Order(id=r[0], customer_id=r[1], order_date=r[2], status=r[3], total=r[4])
            orders.append(order)
        return orders

    @staticmethod
    def get_by_id(order_id):
        """Найти заказ по ID"""
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT id, customer_id, order_date, status, total FROM orders WHERE id=?", (order_id,))
        row = cursor.fetchone()
        conn.close()
        if row:
            order = Order(id=row[0], customer_id=row[1], order_date=row[2], status=row[3], total=row[4])
            return order
        return None
    
class Report:
    @staticmethod
    def orders_by_status():
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT status, COUNT(*) FROM orders GROUP BY status")
        rows = cursor.fetchall()
        conn.close()
        return {status: count for status, count in rows}

    @staticmethod
    def total_revenue(period="month"):
        from datetime import datetime, timedelta

        conn = get_connection()
        cursor = conn.cursor()

        now = datetime.now()

        if period == "day":
            date_from = now.strftime("%Y-%m-%d")
        elif period == "week":
            date_from = (now - timedelta(days=7)).strftime("%Y-%m-%d")
        elif period == "month":
            date_from = (now - timedelta(days=30)).strftime("%Y-%m-%d")
        else:
            date_from = (now - timedelta(days=30)).strftime("%Y-%m-%d")


        cursor.execute(
            "SELECT COALESCE(SUM(total), 0) FROM orders WHERE order_date >= ? AND status != 'отменён'",
            (date_from,)
        )
        total = cursor.fetchone()[0]
        conn.close()
        return total if total else 0
    @staticmethod
    def top_customers(limit=3):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT c.id, c.name, COALESCE(SUM(o.total), 0) as total_sum
            FROM customers c
            JOIN orders o ON c.id = o.customer_id
            WHERE o.status != 'отменён'
            GROUP BY c.id
            ORDER BY total_sum DESC
            LIMIT ?
        """, (limit,))
        rows = cursor.fetchall()
        conn.close()
        return [{"id": r[0], "name": r[1], "total": r[2]} for r in rows]

    @staticmethod
    def orders_count_by_date(date_from=None, date_to=None):
        conn = get_connection()
        cursor = conn.cursor()
        query = "SELECT COUNT(*) FROM orders WHERE 1=1"
        params = []
        if date_from:
            query += " AND order_date >= ?"
            params.append(date_from)
        if date_to:
            query += " AND order_date <= ?"
            params.append(date_to)
        cursor.execute(query, params)
        count = cursor.fetchone()[0]
        conn.close()
        return count