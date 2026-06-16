# Система учёта заказов «Быстрая доставка»

Приложение для управления клиентами и заказами компании доставки. Работает через графический интерфейс (Tkinter) и командную строку (CLI).

## Возможности

* Управление клиентами (добавление, изменение, удаление, просмотр).
* Управление заказами и товарами в заказе.
* Статусы заказов:

  * новый
  * в доставке
  * выполнен
  * отменён
* Фильтрация заказов по статусу и дате.
* Формирование отчётов:

  * количество заказов по статусам;
  * выручка за период;
  * топ-3 клиента по сумме выполненных заказов.
* Экспорт и импорт данных в JSON.

## Используемые технологии

* Python 3.8+
* SQLite
* Tkinter
* argparse
* pytest

## Структура проекта

```text
delivery_system/
│
├── main_cli.py
├── main_gui.py
├── database.py
├── models.py
├── data_export.py
├── logger_config.py
├── requirements.txt
├── README.md
│
├── tests/
│ ├── test_database.py
│ ├── test_models.py
│ └── test_export.py
├── logs/
├── data/
│ └── delivery.db
└── export/
```

## Установка


pip install -r requirements.txt
```

База данных создаётся автоматически при первом запуске.

## Запуск

### Графический интерфейс

```bash
python main_gui.py
```

### Командная строка

Получить отчёт:

```bash
python main_cli.py report --period month
```

Экспорт данных:

```bash
python main_cli.py export --orders export/orders.json
```

Импорт данных:

```bash
python main_cli.py import --customers export/customers.json
python main_cli.py import --orders export/orders.json
```

## Тестирование

Запуск всех тестов:

```bash
pytest
```

## База данных

### customers

* id
* name
* phone
* address

### orders

* id
* customer_id
* order_date
* status
* total

### order_items

* id
* order_id
* product_name
* quantity
* price

## Логи

Логи сохраняются в папке `logs/`.
