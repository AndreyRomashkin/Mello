import secrets
import hashlib


def hash_password(password: str) -> str:

    # 1. Генерируем случайную соль (16 байт = 32 символа в hex)
    salt = secrets.token_hex(16)

    # 2. Хэшируем пароль с солью через PBKDF2
    hash_obj = hashlib.pbkdf2_hmac(
        'sha256',  # Алгоритм хэширования
        password.encode(),  # Пароль в байты
        salt.encode(),  # Соль в байты
        100000  # Количество итераций (чем больше, тем безопаснее)
    )

    # 3. Сохраняем соль и хэш вместе
    return f"{salt}${hash_obj.hex()}"

print(hash_password('1234'))

def verify_password(password: str, stored_hash: str) -> bool:
    """
    Проверяет пароль

    Args:
        password: Введенный пароль
        stored_hash: Хэш из БД (формат: "salt$hash")

    Returns:
        True если пароль правильный, иначе False
    """
    # Разделяем соль и хэш
    salt, hash_value = stored_hash.split('$')

    # Хэшируем введенный пароль с той же солью
    new_hash = hashlib.pbkdf2_hmac(
        'sha256',
        password.encode(),
        salt.encode(),
        100000
    ).hex()

    # Сравниваем хэши (безопасное сравнение)
    return new_hash == hash_value

