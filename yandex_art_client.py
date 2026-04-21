"""
Модуль для работы с YandexART API (генерация изображений).
Создает UI-макеты и дизайн-изображения на основе текстовых промптов.
"""

import os
import json
import re
import time
import base64
import requests
from dotenv import load_dotenv

load_dotenv()


class YandexArtClient:
    """Клиент для взаимодействия с YandexART API."""

    def __init__(self):
        self.api_key = os.getenv("YANDEX_API_KEY")
        self.folder_id = os.getenv("YANDEX_FOLDER_ID")
        
        if not self.api_key or not self.folder_id:
            raise ValueError(
                "Необходимо установить переменные окружения YANDEX_API_KEY и YANDEX_FOLDER_ID"
            )
        
        # Base URL для YandexART API
        self.base_url = "https://llm.api.cloud.yandex.net/foundationModels/v1/imageGenerationAsync"
        self.headers = {
            "Content-Type": "application/json",
            "Authorization": f"Api-Key {self.api_key}",
            "x-folder-id": self.folder_id
        }
        
        # Директория для сохранения сгенерированных изображений
        self.output_dir = "generated_images"
        os.makedirs(self.output_dir, exist_ok=True)

    def generate_image(
        self,
        prompt: str,
        model_version: str = "yandex-art/latest",
        seed: int = None,
        aspect_ratio: str = "16:9",
        num_images: int = 1
    ) -> list:
        """
        Генерирует изображение(я) на основе текстового промпта.
        
        Args:
            prompt: Текстовый промпт для генерации
            model_version: Версия модели (yandex-art/latest)
            seed: Seed для воспроизводимости результатов
            aspect_ratio: Соотношение сторон (16:9, 4:3, 1:1, 3:4, 9:16)
            num_images: Количество изображений для генерации (1-4)
            
        Returns:
            Список путей к сохраненным изображениям
        """
        print(f"\n⏳ Запускаю генерацию {num_images} изображения(й)...")
        print(f"   Промпт ({len(prompt)} симв.): {prompt[:80]}...")
        
        try:
            # Формируем payload для API (исправленный формат)
            payload = {
                "modelUri": f"art://{self.folder_id}/{model_version}",
                "generationOptions": {
                    "mimeFormat": "image/png",
                    "aspectRatio": {
                        "widthRatio": int(aspect_ratio.split(":")[0]),
                        "heightRatio": int(aspect_ratio.split(":")[1])
                    },
                    "seed": seed if seed is not None else 0,
                    "numImages": min(max(num_images, 1), 4)  # Ограничение 1-4
                },
                "messages": [
                    {
                        "weight": 1,
                        "text": prompt
                    }
                ]
            }

            # Отправляем асинхронный запрос на генерацию
            response = requests.post(
                self.base_url,
                headers=self.headers,
                json=payload,
                timeout=30
            )
            
            # Логируем ответ для отладки
            if response.status_code != 200:
                print(f"\n❌ Ошибка API: {response.status_code}")
                print(f"   URL: {self.base_url}")
                print(f"   Payload: {payload}")
                try:
                    error_detail = response.json()
                    print(f"   Детали ошибки: {error_detail}")
                except:
                    print(f"   Текст ошибки: {response.text}")
            
            response.raise_for_status()
            
            result = response.json()
            operation_id = result.get("id")
            
            if not operation_id:
                raise Exception("Не получен ID операции генерации")
            
            print(f"   Операция запущена: {operation_id}")
            print(f"   Ожидаю завершения генерации...")
            
            # Ждем завершения генерации
            image_paths = self._wait_for_completion(operation_id)
            
            return image_paths
            
        except requests.exceptions.RequestException as e:
            raise Exception(f"Ошибка при обращении к YandexART API: {str(e)}")

    def _wait_for_completion(self, operation_id: str, max_wait_time: int = 300) -> list:
        """
        Ожидает завершения операции генерации и возвращает результаты.
        
        Args:
            operation_id: ID операции генерации
            max_wait_time: Максимальное время ожидания в секундах
            
        Returns:
            Список путей к сохраненным изображениям
        """
        status_url = f"https://llm.api.cloud.yandex.net/operations/{operation_id}"
        start_time = time.time()
        
        while time.time() - start_time < max_wait_time:
            try:
                # Проверяем статус операции
                response = requests.get(status_url, headers=self.headers, timeout=10)
                response.raise_for_status()
                
                result = response.json()
                done = result.get("done", False)
                
                if done:
                    # Операция завершена, извлекаем изображения
                    return self._extract_images(result)
                
                # Ждем перед следующей проверкой
                time.sleep(5)
                print(f"   Генерация в процессе... ({int(time.time() - start_time)}с)")
                
            except requests.exceptions.RequestException as e:
                print(f"   Предупреждение: ошибка проверки статуса: {e}")
                time.sleep(5)
        
        raise TimeoutError(f"Превышено время ожидания генерации ({max_wait_time}с)")

    def _extract_images(self, operation_result: dict) -> list:
        """
        Извлекает сгенерированные изображения из результата операции.
        
        Args:
            operation_result: Результат операции генерации
            
        Returns:
            Список путей к сохраненным изображениям
        """
        image_paths = []
        
        try:
            # Логируем полную структуру ответа для отладки (только при ошибке)
            debug_mode = False  # Установите True для отладки
            
            # Получаем ответ от операции
            response_data = operation_result.get("response", {})
            
            # Проверяем разные варианты структуры ответа
            image_models = []
            
            # Вариант 1: Прямое поле image (одно изображение в base64)
            single_image = response_data.get("image", "")
            if single_image:
                image_models = [{"image": single_image}]
            
            # Вариант 2: Массив imageModels
            if not image_models:
                image_models = response_data.get("imageModels", [])
            
            # Вариант 3: Массив images
            if not image_models:
                images_array = response_data.get("images", [])
                if images_array:
                    image_models = [{"image": img} for img in images_array] if isinstance(images_array[0], str) else images_array
            
            # Вариант 4: result.images или result.imageModels
            if not image_models:
                result_data = response_data.get("result", {})
                if result_data:
                    result_images = result_data.get("images", []) or result_data.get("imageModels", [])
                    if result_images:
                        image_models = result_images
            
            # Вариант 5: Прямой доступ к images
            if not image_models:
                direct_images = operation_result.get("images", [])
                if direct_images:
                    image_models = direct_images
            
            if debug_mode:
                print(f"   [DEBUG] Найдено изображений: {len(image_models)}")
            
            if not image_models:
                raise Exception("Не получены сгенерированные изображения")
            
            # Сохраняем каждое изображение
            for idx, image_model in enumerate(image_models, 1):
                image_bytes = image_model.get("image", "")
                
                if image_bytes:
                    # Декодируем base64 и сохраняем файл
                    file_path = self._save_image(image_bytes, idx)
                    image_paths.append(file_path)
                    print(f"   ✓ Изображение {idx} сохранено: {file_path}")
            
            if not image_paths:
                raise Exception("Не удалось сохранить ни одно изображение")
            
            return image_paths
            
        except Exception as e:
            raise Exception(f"Ошибка при извлечении изображений: {str(e)}")

    def _save_image(self, base64_data: str, index: int) -> str:
        """
        Сохраняет изображение из base64 в файл.
        
        Args:
            base64_data: Base64-кодированное изображение
            index: Индекс изображения для имени файла
            
        Returns:
            Путь к сохраненному файлу
        """
        import datetime
        
        # Создаем уникальное имя файла
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"art_{timestamp}_{index}.png"
        filepath = os.path.join(self.output_dir, filename)
        
        try:
            # Декодируем base64
            image_data = base64.b64decode(base64_data)
            
            # Сохраняем файл
            with open(filepath, "wb") as f:
                f.write(image_data)
            
            return filepath
            
        except Exception as e:
            raise Exception(f"Ошибка при сохранении изображения: {str(e)}")

    def generate_ui_mockup(
        self,
        design_prompt: str,
        ui_type: str = "mobile_app",
        save_to_history: bool = True
    ) -> dict:
        """
        Генерирует UI-макет на основе дизайн-промпта.
        
        Args:
            design_prompt: Дизайн-промпт от YandexGPT
            ui_type: Тип интерфейса (mobile_app, web_app, dashboard, landing)
            save_to_history: Сохранять ли в историю
            
        Returns:
            Словарь с информацией о сгенерированных изображениях
        """
        # Уточняем промпт для лучшего качества UI
        enhanced_prompt = self._enhance_ui_prompt(design_prompt, ui_type)
        
        # Определяем соотношение сторон в зависимости от типа UI
        aspect_ratios = {
            "mobile_app": "9:16",
            "web_app": "16:9",
            "dashboard": "16:9",
            "landing": "16:9"
        }
        
        aspect_ratio = aspect_ratios.get(ui_type, "16:9")
        
        # Генерируем изображение
        try:
            image_paths = self.generate_image(
                prompt=enhanced_prompt,
                aspect_ratio=aspect_ratio,
                num_images=1
            )
            
            result = {
                "success": True,
                "image_paths": image_paths,
                "ui_type": ui_type,
                "original_prompt": design_prompt,
                "enhanced_prompt": enhanced_prompt
            }
            
            print(f"\n✓ UI-макет успешно сгенерирован!")
            print(f"   Тип: {ui_type}")
            print(f"   Файлы: {', '.join(image_paths)}")
            
            return result
            
        except Exception as e:
            print(f"\n❌ Ошибка генерации UI-макета: {e}")
            return {
                "success": False,
                "error": str(e),
                "ui_type": ui_type,
                "original_prompt": design_prompt
            }

    def _enhance_ui_prompt(self, design_prompt: str, ui_type: str) -> str:
        """
        Улучшает промпт для лучшей генерации UI и сокращает до лимита API.
        
        Args:
            design_prompt: Исходный дизайн-промпт
            ui_type: Тип интерфейса
            
        Returns:
            Улучшенный и сокращенный промпт (макс. 500 символов)
        """
        # Добавляем специфичные для UI ключевые слова
        ui_keywords = {
            "mobile_app": "mobile app interface, iOS/Android design, clean modern UI",
            "web_app": "web application interface, responsive design, professional UI",
            "dashboard": "analytics dashboard, data visualization, charts and graphs",
            "landing": "landing page design, hero section, call-to-action buttons"
        }
        
        keywords = ui_keywords.get(ui_type, "user interface design")
        
        # Извлекаем ключевые элементы из промпта
        # Удаляем markdown разметку и лишние пробелы
        clean_prompt = design_prompt
        
        # Удаляем markdown заголовки (###, ####, и т.д.)
        clean_prompt = re.sub(r'^#{1,6}\s*', '', clean_prompt, flags=re.MULTILINE)
        
        # Удаляем маркеры списков (-, *, •)
        clean_prompt = re.sub(r'^\s*[-*•]\s*', '', clean_prompt, flags=re.MULTILINE)
        
        # Удаляем markdown жирность/курсив (**text**, *text*)
        clean_prompt = re.sub(r'\*\*(.+?)\*\*', r'\1', clean_prompt)
        clean_prompt = re.sub(r'\*(.+?)\*', r'\1', clean_prompt)
        
        # Удаляем ссылки [text](url)
        clean_prompt = re.sub(r'\[(.+?)\]\(.+?\)', r'\1', clean_prompt)
        
        # Разбиваем на строки и берем первые значимые
        lines = [line.strip() for line in clean_prompt.split('\n') if line.strip()]
        
        key_phrases = []
        char_count = 0
        max_chars = 380  # Оставляем запас для keywords
        
        for line in lines[:8]:  # Максимум 8 строк
            # Пропускаем очень короткие строки и номера разделов
            if len(line) < 20 or re.match(r'^\d+\.\s*$', line):
                continue
            
            # Удаляем номера разделов в начале (1., 2., и т.д.)
            line = re.sub(r'^\d+\.\s*', '', line)
            
            # Берем только первую часть длинных строк
            if len(line) > 80:
                line = line[:80]
            
            if char_count + len(line) + 2 <= max_chars:  # +2 для ". "
                key_phrases.append(line)
                char_count += len(line) + 2
            else:
                break
        
        # Если не удалось извлечь фразы, берем первые 380 символов
        if not key_phrases:
            concise_prompt = design_prompt[:380].replace('\n', ' ')
            # Очищаем от markdown
            concise_prompt = re.sub(r'[#*\[\]]', '', concise_prompt)
        else:
            concise_prompt = ', '.join(key_phrases)
        
        # Формируем финальный промпт для генерации изображений
        # Делаем его более визуальным и менее техническим
        enhanced = f"UI design mockup: {concise_prompt}. Style: {keywords}, high quality, detailed, professional design, clean layout, modern aesthetics"
        
        # Обрезаем до 500 символов если нужно
        if len(enhanced) > 500:
            enhanced = enhanced[:497] + "..."
        
        return enhanced

    def batch_generate(
        self,
        prompt: str,
        variations: int = 3,
        aspect_ratio: str = "16:9"
    ) -> list:
        """
        Генерирует несколько вариантов изображений с разными seed.
        
        Args:
            prompt: Текстовый промпт
            variations: Количество вариантов
            aspect_ratio: Соотношение сторон
            
        Returns:
            Список всех сгенерированных путей к изображениям
        """
        all_paths = []
        
        print(f"\n🎨 Генерирую {variations} вариантов...")
        
        for i in range(variations):
            seed = i * 1000  # Разные seed для разнообразия
            print(f"\n--- Вариант {i+1}/{variations} (seed={seed}) ---")
            
            try:
                paths = self.generate_image(
                    prompt=prompt,
                    seed=seed,
                    aspect_ratio=aspect_ratio,
                    num_images=1
                )
                all_paths.extend(paths)
            except Exception as e:
                print(f"   ⚠ Ошибка в варианте {i+1}: {e}")
                continue
        
        print(f"\n✓ Всего сгенерировано: {len(all_paths)} изображений")
        return all_paths
