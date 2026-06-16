from models import Customer, Order, Report


def test_create_customer():
    customer = Customer(
        name="Тест",
        phone="123456",
        address="Москва"
    )

    customer.save()

    assert customer.id is not None


def test_get_customer_by_id():
    customer = Customer(
        name="Иван",
        phone="111",
        address="СПб"
    )

    customer.save()

    found = Customer.get_by_id(customer.id)

    assert found is not None
    assert found.name == "Иван"

def test_search_customer():
    customer = Customer(
        name="Петров",
        phone="555",
        address="Казань"
    )

    customer.save()

    result = Customer.search("Петров")

    assert len(result) > 0

def test_create_order():
    customer = Customer(
        name="Заказчик",
        phone="999",
        address="Тест"
    )

    customer.save()

    order = Order(
        customer_id=customer.id,
        order_date="2025-06-01",
        status="новый"
    )

    order.add_item("Пицца", 2, 500)

    order.save()

    assert order.id is not None
    assert order.total == 1000


def test_report_status_returns_dict():
    result = Report.orders_by_status()

    assert isinstance(result, dict)

def test_customer_save_insert_and_update():
    c = Customer(name="Test", phone="123", address="Street")
    c.save()
    assert c.id is not None

    c.name = "Updated"
    c.save()

    c2 = Customer.get_by_id(c.id)
    assert c2.name == "Updated"


def test_customer_delete():
    c = Customer(name="DeleteMe")
    c.save()

    result = c.delete()
    assert result is True

    assert Customer.get_by_id(c.id) is None


def test_customer_search():
    c = Customer(name="SearchUser", phone="999", address="City")
    c.save()

    results = Customer.search("SearchUser")
    assert any(x.name == "SearchUser" for x in results)

def test_order_add_remove_items_and_total():
    c = Customer(name="OrderUser")
    c.save()

    order = Order(customer_id=c.id, order_date="2026-01-01")

    order.add_item("Pizza", 2, 10)
    order.add_item("Burger", 1, 5)

    assert order.total == 25

    order.remove_item(0)
    assert order.total == 5


def test_order_save_and_get():
    c = Customer(name="OrderUser2")
    c.save()

    order = Order(customer_id=c.id, order_date="2026-01-01", status="новый")
    order.add_item("Item", 1, 100)
    order.save()

    loaded = Order.get_by_id(order.id)
    assert loaded is not None
    assert loaded.customer_id == c.id

def test_report_orders_by_status():
    result = Report.orders_by_status()
    assert isinstance(result, dict)


def test_report_total_revenue():
    total = Report.total_revenue("month")
    assert isinstance(total, (int, float))


def test_report_top_customers():
    top = Report.top_customers(3)
    assert isinstance(top, list)