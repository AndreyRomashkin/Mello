from email.header import Header
from main.middleware.cookies import Cookies
from http.server import HTTPServer, BaseHTTPRequestHandler
import os
from routes import handle_finder
from urllib.parse import urlparse, parse_qs

import mimetypes
import sqlite3
from urllib.parse import urlparse
import json

import urllib



class Heandler(BaseHTTPRequestHandler):

    STATIC_DIR = 'static'

    def do_GET(self):
        if self.path.startswith('/css/'):
            self.serve_static(self.path[1:])  # убираем первый слеш
        elif self.path.startswith('/js/'):
            self.serve_static(self.path[1:])
        elif self.path.endswith('.html'):
            self.serve_html(self.path[1:])  # убираем первый слеш
        elif self.path.startswith('/images/'):  # 👈 ДОБАВИТЬ ЭТО
            self.serve_static(self.path[1:])
        elif self.path.startswith('/static/'):  # 👈 ДОБАВИТЬ ЭТО
            self.serve_static(self.path[1:], path=True)

        elif handle_finder(self):
            ...


    def do_POST(self):

        if handle_finder(self):
            ...


    def serve_html(self, filename, html_dir, header='Content-type',
                   url='text/html; charset=utf-8', forms=None,
                   cookie=None):
        csrf_token = Cookies(self).get_or_create_csrf_token()
        if cookie:
            print(cookie)
            Cookies(self).set_session_cookie(cookie)
            print('COOKIE SET')
        try:
            file_path = os.path.join(html_dir, filename)
            with open(file_path, 'r') as f:
                content = f.read()
            content = content.replace('{{CSRF_TOKEN}}', csrf_token)
            if forms:
                for name, value in forms:
                    content = content.replace(name, value)
                    print('FROM REC')

            self.send_header(header, url)
            self.end_headers()
            self.wfile.write(content.encode('utf-8'))


        except FileNotFoundError:
            self.serve_404(f'serer_html templates {filename}')



    def serve_static(self, file_path, path=False):
        """Отдает статические файлы (CSS, JS, изображения и т.д.)"""

        try:
            if not path:
                file_path = os.path.join(self.STATIC_DIR, file_path)

            with open(file_path, 'rb') as file:
                content = file.read()

            mime_type, _ = mimetypes.guess_type(file_path)
            if mime_type is None:
                mime_type = 'application/octet-stream'

            self.send_response(200)
            self.send_header('Content-type', mime_type)
            self.end_headers()
            self.wfile.write(content)
        except FileNotFoundError:
            self.serve_404('server_static')

    def serve_404(self, response):
        self.send_response(404)
        self.send_header('Content-type', 'text/html; charset=utf-8')
        self.end_headers()
        self.wfile.write(f'<h1>{response}</h1>'.encode('utf-8'))

    def log_message(self, format, *args):

        print(f"{self.address_string()} - {format % args}")

    def json_response(self, data, status=200):
        if status != 0:
            self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.end_headers()
        self.wfile.write(json.dumps(data, ensure_ascii=False).encode('utf-8'))

    def get_param(self, name, default=None):

        parsed = urlparse(self.path)
        params = parse_qs(parsed.query)

        values = params.get(name, [])

        if values:
            return values[0]

        return default

def run_server():

    print('RUN SERVER')
    httpd = HTTPServer(('', 8000), Heandler)

    print('УСПЕХ✅✅✅✅✅✅✅✅✅✅')
    print('NAVIGATION')
    print('''
http://127.0.0.1:8000, index
http://127.0.0.1:8000/admin, admin
http://127.0.0.1:8000/profile, profile
''')

    httpd.serve_forever()

if __name__ == '__main__':
    run_server()