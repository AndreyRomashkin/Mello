
from main.bd.models import User
import uuid
from main.utils.hashing import hash_password


name = input('Имя')
pas = input('пароль')
uid = str(uuid.uuid4())
pas = hash_password(pas)

User.create(data={'username': name, 'hash': pas, 'id': uid, 'admin': True})

print(User.check_admin(uid))

