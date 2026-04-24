import json
import secrets
from main.bd.models import Session, User, Announcement
from main.middleware.cookies import Cookies

def parse_body(self):
    """Парсит тело запроса в зависимости от Content-Type"""
    content_length = int(self.headers.get('Content-Length', 0))
    if content_length == 0:
        return {}

    post_data = self.rfile.read(content_length)
    content_type = self.headers.get('Content-Type', '')

    if 'application/json' in content_type:
        try:
            return json.loads(post_data.decode('utf-8'))
        except:
            return {}


    if 'application/x-www-form-urlencoded' in content_type:
        result = {}
        for pair in post_data.decode('utf-8').split('&'):
            if '=' in pair:
                key, value = pair.split('=', 1)
                result[key] = value
        return result


    return {'_raw': post_data.decode('utf-8')}

def session_cookie_check(token, cookie_manager):

    if not Session.is_valid(token):
        cookie_manager.delete_cookie('session_id')
        return False

def parse_multipart_form_data(post_data, content_type):
    """
    Парсит multipart/form-data (загрузка файлов)

    Returns:
        dict: {
            'field_name': 'value',  # значение очищено от \r\n
            'photo': {
                'filename': 'image.jpg',
                'content_type': 'image/jpeg',
                'data': b'...'
            }
        }
    """
    # Извлекаем boundary
    boundary = None
    for part in content_type.split(';'):
        part = part.strip()
        if part.startswith('boundary='):
            boundary = part[9:].encode()
            break

    if not boundary:
        return {}

    # Разделяем на части
    parts = post_data.split(boundary)
    result = {}

    for part in parts:
        # Пропускаем пустые части и закрывающий boundary
        if not part or part == b'--' or part == b'--\r\n':
            continue

        # Отделяем заголовки от тела
        headers_end = part.find(b'\r\n\r\n')
        if headers_end == -1:
            continue

        headers = part[:headers_end].decode()
        body = part[headers_end + 4:-2]  # убираем \r\n в конце

        # Парсим заголовки
        content_disposition = None
        content_type_header = None

        for line in headers.split('\r\n'):
            if line.startswith('Content-Disposition:'):
                content_disposition = line
            elif line.startswith('Content-Type:'):
                content_type_header = line.split(':', 1)[1].strip()

        if not content_disposition:
            continue

        # Извлекаем имя поля
        name_start = content_disposition.find('name="')
        if name_start == -1:
            continue

        name_end = content_disposition.find('"', name_start + 6)
        field_name = content_disposition[name_start + 6:name_end]

        # Проверяем, есть ли filename (это файл)
        filename_start = content_disposition.find('filename="')

        if filename_start != -1:
            # Это файл
            filename_end = content_disposition.find('"', filename_start + 10)
            filename = content_disposition[filename_start + 10:filename_end]

            result[field_name] = {
                'filename': filename,
                'content_type': content_type_header or 'application/octet-stream',
                'data': body
            }
        else:
            # Обычное текстовое поле - очищаем от \r\n и пробелов
            try:
                value = body.decode('utf-8').strip()
                result[field_name] = value
            except UnicodeDecodeError:
                value = body.decode('latin-1').strip()
                result[field_name] = value

    return result

def get_play_loud(handler, max_size):
    """
    Парсит тело запроса: JSON, form-data или multipart/form-data (файлы)

    Returns:
        dict: данные запроса или None при ошибке
    """
    content_length = int(handler.headers.get('Content-Length', 0))

    if content_length == 0:
        handler.send_json_error('Empty request body', 400)
        return None

    if content_length > max_size:
        handler.send_json_error(f'Request too large (max {max_size} bytes)', 413)
        return None

    post_data = handler.rfile.read(content_length)
    content_type = handler.headers.get('Content-Type', '')

    # ===== JSON =====
    if 'application/json' in content_type:
        try:
            return json.loads(post_data.decode('utf-8'))
        except:
            handler.send_json_error('Invalid JSON', 400)
            return None

    # ===== Form-data (x-www-form-urlencoded) =====
    if 'application/x-www-form-urlencoded' in content_type:
        result = {}
        for pair in post_data.decode('utf-8').split('&'):
            if '=' in pair:
                key, value = pair.split('=', 1)
                result[key] = value.strip()
        return result

    # ===== Multipart/form-data (для файлов) =====
    if 'multipart/form-data' in content_type:
        return parse_multipart_form_data(post_data, content_type)

    handler.send_json_error(f'Unsupported Content-Type: {content_type}', 415)
    return None






def check_csrf(body, cook):

    csrf_body = body.get('csrf_token')  # из тела
    csrf_cookie = cook.get_cookie('XSRF-TOKEN')  # из куки

    if not csrf_body or not csrf_cookie:
        return False

    return secrets.compare_digest(csrf_cookie, csrf_body)



def validate_data(body, validators: dict):

    result = {}

    for field, validator in validators.items():
        if field not in body:
            return False

        value = body[field]

        is_valid = validator(value)

        if not is_valid:
            return False

        result[field] = value

    return result


def is_authenticated(handler):
    cook = Cookies(handler)
    session_token = cook.get_cookie('session_id')

    if not session_token:
        return False

    return Session.is_valid(session_token, handler)

def is_admin(handler):
    handler.send_response(200)
    cook = Cookies(handler)
    session_token = cook.get_cookie('session_id')
    if not session_token:
        return False

    if not Session.is_valid(session_token, handler):
        return False

    user_id = Session.get(session_token).get('user_id')

    print(user_id, "D")
    return User.check_admin(user_id)


def render_table_with_pagination(data, model, current_page=1, per_page=30):

    attributes = data['attributes']
    rows = data['rows']
    total = data.get('total', len(rows))
    total_pages = (total + per_page - 1) // per_page

    html = f'''
    <div class="table-container">
        <h2>Модель: {model}</h2>
        <p>Всего записей: {total}</p>

        <table border="1" style="border-collapse: collapse; width: 100%;">
            <thead>
                <tr>
    '''

    # Заголовки
    for attr in attributes:
        html += f'<th style="padding: 8px; background: #f2f2f2;">{attr}</th>'
    html += '<th style="padding: 8px; background: #f2f2f2;">Действия</th>'
    html += '</tr></thead><tbody>'

    # Данные
    for row in rows:
        row_id = row.get('id', '')
        html += '<tr>'
        for attr in attributes:
            value = row.get(attr, '')
            html += f'<td style="padding: 8px;">{value}</td>'

        # Кнопка удаления
        html += f'''
        <td style="padding: 8px;">
            <button onclick="deleteRow('{row_id}', '{model}')" 
                    style="background: #ff4444; color: white; border: none; padding: 5px 10px; cursor: pointer;">
                Удалить
            </button>
        </td>
        '''
        html += '</tr>'

    html += '</tbody></table>'

    # Пагинация
    if total_pages > 1:
        html += '<div class="pagination" style="margin-top: 20px;">'

        # Кнопка "Первая"
        if current_page > 1:
            html += f'<button onclick="loadPage(1, \'{model}\')" style="margin: 0 5px;">« Первая</button>'

        # Кнопка "Предыдущая"
        if current_page > 1:
            html += f'<button onclick="loadPage({current_page - 1}, \'{model}\')" style="margin: 0 5px;">‹ Предыдущая</button>'

        # Номера страниц
        start_page = max(1, current_page - 2)
        end_page = min(total_pages, current_page + 2)

        for page in range(start_page, end_page + 1):
            if page == current_page:
                html += f'<button disabled style="margin: 0 5px; background: #007bff; color: white;">{page}</button>'
            else:
                html += f'<button onclick="loadPage({page}, \'{model}\')" style="margin: 0 5px;">{page}</button>'

        # Кнопка "Следующая"
        if current_page < total_pages:
            html += f'<button onclick="loadPage({current_page + 1}, \'{model}\')" style="margin: 0 5px;">Следующая ›</button>'

        # Кнопка "Последняя"
        if current_page < total_pages:
            html += f'<button onclick="loadPage({total_pages}, \'{model}\')" style="margin: 0 5px;">Последняя »</button>'

        html += '</div>'

    # JavaScript для AJAX
    html += '''
    <script>
    async function deleteRow(id, model) {
        if (!confirm('Удалить запись ' + id + '?')) return;

        const response = await fetch('/api/admin/delete', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({model: model, id: id})
        });

        const result = await response.json();

        if (result.success) {
            // Перезагружаем текущую страницу
            loadPage(currentPage, model);
        } else {
            alert('Ошибка: ' + result.message);
        }
    }

    async function loadPage(page, model) {
        const response = await fetch(`/api/admin/model/${model}?page=${page}`);
        const data = await response.json();

        if (data.success) {
            // Обновляем таблицу
            const newTable = renderTable(data);
            document.querySelector('.table-container').innerHTML = newTable;
            currentPage = page;
        }
    }

    let currentPage = ''' + str(current_page) + ''';
    </script>
    </div>
    '''

    return html


def perrmission(handler, an_id):

    cook = Cookies(handler)
    token = cook.get_cookie('session_id')
    if not token:
        return False
    user_id = Session.get_user_id(token)
    if User.check_admin(user_id):
        return True

    if Announcement.check_us(an_id):
        return True
    return False

