import argparse
import sys
from datetime import datetime
from logger_config import logger
from models import Report
import data_export


def create_parser():
    parser = argparse.ArgumentParser(
        prog='delivery',
        description='Система учёта заказов "Быстрая доставка"'
    )
    
    subparsers = parser.add_subparsers(dest='command', required=True)
    
    report_parser = subparsers.add_parser('report', help='Отчёт за период')
    report_parser.add_argument('--period', choices=['day', 'week', 'month'], required=True)
    
    export_parser = subparsers.add_parser('export', help='Экспорт данных')
    export_parser.add_argument('--customers', help='Файл для клиентов')
    export_parser.add_argument('--orders', help='Файл для заказов')
    
    import_parser = subparsers.add_parser('import', help='Импорт данных')
    import_parser.add_argument('--customers', help='Файл с клиентами')
    import_parser.add_argument('--orders', help='Файл с заказами')
    
    logger.debug("Парсер аргументов создан")
    return parser


def handle_report(args):
    logger.info(f"Запрос отчёта за период: {args.period}")
    
    try:
        orders_by_status = Report.orders_by_status()
        logger.debug(f"Получены статусы заказов: {len(orders_by_status)} статусов")
        
        total_revenue = Report.total_revenue(args.period)
        logger.debug(f"Выручка за {args.period}: {total_revenue}")
        
        top_customers = Report.top_customers(3)
        logger.debug(f"Получено {len(top_customers)} лучших клиентов")
        
        print(f"\nотчет за {args.period.upper()}")
        print("\nЗаказы по статусам:")
        for status, count in orders_by_status.items():
            print(f"  {status}: {count}")
        
        print(f"\nВыручка: {total_revenue:,.2f} руб.")
        
        print("\nТоп-3 клиента:")
        for i, c in enumerate(top_customers, 1):
            print(f"  {i}. {c['name']} - {c['total']:,.2f} руб.")
            
        logger.info(f"Отчёт за {args.period} успешно сформирован")
        
    except Exception as e:
        logger.error(f"Ошибка формирования отчёта: {e}", exc_info=True)
        raise


def handle_export(args):
    logger.info(f"Начало экспорта данных")
    
    if args.customers:
        logger.info(f"Экспорт клиентов в файл: {args.customers}")
        try:
            success = data_export.export_customers_to_json(args.customers, pretty=True)
            if success:
                logger.info(f"Клиенты успешно экспортированы в {args.customers}")
                print(f"Клиенты экспортированы в {args.customers}")
            else:
                logger.error(f"Ошибка экспорта клиентов в {args.customers}")
                print("Ошибка экспорта клиентов")
                sys.exit(1)
        except Exception as e:
            logger.error(f"Исключение при экспорте клиентов: {e}", exc_info=True)
            raise
    
    if args.orders:
        logger.info(f"Экспорт заказов в файл: {args.orders}")
        try:
            success = data_export.export_orders_to_json(args.orders, pretty=True)
            if success:
                logger.info(f"Заказы успешно экспортированы в {args.orders}")
                print(f"Заказы экспортированы в {args.orders}")
            else:
                logger.error(f"Ошибка экспорта заказов в {args.orders}")
                print("Ошибка экспорта заказов")
                sys.exit(1)
        except Exception as e:
            logger.error(f"Исключение при экспорте заказов: {e}", exc_info=True)
            raise
    
    if not args.customers and not args.orders:
        logger.warning("Экспорт вызван без указания файлов")
    
    logger.info("Экспорт завершён")


def handle_import(args):
    logger.info("Начало импорта данных")
    
    if not args.customers and not args.orders:
        logger.warning("Импорт вызван без указания аргументов")
        print("Укажите --customers или --orders")
        sys.exit(1)
    
    customers_map = {}
    
    if args.customers:
        logger.info(f"Импорт клиентов из файла: {args.customers}")
        try:
            customers_map = data_export.import_customers_from_json(args.customers)
            logger.info(f"Импортировано {len(customers_map)} клиентов")
            print(f"Клиенты импортированы из {args.customers}")
        except Exception as e:
            logger.error(f"Ошибка импорта клиентов из {args.customers}: {e}", exc_info=True)
            raise
    
    if args.orders:
        logger.info(f"Импорт заказов из файла: {args.orders}")
        try:
            data_export.import_orders_from_json(args.orders, customers_map if customers_map else None)
            logger.info(f"Заказы успешно импортированы из {args.orders}")
            print(f"Заказы импортированы из {args.orders}")
        except Exception as e:
            logger.error(f"Ошибка импорта заказов из {args.orders}: {e}", exc_info=True)
            raise
    
    logger.info("Импорт завершён")


def main():
    logger.info("Запуск приложения")
    logger.debug(f"Аргументы командной строки: {sys.argv}")
    
    parser = create_parser()
    
    if len(sys.argv) == 1:
        logger.info("Приложение запущено без аргументов, выводится справка")
        parser.print_help()
        sys.exit(0)
    
    try:
        args = parser.parse_args()
        logger.info(f"Выбрана команда: {args.command}")
        logger.debug(f"Параметры команды: {vars(args)}")
    except SystemExit as e:
        logger.error(f"Ошибка парсинга аргументов: {e}")
        sys.exit(e.code)
    
    handlers = {
        'report': handle_report,
        'export': handle_export,
        'import': handle_import,
    }
    
    handler = handlers.get(args.command)
    if not handler:
        logger.error(f"Неизвестная команда: {args.command}")
        parser.print_help()
        sys.exit(1)
    
    try:
        handler(args)
        logger.info("Выполнение команды успешно завершено")
    except KeyboardInterrupt:
        logger.warning("Приложение прервано пользователем (KeyboardInterrupt)")
        print("\nПрервано")
        sys.exit(130)
    except Exception as e:
        logger.error(f"Критическая ошибка: {e}", exc_info=True)
        print(f"Ошибка: {e}")
        sys.exit(1)
    finally:
        logger.info("Завершение работы приложения")


if __name__ == '__main__':
    main()