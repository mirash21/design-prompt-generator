"""
Модуль для работы с Yandex Vision API.
Анализирует изображения и извлекает информацию о визуальном стиле.
"""

import os
import base64
import requests
from dotenv import load_dotenv

load_dotenv()


class YandexVisionClient:
    """Клиент для взаимодействия с Yandex Vision API."""

    def __init__(self):
        self.api_key = os.getenv("YANDEX_API_KEY")
        self.folder_id = os.getenv("YANDEX_FOLDER_ID")
        
        if not self.api_key or not self.folder_id:
            raise ValueError(
                "Необходимо установить переменные окружения YANDEX_API_KEY и YANDEX_FOLDER_ID"
            )
        
        self.base_url = "https://vision.api.cloud.yandex.net/vision/v1/batchAnalyze"
        self.headers = {
            "Content-Type": "application/json",
            "Authorization": f"Api-Key {self.api_key}"
        }

    def _encode_image_to_base64(self, image_path: str) -> str:
        """
        Кодирует изображение в base64.
        
        Args:
            image_path: Путь к файлу изображения
            
        Returns:
            Base64-строка изображения
        """
        with open(image_path, "rb") as image_file:
            encoded_string = base64.b64encode(image_file.read()).decode('utf-8')
        return encoded_string

    def analyze_image(self, image_path: str) -> dict:
        """
        Анализирует изображение через Yandex Vision API.
        
        Args:
            image_path: Путь к файлу изображения
            
        Returns:
            Словарь с результатами анализа
        """
        try:
            # Кодируем изображение
            image_base64 = self._encode_image_to_base64(image_path)
            
            # Формируем запрос для Vision API
            payload = {
                "analyzeSpecs": [
                    {
                        "content": {
                            "imageBytes": image_base64
                        },
                        "features": [
                            {
                                "type": "IMAGE_CLASSIFICATION",
                                "imageClassificationConfig": {
                                    "maxPredictions": 10
                                }
                            },
                            {
                                "type": "TEXT_DETECTION",
                                "textDetectionConfig": {
                                    "languageCodes": ["ru", "en"]
                                }
                            },
                            {
                                "type": "FACE_DETECTION",
                                "faceDetectionConfig": {
                                    "maxFaces": 5
                                }
                            }
                        ]
                    }
                ]
            }

            response = requests.post(self.base_url, headers=self.headers, json=payload, timeout=30)
            response.raise_for_status()
            
            result = response.json()
            
            # Извлекаем полезную информацию из ответа
            analysis_result = self._parse_vision_response(result)
            
            return analysis_result
            
        except FileNotFoundError:
            raise Exception(f"Файл не найден: {image_path}")
        except requests.exceptions.RequestException as e:
            raise Exception(f"Ошибка при обращении к Yandex Vision API: {str(e)}")

    def _parse_vision_response(self, response: dict) -> dict:
        """
        Парсит ответ от Vision API и извлекает ключевую информацию.
        
        Args:
            response: Сырой ответ от API
            
        Returns:
            Структурированный результат анализа
        """
        parsed = {
            "categories": [],
            "detected_text": [],
            "faces_detected": 0,
            "visual_style_description": ""
        }

        try:
            results = response.get("results", [])
            if not results:
                return parsed

            first_result = results[0]
            
            # Извлекаем классификацию изображений
            classification_results = first_result.get("classificationResults", [])
            for item in classification_results:
                annotations = item.get("annotations", [])
                for annotation in annotations:
                    parsed["categories"].append({
                        "name": annotation.get("name", ""),
                        "confidence": annotation.get("confidence", 0)
                    })

            # Извлекаем распознанный текст
            text_detection_results = first_result.get("textDetectionResults", [])
            for item in text_detection_results:
                pages = item.get("pages", [])
                for page in pages:
                    blocks = page.get("blocks", [])
                    for block in blocks:
                        lines = block.get("lines", [])
                        for line in lines:
                            words = line.get("words", [])
                            text = " ".join([w.get("text", "") for w in words])
                            if text:
                                parsed["detected_text"].append(text)

            # Извлекаем информацию о лицах
            face_detection_results = first_result.get("faceDetectionResults", [])
            for item in face_detection_results:
                faces = item.get("faces", [])
                parsed["faces_detected"] = len(faces)

            # Формируем описание визуального стиля
            parsed["visual_style_description"] = self._generate_style_description(parsed)

        except Exception as e:
            print(f"Предупреждение: ошибка при парсинге ответа Vision API: {e}")

        return parsed

    def _generate_style_description(self, parsed_data: dict) -> str:
        """
        Генерирует текстовое описание визуального стиля на основе данных Vision API.
        
        Args:
            parsed_data: Распарсенные данные анализа
            
        Returns:
            Описание визуального стиля
        """
        description_parts = []

        # Добавляем категории
        if parsed_data["categories"]:
            top_categories = parsed_data["categories"][:5]
            categories_str = ", ".join([cat["name"] for cat in top_categories])
            description_parts.append(f"Основные категории/темы: {categories_str}")

        # Добавляем обнаруженный текст
        if parsed_data["detected_text"]:
            text_preview = "; ".join(parsed_data["detected_text"][:5])
            description_parts.append(f"Обнаруженный текст на изображении: {text_preview}")

        # Добавляем информацию о лицах
        if parsed_data["faces_detected"] > 0:
            description_parts.append(f"На изображении обнаружено лиц: {parsed_data['faces_detected']}")

        return "\n".join(description_parts) if description_parts else "Не удалось определить визуальный стиль"

    def get_detailed_analysis(self, image_path: str, gpt_client=None) -> str:
        """
        Получает детальный анализ изображения с использованием GPT для интерпретации.
        
        Args:
            image_path: Путь к файлу изображения
            gpt_client: Экземпляр YandexGPTClient для генерации описания (опционально)
            
        Returns:
            Детальное описание визуального стиля
        """
        # Базовый анализ через Vision API
        vision_result = self.analyze_image(image_path)
        
        if gpt_client:
            # Используем GPT для создания более качественного описания
            interpretation_prompt = f"""
Проанализируй следующие данные об изображении, полученные от Vision API, 
и создай подробное описание визуального стиля для использования в дизайне интерфейса.

ДАННЫЕ VISION API:
{vision_result}

ЗАДАЧА:
Создай структурированное описание визуального стиля, включающее:
1. Общую тематику и настроение изображения
2. Цветовую палитру (если можно определить)
3. Композиционные особенности
4. Типографику (если есть текст)
5. Рекомендации по использованию этого стиля в UI-дизайне

Ответ должен быть на русском языке, подробным и практичным.
"""
            
            detailed_description = gpt_client.generate_text(interpretation_prompt, temperature=0.5, max_tokens=2000)
            return detailed_description
        else:
            # Возвращаем базовое описание без GPT
            return vision_result.get("visual_style_description", "Анализ недоступен")
