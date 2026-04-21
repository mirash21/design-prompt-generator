"""
Модуль для работы с YandexGPT API.
Отвечает за генерацию текста, уточнение требований и формирование промптов.
"""

import os
import json
import requests
from dotenv import load_dotenv

load_dotenv()


class YandexGPTClient:
    """Клиент для взаимодействия с YandexGPT API."""

    def __init__(self):
        self.api_key = os.getenv("YANDEX_API_KEY")
        self.folder_id = os.getenv("YANDEX_FOLDER_ID")
        
        if not self.api_key or not self.folder_id:
            raise ValueError(
                "Необходимо установить переменные окружения YANDEX_API_KEY и YANDEX_FOLDER_ID"
            )
        
        self.base_url = "https://llm.api.cloud.yandex.net/foundationModels/v1/completion"
        self.headers = {
            "Content-Type": "application/json",
            "Authorization": f"Api-Key {self.api_key}",
            "x-folder-id": self.folder_id
        }

    def generate_text(self, prompt: str, temperature: float = 0.7, max_tokens: int = 2000) -> str:
        """
        Генерирует текст на основе промпта через YandexGPT API.
        
        Args:
            prompt: Входной промпт для модели
            temperature: Температура генерации (0.0 - 1.0)
            max_tokens: Максимальное количество токенов в ответе
            
        Returns:
            Сгенерированный текст
        """
        payload = {
            "modelUri": f"gpt://{self.folder_id}/yandexgpt/latest",
            "completionOptions": {
                "stream": False,
                "temperature": temperature,
                "maxTokens": max_tokens
            },
            "messages": [
                {
                    "role": "user",
                    "text": prompt
                }
            ]
        }

        try:
            response = requests.post(self.base_url, headers=self.headers, json=payload, timeout=30)
            response.raise_for_status()
            
            result = response.json()
            generated_text = result.get("result", {}).get("alternatives", [{}])[0].get("message", {}).get("text", "")
            
            return generated_text
            
        except requests.exceptions.RequestException as e:
            raise Exception(f"Ошибка при обращении к YandexGPT API: {str(e)}")

    def clarify_requirements(self, user_input: str) -> dict:
        """
        Анализирует входное описание и задает уточняющие вопросы для формирования ТЗ.
        
        Args:
            user_input: Исходное описание от пользователя
            
        Returns:
            Словарь с ТЗ и уточняющими вопросами
        """
        clarification_prompt = f"""
Ты — опытный системный аналитик и product manager. Твоя задача — помочь пользователю 
сформулировать детальное техническое задание (ТЗ) на разработку интерфейса или продукта.

Входные данные от пользователя:
"{user_input}"

Проанализируй описание и выполни следующие шаги:

1. Выдели ключевые требования и функциональность
2. Определи, какая информация отсутствует или неясна
3. Сформулируй предварительное ТЗ на русском языке
4. Задай 3-5 уточняющих вопросов, если необходимо больше информации

Формат ответа должен быть JSON со следующей структурой:
{{
  "preliminary_tz": "Предварительное ТЗ с описанием функционала, целевой аудитории, основных экранов",
  "clarifying_questions": ["Вопрос 1", "Вопрос 2", "Вопрос 3"],
  "confidence_level": "high/medium/low (насколько полно описание)"
}}

Если описание достаточно полное, верни пустой список вопросов.
"""

        response_text = self.generate_text(clarification_prompt, temperature=0.5, max_tokens=2500)
        
        try:
            # Пытаемся извлечь JSON из ответа
            start_idx = response_text.find('{')
            end_idx = response_text.rfind('}') + 1
            if start_idx != -1 and end_idx != 0:
                json_str = response_text[start_idx:end_idx]
                result = json.loads(json_str)
                return result
            else:
                return {
                    "preliminary_tz": response_text,
                    "clarifying_questions": [],
                    "confidence_level": "medium"
                }
        except json.JSONDecodeError:
            return {
                "preliminary_tz": response_text,
                "clarifying_questions": [],
                "confidence_level": "medium"
            }

    def create_final_prompt(self, tz_text: str, vision_analysis: str = None) -> str:
        """
        Формирует финальный промпт для дизайнера или системы генерации изображений.
        
        Args:
            tz_text: Текст технического задания
            vision_analysis: Анализ изображения от Vision API (опционально)
            
        Returns:
            Финальный промпт для генерации макета
        """
        if vision_analysis:
            prompt = f"""
На основе следующего технического задания и анализа визуального стиля создай детальный промпт 
для дизайнера или системы генерации UI-макетов.

ТЕХНИЧЕСКОЕ ЗАДАНИЕ:
{tz_text}

АНАЛИЗ ВИЗУАЛЬНОГО СТИЛЯ (из референсов/скриншотов):
{vision_analysis}

ЗАДАЧА:
Создай подробное описание дизайна интерфейса, включающее:
1. Цветовую палитру и визуальный стиль
2. Типографику и иерархию шрифтов
3. Композицию и расположение элементов на основных экранах
4. Стиль иконок, кнопок и интерактивных элементов
5. Отступы, сетку и пространственную организацию
6. Особенности адаптивности (если применимо)

Ответ должен быть на русском языке, структурированным и готовым для передачи дизайнеру 
или использования в системе генерации изображений (например, Midjourney, DALL-E, Stable Diffusion).
"""
        else:
            prompt = f"""
На основе следующего технического задания создай детальный промпт для дизайнера 
или системы генерации UI-макетов.

ТЕХНИЧЕСКОЕ ЗАДАНИЕ:
{tz_text}

ЗАДАЧА:
Создай подробное описание дизайна интерфейса, включающее:
1. Рекомендуемую цветовую палитру и визуальный стиль
2. Типографику и иерархию шрифтов
3. Композицию и расположение элементов на основных экранах
4. Стиль иконок, кнопок и интерактивных элементов
5. Отступы, сетку и пространственную организацию
6. Особенности адаптивности (если применимо)

Ответ должен быть на русском языке, структурированным и готовым для передачи дизайнеру 
или использования в системе генерации изображений.
"""

        final_prompt = self.generate_text(prompt, temperature=0.6, max_tokens=3000)
        return final_prompt

    def process_feedback(self, feedback: str, previous_prompt: str) -> str:
        """
        Учитывает фидбэк пользователя и корректирует промпт.
        
        Args:
            feedback: Отзыв пользователя ("нравится"/"не нравится" + комментарии)
            previous_prompt: Предыдущая версия промпта
            
        Returns:
            Улучшенный промпт
        """
        improvement_prompt = f"""
Пользователь предоставил фидбэк на предыдущий дизайн-промпт.

ПРЕДЫДУЩИЙ ПРОМПТ:
{previous_prompt}

ФИДБЭК ПОЛЬЗОВАТЕЛЯ:
{feedback}

ЗАДАЧА:
Проанализируй фидбэк и скорректируй промпт так, чтобы он лучше соответствовал 
предпочтениям пользователя. Сохрани все хорошие аспекты предыдущей версии и 
внеси изменения на основе критики.

Верни только обновленный промпт без дополнительных комментариев.
"""

        improved_prompt = self.generate_text(improvement_prompt, temperature=0.5, max_tokens=500)
        return improved_prompt
