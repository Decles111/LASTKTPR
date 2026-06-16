from database import init_db, get_connection


def test_database_tables_exist():
    init_db()

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT name
        FROM sqlite_master
        WHERE type='table'
    """)

    tables = {row[0] for row in cursor.fetchall()}

    conn.close()

    assert "customers" in tables
    assert "orders" in tables
    assert "order_items" in tables