from main.handlers import Main_Handlers, Announcement_API
from admin_app.handlers import Admin_Handlers
from user_app.handlers import User_Handlers
from urllib.parse import urlparse
from main.bd.models import MODELS


ROUTES = [
    ('/', Main_Handlers.index),
    ('/test', Main_Handlers.index_test),
    ('/admin', Admin_Handlers.admin),
    ('/profile', User_Handlers.profile),
    ('/login', User_Handlers.login),
    ('/ann', Announcement_API.an_form),
    ('/ann/create', Announcement_API.an_create),
    ('/api/anns', Announcement_API.get_announcements)
]

ROUTES_API = [
    ('/api/admin_login', Admin_Handlers.login),
    ('/api/admin/delete', Admin_Handlers.delete_row),
    ('/api/register', User_Handlers.register_post),
    ('/api/login', User_Handlers.login_post),
    ('/api/avatar_upload', User_Handlers.upload_avatar),
    ('/api/ann/upload_photo', Announcement_API.send_photo),
    ('/api/ann/upload', Announcement_API.update),
    ('/api/ann/delete', Announcement_API.delete),
    ('/api/ann/create', Announcement_API.create),
]

def handle_finder(heandler):
    print(heandler.command)
    pars_path = urlparse(heandler.path)
    if heandler.command == 'GET':
        for route, func in ROUTES:
            if route == pars_path.path:
                return func(heandler), True
        if pars_path.path[:13] == '/admin/models':

            for model in MODELS:
                if pars_path.path[14:] == model:
                    Admin_Handlers.get_model(heandler, model=model)
                    return
        heandler.serve_404('do_GET')

    elif heandler.command == 'POST':
        for route, func in ROUTES_API:
            if route == pars_path.path:

                return func(heandler), True


    else:
        heandler.send_error(405, f'Method {heandler.command} not allowed')



