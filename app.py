"""
Flask веб-приложение для генерации дизайн-промптов и UI-макетов.
"""

import os
import json
from flask import Flask, render_template, request, jsonify, send_from_directory
from dotenv import load_dotenv

from yandex_gpt_client import YandexGPTClient
from yandex_vision_client import YandexVisionClient
from yandex_art_client import YandexArtClient
from history_logger import HistoryLogger

# Загружаем переменные окружения
load_dotenv()

# Инициализация Flask приложения
app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # Максимальный размер загрузки 16MB
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')

# Создаем папку для загрузок
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Инициализация клиентов (ленивая инициализация при первом запросе)
gpt_client = None
vision_client = None
art_client = None
logger = None


def get_clients():
    """Получает или инициализирует клиенты API."""
    global gpt_client, vision_client, art_client, logger
    
    if gpt_client is None:
        gpt_client = YandexGPTClient()
        vision_client = YandexVisionClient()
        art_client = YandexArtClient()
        logger = HistoryLogger()
    
    return gpt_client, vision_client, art_client, logger


@app.route('/')
def index():
    """Главная страница с wizard интерфейсом."""
    return render_template('index.html')


@app.route('/history')
def history_page():
    """Страница истории генераций."""
    _, _, _, hist_logger = get_clients()
    history = hist_logger.get_history()
    return render_template('history.html', history=history)


@app.route('/api/generate-tz', methods=['POST'])
def api_generate_tz():
    """API: Генерация технического задания из описания."""
    try:
        data = request.json
        user_input = data.get('description', '')
        
        if not user_input:
            return jsonify({'error': 'Описание не может быть пустым'}), 400
        
        gpt, _, _, _ = get_clients()
        tz_data = gpt.clarify_requirements(user_input)
        
        return jsonify({
            'success': True,
            'tz': tz_data
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/analyze-image', methods=['POST'])
def api_analyze_image():
    """API: Анализ загруженного изображения."""
    try:
        if 'image' not in request.files:
            return jsonify({'error': 'Файл не загружен'}), 400
        
        image_file = request.files['image']
        if image_file.filename == '':
            return jsonify({'error': 'Файл не выбран'}), 400
        
        # Сохраняем файл
        filename = f"upload_{request.form.get('session_id', 'default')}_{image_file.filename}"
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        image_file.save(filepath)
        
        # Анализируем изображение
        _, vision, gpt, _ = get_clients()
        analysis = vision.get_detailed_analysis(filepath, gpt)
        
        return jsonify({
            'success': True,
            'analysis': analysis,
            'image_path': filepath
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/generate-prompt', methods=['POST'])
def api_generate_prompt():
    """API: Генерация финального промпта."""
    try:
        data = request.json
        tz_text = data.get('tz_text', '')
        vision_analysis = data.get('vision_analysis', None)
        
        if not tz_text:
            return jsonify({'error': 'ТЗ не может быть пустым'}), 400
        
        gpt, _, _, _ = get_clients()
        final_prompt = gpt.create_final_prompt(tz_text, vision_analysis)
        
        return jsonify({
            'success': True,
            'prompt': final_prompt
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/generate-image', methods=['POST'])
def api_generate_image():
    """API: Генерация UI-макета."""
    try:
        data = request.json
        prompt = data.get('prompt', '')
        ui_type = data.get('ui_type', 'mobile_app')
        user_input = data.get('user_input', '')
        tz_data = data.get('tz_data', {})
        vision_analysis = data.get('vision_analysis', None)
        image_path = data.get('image_path', None)
        
        if not prompt:
            return jsonify({'error': 'Промпт не может быть пустым'}), 400
        
        _, _, art, hist_logger = get_clients()
        
        # Генерируем UI-макет
        result = art.generate_ui_mockup(
            design_prompt=prompt,
            ui_type=ui_type
        )
        
        if result['success']:
            # Сохраняем в историю
            hist_logger.add_entry(
                user_input=user_input,
                tz_data=tz_data,
                vision_analysis=vision_analysis,
                image_path=image_path,
                final_prompt=prompt,
                generated_images=result['image_paths']
            )
            
            return jsonify({
                'success': True,
                'image_paths': result['image_paths'],
                'ui_type': ui_type
            })
        else:
            return jsonify({
                'success': False,
                'error': result.get('error', 'Неизвестная ошибка')
            }), 500
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/improve-prompt', methods=['POST'])
def api_improve_prompt():
    """API: Улучшение промпта на основе фидбэка."""
    try:
        data = request.json
        feedback = data.get('feedback', '')
        previous_prompt = data.get('previous_prompt', '')
        
        if not feedback or not previous_prompt:
            return jsonify({'error': 'Необходимы фидбэк и предыдущий промпт'}), 400
        
        gpt, _, _, _ = get_clients()
        improved_prompt = gpt.process_feedback(feedback, previous_prompt)
        
        return jsonify({
            'success': True,
            'improved_prompt': improved_prompt
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/generated_images/<filename>')
def serve_generated_image(filename):
    """Раздача сгенерированных изображений."""
    return send_from_directory('generated_images', filename)


@app.route('/uploads/<filename>')
def serve_upload(filename):
    """Раздача загруженных изображений."""
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)


if __name__ == '__main__':
    print("\n" + "=" * 80)
    print("ГЕНЕРАТОР ДИЗАЙН-ПРОМПТОВ - ВЕБ-ВЕРСИЯ")
    print("=" * 80)
    print("Запуск сервера...")
    print("Откройте браузер и перейдите по адресу: http://localhost:5000")
    print("=" * 80 + "\n")
    
    app.run(debug=True, host='0.0.0.0', port=5000)
