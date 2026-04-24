# migrate.py
import sys
from main.bd.models import *

def sync_all_models(db_path='database.db'):

    print('Модели')

    models = [User, Session, Photo, Announcement]

    for model in models:
        print(f"  Создаю таблицу: {model.__tablename__}")
        model.create_table(db_path)

    print("Синхронизация завершена ")


def drop_all_tables(db_path='database.db'):
    """Удаляет все таблицы"""
    confirm = input("⚠️ Удалить ВСЕ таблицы? (yes/no): ")
    if confirm.lower() == 'yes':
        models = [User]
        for model in models:
            print(f"  Удаляю таблицу: {model.__tablename__}")
            model.drop_table(db_path)
        print("✅ Все таблицы удалены!")
    else:
        print("❌ Отменено")


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'drop':
        drop_all_tables()
    else:
        sync_all_models()