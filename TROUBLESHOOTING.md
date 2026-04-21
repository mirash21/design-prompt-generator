# Устранение ошибок YandexART API

## Ошибка 400 Bad Request

### Возможные причины и решения:

#### 1. Неверный формат запроса

**Проблема:** Неправильная структура payload.

**Решение:** Обновите `yandex_art_client.py` - исправленный формат уже применен.

Правильная структура:
```python
payload = {
    "modelUri": f"art://{folder_id}/yandex-art/latest",
    "generationOptions": {
        "mimeFormat": "image/png",
        "aspectRatio": {"widthRatio": 16, "heightRatio": 9},
        "seed": 0,
        "numImages": 1
    },
    "messages": [
        {
            "weight": 1,
            "text": "your prompt here"
        }
    ]
}
```

#### 2. Неверные API ключи

**Проверка:**
```powershell
# Проверьте файл .env
cat .env

# Должно быть:
YANDEX_API_KEY=ваш_ключ
YANDEX_FOLDER_ID=ваш_folder_id
```

**Где взять:**
- Перейдите в [Yandex Cloud Console](https://console.cloud.yandex.ru/)
- Создайте сервисный аккаунт
- Сгенерируйте API Key
- Скопируйте Folder ID из настроек каталога

#### 3. Недостаточно прав у сервисного аккаунта

**Решение:**
1. Откройте Yandex Cloud Console
2. Перейдите в Service Accounts
3. Выберите ваш аккаунт
4. Добавьте роли:
   - `ai.foundationModels.user` - для доступа к моделям
   - `viewer` - для чтения ресурсов каталога

#### 4. Модель недоступна в вашем каталоге

**Проверка:**
```python
# Проверьте доступность модели
import requests

api_key = "ваш_ключ"
folder_id = "ваш_folder_id"

url = f"https://llm.api.cloud.yandex.net/foundationModels/v1/models"
headers = {
    "Authorization": f"Api-Key {api_key}",
    "x-folder-id": folder_id
}

response = requests.get(url, headers=headers)
print(response.json())
```

#### 5. Превышен лимит запросов

**Решение:**
- Подождите несколько минут
- Проверьте квоты в Yandex Cloud Console
- Уменьшите частоту запросов

## Диагностика

### Шаг 1: Запустите тестовый скрипт

```powershell
.\venv\Scripts\activate
python test_art_api.py
```

Скрипт проверит:
- ✓ Подключение к API
- ✓ Простую генерацию изображения
- ✓ Генерацию UI-макета

### Шаг 2: Проверьте логи

При ошибке приложение выведет:
```
❌ Ошибка API: 400
   URL: https://llm.api.cloud.yandex.net/foundationModels/v1/imageGenerationAsync
   Payload: {...}
   Детали ошибки: {...}
```

Сохраните эти данные для анализа.

### Шаг 3: Проверьте баланс

```powershell
# Перейдите в Billing Yandex Cloud
# Убедитесь, что есть средства на счету
```

## Частые ошибки и решения

### Error: "Model not found"

**Причина:** Неверное имя модели или модель недоступна.

**Решение:**
```python
# Используйте правильную версию модели
model_version = "yandex-art/latest"  # Последняя версия
# или
model_version = "yandex-art/1.0"     # Конкретная версия
```

### Error: "Invalid aspect ratio"

**Причина:** Неподдерживаемое соотношение сторон.

**Решение:** Используйте только поддерживаемые значения:
- `16:9` (широкий формат)
- `9:16` (вертикальный формат)
- `4:3` (стандартный)
- `3:4` (портретный)
- `1:1` (квадрат)

### Error: "Text is too long"

**Причина:** Промпт превышает лимит символов.

**Решение:**
```python
# Ограничьте длину промпта
max_prompt_length = 7000  # символов
if len(prompt) > max_prompt_length:
    prompt = prompt[:max_prompt_length]
```

### Error: "Authentication failed"

**Причина:** Неверный API ключ.

**Решение:**
1. Сгенерируйте новый API Key в консоли
2. Обновите файл `.env`
3. Перезапустите приложение

### Error: "Folder not found"

**Причина:** Неверный Folder ID.

**Решение:**
1. Откройте Yandex Cloud Console
2. Перейдите в настройки каталога
3. Скопируйте правильный Folder ID
4. Обновите `.env`

## Временное решение: Mock режим

Если API недоступен, можно использовать mock-режим для тестирования:

```python
# В yandex_art_client.py добавьте флаг
USE_MOCK = True

def generate_image(self, prompt: str, ...):
    if USE_MOCK:
        # Возвращаем тестовый путь вместо реальной генерации
        return ["mock_image.png"]
    
    # Реальная генерация
    ...
```

## Проверка работоспособности API

### curl тест

```bash
curl -X POST \
  "https://llm.api.cloud.yandex.net/foundationModels/v1/imageGenerationAsync" \
  -H "Content-Type: application/json" \
  -H "Authorization: Api-Key YOUR_API_KEY" \
  -H "x-folder-id: YOUR_FOLDER_ID" \
  -d '{
    "modelUri": "art://YOUR_FOLDER_ID/yandex-art/latest",
    "generationOptions": {
      "mimeFormat": "image/png",
      "aspectRatio": {"widthRatio": 1, "heightRatio": 1},
      "seed": 0,
      "numImages": 1
    },
    "messages": [
      {
        "weight": 1,
        "text": "blue circle on white background"
      }
    ]
  }'
```

Ожидаемый ответ:
```json
{
  "id": "operation-id-here",
  "description": "...",
  "createdAt": "...",
  "done": false
}
```

## Получение помощи

Если ошибка сохраняется:

1. **Соберите информацию:**
   - Полный текст ошибки
   - Payload запроса
   - Response от API
   - Версии Python и библиотек

2. **Проверьте документацию:**
   - [YandexART API Docs](https://cloud.yandex.ru/docs/yandexgpt/)
   - [API Reference](https://cloud.yandex.ru/api-ref/)

3. **Обратитесь в поддержку:**
   - Создайте тикет в Yandex Cloud Support
   - Приложите логи и примеры запросов

## Альтернативные решения

Если YandexART недоступен, можно интегрировать другие сервисы:

### DALL-E 3 (OpenAI)
```python
import openai

client = openai.OpenAI(api_key="sk-...")
response = client.images.generate(
    model="dall-e-3",
    prompt=prompt,
    size="1024x1024",
    n=1
)
```

### Midjourney (через API)
```python
# Используйте unofficial API или Discord bot
```

### Stable Diffusion (локально)
```python
from diffusers import StableDiffusionPipeline

pipe = StableDiffusionPipeline.from_pretrained("runwayml/stable-diffusion-v1-5")
image = pipe(prompt).images[0]
image.save("output.png")
```

## Мониторинг статуса API

Проверьте статус сервисов Yandex Cloud:
- [Status Page](https://status.yandexcloud.ru/)
- Telegram канал с обновлениями

## Обновление клиента

Убедитесь, что используете последнюю версию:

```powershell
# Проверьте изменения в yandex_art_client.py
git log --oneline yandex_art_client.py

# Или скачайте актуальную версию
```

## Рекомендации

1. **Всегда проверяйте API ключи** перед запуском
2. **Используйте тестовый скрипт** для диагностики
3. **Логируйте все запросы** для отладки
4. **Обрабатывайте ошибки gracefully** в production
5. **Имейте fallback** на другие сервисы генерации
