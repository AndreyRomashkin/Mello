import sqlite3


class BaseModel:

    __tablename__ = None
    __fields__ = {}

    @classmethod
    def _get_table_name(cls):
        if cls.__tablename__:
            return cls.__tablename__
        return cls.__name__.lower()

    @classmethod
    def _get_fields(cls):
        fields = {}

        for name, value in cls.__dict__.items():
            # Не берем служебные атрибуты и методы
            if not name.startswith('_') and not callable(value):
                if isinstance(value, Field):
                    fields[name] = value

        return fields

    @classmethod
    def _get_current_columns(cls, conn):
        table_name = cls._get_table_name()
        cursor = conn.cursor()

        try:
            cursor.execute(f"PRAGMA table_info({table_name})")
            columns = {row[1]: row for row in cursor.fetchall()}
            return columns
        except:
            return {}

    @classmethod
    def create_table(cls, db_path='database.db'):
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()

        table_name = cls._get_table_name()
        fields = cls._get_fields()

        existing_columns = cls._get_current_columns(conn)

        if not existing_columns:

            cls._create_new_table(cursor, table_name, fields)
        else:

            cls._update_table(cursor, table_name, fields, existing_columns)

        conn.commit()
        conn.close()

    @classmethod
    def _create_new_table(cls, cursor, table_name, fields):
        columns = []
        for name, field in fields.items():
            col_def = f"{name} {field.field_type}"
            if field.primary_key:
                col_def += " PRIMARY KEY"
            if field.auto_increment:
                col_def += " AUTOINCREMENT"
            if field.unique:
                col_def += " UNIQUE"
            if not field.nullable:
                col_def += " NOT NULL"
            if field.default is not None:
                col_def += f" DEFAULT {field.default}"
            columns.append(col_def)

        query = f"CREATE TABLE IF NOT EXISTS {table_name} ({', '.join(columns)})"
        cursor.execute(query)
        print(f"  ✅ Создана таблица: {table_name}")

    @classmethod
    def _update_table(cls, cursor, table_name, fields, existing_columns):
        for name, field in fields.items():
            if name not in existing_columns:
                # Новая колонка - добавляем
                col_def = f"{name} {field.field_type}"
                if field.unique:
                    col_def += " UNIQUE"
                if not field.nullable:
                    col_def += " NOT NULL"
                if field.default is not None:
                    col_def += f" DEFAULT {field.default}"

                try:
                    cursor.execute(f"ALTER TABLE {table_name} ADD COLUMN {col_def}")
                    print(f"  ➕ Добавлена колонка: {table_name}.{name}")
                except Exception as e:
                    print(f"  ⚠️ Не удалось добавить {name}: {e}")

    @classmethod
    def drop_table(cls, db_path='database.db'):
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()

        table_name = cls._get_table_name()
        cursor.execute(f"DROP TABLE IF EXISTS {table_name}")

        conn.commit()
        conn.close()
        print(f"  ❌ Удалена таблица: {table_name}")

    @classmethod
    def drop_all_tables(cls, db_path='database.db'):
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()

        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = cursor.fetchall()

        for (table_name,) in tables:
            if table_name != 'sqlite_sequence':
                cursor.execute(f"DROP TABLE IF EXISTS {table_name}")
                print(f"  ❌ Удалена: {table_name}")

        conn.commit()
        conn.close()

    def save(self, db_path='database.db'):
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()

        table_name = self._get_table_name()
        fields = self._get_fields()

        # Собираем данные
        data = {}
        for name, field in fields.items():
            value = getattr(self, name, field.default)
            if value is not None:
                data[name] = value

        if hasattr(self, 'id') and self.id:
            # UPDATE
            set_clause = ', '.join([f"{k} = ?" for k in data.keys()])
            values = list(data.values()) + [self.id]
            query = f"UPDATE {table_name} SET {set_clause} WHERE id = ?"
            cursor.execute(query, values)
        else:
            # INSERT
            columns = ', '.join(data.keys())
            placeholders = ', '.join(['?' for _ in data])
            values = list(data.values())
            query = f"INSERT INTO {table_name} ({columns}) VALUES ({placeholders})"
            cursor.execute(query, values)
            self.id = cursor.lastrowid

        conn.commit()
        conn.close()
        return self.id

    @classmethod
    def get_all(cls, db_path='database.db'):
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()

        table_name = cls._get_table_name()
        fields = cls._get_fields()

        columns = ', '.join(fields.keys())
        cursor.execute(f"SELECT {columns} FROM {table_name}")

        rows = cursor.fetchall()
        conn.close()

        objects = []
        for row in rows:
            obj = cls()
            for i, (name, field) in enumerate(fields.items()):
                setattr(obj, name, row[i])
            objects.append(obj)

        return objects

    @classmethod
    def get_by_id(cls, id_value, db_path='database.db'):
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()

        table_name = cls._get_table_name()
        fields = cls._get_fields()

        columns = ', '.join(fields.keys())
        cursor.execute(f"SELECT {columns} FROM {table_name} WHERE id = ?", (id_value,))
        row = cursor.fetchone()
        conn.close()

        if row:
            obj = cls()
            for i, (name, field) in enumerate(fields.items()):
                setattr(obj, name, row[i])
            return obj
        return None

    @classmethod
    def delete(cls, id_value, db_path='database.db'):
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()

        table_name = cls._get_table_name()
        cursor.execute(f"DELETE FROM {table_name} WHERE id = ?", (id_value,))

        conn.commit()
        affected = cursor.rowcount
        conn.close()
        return affected > 0

    @classmethod
    def get_attributes(cls):
        attributes = []
        for name, value in cls.__dict__.items():
            if not name.startswith('_') and not callable(value):
                if isinstance(value, (TextField, IntegerField, CharField, BooleanField)):
                    attributes.append(name)
        return attributes



class Field:

    def __init__(self, field_type, primary_key=False, auto_increment=False,
                 unique=False, nullable=True, default=None):
        self.field_type = field_type
        self.primary_key = primary_key
        self.auto_increment = auto_increment
        self.unique = unique
        self.nullable = nullable
        self.default = default


class IntegerField(Field):
    def __init__(self, **kwargs):
        super().__init__('INTEGER', **kwargs)


class TextField(Field):
    def __init__(self, **kwargs):
        super().__init__('TEXT', **kwargs)


class CharField(Field):
    def __init__(self, max_length=255, **kwargs):
        super().__init__(f'VARCHAR({max_length})', **kwargs)


class BooleanField(Field):
    def __init__(self, **kwargs):
        super().__init__('BOOLEAN', **kwargs)


class DateTimeField(Field):
    def __init__(self, **kwargs):
        super().__init__('TIMESTAMP', **kwargs)


class FloatField(Field):
    def __init__(self, **kwargs):
        super().__init__('REAL', **kwargs)