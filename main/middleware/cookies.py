import urllib
from datetime import datetime, timedelta
import secrets

class Cookies:
    def __init__(self, handler):
        self.handler = handler
        self.headers = self.handler.headers
        self.send_header = self.handler.send_header

    def parse_cookies(self):

        cookies = {}

        # Получаем заголовок Cookie (может быть None)
        cookie_header = self.headers.get('Cookie')

        if not cookie_header:
            return cookies

        # Разделяем отдельные куки
        for cookie_part in cookie_header.split(';'):
            cookie_part = cookie_part.strip()

            if not cookie_part:
                continue

            # Находим первый знак '='
            if '=' not in cookie_part:
                # Кука без значения (редко, но бывает)
                cookies[cookie_part] = ''
                continue

            # Разделяем на имя и значение
            name, value = cookie_part.split('=', 1)
            name = name.strip()

            # Декодируем URL-encoded значение
            try:
                value = urllib.parse.unquote(value)
            except Exception:
                pass  # Если не удалось декодировать, оставляем как есть

            cookies[name] = value

        return cookies

    def get_cookie(self, name):

        cookies = self.parse_cookies()
        return cookies.get(name)

    def set_cookie(self, name, value, path='/', expires=None, httponly=False, secure=False, samesite='Lax'):

        cookie = f"{name}={value}; Path={path}; SameSite={samesite}"

        if expires:
            expires_str = expires.strftime('%a, %d %b %Y %H:%M:%S GMT')
            cookie += f"; Expires={expires_str}"

        if httponly:
            cookie += "; HttpOnly"

        if secure:
            cookie += "; Secure"

        self.send_header('Set-Cookie', cookie)




    def set_csrf_cookie(self, token):
        """Устанавливает CSRF-токен в куку"""
        expires = datetime.utcnow() + timedelta(hours=1)

        self.set_cookie('XSRF-TOKEN', token,
                           expires=expires,
                           samesite='Lax')

    def get_or_create_csrf_token(self):

        existing_token = self.get_cookie('XSRF-TOKEN')

        if existing_token:
            print(f"Использую существующий токен: {existing_token}")
            return existing_token
        else:
            new_token = secrets.token_urlsafe(32)
            self.set_csrf_cookie(new_token)
            print(f"Создал новый токен: {new_token}")
            return new_token

    def set_csrf_cookie(self, token):
        """Устанавливает CSRF-токен в куку"""
        expires = datetime.utcnow() + timedelta(hours=1)
        self.set_cookie('XSRF-TOKEN', token,
                           expires=expires,
                           samesite='Lax')

    def get_session_cookie(self):
        existing_token = self.get_cookie('session_id')

        if existing_token:
            return existing_token

        else:
            return False

    def set_session_cookie(self, token):

        """Устанавливает сессионную куку (для авторизации)"""
        expires = datetime.utcnow() + timedelta(hours=24)  # Сессия на 24 часа
        self.set_cookie('session_id', token,
                        expires=expires,
                        samesite='Lax',
                        httponly=True)
        return


    def delete_session_cookie(self):

        session_token = self.get_cookie('session_id')

        if session_token:

            # Удаляем куку (устанавливаем в прошлом)
            expires = datetime.utcnow() - timedelta(days=1)
            self.set_cookie('session_id', '',
                            expires=expires,
                            samesite='Lax',
                            httponly=True)

            # self.delete_csrf_cookie()
            print("DELETE")
            return True
        return False

    def delete_csrf_cookie(self):
        """Удаляет CSRF куку"""
        expires = datetime.utcnow() - timedelta(days=1)
        self.set_cookie('XSRF-TOKEN', '',
                        expires=expires,
                        samesite='Lax',
                        httponly=False)
