import re
def validation_str(text, min_len=4, max_length=128, space=True,
                   digit=True, spec=True, min_letter=0,
                   min_digit=0, min_spec_sym=0, spec_sym='!/_()*&?%$'):
    """
    Валидация строки по различным параметрам

    Параметры:
    - text: проверяемая строка
    - min_len: минимальная длина
    - max_length: максимальная длина
    - space: разрешены ли пробелы
    - digit: разрешены ли цифры
    - spec: разрешены ли спецсимволы
    - min_letter: минимальное количество букв
    - min_digit: минимальное количество цифр
    - min_spec_sym: минимальное количество спецсимволов
    - spec_sym: строка с разрешенными спецсимволами

    Возвращает: (is_valid, error_message)
    """
    if not text or not isinstance(text, str):
        return False, "Строка не может быть пустой"


    if len(text) < min_len:
        return False, f"Длина строки должна быть не менее {min_len} символов"

    if len(text) > max_length:
        return False, f"Длина строки должна быть не более {max_length} символов"

    if not space and ' ' in text:
        return False, "Строка не должна содержать пробелы"

    allowed_chars = []

    allowed_chars.append('а-яА-Яa-zA-Z')

    if digit:
        allowed_chars.append('0-9')

    if space:
        allowed_chars.append(' ')

    if spec and spec_sym:
        escaped_spec = re.escape(spec_sym)
        allowed_chars.append(escaped_spec)

    pattern = f'^[{"".join(allowed_chars)}]+$'

    if not re.match(pattern, text):
        return False, "Строка содержит недопустимые символы"

    letters_count = sum(1 for char in text if char.isalpha())
    digits_count = sum(1 for char in text if char.isdigit())
    spec_count = sum(1 for char in text if char in spec_sym)

    if letters_count < min_letter:
        return False, f"Строка должна содержать минимум {min_letter} букв (сейчас {letters_count})"

    if digits_count < min_digit:
        return False, f"Строка должна содержать минимум {min_digit} цифр (сейчас {digits_count})"

    if spec_count < min_spec_sym:
        return False, f"Строка должна содержать минимум {min_spec_sym} спецсимволов (сейчас {spec_count})"
    return True

def validate_username(username):

    return validation_str(
        username,
        space=False,
        min_len=6,
        max_length=32,
        min_letter=3,
        spec=False
    )

def validate_password(password):
    return validation_str(
        password,
        space=False,
        min_len=8,
        max_length=64,
        min_letter=6
    )