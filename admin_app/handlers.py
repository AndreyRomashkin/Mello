from main.middleware.handler_func import *
from main.utils.validators import *
from main.bd.sql_manager import bd
from main.bd.models import MODELS
from main.middleware.cookies import Cookies

HTML_DIR = 'admin_app/templates'
class Admin_Handlers:

    # POST
    @staticmethod
    def login(handler):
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
                'redirect_url': '/admin',
                'message': 'Вход выполнен'
            })
            print('YES')
        else:
            handler.json_response({
                'success': False,
                'message': 'Не верный пользователь или пароль'
            }, status=401)
            print('html')

    @staticmethod
    def delete_row(handler):
        print("LOOOOL")
        """Удаление строки с каскадным удалением связанных данных"""
        if not is_admin(handler):
            return
        data = get_play_loud(handler, 1024)

        model = data.get('model')
        row_id = data.get('id')

        foreign_keys = bd._get_foreign_keys(model)

        if foreign_keys:

            print(f"⚠️ Есть связанные таблицы: {foreign_keys}")
            result = bd.delete_cascade_by_id(model, row_id)

            handler.json_response({
                'success': True,
                'deleted': result,
                'message': f'Удалено записей: {result}'
            })
        else:
            # Если нет связей - обычное удаление
            success = bd.delete_by_id(model, row_id)
            handler.json_response({'success': success})

    # GET
    @staticmethod
    def admin(handler):

        handler.send_response(200)
        if not is_admin(handler):
            handler.serve_html('admin_form.html', HTML_DIR)
            return

        tables = MODELS
        form = ''
        for table in tables:
            form += f'''
    <li>
        <form action="/admin/models/{table}" method="GET">
            <button type="submit">{table}</button>
        </form>
    </li>
    '''

        handler.serve_html('admin_models.html', HTML_DIR, forms=[('{{MODELS}}', form)])

    @staticmethod
    def get_model(handler, model):
        page = int(handler.get_param('page', 1))
        per_page = 30  # 30 строк на страницу

        data = bd.get_table_data(model, page=page, per_page=per_page)

        html = render_table_with_pagination(data, model)

        html += '''
            <script>
                    // ✅ Правильно - обрабатываем ответ
            async function deleteRow(id, model) {
                try {
                    const response = await fetch('/api/admin/delete', {
                        method: 'POST',
                        headers: {'Content-Type': 'application/json'},
                        body: JSON.stringify({model: model, id: id})
                    });
    
                    const result = await response.json();
    
                    if (result.success) {
                        // Удаляем строку из таблицы без перезагрузки
                        document.getElementById(`row-${id}`).remove();
                    } else {
                        alert('Ошибка: ' + result.error);
                    }
                } catch (error) {
                    console.error('Ошибка запроса:', error);
                }
            }
            </script>
            '''
        handler.send_response(200)
        handler.serve_html('admin_model.html', HTML_DIR, forms=[('{{MODEL}}', html)])

