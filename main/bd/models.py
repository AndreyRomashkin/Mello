import uuid

from main.bd.base_model import BaseModel, IntegerField, TextField, CharField,\
    DateTimeField, BooleanField, FloatField
from main.bd.sql_manager import bd
from main.utils.hashing import verify_password
from datetime import datetime, timedelta
import secrets
from main.middleware.cookies import Cookies
import os

MODELS = ['sessions', 'users', 'photos', 'announcement']

class User(BaseModel):
    __tablename__ = 'users'

    id = TextField(primary_key=True)
    hash = TextField(nullable=False)
    username = TextField(unique=True, nullable=False)
    email = TextField(unique=True)
    age = IntegerField(default=0)
    city = CharField(max_length=100)
    phone = TextField(unique=True)
    admin = BooleanField()


    @staticmethod
    def check_username(username):
        result = bd.select('users', columns=['id'], where={'username':username})
        if not result:
            return False
        return result[0][0]

    @staticmethod
    def check_admin(id):
        select = bd.select('users', columns=['admin'], where={'id': id})
        print(select)
        if select == [(1,)]:

            return True
        print('r')
        return False


    @staticmethod
    def create(data):
        bd.insert('users', data=data)

    @staticmethod
    def chek_password(username, password):
        password_hash = bd.select('users', columns=['hash'], where={'username': username})
        if not password_hash:
            return False
        return verify_password(password, password_hash[0][0])

    @staticmethod
    def logout(token, cookie_manager):
        try:
            bd.begin_transaction()

            bd.delete('sessions', where={'token': token})

            cookie_manager.delete_cookie('session_id')

            bd.commit()

        except Exception as e:
            bd.rollback()
            raise e



class Announcement(BaseModel):
    __tablename__ = 'announcement'
    id = TextField(primary_key=True)
    user_id = TextField(nullable=False)
    cost = IntegerField(nullable=False)
    square = FloatField(nullable=False)
    address = TextField(nullable=False)
    target = TextField(nullable=False)
    an_type = TextField(nullable=False)
    floor = IntegerField()

    @staticmethod
    def update(announcement_id, d):
        bd.update('announcement', data=d, where={'id': announcement_id})

    @staticmethod
    def get_by_id(announcement_id):
        return bd.select('announcement',  columns=['cost', 'square', 'address', 'target',
            'an_type', 'floor'], where={'id': announcement_id})

    @staticmethod
    def get_ans():
        return bd.select('announcement')

    @staticmethod
    def create(data):

        data['id'] = str(uuid.uuid4())

        return bd.insert('announcement', data=data)

    @staticmethod
    def update(announcement_id, d):
        bd.update('announcement', data=d, where={'id': announcement_id})

    @staticmethod
    def delete(announcement_id):
        return bd.delete('announcement', where={'id': announcement_id})

    @staticmethod
    def check_us(an_id):
        return bd.select('announcement', columns=['user_id'], where={'id': an_id})

# class ActivityLog(BaseModel):
#     __tablename__ = 'activity_log'
#
#     id = IntegerField(primary_key=True, auto_increment=True)
#     user_id = IntegerField()
#     action = TextField()  # 'view', 'click', 'favorite', 'share'
#     target_id = IntegerField()  # id объявления
#     target_type = TextField()  # 'ad', 'user', 'category'
#     ip_address = TextField()
#     user_agent = TextField()
#     created_at = DateTimeField(default="CURRENT_TIMESTAMP")
#
# class Recommendation(BaseModel):
#     __tablename__ = 'recommendations'
#
#     id = IntegerField(primary_key=True, auto_increment=True)
#     user_id = IntegerField()
#     item_id = IntegerField()
#     item_type = TextField(default="'ad'")
#     score = FloatField(default=0)
#     reason = TextField()  # 'popular', 'similar', 'viewed', 'location'
#     expires_at = DateTimeField()
#     created_at = DateTimeField(default="CURRENT_TIMESTAMP")
#
# class User_Profile(BaseModel):
#     __tablename__ = 'user_recommendation'
#     id = TextField()
#     preferred_category = TextField()
#     avg_price_viewed = TextField()
#     # target = TextField(

class Session(BaseModel):
    __tablename__ = 'sessions'

    id = TextField(primary_key=True)
    token = TextField(unique=True, nullable=False)
    user_id = IntegerField(nullable=False)
    expires_at = DateTimeField(nullable=False)
    created_at = DateTimeField(default="CURRENT_TIMESTAMP")
    ip_address = TextField(nullable=True)
    user_agent = TextField(nullable=True)

    @staticmethod
    def create(user_id, hours=24, ip_address=None, user_agent=None):
        session_id = str(uuid.uuid4())
        token = secrets.token_urlsafe(32)
        expires_at = datetime.utcnow() + timedelta(hours=hours)

        session_id = bd.insert('sessions', {
            'id': session_id,
            'token': token,
            'user_id': user_id,
            'expires_at': expires_at.isoformat(),
            'ip_address': ip_address,
            'user_agent': user_agent
        })

        return token, session_id

    @staticmethod
    def get(token):

        result = bd.select('sessions', where={'token': token})

        if not result:
            return None

        row = result[0]
        return {
            'id': row[0],
            'token': row[1],
            'user_id': row[2],
            'expires_at': datetime.fromisoformat(row[3]),
            'created_at': datetime.fromisoformat(row[4]),
            'ip_address': row[5],
            'user_agent': row[6]
        }

    @staticmethod
    def get_user_id(token):
        result = bd.select('sessions', columns=['user_id'], where={'token': token})
        if not result:
            return None
        return result[0][0]

    @staticmethod
    def delete(token):
        bd.delete('sessions', where={'token': token})

    @staticmethod
    def delete_all_user_sessions(user_id):
        bd.delete('sessions', where={'user_id': user_id})

    @staticmethod
    def clean_expired():
        bd.delete('sessions', where_raw='expires_at < ?',
                  where_raw_params=(datetime.utcnow().isoformat(),))

    @staticmethod
    def is_valid(token, handler):
        cook = Cookies(handler)
        session = Session.get(token)

        if not session:
            cook.delete_session_cookie()
            return False

        if session['expires_at'] < datetime.utcnow():
            cook.delete_session_cookie()
            Session.delete(token)
            return False

        return True


class Photo(BaseModel):
    __tablename__ = 'photos'

    id = TextField(primary_key=True)
    user_id = TextField()
    ad_id = TextField()
    file_path = TextField()
    original_name = TextField()
    file_size = IntegerField(default=0)
    mime_type = TextField(default="'image/jpeg'")
    is_main = IntegerField(default=0)
    sort_order = IntegerField(default=0)
    created_at = TextField()

    @staticmethod
    def create_photo(user_id, ad_id, file_path, original_name, is_main=False):

        photo_id = str(uuid.uuid4())

        bd.insert('photos', {
            'id': photo_id,
            'user_id': user_id,
            'ad_id': ad_id,
            'file_path': file_path,
            'original_name': original_name,
            'is_main': 1 if is_main else 0,
            'created_at': datetime.now().isoformat()
        })

        return photo_id

    @staticmethod
    def set_main_photo(photo_id, ad_id):
        """Устанавливает фото как главное для объявления"""

        bd.update('photos',
                  data={'is_main': 0},
                  where={'ad_id': ad_id})

        bd.update('photos',
                  data={'is_main': 1},
                  where={'id': photo_id})

    @staticmethod
    def delete_photo(photo_id):

        result = bd.select('photos', columns=['file_path'], where={'id': photo_id})
        if result:
            file_path = result[0][0]


            if os.path.exists(file_path):
                os.remove(file_path)

        bd.delete('photos', where={'id': photo_id})

    @staticmethod
    def get_avatar(user_id):
        path = bd.select('photos', columns=['file_path'], where={'user_id': user_id})
        if path:
            return path[0][0]
        return '/static/avatars/base_avatar.png'

    @staticmethod
    def get_an(an_id):
        path = bd.select('photos', columns=['file_path'], where={'ad_id': an_id})
        if path:
            return path[0][0]
        return '/static/avatars/base_avatar.png'
