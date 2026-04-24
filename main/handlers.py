
from main.forms import *
from main.middleware.handler_func import is_authenticated
from main.bd.models import Announcement, Photo, Session
from main.middleware.handler_func import get_play_loud, check_csrf, perrmission
from main.middleware.cookies import Cookies
import os
from datetime import datetime
import uuid

HTML_DIR = 'main/templates'
class Main_Handlers:
    @staticmethod
    def index(handler):
        handler.send_response(200)
        if is_authenticated(handler):
            handler.serve_html('index.html', HTML_DIR, forms=[avatar])
        else:
            handler.serve_html('index.html', HTML_DIR, forms=[login_buttom])
    @staticmethod
    def index_test(handler):
        handler.send_response(200)
        handler.serve_html('index_data.html', HTML_DIR)

class Announcement_API:
    @staticmethod
    def get_announcements(handler):
        ans = Announcement.get_ans()

        result = []
        for an in ans:
            img = Photo.get_an(an[0])

            result.append({
                'img': img,
                'user_id': an[1],
                'cost': an[2],
                'square': an[3],
                'address': an[4],
                'target': an[5],
                'an_type': an[6],
                'floor': an[7]
            })

        handler.json_response({
            'success': True,
            'count': len(result),
            'announcements': result
        }, 200)


    @staticmethod
    def an_form(handler):
        handler.send_response(200)
        handler.serve_html('an_form.html', HTML_DIR)

    @staticmethod
    def an_create(handler):
        handler.send_response(200)
        handler.serve_html('an_ad.html', HTML_DIR)
        return

    @staticmethod
    def send_photo(handler):
        print(1)
        cook = Cookies(handler)

        body = get_play_loud(handler, 1024 * 1024 * 5)

        if not body:
            handler.json_response({'success': False, 'error': 'Файл слишком большой или не загружен'}, 400)
            return
        print(2)
        if not check_csrf(body, cook):
            handler.json_response({'message': 'Не верный csrf'})
            return
        print(3)
        if 'photo' not in body:
            handler.json_response({'success': False, 'error': 'Файл не найден'}, 400)
            return
        print(4)
        if 'id'not in body:
            handler.json_response({'success': False, 'error': 'не указан айди'}, 400)
            return

        ad_id = body['id']
        file_data = body['photo']
        original_name = file_data.get('filename', 'unknown.jpg')
        file_content = file_data.get('data', b'')
        mime_type = file_data.get('content_type', '')

        allowed_types = ['image/jpeg', 'image/png', 'image/gif', 'image/webp']
        if mime_type not in allowed_types:
            handler.json_response({'success': False, 'error': 'Можно загружать только JPG, PNG, GIF или WEBP'}, 400)
            return

        ext = mime_type.split('/')[-1]
        filename = f"avatar_{ad_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:8]}.{ext}"
        filepath = os.path.join('static', 'an_photo', filename)

        os.makedirs(os.path.dirname(filepath), exist_ok=True)

        with open(filepath, 'wb') as f:
            print(5)
            f.write(file_content)

        avatar_url = f'/static/an_photo/{filename}'

        Photo.create_photo(
            user_id=None,
            file_path=avatar_url,
            original_name=original_name,
            ad_id=ad_id,
            is_main=True
        )

        handler.json_response({
            'success': True,
            'message': 'Аватар успешно загружен',
            'avatar_url': avatar_url,
            'file_size': len(file_content)
        }, 200)

    @staticmethod
    def create(handler):
        if not is_authenticated(handler):
            handler.json_response({'mes': 'не авторизован'})
        cook = Cookies(handler)
        body = get_play_loud(handler, 5*1024)
        session = cook.get_cookie('session_id')
        if not body:
            handler.json_response({'success': False, 'error': 'Файл слишком большой или не загружен'}, 400)
            return

        if not check_csrf(body, cook):
            handler.json_response({'message': 'Не верный csrf'})
            return

        user_id = Session.get_user_id(session)
        cost, square, address, target, an_type, floor = body['cost'], body['square'], \
            body['address'], body['target'], body['an_type'], body['floor']

        Announcement.create({
            'user_id': user_id,
            'cost': cost,
            'square': square,
            'address': address,
            'target': target,
            'an_type': an_type,
            'floor': floor
        })
        handler.json_response({'success': True}, 200)

    @staticmethod
    def delete(handler):
        cook = Cookies(handler)
        body = get_play_loud(handler, 5 * 1024)
        if not body:
            handler.json_response({'success': False, 'error': 'Файл слишком большой или не загружен'}, 400)
            return

        if not check_csrf(body, cook):
            handler.json_response({'message': 'Не верный csrf'})
            return

        an_id = body['id']
        if not perrmission(handler, an_id):
            handler.json_response({'message': 'Нет прав'})
            return

        Announcement.delete(an_id)
        handler.json_response({'message': 'Нет прав'})

    @staticmethod
    def update(handler):
        cook = Cookies(handler)
        body = get_play_loud(handler, 5 * 1024)
        if not body:
            handler.json_response({'success': False, 'error': 'Файл слишком большой или не загружен'}, 400)
            return

        if not check_csrf(body, cook):
            handler.json_response({'message': 'Не верный csrf'})
            return

        an_id = body['id']
        if not perrmission(handler, an_id):
            handler.json_response({'message': 'Нет прав'})
            return

        cost, square, address, target, an_type, floor = body['cost'], body['square'], \
            body['address'], body['target'], body['an_type'], body['floor']

        Announcement.update({
            'cost': cost,
            'square': square,
            'address': address,
            'target': target,
            'an_type': an_type,
            'floor': floor
        })
        handler.json_response({'message': 'Успех'})





