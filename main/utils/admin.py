from main.bd.models import User
from utils.hashing import hash_password
import uuid

id = str(uuid.uuid4())
name = input('имя: ')
password = hash_password(input('пароль: '))

User.create({'id': id, 'username': name, 'hash': password, 'admin': True})

if User.check_admin(id):
    print('YES')
else:
    print('NO')

