from flask import Flask, send_from_directory, render_template
from mvc.controllers.pdf_controller import pdf_controller
import os

app = Flask(__name__,
            static_folder='static',
            template_folder='mvc/views/templates')
app.config['SECRET_KEY'] = 'your-secret-key-change-this'
app.config['MAX_CONTENT_LENGTH'] = 100 * 1024 * 1024  # 100MB max file size
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['OUTPUT_FOLDER'] = 'outputs'

# Создаем необходимые папки
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(app.config['OUTPUT_FOLDER'], exist_ok=True)
os.makedirs('logs', exist_ok=True)

# Регистрируем blueprint контроллера
app.register_blueprint(pdf_controller)


# Маршрут для статических файлов
@app.route('/static/<path:filename>')
def serve_static(filename):
    return send_from_directory('static', filename)


# Маршрут для компонентов - каждый компонент доступен по имени
@app.route('/component/<component_name>/<file_type>')
def get_component_file(component_name, file_type):
    """Возвращает файлы компонента (html, css, js)"""
    if file_type not in ['html', 'css', 'js']:
        return "Invalid file type", 404

    filename = f'component.{file_type}'
    component_path = os.path.join('mvc', 'views', 'components', component_name)

    return send_from_directory(component_path, filename)


# Маршрут для получения всех компонентов сразу (для быстрой загрузки)
@app.route('/api/components')
def get_components_list():
    """Возвращает список доступных компонентов"""
    components_path = os.path.join('mvc', 'views', 'components')
    if os.path.exists(components_path):
        components = [d for d in os.listdir(components_path)
                      if os.path.isdir(os.path.join(components_path, d))]
        return {'components': components}
    return {'components': []}


if __name__ == '__main__':
    app.run(debug=True, host='localhost', port=5000)