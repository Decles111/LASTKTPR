from tkinter import *
from tkinter import ttk, filedialog
from models import Customer, Order, Report
from tkinter.messagebox import showerror, showwarning, showinfo, askyesno
from data_export import export_all_to_json, export_customers_to_json,export_orders_to_json,import_customers_from_json,import_all_from_json,import_orders_from_json
from logger_config import logger
import os
import traceback

logger.info("Приложение запущено")

root = Tk()
root.title("Table")
root.geometry("1000x500")
tree = None
scrollbar = None

def center_dialog(dialog):
    dialog.update_idletasks()
    x = root.winfo_x() + (root.winfo_width() - dialog.winfo_width()) // 2
    y = root.winfo_y() + (root.winfo_height() - dialog.winfo_height()) // 2
    dialog.geometry(f"+{x}+{y}")

def create_dialog(title, geometry, parent=root):
    dialog = Toplevel(parent)
    dialog.title(title)
    dialog.geometry(geometry)
    dialog.resizable(False, False)
    dialog.transient(parent)
    dialog.grab_set()
    center_dialog(dialog)
    logger.debug(f"Создано диалоговое окно: {title}")
    return dialog

def create_dir_browser(dialog, label_text, initial_dir=None):
    dir_frame = ttk.Frame(dialog)
    dir_frame.pack(fill=X, padx=20, pady=10)
    
    ttk.Label(dir_frame, text=label_text).pack(anchor=W)
    
    dir_path = StringVar(value=initial_dir or "")
    
    dir_entry = ttk.Entry(dir_frame, textvariable=dir_path, width=50)
    dir_entry.pack(side=LEFT, fill=X, expand=True, pady=(5, 0))
    
    browse_btn = ttk.Button(dir_frame, text="Обзор", command=lambda: browse_directory(dir_path))
    browse_btn.pack(side=RIGHT, padx=(5, 0), pady=(5, 0))
    
    return dir_path

def browse_directory(dir_path_var, title="Выберите директорию"):
    directory = filedialog.askdirectory(
        title=title,
        initialdir=dir_path_var.get()
    )
    if directory:
        dir_path_var.set(directory)
        logger.debug(f"Выбрана директория: {directory}")

def create_progress_label(dialog, initial_text="Готов к выполнению"):
    progress_var = StringVar(value=initial_text)
    ttk.Label(dialog, textvariable=progress_var, foreground="gray").pack(pady=5)
    return progress_var

def create_action_buttons(dialog, action_text, action_command, cancel_text="Отмена"):
    btn_frame = ttk.Frame(dialog)
    btn_frame.pack(pady=15)
    
    ttk.Button(btn_frame, text=action_text, command=action_command, width=max(15, len(action_text) + 5)).pack(side=LEFT, padx=5)
    ttk.Button(btn_frame, text=cancel_text, command=dialog.destroy, width=10).pack(side=LEFT, padx=5)
    
    return btn_frame

def show_export_dialog():
    logger.info("Открыто окно экспорта данных")
    dialog = create_dialog("Экспорт данных", "500x400")
    
    ttk.Label(dialog, text="Экспорт данных в JSON", font=("Arial", 12, "bold")).pack(pady=15)
    
    dir_path = create_dir_browser(dialog, "Директория для сохранения:", initial_dir=os.path.expanduser("~"))
    
    report_type = StringVar(value="")
    ttk.Label(dialog, text="Тип экспорта:").pack(anchor=W, padx=20, pady=(10,0))
    
    report_combo = ttk.Combobox(
        dialog, 
        textvariable=report_type,
        values=["экспортировать клиентов", "экспортировать заказы", "экспортировать всё"],
        state="readonly",
        width=30
    )
    report_combo.pack(padx=20, pady=5)
    
    info_frame = ttk.LabelFrame(dialog, text="Информация")
    info_frame.pack(fill=X, padx=20, pady=10)
    
    info_label = ttk.Label(info_frame, text="Будут экспортированы:")
    info_label.pack(anchor=W, padx=10, pady=5)
    
    files_label = ttk.Label(info_frame, text="")
    files_label.pack(anchor=W, padx=20, pady=5)
    
    def update_info(event=None):
        selected = report_type.get()
        if selected == "экспортировать клиентов":
            files_label.config(text="customers.json")
        elif selected == "экспортировать заказы":
            files_label.config(text="orders.json")
        elif selected == "экспортировать всё":
            files_label.config(text="customers.json\n• orders.json")
        else:
            files_label.config(text="")
    
    report_combo.bind('<<ComboboxSelected>>', update_info)
    
    progress_var = create_progress_label(dialog, "Готов к экспорту")
    
    def start_export():
        selected_report = report_type.get()
        path = dir_path.get()
        
        logger.info(f"Начат экспорт: тип={selected_report}, путь={path}")
        if not selected_report:
            logger.warning("Попытка экспорта без выбора типа")
            showwarning("Ошибка", "Выберите тип экспорта!")
            return
        
        if not path:
            logger.warning("Попытка экспорта без указания директории")
            showwarning("Ошибка", "Укажите директорию для сохранения!")
            return
        
        if not os.path.exists(path):
            try:
                os.makedirs(path)
                logger.info(f"Создана директория: {path}")
            except Exception as e:
                logger.error(f"Ошибка создания директории {path}: {str(e)}")
                showerror("Ошибка", f"Не удалось создать директорию:\n{str(e)}")
                return
        
        if not askyesno("Подтверждение", 
                       f"Экспортировать данные в:\n{path}\n\n"
                       "Существующие файлы будут перезаписаны."):
            logger.info("Экспорт отменен пользователем")
            return
        report_actions = {
            "экспортировать клиентов": lambda: export_customers_to_json(
                os.path.join(path, "customers.json"), pretty=True
            ),
            "экспортировать заказы": lambda: export_orders_to_json(
                os.path.join(path, "orders.json"), pretty=True
            ),
            "экспортировать всё": lambda: export_all_to_json(path, pretty=True)
        }
        
        try:
            progress_var.set("Выполняется экспорт...")
            dialog.update()
            
            action = report_actions.get(selected_report)
            if action:
                logger.debug(f"Выполнение экспорта: {selected_report}")
                action()
                progress_var.set("Экспорт завершен!")
                logger.info(f"Экспорт успешно завершен в {path}")
                showinfo("Успех", f"Данные успешно экспортированы в:\n{path}")
                dialog.destroy()
            else:
                logger.error(f"Неизвестный тип экспорта: {selected_report}")
                showerror("Ошибка", "Неизвестный тип экспорта")
                
        except Exception as e:
            logger.error(f"Ошибка экспорта: {str(e)}\n{traceback.format_exc()}")
            progress_var.set("Ошибка экспорта!")
            showerror("Ошибка", f"Не удалось экспортировать данные:\n{str(e)}")
    
    create_action_buttons(dialog, "Экспортировать", start_export)

def show_import_dialog():
    logger.info("Открыто окно импорта данных")
    dialog = create_dialog("Импорт данных", "500x400")
    
    ttk.Label(dialog, text="Импорт данных в JSON", font=("Arial", 12, "bold")).pack(pady=15)
    
    dir_path = create_dir_browser(dialog, "Директория где хранятся файлы для импорта:", initial_dir=os.path.expanduser("~"))
    
    report_type = StringVar(value="")
    ttk.Label(dialog, text="Тип импорта:").pack(anchor=W, padx=20, pady=(10,0))
    
    report_combo = ttk.Combobox(
        dialog, 
        textvariable=report_type,
        values=["импортировать клиентов", "импортировать заказы", "импортировать всё"],
        state="readonly",
        width=30
    )
    report_combo.pack(padx=20, pady=5)
    
    info_frame = ttk.LabelFrame(dialog, text="Информация")
    info_frame.pack(fill=X, padx=20, pady=10)
    
    info_label = ttk.Label(info_frame, text="Будут Импортированы:")
    info_label.pack(anchor=W, padx=10, pady=5)
    
    files_label = ttk.Label(info_frame, text="")
    files_label.pack(anchor=W, padx=20, pady=5)

    def update_info(event=None):
        selected = report_type.get()
        if selected == "импортировать клиентов":
            files_label.config(text="customers.json")
        elif selected == "импортировать заказы":
            files_label.config(text="orders.json")
        elif selected == "импортировать всё":
            files_label.config(text="customers.json\n orders.json")
        else:
            files_label.config(text="")
    
    report_combo.bind('<<ComboboxSelected>>', update_info)

    progress_var = create_progress_label(dialog, "Готов к импорту")
    
    def start_import():
        selected_report = report_type.get()
        path = dir_path.get()
        
        logger.info(f"Начат импорт: тип={selected_report}, путь={path}")
        
        # Валидация
        if not selected_report:
            logger.warning("Попытка импорта без выбора типа")
            showwarning("Ошибка", "Выберите тип импорта!")
            return
        
        if not path:
            logger.warning("Попытка импорта без указания директории")
            showwarning("Ошибка", "Укажите директорию с файлами!")
            return
        
        if not os.path.exists(path):
            logger.error(f"Директория не найдена: {path}")
            showerror("Ошибка", f"Директория не найдена:\n{path}")
            return

        customers_file = os.path.join(path, "customers.json")
        orders_file = os.path.join(path, "orders.json")
        
        if selected_report == "импортировать клиентов" and not os.path.exists(customers_file):
            logger.error(f"Файл не найден: {customers_file}")
            showerror("Ошибка", f"Файл не найден:\n{customers_file}")
            return
        
        if selected_report in ["импортировать заказы", "импортировать всё"]:
            if not os.path.exists(orders_file):
                logger.error(f"Файл не найден: {orders_file}")
                showerror("Ошибка", f"Файл не найден:\n{orders_file}")
                return
        
        if not askyesno("Подтверждение", 
                       f"Импортировать данные из:\n{path}\n\n"
                       "Существующие данные могут быть изменены."):
            logger.info("Импорт отменен пользователем")
            return
        
        try:
            progress_var.set("Выполняется импорт...")
            dialog.update()
            
            if selected_report == "импортировать клиентов":
                logger.debug("Импорт клиентов")
                import_customers_from_json(customers_file)
                
            elif selected_report == "импортировать заказы":
                logger.debug("Импорт заказов")
                import_orders_from_json(orders_file)
                
            elif selected_report == "импортировать всё":
                logger.debug("Импорт всех данных")
                import_all_from_json(path)
            
            progress_var.set("Импорт завершен!")
            logger.info(f"Импорт успешно завершен из {path}")
            showinfo("Успех", f"Данные успешно импортированы из:\n{path}")
            dialog.destroy()
                
        except Exception as e:
            logger.error(f"Ошибка импорта: {str(e)}\n{traceback.format_exc()}")
            progress_var.set("Ошибка импорта!")
            showerror("Ошибка", f"Не удалось импортировать данные:\n{str(e)}")
    
    create_action_buttons(dialog, "Импортировать", start_import)

def get_clients_data():
    logger.debug("Получение данных клиентов")
    customers = Customer.get_all()
    logger.debug(f"Получено клиентов: {len(customers)}")
    return [[c.id, c.name, c.phone, c.address] for c in customers]

def sort(col, reverse):
    l = [(tree.set(k, col), k) for k in tree.get_children("")]
    l.sort(reverse=reverse)
    for index, (_, k) in enumerate(l):
        tree.move(k, "", index)
    tree.heading(col, command=lambda: sort(col, not reverse))
    logger.debug(f"Сортировка по столбцу {col}, reverse={reverse}")

def get_unique_customers():
    orders = Order.get_all()
    customers_dict = {}
    for order in orders:
        customer = Customer.get_by_id(order.customer_id)
        if customer:
            customers_dict[customer.id] = customer.name
    logger.debug(f"Получено уникальных клиентов: {len(customers_dict)}")
    return customers_dict

def get_orders_data():
    orders = Order.get_all()
    sort_by_date = sort_date_var.get()
    filter_status = filter_status_var.get()
    filter_customer = filter_customer_var.get()

    logger.debug(f"Получение данных заказов с фильтрами: статус={filter_status}, клиент={filter_customer}, сортировка={sort_by_date}")
    filtered_orders = filter_orders(orders, filter_status, filter_customer)

    if sort_by_date:
        from datetime import datetime
        filtered_orders.sort(
            key=lambda x: datetime.strptime(x.order_date, "%Y-%m-%d"), 
            reverse=True
        )
    
    logger.debug(f"Отфильтровано заказов: {len(filtered_orders)} из {len(orders)}")
    return [format_order_data(order) for order in filtered_orders]

def filter_orders(orders, filter_status, filter_customer):
    filtered = []
    for order in orders:
        if filter_status and order.status != filter_status:
            continue
        
        if filter_customer:
            customer = Customer.get_by_id(order.customer_id)
            if not customer or customer.name != filter_customer:
                continue
        
        filtered.append(order)
    return filtered

def format_order_data(order):
    customer = Customer.get_by_id(order.customer_id)
    customer_name = customer.name if customer else "Неизвестный"
    
    items = order.items
    
    if items:
        product_names = [item.product_name for item in items]
        quantities = [str(item.quantity) for item in items]
        prices = [str(item.price) for item in items]
        
        return [
            order.id,
            order.order_date,
            customer_name,
            "\n".join(product_names),
            "\n".join(quantities),
            "\n".join(prices),
            order.status,
            order.total
        ]
    else:
        return [
            order.id,
            order.order_date,
            customer_name,
            "",
            "0",
            "0.0",
            order.status,
            0.0
        ]

def setup_style():
    style = ttk.Style()
    style.configure("Treeview", rowheight=60, font=("Arial", 10))
    style.configure("Treeview.Heading", font=("Arial", 10, "bold"))
    logger.debug("Стили настроены")

def setup_table_headers(tree, headers_config):
    for key, (text, width, anchor) in headers_config.items():
        tree.heading(key, text=text, command=lambda col=key: sort(col, False))
        tree.column(key, width=width, anchor=anchor)

def setup_client_table(tree):
    headers_config = {
        "id": ("ID", 180, CENTER),
        "name": ("Имя", 180, CENTER),
        "phone": ("Телефон", 180, CENTER),
        "address": ("Адрес", 180, CENTER)
    }
    setup_table_headers(tree, headers_config)
    logger.debug("Заголовки таблицы клиентов настроены")

def setup_order_table(tree):
    headers_config = {
        "id": ("ID", 80, CENTER),
        "date": ("Дата", 80, CENTER),
        "name": ("Имя", 80, CENTER),
        "product_name": ("Продукт", 100, W),
        "quantity": ("Кол-во", 100, W),
        "price": ("Цена", 100, W),
        "status": ("Статус", 80, CENTER),
        "total": ("Итого", 80, CENTER)
    }
    setup_table_headers(tree, headers_config)
    logger.debug("Заголовки таблицы заказов настроены")

def create_table(columns):
    global tree, scrollbar

    if tree:
        tree.destroy()
    if scrollbar:
        scrollbar.destroy()
    
    tree = ttk.Treeview(root, columns=columns, show="headings")
    scrollbar = ttk.Scrollbar(root, orient="vertical", command=tree.yview)
    tree.configure(yscrollcommand=scrollbar.set)
    
    tree.pack(side=LEFT, fill=BOTH, expand=True)
    scrollbar.pack(side=RIGHT, fill=Y)
    logger.debug(f"Таблица создана с колонками: {columns}")

def fill_table(data):
    for row in data:
        tree.insert("", END, values=row)
    logger.debug(f"Таблица заполнена: {len(data)} записей")

def update_filters():
    if seltable.get() == "Заказы":
        customers_dict = get_unique_customers()
        customer_names = [""] + list(customers_dict.values())
        filter_customer_combo['values'] = customer_names
        logger.debug("Фильтры обновлены")

def update_table():
    logger.info(f"Обновление таблицы: тип={seltable.get()}")
    if seltable.get() == "Клиенты":
        columns = ["id", "name", "phone", "address"]
        data = get_clients_data()
        create_table(columns)
        setup_client_table(tree)
        filter_frame.pack_forget()
    else:
        columns = ["id", "date", "name", "product_name", "quantity", "price", "status", "total"]
        data = get_orders_data()
        create_table(columns)
        setup_order_table(tree)
        filter_frame.pack(side=RIGHT, padx=10)
        update_filters()
    
    fill_table(data)

def select():
    logger.info(f"Выбрана таблица: {seltable.get()}")
    update_table()

def apply_filter(*args):
    if seltable.get() == "Заказы":
        logger.debug("Применение фильтров")
        update_table()

def reset_filters():
    sort_date_var.set(False)
    filter_status_var.set("")
    filter_customer_var.set("")
    logger.info("Фильтры сброшены")
    if seltable.get() == "Заказы":
        update_table()

def create_item_entry(item_frame, items_entries):
    fields_frame = ttk.Frame(item_frame)
    fields_frame.pack(fill=X)
    
    product_entry = ttk.Entry(fields_frame, width=20)
    product_entry.pack(side=LEFT, padx=(0, 5))
    
    quantity_entry = ttk.Entry(fields_frame, width=10)
    quantity_entry.pack(side=LEFT, padx=(0, 5))
    
    price_entry = ttk.Entry(fields_frame, width=10)
    price_entry.pack(side=LEFT)
    
    def remove_item():
        if len(items_entries) > 1:
            items_entries.remove((product_entry, quantity_entry, price_entry))
            item_frame.destroy()
            logger.debug("Удален товар из формы заказа")
    
    ttk.Button(fields_frame, text="X", width=3, 
              command=remove_item).pack(side=LEFT, padx=(5, 0))
    
    return product_entry, quantity_entry, price_entry

def add_item_row(items_container, items_entries):
    item_frame = ttk.Frame(items_container)
    item_frame.pack(fill=X, pady=2)
    entries = create_item_entry(item_frame, items_entries)
    items_entries.append(entries)
    logger.debug(f"Добавлен товар в форму (всего: {len(items_entries)})")
    return entries

def show_form(title, fields, on_save, edit_data=None, is_order=False):
    logger.debug(f"Открыта форма: {title}")
    dialog = create_dialog(title, "550x550" if is_order else "400x300")
    
    entries = {}
    items_entries = []
    
    main_frame = ttk.Frame(dialog)
    main_frame.pack(fill=BOTH, expand=True, padx=20, pady=10)
    
    for label, key in fields:
        create_form_field(main_frame, label, key, entries, edit_data)
    
    if is_order:
        create_order_items_section(main_frame, items_entries, edit_data)
    
    def save():
        try:
            if is_order:
                on_save(entries, items_entries, dialog)
            else:
                data = get_form_data(entries)
                on_save(data, dialog)
        except Exception as e:
            logger.error(f"Ошибка при сохранении формы: {str(e)}\n{traceback.format_exc()}")
            showerror("Ошибка", f"Не удалось сохранить данные:\n{str(e)}")
    
    create_action_buttons(dialog, "Сохранить", save)

def create_form_field(parent, label, key, entries, edit_data=None):
    ttk.Label(parent, text=label).pack(pady=(10, 0))
    
    if key == "status":
        combo = ttk.Combobox(parent, values=list(Order.STATUSES), state="readonly", width=37)
        combo.pack(pady=(0, 5))
        default_value = edit_data.get(key) if edit_data and key in edit_data else "новый"
        combo.set(default_value)
        entries[key] = combo
    else:
        entry = ttk.Entry(parent, width=40)
        entry.pack(pady=(0, 5))
        if edit_data and key in edit_data:
            entry.insert(0, edit_data[key])
        entries[key] = entry

def create_order_items_section(parent, items_entries, edit_data=None):
    ttk.Separator(parent, orient=HORIZONTAL).pack(fill=X, pady=10)
    
    items_header = ttk.Frame(parent)
    items_header.pack(fill=X, pady=5)
    ttk.Label(items_header, text="Товары:", 
             font=("Arial", 10, "bold")).pack(side=LEFT)
    
    items_container = ttk.Frame(parent)
    items_container.pack(fill=BOTH, expand=True, pady=5)
    
    def add_item_row(container, entries_list):
        item_frame = ttk.Frame(container)
        item_frame.pack(fill=X, pady=2)
        if len(entries_list) == 0:
            labels_frame = ttk.Frame(item_frame)
            labels_frame.pack(fill=X, pady=(0, 2))
            ttk.Label(labels_frame, text="Название", width=20, anchor=W, 
                     font=("Arial", 9, "bold")).pack(side=LEFT, padx=(0, 5))
            ttk.Label(labels_frame, text="Кол-во", width=10, anchor=W, 
                     font=("Arial", 9, "bold")).pack(side=LEFT, padx=(0, 5))
            ttk.Label(labels_frame, text="Цена", width=10, anchor=W, 
                     font=("Arial", 9, "bold")).pack(side=LEFT)
            ttk.Label(labels_frame, text="", width=4).pack(side=LEFT)
        
        # Поля ввода
        fields_frame = ttk.Frame(item_frame)
        fields_frame.pack(fill=X)
        
        product_entry = ttk.Entry(fields_frame, width=20)
        product_entry.pack(side=LEFT, padx=(0, 5))
        
        quantity_entry = ttk.Entry(fields_frame, width=10)
        quantity_entry.pack(side=LEFT, padx=(0, 5))
        
        price_entry = ttk.Entry(fields_frame, width=10)
        price_entry.pack(side=LEFT)
        def remove_item():
            if len(entries_list) > 1:
                entries_list.remove((product_entry, quantity_entry, price_entry))
                item_frame.destroy()
        
        ttk.Button(fields_frame, text="X", width=3, command=remove_item).pack(side=LEFT, padx=(5, 0))
        
        entries_list.append((product_entry, quantity_entry, price_entry))
        return (product_entry, quantity_entry, price_entry)
    
    add_btn = ttk.Button(items_header, text="+ Добавить товар",command=lambda: add_item_row(items_container, items_entries))
    add_btn.pack(side=RIGHT)
    
    if edit_data and "items" in edit_data:
        for item in edit_data["items"]:
            entries = add_item_row(items_container, items_entries)
            product_entry, quantity_entry, price_entry = entries
            product_entry.insert(0, item.get("product_name", ""))
            quantity_entry.insert(0, str(item.get("quantity", "")))
            price_entry.insert(0, str(item.get("price", "")))
    else:
        add_item_row(items_container, items_entries)

def get_form_data(entries):
    return {key: entry.get().strip() if not isinstance(entry, ttk.Combobox) 
            else entry.get() for key, entry in entries.items()}

def validate_order_items(items_entries):
    items_data = []
    for product_entry, quantity_entry, price_entry in items_entries:
        product_name = product_entry.get().strip()
        quantity_str = quantity_entry.get().strip()
        price_str = price_entry.get().strip()
        
        if product_name and quantity_str and price_str:
            try:
                quantity = int(quantity_str)
                price = float(price_str)
                items_data.append((product_name, quantity, price))
            except ValueError:
                logger.warning(f"Ошибка валидации товара: {product_name}, qty={quantity_str}, price={price_str}")
                showerror("Ошибка", "Количество и цена должны быть числами!")
                return None
    
    logger.debug(f"Провалидировано товаров: {len(items_data)}")
    return items_data

def add_data():
    if seltable.get() == "Клиенты":
        add_client()
    else:
        add_order()

def add_client():
    logger.info("Добавление нового клиента")
    fields = [("Имя", "name"), ("Телефон", "phone"), ("Адрес", "address")]
    
    def save_client(data, dialog):
        if not data["name"]:
            logger.warning("Попытка сохранения клиента без имени")
            showwarning("Ошибка", "Имя обязательно!")
            return
        c = Customer(**data)
        c.save()
        logger.info(f"Клиент добавлен: {data['name']}")
        showinfo("Успех", f"Клиент '{data['name']}' добавлен")
        dialog.destroy()
        update_table()
    
    show_form("Добавление клиента", fields, save_client)

def add_order():
    logger.info("Добавление нового заказа")
    fields = [
        ("ID клиента", "customer_id"),
        ("Дата заказа (ГГГГ-ММ-ДД)", "order_date"),
        ("Статус", "status")
    ]
    
    def save_order(entries, items_entries, dialog):
        customer_id = validate_customer(entries["customer_id"].get().strip())
        if customer_id is None:
            return
        
        order_date = entries["order_date"].get().strip()
        if not order_date:
            logger.warning("Попытка создания заказа без даты")
            showwarning("Ошибка", "Дата обязательна!")
            return
        
        items_data = validate_order_items(items_entries)
        if items_data is None or not items_data:
            logger.warning("Попытка создания заказа без товаров")
            showwarning("Ошибка", "Добавьте хотя бы один товар!")
            return
        
        status = entries["status"].get()
        order = Order(customer_id=customer_id, order_date=order_date, status=status)
        save_order_items(order, items_data)
        order.save()
        
        logger.info(f"Заказ добавлен: клиент_id={customer_id}, дата={order_date}, товаров={len(items_data)}")
        showinfo("Успех", "Заказ добавлен")
        dialog.destroy()
        update_table()
    
    show_form("Добавление заказа", fields, save_order, is_order=True)

def update_data():
    selected = tree.selection()
    if not selected:
        logger.warning("Попытка редактирования без выбора записи")
        showwarning("Ошибка", "Выберите запись для редактирования!")
        return
    
    item = selected[0]
    values = tree.item(item, "values")
    selected_id = values[0]
    
    if seltable.get() == "Клиенты":
        logger.info(f"Редактирование клиента ID={selected_id}")
        update_client(int(selected_id))
    else:
        logger.info(f"Редактирование заказа ID={selected_id}")
        update_order(int(selected_id))

def update_client(client_id):
    customer = Customer.get_by_id(client_id)
    if not customer:
        logger.error(f"Клиент не найден: ID={client_id}")
        showerror("Ошибка", "Клиент не найден")
        return
    
    fields = [("Имя", "name"), ("Телефон", "phone"), ("Адрес", "address")]
    edit_data = {"name": customer.name, "phone": customer.phone, 
                "address": customer.address}
    
    def save_client(data, dialog):
        if not data["name"]:
            logger.warning("Попытка сохранения клиента без имени")
            showwarning("Ошибка", "Имя обязательно!")
            return
        customer.name = data["name"]
        customer.phone = data["phone"]
        customer.address = data["address"]
        customer.save()
        logger.info(f"Клиент обновлён: ID={client_id}, имя={data['name']}")
        showinfo("Успех", "Клиент обновлён")
        dialog.destroy()
        update_table()
    
    show_form("Редактирование клиента", fields, save_client, edit_data)

def update_order(order_id):
    order = Order.get_by_id(order_id)
    if not order:
        logger.error(f"Заказ не найден: ID={order_id}")
        showerror("Ошибка", "Заказ не найден")
        return
    
    fields = [
        ("ID клиента", "customer_id"),
        ("Дата заказа (ГГГГ-ММ-ДД)", "order_date"),
        ("Статус", "status")
    ]
    
    edit_data = {
        "customer_id": str(order.customer_id),
        "order_date": order.order_date,
        "status": order.status,
        "items": [{"product_name": item.product_name, 
                  "quantity": item.quantity, 
                  "price": item.price} for item in order.items] if order.items else []
    }
    
    def save_order(entries, items_entries, dialog):
        customer_id = validate_customer(entries["customer_id"].get().strip())
        if customer_id is None:
            return
        
        items_data = validate_order_items(items_entries)
        if items_data is None or not items_data:
            showwarning("Ошибка", "Добавьте хотя бы один товар!")
            return
        
        order.customer_id = customer_id
        order.order_date = entries["order_date"].get().strip()
        order.status = entries["status"].get()
        order._items = []
        save_order_items(order, items_data)
        order.save()
        
        logger.info(f"Заказ обновлён: ID={order_id}, товаров={len(items_data)}")
        showinfo("Успех", "Заказ обновлён")
        dialog.destroy()
        update_table()
    
    show_form("Редактирование заказа", fields, save_order, edit_data, is_order=True)

def validate_customer(customer_id_str):
    if not customer_id_str:
        logger.warning("Валидация: пустой ID клиента")
        showwarning("Ошибка", "ID клиента обязателен!")
        return None
    
    try:
        customer_id = int(customer_id_str)
    except ValueError:
        logger.warning(f"Валидация: некорректный ID клиента: {customer_id_str}")
        showerror("Ошибка", "ID клиента должен быть числом!")
        return None
    
    customer = Customer.get_by_id(customer_id)
    if not customer:
        logger.warning(f"Валидация: клиент не найден: ID={customer_id}")
        showerror("Ошибка", f"Клиент с ID {customer_id} не найден!")
        return None
    
    return customer_id

def save_order_items(order, items_data):
    for product_name, quantity, price in items_data:
        order.add_item(product_name, quantity, price)
    logger.debug(f"Сохранено товаров в заказ: {len(items_data)}")

def delete_data():
    selected = tree.selection()
    if not selected:
        logger.warning("Попытка удаления без выбора записи")
        return None
    
    item = selected[0]
    values = tree.item(item, "values")
    selected_id = values[0]
    
    if seltable.get() == "Клиенты":
        c = Customer.get_by_id(selected_id)
        if not c.delete():
            logger.warning(f"Не удалось удалить клиента ID={selected_id}: есть заказы")
            showerror(title="Ошибка", message="У клиента есть заказы")
        else:
            logger.info(f"Клиент удалён: ID={selected_id}")
    else:
        c = Order.get_by_id(selected_id)
        c.delete()
        logger.info(f"Заказ удалён: ID={selected_id}")
    
    update_table()

def show_report_window(title, geometry="500x400"):
    report_window = create_dialog(title, geometry, root)
    return report_window

def show_report_customers(title):
    logger.info("Формирование отчёта: ТОП клиентов")
    report_window = show_report_window(title)
    
    stats = Report.top_customers()
    columns = ("id", "name", "total")
    report_tree = ttk.Treeview(report_window, columns=columns, show="headings")
    
    report_tree.heading("id", text="ID")
    report_tree.heading("name", text="Имя клиента")
    report_tree.heading("total", text="Выручка")
    
    report_tree.column("id", width=200, anchor=W)
    report_tree.column("name", width=100, anchor=CENTER)
    report_tree.column("total", width=100, anchor=E)
    
    for customer in stats:
        report_tree.insert("", END, values=(
            customer["id"], customer["name"], customer["total"]
        ))
    
    report_tree.pack(fill=BOTH, expand=True, padx=10, pady=10)
    logger.debug(f"Отчет ТОП клиентов сформирован: {len(stats)} записей")

def show_report_status(title):
    logger.info("Формирование отчета: заказы по статусам")
    report_window = show_report_window(title)
    
    stats = Report.orders_by_status()
    columns = ("name", "count")
    report_tree = ttk.Treeview(report_window, columns=columns, show="headings")
    
    report_tree.heading("name", text="Название")
    report_tree.heading("count", text="Количество")
    
    report_tree.column("name", width=200, anchor=W)
    report_tree.column("count", width=100, anchor=CENTER)
    
    for name, count in stats.items():
        report_tree.insert("", END, values=(name, count))
    
    report_tree.pack(fill=BOTH, expand=True, padx=10, pady=10)
    logger.debug(f"Отчет по статусам сформирован: {len(stats)} статусов")

def show_report_dates(title, per="день"):
    logger.info(f"Формирование отчета: выручка за период ({per})")
    dialog = create_dialog("Выбор периода", "300x150")
    
    ttk.Label(dialog, text="Выберите период:").pack(pady=10)
    
    selected_period = StringVar(value=per)
    report_combo = ttk.Combobox(
        dialog, 
        textvariable=selected_period,
        values=["день", "неделя", "месяц"],
        state="readonly",
        width=25
    )
    report_combo.pack(pady=10)
    
    def generate_report():
        period_map = {
            "день": "day",
            "неделя": "week", 
            "месяц": "month",
        }
        period_key = period_map.get(selected_period.get(), "month")
        total = Report.total_revenue(period_key)
        
        logger.info(f"Выручка за {selected_period.get()}: {total}")
        
        report_window = show_report_window(title)
        ttk.Label(
            report_window, 
            text=f"За период {selected_period.get()} выручка составила:", 
            font=("Arial", 12)
        ).pack(pady=10)
        ttk.Label(
            report_window, 
            text=f"{total} р", 
            font=("Arial", 14, "bold")
        ).pack(pady=10)
        ttk.Button(report_window, text="Закрыть", 
                  command=report_window.destroy).pack(pady=10)
        
        dialog.destroy()
    
    ttk.Button(dialog, text="Сформировать", 
              command=generate_report).pack(pady=20)

def show_report():
    logger.info("Открыто меню отчетов")
    dialog = create_dialog("Отчеты", "300x200")
    
    ttk.Label(dialog, text="Выберите тип отчета:", 
             font=("Arial", 10)).pack(pady=20)
    
    report_type = StringVar(value="")
    report_combo = ttk.Combobox(
        dialog, 
        textvariable=report_type,
        values=["ТОП 3 клиента", "количество по статусам", "Общая выручка за период"],
        state="readonly",
        width=25
    )
    report_combo.pack(pady=10)
    
    def generate_report():
        selected_report = report_type.get()
        if not selected_report:
            logger.warning("Попытка формирования отчета без выбора типа")
            showwarning("Ошибка", "Выберите тип отчета!")
            return
        
        logger.info(f"Выбран тип отчета: {selected_report}")
        
        report_actions = {
            "ТОП 3 клиента": lambda: show_report_customers(dialog),
            "количество по статусам": lambda: show_report_status(dialog),
            "Общая выручка за период": lambda: show_report_dates(dialog)
        }
        
        action = report_actions.get(selected_report)
        if action:
            action()
    
    ttk.Button(dialog, text="Сформировать", 
              command=generate_report).pack(pady=20)

def on_closing():
    logger.info("Приложение закрыто")
    root.destroy()

setup_style()
logger.debug("Стили настроены")

btn_frame = Frame(root)
btn_frame.pack(fill=X, padx=10, pady=10)

buttons_config = [
    ("добавить", add_data),
    ("редактировать", update_data),
    ("удалить", delete_data),
    ("отчёт", show_report),
    ("экспорт", show_export_dialog),
    ("импорт", show_import_dialog)
]

for text, command in buttons_config:
    ttk.Button(btn_frame, text=text, command=command).pack(side=LEFT, padx=5)

logger.debug("Кнопки управления созданы")

radio_frame = Frame(root)
radio_frame.pack(fill=X, padx=10, pady=5)

seltable = StringVar(value="Клиенты")
for text in ["Клиенты", "Заказы"]:
    ttk.Radiobutton(
        radio_frame,
        text=text,
        value=text,
        variable=seltable,
        command=select
    ).pack(side=LEFT, padx=6)

filter_frame = Frame(radio_frame)

sort_date_var = BooleanVar(value=False)
filter_status_var = StringVar()
filter_customer_var = StringVar()

for var in [sort_date_var, filter_status_var, filter_customer_var]:
    var.trace('w', apply_filter)

date_check = ttk.Checkbutton(filter_frame, text="Сортировать по дате", variable=sort_date_var)
date_check.pack(side=LEFT, padx=(20, 10))

ttk.Separator(filter_frame, orient=VERTICAL).pack(side=LEFT, fill=Y, padx=10)

ttk.Label(filter_frame, text="Клиент:").pack(side=LEFT, padx=5)
filter_customer_combo = ttk.Combobox(filter_frame, textvariable=filter_customer_var, values=[""], state="readonly", width=15)
filter_customer_combo.pack(side=LEFT, padx=(0, 10))

ttk.Label(filter_frame, text="Статус:").pack(side=LEFT, padx=5)
filter_status_combo = ttk.Combobox(filter_frame, textvariable=filter_status_var, values=list(Order.STATUSES), state="readonly", width=15)
filter_status_combo.pack(side=LEFT, padx=(0, 10))

reset_btn = ttk.Button(filter_frame, text="Сбросить", command=reset_filters)
reset_btn.pack(side=LEFT, padx=5)

filter_frame.pack_forget()

logger.debug("Элементы управления фильтрами созданы")


update_table()

root.protocol("WM_DELETE_WINDOW", on_closing)

logger.info("Интерфейс инициализирован, запуск главного цикла")
root.mainloop()