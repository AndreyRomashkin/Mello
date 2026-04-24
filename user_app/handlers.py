from main.middleware.cookies import Cookies
from main.middleware.handler_func import *
from main.utils.validators import *
from main.utils.hashing import hash_password
from main.bd.models import *
import uuid
import os
from datetime import datetime


HTML_DIR = 'user_app/templates'

class User_Handlers:
    # POST
    @staticmethod
    def register_post(handler):
        handler.send_response(200)
        cook = Cookies(handler)
        body = get_play_loud(handler, 10 * 1024)
        if not body:
            handler.json_response({'message': 'Не верный play_loud'})
            return
    
        if not check_csrf(body, cook):
            handler.json_response({'message': 'Не верный csrf'})
            return
    
        data = validate_data(body, {'username': validate_username, 'password': validate_password})
    
        if not data:
            handler.json_response({'message': 'Нет полезной нагрузки'})
            return
        user_id = str(uuid.uuid4())
        password = hash_password(data['password'])
        User.create({'id': user_id, 'username': data['username'], 'hash': password, 'admin': False})
        user_id = User.check_username(data['username'])
        ip_address = handler.client_address[0]
        user_agent = handler.headers.get('User-Agent')
        token, session_id = Session.create(user_id=user_id, ip_address=ip_address,
                                           user_agent=user_agent)
        cook.set_session_cookie(token)
        handler.json_response({"success": True}, status=0)

    @staticmethod
    def login_post(handler):
        cook = Cookies(handler)
        body = get_play_loud(handler, 10 * 1024)
        if not body:
            handler.json_response({'message': 'Не верный play_loud'})
            return
    
        if not check_csrf(body, cook):
            handler.json_response({'message': 'Не верный csrf'})
            return
    
        data = validate_data(body, {'username': validate_username, 'password': validate_password})
    
        if not data:
            handler.json_response({'message': 'Нет полезной нагрузки'})
            return
    
        if User.chek_password(data['username'], data['password']):
            handler.send_response(200)
            user_id = User.check_username(data['username'])
            ip_address = handler.client_address[0]
            user_agent = handler.headers.get('User-Agent')
            token, session_id = Session.create(user_id=user_id, ip_address=ip_address,
                                               user_agent=user_agent)
            cook.set_session_cookie(token)
    
            handler.json_response({
                'success': True,
            }, status=0)
            print('YES')
        else:
            handler.json_response({
                'success': False,
                'message': 'Не верный пользователь или пароль'
            }, status=401)
            print('html')

    @staticmethod
    def upload_avatar(handler):
        body = get_play_loud(handler, 5 * 1024 * 1024)
        if not body:
            return handler.json_response({'success': False, 'error': 'Не правильный данные'}, 401)
        cookie = Cookies(handler)
    
        user_id = Session.get_user_id(cookie.get_cookie('session_id'))
        print(user_id)
        if not user_id:
            handler.json_response({'success': False, 'error': 'Не авторизован'}, 401)
            return

        if not body:
            handler.json_response({'success': False, 'error': 'Файл слишком большой или не загружен'}, 400)
            return
    
        if not check_csrf(body, cookie):
            handler.json_response({'success': False, 'error': 'Неверный CSRF токен'}, 403)
            return
    
        if 'avatar' not in body:
            handler.json_response({'success': False, 'error': 'Файл не найден'}, 400)
            return
        print('AVATAR')
        file_data = body['avatar']
        original_name = file_data.get('filename', 'unknown.jpg')
        file_content = file_data.get('data', b'')
        mime_type = file_data.get('content_type', '')
    
        allowed_types = ['image/jpeg', 'image/png', 'image/gif', 'image/webp']
        if mime_type not in allowed_types:
            handler.json_response({'success': False, 'error': 'Можно загружать только JPG, PNG, GIF или WEBP'}, 400)
            return
    
        ext = mime_type.split('/')[-1]
        filename = f"avatar_{user_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:8]}.{ext}"
        filepath = os.path.join('static', 'avatars', filename)

        os.makedirs(os.path.dirname(filepath), exist_ok=True)

        with open(filepath, 'wb') as f:
            f.write(file_content)
    
    
        avatar_url = f'/static/avatars/{filename}'
    

        Photo.create_photo(
            user_id=user_id,
            file_path=avatar_url,
            original_name=original_name,
            ad_id=None,
            is_main=True
        )
    
        handler.json_response({
            'success': True,
            'message': 'Аватар успешно загружен',
            'avatar_url': avatar_url,
            'file_size': len(file_content)
        }, 200)

    @staticmethod
    def logout(html_render, handler):
        cook = Cookies(handler)
        body = get_play_loud(handler, 1024)
    
        if not check_csrf(body, handler):
            return False
    
    #GET
    @staticmethod
    def profile(handler):
        handler.send_response(200)

        if not is_authenticated(handler):
            img = 'static/avatars/base_avatar.png'
            handler.serve_html('register.html', HTML_DIR, forms=[('{{IMG_URL}}', img)])
            return
        cook = Cookies(handler)
        session_token = cook.get_cookie('session_id')
        user_id = Session.get(session_token).get('user_id')

        img = Photo.get_avatar(user_id)
        handler.serve_html('user_form.html', HTML_DIR, forms=[('{{IMG_URL}}', img)])

    @staticmethod
    def login(handler):
        handler.send_response(200)

        handler.serve_html('login.html', HTML_DIR)
