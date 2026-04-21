# Веб-версия приложения (Flask)

## Быстрый старт

### 1. Установка зависимостей

```bash
pip install -r requirements.txt
```

### 2. Запуск сервера

```bash
python app.py
```

Сервер запустится на `http://localhost:5000`

### 3. Открытие в браузере

Перейдите по адресу: **http://localhost:5000**

---

## Пошаговый wizard

Приложение использует пошаговый интерфейс для создания дизайн-промптов:

### Шаг 1: Описание идеи
- Введите текстовое описание вашего проекта
- Пример: "Мобильное приложение для доставки еды с каталогом ресторанов"
- Нажмите "Сформировать ТЗ"

### Шаг 2: Техническое задание
- Просмотрите сгенерированное ТЗ от YandexGPT
- При необходимости ответьте на уточняющие вопросы
- Нажмите "Далее"

### Шаг 3: Загрузка референса (опционально)
- Загрузите скриншот или пример дизайна
- Система проанализирует визуальный стиль через Yandex Vision API
- Или нажмите "Пропустить" если нет референса

### Шаг 4: Финальный промпт
- Просмотрите и отредактируйте финальный промпт
- Промпт объединяет ТЗ и анализ изображения
- Можно вручную скорректировать перед генерацией

### Шаг 5: Генерация UI-макета
- Выберите тип интерфейса:
  - Мобильное приложение (9:16)
  - Веб-приложение (16:9)
  - Дашборд (16:9)
  - Лендинг (16:9)
- Нажмите "Сгенерировать макет"
- Дождитесь результата (обычно 10-30 секунд)

---

## История генераций

Для просмотра истории перейдите по ссылке "История" или по адресу `/history`

Возможности:
- Просмотр всех проектов в виде карточек
- Клик по "Подробнее" для детальной информации
- Просмотр сгенерированных изображений
- Доступ к исходным промптам и ТЗ

---

## RESTful API

Все функции доступны через API endpoints:

### Генерация ТЗ
```bash
POST /api/generate-tz
Content-Type: application/json

{
  "description": "Описание вашей идеи"
}
```

### Анализ изображения
```bash
POST /api/analyze-image
Content-Type: multipart/form-data

image: <файл изображения>
session_id: <уникальный ID сессии>
```

### Создание промпта
```bash
POST /api/generate-prompt
Content-Type: application/json

{
  "tz_text": "Текст технического задания",
  "vision_analysis": "Анализ изображения (опционально)"
}
```

### Генерация изображения
```bash
POST /api/generate-image
Content-Type: application/json

{
  "prompt": "Финальный промпт",
  "ui_type": "mobile_app|web_app|dashboard|landing",
  "user_input": "Исходное описание",
  "tz_data": {...},
  "vision_analysis": "...",
  "image_path": "..."
}
```

---

## Структура проекта

```
├── app.py                  # Flask приложение
├── templates/              # HTML шаблоны
│   ├── base.html          # Базовый шаблон
│   ├── index.html         # Главная страница (wizard)
│   └── history.html       # Страница истории
├── static/                 # Статические файлы (CSS, JS)
├── uploads/                # Загруженные изображения
├── generated_images/       # Сгенерированные UI-макеты
├── yandex_gpt_client.py    # Клиент YandexGPT
├── yandex_vision_client.py # Клиент Yandex Vision
├── yandex_art_client.py    # Клиент YandexART
├── history_logger.py       # Логирование истории
└── .env                    # Переменные окружения
```

---

## Настройка production

Для запуска в production режиме:

1. Установите WSGI сервер:
```bash
pip install gunicorn  # Linux/Mac
pip install waitress  # Windows
```

2. Запустите через waitress (Windows):
```bash
waitress-serve --port=5000 app:app
```

3. Или через gunicorn (Linux/Mac):
```bash
gunicorn --bind 0.0.0.0:5000 app:app
```

---

## Troubleshooting

### Ошибка "ModuleNotFoundError: No module named 'flask'"
```bash
pip install flask==3.0.0
```

### Ошибка CORS при запросах API
Установите flask-cors:
```bash
pip install flask-cors
```

Добавьте в app.py:
```python
from flask_cors import CORS
CORS(app)
```

### Изображения не отображаются
Проверьте права доступа к папкам:
- `uploads/` - должна быть доступна для записи
- `generated_images/` - должна быть доступна для чтения

---

## Дополнительная информация

- Полная документация: [README.md](../README.md)
- CLI версия: `python main.py`
- История в JSON: `history.json`
