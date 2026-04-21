"""
CLI-приложение для генерации дизайн-промптов через YandexGPT и Vision API.
Эмулирует работу с мессенджером Max через консольный интерфейс.
"""

import os
import sys
from dotenv import load_dotenv

from yandex_gpt_client import YandexGPTClient
from yandex_vision_client import YandexVisionClient
from yandex_art_client import YandexArtClient
from history_logger import HistoryLogger

# Загружаем переменные окружения
load_dotenv()


def print_header():
    """Выводит заголовок приложения."""
    print("\n" + "=" * 80)
    print("ГЕНЕРАТОР ДИЗАЙН-ПРОМПТОВ ЧЕРЕЗ YANDEX GPT")
    print("=" * 80)
    print("Описание: Помощник для создания ТЗ и промптов для UI/UX дизайна")
    print("Подсказка: Введите 'help' для списка команд\n")


def print_help():
    """Выводит справку по командам."""
    print("\nДОСТУПНЫЕ КОМАНДЫ:")
    print("-" * 80)
    print("new          - Начать новый проект (описание идеи)")
    print("image <path> - Добавить изображение для анализа")
    print("generate     - Сгенерировать UI-макет по текущему промпту")
    print("batch <N>    - Сгенерировать N вариантов макета (2-4)")
    print("history      - Показать историю (последние 5 записей)")
    print("export       - Экспортировать историю в текстовый файл")
    print("clear        - Очистить историю")
    print("quit/exit    - Выход из приложения")
    print("help         - Показать эту справку")
    print("-" * 80 + "\n")


def get_user_input(prompt_text: str = "Вы: ") -> str:
    """
    Получает ввод от пользователя через консоль.
    
    Args:
        prompt_text: Текст приглашения для ввода
        
    Returns:
        Введенная строка
    """
    try:
        return input(prompt_text).strip()
    except (EOFError, KeyboardInterrupt):
        print("\n\nЗавершение работы...")
        sys.exit(0)


def process_new_project(gpt_client: YandexGPTClient, logger: HistoryLogger):
    """
    Обрабатывает создание нового проекта на основе описания пользователя.
    
    Args:
        gpt_client: Клиент YandexGPT
        logger: Логгер истории
    """
    print("\n" + "-" * 80)
    print("ШАГ 1: ОПИСАНИЕ ИДЕИ")
    print("-" * 80)
    print("Опишите вашу идею интерфейса или продукта.")
    print("Пример: 'Мобильное приложение для доставки еды с каталогом ресторанов'\n")
    
    user_description = get_user_input("Ваше описание: ")
    
    if not user_description:
        print("⚠ Описание не может быть пустым")
        return None, None
    
    print("\n⏳ Анализирую описание и формирую ТЗ...")
    
    try:
        # Уточняем требования через GPT
        tz_data = gpt_client.clarify_requirements(user_description)
        
        print("\n" + "=" * 80)
        print("ПРЕДВАРИТЕЛЬНОЕ ТЕХНИЧЕСКОЕ ЗАДАНИЕ")
        print("=" * 80)
        print(tz_data.get("preliminary_tz", "Не удалось сформировать ТЗ"))
        print("=" * 80)
        
        # Показываем уточняющие вопросы, если есть
        questions = tz_data.get("clarifying_questions", [])
        if questions:
            print("\nУТОЧНЯЮЩИЕ ВОПРОСЫ:")
            for i, question in enumerate(questions, 1):
                print(f"{i}. {question}")
            
            print("\nХотите ответить на вопросы для улучшения ТЗ? (да/нет)")
            answer = get_user_input("> ").lower()
            
            if answer in ["да", "yes", "д"]:
                print("\nВведите ваши ответы (можно кратко, через запятую или отдельными строками):")
                responses = []
                for i, question in enumerate(questions, 1):
                    response = get_user_input(f"Ответ на вопрос {i}: ")
                    responses.append(response)
                
                # Добавляем ответы к исходному описанию
                enhanced_description = user_description + "\n\nДополнительная информация:\n"
                for q, r in zip(questions, responses):
                    enhanced_description += f"- {q}: {r}\n"
                
                print("\n⏳ Перегенерирую ТЗ с учетом ваших ответов...")
                tz_data = gpt_client.clarify_requirements(enhanced_description)
                
                print("\n" + "=" * 80)
                print("ОБНОВЛЕННОЕ ТЕХНИЧЕСКОЕ ЗАДАНИЕ")
                print("=" * 80)
                print(tz_data.get("preliminary_tz", "Не удалось сформировать ТЗ"))
                print("=" * 80)
        
        return user_description, tz_data
        
    except Exception as e:
        print(f"\n❌ Ошибка при анализе: {e}")
        return None, None


def process_image_analysis(
    vision_client: YandexVisionClient,
    gpt_client: YandexGPTClient,
    image_path: str
) -> str:
    """
    Обрабатывает анализ изображения.
    
    Args:
        vision_client: Клиент Yandex Vision
        gpt_client: Клиент YandexGPT
        image_path: Путь к изображению
        
    Returns:
        Результат анализа
    """
    if not os.path.exists(image_path):
        print(f"❌ Файл не найден: {image_path}")
        return None
    
    print(f"\n⏳ Анализирую изображение: {image_path}...")
    
    try:
        # Получаем детальный анализ с использованием GPT
        analysis = vision_client.get_detailed_analysis(image_path, gpt_client)
        
        print("\n" + "=" * 80)
        print("АНАЛИЗ ВИЗУАЛЬНОГО СТИЛЯ")
        print("=" * 80)
        print(analysis)
        print("=" * 80)
        
        return analysis
        
    except Exception as e:
        print(f"\n❌ Ошибка при анализе изображения: {e}")
        return None


def generate_final_prompt(
    gpt_client: YandexGPTClient,
    tz_text: str,
    vision_analysis: str = None
) -> str:
    """
    Генерирует финальный промпт для дизайнера.
    
    Args:
        gpt_client: Клиент YandexGPT
        tz_text: Текст ТЗ
        vision_analysis: Анализ изображения (опционально)
        
    Returns:
        Финальный промпт
    """
    print("\n⏳ Формирую финальный промпт для дизайнера...")
    
    try:
        final_prompt = gpt_client.create_final_prompt(tz_text, vision_analysis)
        
        print("\n" + "=" * 80)
        print("ФИНАЛЬНЫЙ ПРОМПТ ДЛЯ ДИЗАЙНЕРА / ГЕНЕРАЦИИ ИЗОБРАЖЕНИЙ")
        print("=" * 80)
        print(final_prompt)
        print("=" * 80)
        
        return final_prompt
        
    except Exception as e:
        print(f"\n❌ Ошибка при генерации промпта: {e}")
        return None


def generate_ui_mockup(
    art_client: YandexArtClient,
    final_prompt: str,
    user_input: str,
    tz_data: dict,
    vision_analysis: str,
    image_path: str,
    logger: HistoryLogger,
    ui_type: str = "mobile_app"
) -> list:
    """
    Генерирует UI-макет на основе финального промпта.
    
    Args:
        art_client: Клиент YandexART
        final_prompt: Финальный дизайн-промпт
        user_input: Исходный ввод пользователя
        tz_data: Данные ТЗ
        vision_analysis: Анализ изображения
        image_path: Путь к референсу
        logger: Логгер истории
        ui_type: Тип интерфейса
        
    Returns:
        Список путей к сгенерированным изображениям
    """
    print("\n" + "-" * 80)
    print("ГЕНЕРАЦИЯ UI-МАКЕТА")
    print("-" * 80)
    print(f"Тип интерфейса: {ui_type}")
    print("Использую финальный промпт для генерации изображения...\n")
    
    try:
        result = art_client.generate_ui_mockup(
            design_prompt=final_prompt,
            ui_type=ui_type
        )
        
        if result["success"]:
            image_paths = result["image_paths"]
            
            # Обновляем запись в истории с путями к изображениям
            logger.add_entry(
                user_input=user_input,
                tz_data=tz_data,
                vision_analysis=vision_analysis,
                image_path=image_path,
                final_prompt=final_prompt,
                generated_images=image_paths
            )
            
            return image_paths
        else:
            print(f"\n❌ Не удалось сгенерировать макет: {result.get('error', 'Неизвестная ошибка')}")
            return []
            
    except Exception as e:
        print(f"\n❌ Ошибка генерации: {e}")
        return []


def collect_feedback_and_improve(
    gpt_client: YandexGPTClient,
    previous_prompt: str,
    user_input: str,
    tz_data: dict,
    vision_analysis: str,
    image_path: str,
    logger: HistoryLogger,
    art_client: YandexArtClient = None
):
    """
    Собирает фидбэк и улучшает промпт.
    
    Args:
        gpt_client: Клиент YandexGPT
        previous_prompt: Предыдущий промпт
        user_input: Исходный ввод пользователя
        tz_data: Данные ТЗ
        vision_analysis: Анализ изображения
        image_path: Путь к изображению
        logger: Логгер истории
    """
    print("\n" + "-" * 80)
    print("ОЦЕНКА РЕЗУЛЬТАТА")
    print("-" * 80)
    print("Как вам результат? Введите ваш фидбэк:")
    print("Примеры: 'нравится цветовая палитра, но хочу более современный стиль'")
    print("         'не нравится, слишком минималистично, нужно больше деталей'")
    print("         'отлично, сохраняем как есть'\n")
    
    feedback = get_user_input("Ваш фидбэк: ")
    
    if feedback and feedback.lower() not in ["нет", "no", "н", "сохранить", "ок"]:
        print("\n⏳ Улучшаю промпт с учетом вашего фидбэка...")
        
        try:
            improved_prompt = gpt_client.process_feedback(feedback, previous_prompt)
            
            print("\n" + "=" * 80)
            print("УЛУЧШЕННЫЙ ПРОМПТ")
            print("=" * 80)
            print(improved_prompt)
            print("=" * 80)
            
            # Сохраняем улучшенную версию
            logger.add_entry(
                user_input=user_input,
                tz_data=tz_data,
                vision_analysis=vision_analysis,
                image_path=image_path,
                final_prompt=improved_prompt,
                feedback=feedback
            )
            
            # Предлагаем сгенерировать изображение
            if art_client:
                print("\nХотите сгенерировать UI-макет по улучшенному промпту? (да/нет)")
                gen_answer = get_user_input("> ").lower()
                if gen_answer in ["да", "yes", "д"]:
                    print("\nВыберите тип интерфейса:")
                    print("1. Мобильное приложение (mobile_app)")
                    print("2. Веб-приложение (web_app)")
                    print("3. Дашборд (dashboard)")
                    print("4. Лендинг (landing)")
                    
                    type_choice = get_user_input("Ваш выбор (1-4): ").strip()
                    ui_types = {
                        "1": "mobile_app",
                        "2": "web_app",
                        "3": "dashboard",
                        "4": "landing"
                    }
                    
                    selected_type = ui_types.get(type_choice, "mobile_app")
                    generate_ui_mockup(
                        art_client, improved_prompt, user_input,
                        tz_data, vision_analysis, image_path, logger, selected_type
                    )
            
            return improved_prompt
            
        except Exception as e:
            print(f"\n❌ Ошибка при улучшении промпта: {e}")
            return previous_prompt
    else:
        print("\n✓ Промпт сохранен без изменений")
        return previous_prompt


def main():
    """Основная функция CLI-приложения."""
    print_header()
    
    # Инициализация клиентов
    try:
        gpt_client = YandexGPTClient()
        vision_client = YandexVisionClient()
        art_client = YandexArtClient()
        logger = HistoryLogger()
    except ValueError as e:
        print(f"❌ Ошибка инициализации: {e}")
        print("\nПроверьте файл .env и убедитесь, что установлены:")
        print("  - YANDEX_API_KEY")
        print("  - YANDEX_FOLDER_ID")
        sys.exit(1)
    
    # Основной цикл приложения
    current_user_input = None
    current_tz_data = None
    current_vision_analysis = None
    current_image_path = None
    current_final_prompt = None
    
    while True:
        command = get_user_input("\nКоманда: ")
        
        if not command:
            continue
        
        command_lower = command.lower()
        
        # Команды управления
        if command_lower in ["quit", "exit", "выход", "q"]:
            print("\nДо свидания! 👋\n")
            break
        
        elif command_lower == "help":
            print_help()
            continue
        
        elif command_lower == "history":
            history = logger.get_history(limit=5)
            if history:
                print("\n" + "=" * 80)
                print("ПОСЛЕДНИЕ ЗАПИСИ ИСТОРИИ")
                print("=" * 80)
                for entry in history:
                    print(f"\n#{entry['id']} | {entry['timestamp'][:19]}")
                    print(f"  Ввод: {entry['user_input'][:60]}...")
                    if entry.get('final_prompt'):
                        print(f"  Промпт: {entry['final_prompt'][:60]}...")
                print("=" * 80)
            else:
                print("\nИстория пуста")
            continue
        
        elif command_lower == "export":
            logger.export_to_text()
            continue
        
        elif command_lower == "clear":
            confirm = get_user_input("Вы уверены? (да/нет): ").lower()
            if confirm in ["да", "yes", "д"]:
                logger.clear_history()
            continue
        
        # Команда для нового проекта
        elif command_lower == "new":
            current_user_input, current_tz_data = process_new_project(gpt_client, logger)
            current_vision_analysis = None
            current_image_path = None
            current_final_prompt = None
            
            if current_user_input and current_tz_data:
                # Автоматически переходим к генерации промпта
                tz_text = current_tz_data.get("preliminary_tz", "")
                current_final_prompt = generate_final_prompt(
                    gpt_client, tz_text, current_vision_analysis
                )
                
                if current_final_prompt:
                    # Сохраняем в историю
                    logger.add_entry(
                        user_input=current_user_input,
                        tz_data=current_tz_data,
                        vision_analysis=current_vision_analysis,
                        image_path=current_image_path,
                        final_prompt=current_final_prompt
                    )
                    
                    # Предлагаем улучшить
                    current_final_prompt = collect_feedback_and_improve(
                        gpt_client, current_final_prompt,
                        current_user_input, current_tz_data,
                        current_vision_analysis, current_image_path, logger, art_client
                    )
        
        # Команда для добавления изображения
        elif command_lower.startswith("image "):
            image_path = command[6:].strip()
            
            if not current_user_input or not current_tz_data:
                print("\n⚠ Сначала создайте новый проект командой 'new'")
                continue
            
            current_vision_analysis = process_image_analysis(
                vision_client, gpt_client, image_path
            )
            
            if current_vision_analysis:
                current_image_path = image_path
                
                # Перегенерируем промпт с учетом изображения
                tz_text = current_tz_data.get("preliminary_tz", "")
                current_final_prompt = generate_final_prompt(
                    gpt_client, tz_text, current_vision_analysis
                )
                
                if current_final_prompt:
                    # Обновляем запись в истории
                    logger.add_entry(
                        user_input=current_user_input,
                        tz_data=current_tz_data,
                        vision_analysis=current_vision_analysis,
                        image_path=current_image_path,
                        final_prompt=current_final_prompt
                    )
                    
                    # Предлагаем улучшить
                    current_final_prompt = collect_feedback_and_improve(
                        gpt_client, current_final_prompt,
                        current_user_input, current_tz_data,
                        current_vision_analysis, current_image_path, logger, art_client
                    )
        
        # Команда для генерации UI-макета
        elif command_lower == "generate":
            if not current_final_prompt:
                print("\n⚠ Сначала создайте проект командой 'new' и получите промпт")
                continue
            
            print("\nВыберите тип интерфейса:")
            print("1. Мобильное приложение (mobile_app)")
            print("2. Веб-приложение (web_app)")
            print("3. Дашборд (dashboard)")
            print("4. Лендинг (landing)")
            
            type_choice = get_user_input("Ваш выбор (1-4): ").strip()
            ui_types = {
                "1": "mobile_app",
                "2": "web_app",
                "3": "dashboard",
                "4": "landing"
            }
            
            selected_type = ui_types.get(type_choice, "mobile_app")
            generate_ui_mockup(
                art_client, current_final_prompt, current_user_input,
                current_tz_data, current_vision_analysis, current_image_path,
                logger, selected_type
            )
        
        # Команда для пакетной генерации вариантов
        elif command_lower.startswith("batch "):
            if not current_final_prompt:
                print("\n⚠ Сначала создайте проект командой 'new' и получите промпт")
                continue
            
            try:
                num_variants = int(command[6:].strip())
                if num_variants < 2 or num_variants > 4:
                    print("\n⚠ Количество вариантов должно быть от 2 до 4")
                    continue
            except ValueError:
                print("\n⚠ Укажите число от 2 до 4")
                continue
            
            print("\n🎨 Генерирую несколько вариантов макета...")
            print(f"   Промпт: {current_final_prompt[:100]}...")
            
            try:
                all_paths = art_client.batch_generate(
                    prompt=current_final_prompt,
                    variations=num_variants,
                    aspect_ratio="16:9"
                )
                
                if all_paths:
                    # Сохраняем в историю
                    logger.add_entry(
                        user_input=current_user_input,
                        tz_data=current_tz_data,
                        vision_analysis=current_vision_analysis,
                        image_path=current_image_path,
                        final_prompt=current_final_prompt,
                        generated_images=all_paths
                    )
                    
                    print(f"\n✓ Сгенерировано {len(all_paths)} вариантов!")
                    print("   Пути к файлам:")
                    for path in all_paths:
                        print(f"   - {path}")
                
            except Exception as e:
                print(f"\n❌ Ошибка пакетной генерации: {e}")
        
        else:
            print("\n⚠ Неизвестная команда. Введите 'help' для справки")


if __name__ == "__main__":
    main()
