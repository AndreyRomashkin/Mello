
from typing import List, Dict, Any, Optional, Union
import sqlite3
import os

class SqlManager:
    def __init__(self):

        self.db_path = os.path.abspath('database.db')
        print(f"📁 БД: {self.db_path}")

    def _get_connection(self):
        """Получает соединение (создает новое или берет из транзакции)"""
        if self._in_transaction and self._connection:
            return self._connection
        return sqlite3.connect(self.db_path)

    def begin_transaction(self):
        """Начинает транзакцию"""
        if self._in_transaction:
            raise Exception("Transaction already in progress")

        self._connection = sqlite3.connect(self.db_path)
        self._in_transaction = True
        return self._connection

    def select(self, table: str,
               columns: List[str] = None,
               where: Dict[str, Any] = None,
               order_by: str = None,
               limit: int = None,
               offset: int = None,  # ← ДОБАВИТЬ
               group_by: str = None,
               having: str = None,
               page: int = None,
               per_page: int = None) -> List[tuple]:
        """
        Выполняет SELECT запрос с поддержкой пагинации
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Формируем SELECT часть
        if columns:
            cols = ', '.join(columns)
        else:
            cols = '*'

        query = f"SELECT {cols} FROM {table}"
        params = []

        # Формируем WHERE часть
        if where:
            conditions = []
            for key, value in where.items():
                conditions.append(f"{key} = ?")
                params.append(value)
            query += " WHERE " + " AND ".join(conditions)

        # GROUP BY
        if group_by:
            query += f" GROUP BY {group_by}"

        # HAVING
        if having:
            query += f" HAVING {having}"

        # ORDER BY
        if order_by:
            query += f" ORDER BY {order_by}"

        # ПАГИНАЦИЯ
        if page is not None and per_page is not None:
            offset = (page - 1) * per_page
            query += f" LIMIT ? OFFSET ?"
            params.extend([per_page, offset])
        elif limit is not None:
            query += f" LIMIT ?"
            params.append(limit)
        elif offset is not None:  # ← ДОБАВИТЬ
            query += f" OFFSET ?"
            params.append(offset)

        cursor.execute(query, params)
        result = cursor.fetchall()
        conn.close()

        return result

    def insert(self, table: str, data: Dict[str, Any]) -> int:
        """
        Вставляет запись в таблицу

        Args:
            table: Имя таблицы
            data: Словарь {колонка: значение}

        Returns:
            ID последней вставленной записи
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        columns = ', '.join(data.keys())
        placeholders = ', '.join(['?'] * len(data))
        values = list(data.values())

        query = f"INSERT INTO {table} ({columns}) VALUES ({placeholders})"

        cursor.execute(query, values)
        conn.commit()
        last_id = cursor.lastrowid
        conn.close()

        return last_id

    def update(self, table: str,
               data: Dict[str, Any],
               where: Dict[str, Any]) -> int:
        """
        Обновляет записи в таблице

        Args:
            table: Имя таблицы
            data: Словарь {колонка: новое_значение}
            where: Условия {колонка: значение}

        Returns:
            Количество обновленных строк
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # SET часть
        set_clause = ', '.join([f"{k} = ?" for k in data.keys()])
        values = list(data.values())

        # WHERE часть
        where_clause = ' AND '.join([f"{k} = ?" for k in where.keys()])
        values.extend(list(where.values()))

        query = f"UPDATE {table} SET {set_clause} WHERE {where_clause}"

        cursor.execute(query, values)
        conn.commit()
        affected = cursor.rowcount
        conn.close()

        return affected

    def delete(self, table: str,
               where: Dict[str, Any] = None,
               where_raw: str = None,
               where_raw_params: tuple = None) -> int:
        """
        Удаляет записи из таблицы

        Args:
            table: Имя таблицы
            where: Словарь условий {'id': 5, 'status': 'deleted'}
            where_raw: Строка с сырым WHERE условием 'id > ? AND age < ?'
            where_raw_params: Параметры для сырого WHERE

        Returns:
            Количество удаленных строк

        Examples:
            # Удалить по ID
            delete('users', where={'id': 5})

            # Удалить несколько условий
            delete('users', where={'city': 'Москва', 'status': 'inactive'})

            # Удалить все записи (ОСТОРОЖНО!)
            delete('users')

            # Удалить с сырым условием
            delete('users', where_raw='age > ? AND age < ?', where_raw_params=(18, 30))
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        if where_raw:
            # Используем сырое WHERE условие
            query = f"DELETE FROM {table} WHERE {where_raw}"
            params = where_raw_params or ()
        elif where:
            # Формируем WHERE из словаря
            conditions = ' AND '.join([f"{k} = ?" for k in where.keys()])
            query = f"DELETE FROM {table} WHERE {conditions}"
            params = list(where.values())
        else:
            # Удаляем ВСЕ записи (ОСТОРОЖНО!)
            query = f"DELETE FROM {table}"
            params = ()

        cursor.execute(query, params)
        conn.commit()
        affected = cursor.rowcount
        conn.close()

        return affected

    def delete_by_id(self, table: str, id_value: int, id_column: str = 'id') -> bool:
        """
        Удаляет запись по ID

        Args:
            table: Имя таблицы
            id_value: Значение ID
            id_column: Название колонки ID (по умолчанию 'id')

        Returns:
            True если удалено, False если записи не было
        """
        affected = self.delete(table, where={id_column: id_value})
        return affected > 0

    def delete_many(self, table: str,
                    ids: List[int],
                    id_column: str = 'id') -> int:
        """
        Удаляет несколько записей по списку ID

        Args:
            table: Имя таблицы
            ids: Список ID для удаления
            id_column: Название колонки ID

        Returns:
            Количество удаленных записей
        """
        if not ids:
            return 0

        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        placeholders = ', '.join(['?'] * len(ids))
        query = f"DELETE FROM {table} WHERE {id_column} IN ({placeholders})"

        cursor.execute(query, ids)
        conn.commit()
        affected = cursor.rowcount
        conn.close()

        return affected

    def get_count(self, table: str, where: Dict[str, Any] = None) -> int:
        """
        Возвращает количество записей в таблице
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        query = f"SELECT COUNT(*) FROM {table}"
        params = []

        if where:
            conditions = []
            for key, value in where.items():
                conditions.append(f"{key} = ?")
                params.append(value)
            query += " WHERE " + " AND ".join(conditions)

        cursor.execute(query, params)
        count = cursor.fetchone()[0]
        conn.close()

        return count

    def get_page_info(self, table: str,
                      page: int = 1,
                      per_page: int = 30,
                      where: Dict[str, Any] = None) -> dict:
        """
        Возвращает информацию о странице
        """
        total = self.get_count(table, where)
        pages = (total + per_page - 1) // per_page if per_page > 0 else 0

        return {
            'total': total,
            'page': page,
            'per_page': per_page,
            'pages': pages,
            'has_next': page < pages,
            'has_prev': page > 1
        }

    def select_page(self, table: str,
                    page: int = 1,
                    per_page: int = 30,
                    columns: List[str] = None,
                    where: Dict[str, Any] = None,
                    order_by: str = None) -> dict:
        """
        Получает страницу с данными и информацией
        """
        data = self.select(
            table=table,
            columns=columns,
            where=where,
            order_by=order_by,
            page=page,
            per_page=per_page
        )

        pagination = self.get_page_info(table, page, per_page, where)

        return {
            'data': data,
            'pagination': pagination
        }

    def _get_foreign_keys(self, table: str) -> List[Dict]:
        """
        Получает все внешние ключи для таблицы

        Returns:
            Список словарей с информацией о внешних ключах:
            [{
                'table': 'comments',
                'column': 'user_id',
                'references_table': 'users',
                'references_column': 'id'
            }]
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Получаем информацию о внешних ключах
        cursor.execute(f"PRAGMA foreign_key_list({table})")
        fks = cursor.fetchall()
        conn.close()

        result = []
        for fk in fks:
            result.append({
                'id': fk[0],
                'seq': fk[1],
                'table': fk[2],
                'from': fk[3],
                'to': fk[4],
                'on_update': fk[5],
                'on_delete': fk[6]
            })

        return result

    def _get_tables_that_reference(self, table: str) -> List[Dict]:
        """
        Получает все таблицы, которые ссылаются на данную таблицу

        Returns:
            Список таблиц с внешними ключами на эту таблицу
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Получаем список всех таблиц
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = cursor.fetchall()

        referencing_tables = []

        for (tbl_name,) in tables:
            # Проверяем внешние ключи каждой таблицы
            cursor.execute(f"PRAGMA foreign_key_list({tbl_name})")
            fks = cursor.fetchall()

            for fk in fks:
                if fk[2] == table:  # fk[2] - это references_table
                    referencing_tables.append({
                        'table': tbl_name,
                        'column': fk[3],
                        'references_column': fk[4]
                    })

        conn.close()
        return referencing_tables

    def delete_cascade(self, table: str, where: Dict[str, Any] = None,
                       id_value: int = None, id_column: str = 'id',
                       recursive: bool = True) -> Dict[str, int]:
        """
        Каскадное удаление записи и всех связанных данных

        Args:
            table: Имя таблицы
            where: Условия удаления
            id_value: ID записи (альтернатива where)
            id_column: Название колонки ID
            recursive: Удалять ли связанные записи рекурсивно

        Returns:
            Словарь с количеством удаленных записей по каждой таблице

        Examples:
            # Удалить пользователя и все его данные
            result = db.delete_cascade('users', id_value=5)
            # Результат: {
            #     'users': 1,
            #     'posts': 12,
            #     'comments': 45,
            #     'likes': 23
            # }
        """
        if id_value is not None:
            where = {id_column: id_value}

        if not where:
            raise ValueError("WHERE condition required for cascade delete")

        deleted_counts = {}

        # Рекурсивно удаляем связанные данные
        if recursive:
            self._delete_related_recursive(table, where, deleted_counts)

        # Удаляем саму запись
        deleted_counts[table] = self.delete(table, where=where)

        return deleted_counts

    def _delete_related_recursive(self, table: str, where: Dict[str, Any],
                                  deleted_counts: Dict[str, int]):
        """
        Рекурсивно удаляет все связанные записи
        """
        # Находим все таблицы, которые ссылаются на текущую
        referencing = self._get_tables_that_reference(table)

        # Получаем ID записей, которые будем удалять
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Формируем запрос для получения ID
        conditions = ' AND '.join([f"{k} = ?" for k in where.keys()])
        query = f"SELECT id FROM {table} WHERE {conditions}"
        cursor.execute(query, list(where.values()))
        ids_to_delete = [row[0] for row in cursor.fetchall()]
        conn.close()

        if not ids_to_delete:
            return

        # Для каждой связанной таблицы удаляем записи
        for ref in referencing:
            related_table = ref['table']
            related_column = ref['column']

            # Рекурсивно удаляем связанные записи
            placeholders = ', '.join(['?'] * len(ids_to_delete))
            related_where = {related_column: ids_to_delete}

            # Сначала рекурсивно удаляем записи, которые ссылаются на эти
            self._delete_related_recursive(related_table, related_where, deleted_counts)

            # Затем удаляем сами записи
            count = self.delete(related_table, where=related_where)
            if count > 0:
                deleted_counts[related_table] = deleted_counts.get(related_table, 0) + count

    def delete_cascade_by_id(self, table: str, id_value: int,
                             id_column: str = 'id') -> Dict[str, int]:
        """
        Каскадное удаление записи по ID

        Args:
            table: Имя таблицы
            id_value: ID записи
            id_column: Название колонки ID
        """
        return self.delete_cascade(table, id_value=id_value, id_column=id_column)

    def delete_cascade_many(self, table: str, ids: List[int],
                            id_column: str = 'id') -> Dict[str, int]:
        """
        Каскадное удаление нескольких записей по списку ID

        Args:
            table: Имя таблицы
            ids: Список ID
            id_column: Название колонки ID
        """
        if not ids:
            return {}

        total_deleted = {}

        for id_value in ids:
            result = self.delete_cascade(table, id_value=id_value, id_column=id_column)
            for key, value in result.items():
                total_deleted[key] = total_deleted.get(key, 0) + value

        return total_deleted

    def enable_foreign_keys(self):
        """Включает поддержку внешних ключей в SQLite"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("PRAGMA foreign_keys = ON")
        conn.commit()
        conn.close()

    def get_table_attributes(self, table: str) -> List[str]:

        """Получает список колонок таблицы"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Выполняем PRAGMA напрямую
        cursor.execute(f'PRAGMA table_info("{table}")')
        columns_info = cursor.fetchall()
        conn.close()

        return [col[1] for col in columns_info]

    def get_table_data(self, table: str, limit: int = None, where: Dict = None,
                       page: int = None, per_page: int = 30) -> dict:
        """
        Возвращает данные таблицы в формате: атрибуты + строки + пагинация

        Args:
            table: имя таблицы
            limit: лимит строк (простой, без пагинации)
            where: условия фильтрации
            page: номер страницы (для пагинации)
            per_page: записей на странице (по умолчанию 30)

        Returns:
            dict: {
                'attributes': ['id', 'username', 'email', ...],
                'rows': [...],
                'total': 100,
                'page': 1,
                'per_page': 30,
                'pages': 4
            }
        """
        # Получаем общее количество записей
        total = self.get_count(table, where)

        # Получаем атрибуты
        attributes = self.get_table_attributes(table)
        print(attributes, "ATRIBUTES")

        if not attributes:
            return {
                'attributes': [],
                'rows': [],
                'total': 0,
                'page': 1,
                'per_page': per_page,
                'pages': 0
            }

        # Если указана пагинация
        if page is not None:
            offset = (page - 1) * per_page
            result = self.select(table, columns=attributes, where=where,
                                 limit=per_page, offset=offset)

            pages = (total + per_page - 1) // per_page if per_page > 0 else 0

            rows = []
            for row in result:
                item = {}
                for i, attr in enumerate(attributes):
                    item[attr] = row[i] if i < len(row) else None
                rows.append(item)

            return {
                'attributes': attributes,
                'rows': rows,
                'total': total,
                'page': page,
                'per_page': per_page,
                'pages': pages
            }

        # Без пагинации (старое поведение)
        result = self.select(table, columns=attributes, where=where, limit=limit)

        rows = []
        for row in result:
            item = {}
            for i, attr in enumerate(attributes):
                item[attr] = row[i] if i < len(row) else None
            rows.append(item)

        return {
            'attributes': attributes,
            'rows': rows,
            'total': total,
            'page': 1,
            'per_page': total,
            'pages': 1
        }


bd = SqlManager()

