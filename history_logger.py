"""
Модуль для логирования и сохранения истории взаимодействий.
"""

import json
import os
from datetime import datetime
from typing import List, Dict


class HistoryLogger:
    """Класс для логирования истории генерации промптов."""

    def __init__(self, history_file: str = "history.json"):
        self.history_file = history_file
        self.history = self._load_history()

    def _load_history(self) -> List[Dict]:
        """
        Загружает историю из файла.
        
        Returns:
            Список записей истории
        """
        if os.path.exists(self.history_file):
            try:
                with open(self.history_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except (json.JSONDecodeError, IOError):
                print(f"Предупреждение: не удалось загрузить {self.history_file}, создаем новый файл")
                return []
        return []

    def _save_history(self):
        """Сохраняет историю в файл."""
        try:
            with open(self.history_file, 'w', encoding='utf-8') as f:
                json.dump(self.history, f, ensure_ascii=False, indent=2)
        except IOError as e:
            print(f"Ошибка при сохранении истории: {e}")

    def add_entry(
        self,
        user_input: str,
        tz_data: dict,
        vision_analysis: str = None,
        image_path: str = None,
        final_prompt: str = None,
        feedback: str = None,
        generated_images: list = None
    ):
        """
        Добавляет новую запись в историю.
        
        Args:
            user_input: Исходный ввод пользователя
            tz_data: Данные ТЗ от GPT
            vision_analysis: Анализ изображения (опционально)
            image_path: Путь к изображению (опционально)
            final_prompt: Финальный промпт
            feedback: Фидбэк пользователя (опционально)
        """
        entry = {
            "id": len(self.history) + 1,
            "timestamp": datetime.now().isoformat(),
            "user_input": user_input,
            "tz": {
                "preliminary_tz": tz_data.get("preliminary_tz", ""),
                "clarifying_questions": tz_data.get("clarifying_questions", []),
                "confidence_level": tz_data.get("confidence_level", "medium")
            },
            "vision_analysis": vision_analysis,
            "image_path": image_path,
            "final_prompt": final_prompt,
            "feedback": feedback,
            "generated_images": generated_images or [],
            "iteration": 1
        }

        # Если есть фидбэк, это итерация улучшения
        if feedback:
            # Находим предыдущую запись для этого же ввода
            for prev_entry in reversed(self.history):
                if prev_entry["user_input"] == user_input:
                    entry["iteration"] = prev_entry.get("iteration", 1) + 1
                    break

        self.history.append(entry)
        self._save_history()
        print(f"\n✓ Запись #{entry['id']} сохранена в {self.history_file}")

    def get_history(self, limit: int = None) -> List[Dict]:
        """
        Возвращает историю взаимодействий.
        
        Args:
            limit: Ограничение количества записей
            
        Returns:
            Список записей истории
        """
        if limit:
            return self.history[-limit:]
        return self.history

    def get_entry_by_id(self, entry_id: int) -> Dict:
        """
        Возвращает конкретную запись по ID.
        
        Args:
            entry_id: ID записи
            
        Returns:
            Запись истории или None
        """
        for entry in self.history:
            if entry["id"] == entry_id:
                return entry
        return None

    def clear_history(self):
        """Очищает всю историю."""
        self.history = []
        self._save_history()
        print("История очищена")

    def export_to_text(self, output_file: str = "history_export.txt"):
        """
        Экспортирует историю в текстовый файл для удобного чтения.
        
        Args:
            output_file: Имя выходного файла
        """
        try:
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write("=" * 80 + "\n")
                f.write("ИСТОРИЯ ГЕНЕРАЦИИ ПРОМПТОВ\n")
                f.write("=" * 80 + "\n\n")

                for entry in self.history:
                    f.write(f"Запись #{entry['id']} | {entry['timestamp']}\n")
                    f.write("-" * 80 + "\n")
                    f.write(f"Ввод пользователя:\n{entry['user_input']}\n\n")
                    
                    if entry.get('image_path'):
                        f.write(f"Изображение: {entry['image_path']}\n\n")
                    
                    f.write(f"Техническое задание:\n{entry['tz']['preliminary_tz']}\n\n")
                    
                    if entry.get('vision_analysis'):
                        f.write(f"Анализ изображения:\n{entry['vision_analysis']}\n\n")
                    
                    if entry.get('final_prompt'):
                        f.write(f"Финальный промпт:\n{entry['final_prompt']}\n\n")
                    
                    if entry.get('feedback'):
                        f.write(f"Фидбэк: {entry['feedback']}\n\n")
                    
                    if entry.get('generated_images'):
                        f.write(f"Сгенерированные изображения:\n")
                        for img_path in entry['generated_images']:
                            f.write(f"  - {img_path}\n")
                        f.write("\n")
                    
                    f.write("=" * 80 + "\n\n")

            print(f"История экспортирована в {output_file}")
            
        except IOError as e:
            print(f"Ошибка при экспорте истории: {e}")
