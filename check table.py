import sqlite3


def check_table_exists(table_name, db_path='database.db'):
    """Проверяет, существует ли таблица"""
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # Запрос к системной таблице sqlite_master
    cursor.execute("""
        SELECT name FROM sqlite_master 
        WHERE type='table' AND name=?
    """, (table_name,))

    exists = cursor.fetchone() is not None
    conn.close()

    return exists


# Использование:
if check_table_exists('users'):
    print("✅ Таблица users существует")
else:
    print("❌ Таблицы users нет")