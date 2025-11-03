import os
import sys
import telebot
from telebot import types
import json
import logging
from datetime import datetime
import threading
import time


# ===== АВТОМАТИЧЕСКОЕ СОЗДАНИЕ ФАЙЛОВ =====
def setup_project():
    """Создает необходимые файлы при первом запуске"""

    # Создаем .gitignore если не существует
    if not os.path.exists('.gitignore'):
        gitignore_content = """# Environment variables
.env
*.env

# Python
__pycache__/
*.pyc
*.pyo
*.pyd
.Python
pip-log.txt

# Data files
data.json
backups/
*.log

# IDE
.vscode/
.idea/
*.swp
*.swo
"""
        with open('.gitignore', 'w', encoding='utf-8') as f:
            f.write(gitignore_content)
        print("✅ Создан .gitignore")

    # Создаем .env если не существует
    if not os.path.exists('.env'):
        env_content = """# Токен бота от @BotFather
BOT_TOKEN=your_bot_token_here

# Пароль для регистрации учителей
ADMIN_PASSWORD=school123

# Настройки
MAX_POINTS_PER_ACTION=100
"""
        with open('.env', 'w', encoding='utf-8') as f:
            f.write(env_content)
        print("✅ Создан .env файл")
        print("⚠️  ЗАМЕНИ 'your_bot_token_here' на настоящий токен бота!")

    # Создаем requirements.txt если не существует
    if not os.path.exists('requirements.txt'):
        requirements_content = """pyTelegramBotAPI==4.29.1
requests==2.32.5
"""
        with open('requirements.txt', 'w', encoding='utf-8') as f:
            f.write(requirements_content)
        print("✅ Создан requirements.txt")

    # Создаем папку для бэкапов
    if not os.path.exists('backups'):
        os.makedirs('backups')
        print("✅ Создана папка backups")


# Запускаем настройку проекта
setup_project()


# ===== ПРОСТАЯ ЗАГРУЗКА .env БЕЗ DOTENV =====
def load_env():
    """Простая загрузка переменных из .env"""
    env_vars = {}
    if os.path.exists('.env'):
        with open('.env', 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    key, value = line.split('=', 1)
                    env_vars[key.strip()] = value.strip()
    return env_vars


env_vars = load_env()


class Config:
    BOT_TOKEN = env_vars.get('BOT_TOKEN', 'your_bot_token_here')
    ADMIN_PASSWORD = env_vars.get('ADMIN_PASSWORD', 'school123')
    DATA_FILE = 'data.json'
    BACKUP_DIR = 'backups'

    @classmethod
    def validate_config(cls):
        if not cls.BOT_TOKEN or cls.BOT_TOKEN == 'your_bot_token_here':
            print("\n❌ ОШИБКА: Токен бота не установлен!")
            print("1. Открой файл .env")
            print("2. Замени 'your_bot_token_here' на настоящий токен")
            print("3. Перезапусти бота")
            print("\nКак получить токен:")
            print("1. Напиши @BotFather в Telegram")
            print("2. Команда /newbot")
            print("3. Выбери имя для бота")
            print("4. Скопируй полученный токен")
            sys.exit(1)


# Проверяем конфигурацию
Config.validate_config()

# Создаем бота
bot = telebot.TeleBot(Config.BOT_TOKEN)

# ===== НАСТРОЙКА ЛОГГИРОВАНИЯ =====
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('bot.log', encoding='utf-8')
    ]
)
logger = logging.getLogger(__name__)


# ===== КЛАСС ДЛЯ РАБОТЫ С ДАННЫМИ =====
class DataManager:
    def __init__(self):
        self.data = self.load_data()
        self.create_backup_dir()

    def create_backup_dir(self):
        """Создает папку для бэкапов"""
        if not os.path.exists(Config.BACKUP_DIR):
            os.makedirs(Config.BACKUP_DIR)

    def load_data(self):
        """Загружает данные из файла"""
        try:
            if os.path.exists(Config.DATA_FILE):
                with open(Config.DATA_FILE, 'r', encoding='utf-8') as f:
                    loaded_data = json.load(f)

                    # Проверяем и восстанавливаем структуру данных
                    return self.validate_data_structure(loaded_data)

        except Exception as e:
            logger.error(f"Ошибка загрузки данных: {e}")

        # Возвращаем структуру по умолчанию
        return self.get_default_data()

    def validate_data_structure(self, data):
        """Проверяет и восстанавливает структуру данных"""
        default_data = self.get_default_data()

        # Проверяем наличие всех необходимых ключей
        for key in default_data.keys():
            if key not in data:
                data[key] = default_data[key]
                logger.info(f"Восстановлен ключ: {key}")

        # Проверяем настройки
        if "settings" not in data:
            data["settings"] = default_data["settings"]
        else:
            # Проверяем настройки внутри
            for setting_key in default_data["settings"].keys():
                if setting_key not in data["settings"]:
                    data["settings"][setting_key] = default_data["settings"][setting_key]

        return data

    def get_default_data(self):
        """Возвращает структуру данных по умолчанию"""
        return {
            "teachers": {},
            "groups": {},
            "students": {},
            "settings": {
                "admin_password": Config.ADMIN_PASSWORD,
                "max_points_per_action": 100
            }
        }

    def save_data(self):
        """Сохраняет данные с созданием бэкапа"""
        try:
            # Создаем бэкап если файл существует
            if os.path.exists(Config.DATA_FILE):
                backup_name = f"{Config.BACKUP_DIR}/backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
                import shutil
                shutil.copy2(Config.DATA_FILE, backup_name)

            # Сохраняем новые данные
            with open(Config.DATA_FILE, 'w', encoding='utf-8') as f:
                json.dump(self.data, f, ensure_ascii=False, indent=2)

            # Удаляем старые бэкапы (оставляем последние 5)
            self.cleanup_old_backups()
            return True

        except Exception as e:
            logger.error(f"Ошибка сохранения данных: {e}")
            return False

    def cleanup_old_backups(self):
        """Удаляет старые бэкапы, оставляя только последние 5"""
        try:
            backups = []
            for file in os.listdir(Config.BACKUP_DIR):
                if file.startswith('backup_') and file.endswith('.json'):
                    file_path = os.path.join(Config.BACKUP_DIR, file)
                    backups.append((file_path, os.path.getctime(file_path)))

            # Сортируем по дате создания (старые в начале)
            backups.sort(key=lambda x: x[1])

            # Удаляем старые, оставляем 5 последних
            if len(backups) > 5:
                for i in range(len(backups) - 5):
                    os.remove(backups[i][0])
                    logger.info(f"Удален старый бэкап: {backups[i][0]}")

        except Exception as e:
            logger.error(f"Ошибка очистки бэкапов: {e}")

    def get_teachers(self):
        return self.data.get("teachers", {})

    def get_groups(self):
        return self.data.get("groups", {})

    def get_students(self):
        return self.data.get("students", {})

    def get_settings(self):
        return self.data.get("settings", {
            "admin_password": Config.ADMIN_PASSWORD,
            "max_points_per_action": 100
        })


# Создаем менеджер данных
data_manager = DataManager()
teachers = data_manager.get_teachers()
groups = data_manager.get_groups()
students_data = data_manager.get_students()
settings = data_manager.get_settings()


# ===== ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ =====
def save_data():
    """Безопасное сохранение данных"""
    return data_manager.save_data()


def is_teacher(user_id):
    return str(user_id) in teachers


def is_student(user_id):
    return str(user_id) in students_data


def get_teacher_groups(teacher_id):
    return [group for group, info in groups.items() if info.get("teacher_id") == str(teacher_id)]


def get_student_groups(student_id):
    student_groups = []
    student_name = students_data.get(str(student_id), {}).get("name")
    if student_name:
        for group_name, group_info in groups.items():
            if student_name in group_info.get("students", {}):
                student_groups.append(group_name)
    return student_groups


def get_user_role(user_id):
    """Возвращает роль пользователя"""
    user_id = str(user_id)
    if user_id in teachers:
        return "teacher"
    elif user_id in students_data:
        return "student"
    else:
        return "guest"


# ===== СИСТЕМА АВТОСОХРАНЕНИЯ =====
class AutoSaver:
    def __init__(self, interval=300):  # 5 минут
        self.interval = interval
        self.timer = None
        self.is_running = False

    def start(self):
        """Запускает автосохранение"""
        self.is_running = True
        self._schedule_save()

    def stop(self):
        """Останавливает автосохранение"""
        self.is_running = False
        if self.timer:
            self.timer.cancel()

    def _schedule_save(self):
        """Планирует следующее сохранение"""
        if self.is_running:
            self.timer = threading.Timer(self.interval, self._save_data)
            self.timer.start()

    def _save_data(self):
        """Выполняет автосохранение"""
        try:
            if save_data():
                logger.info("✅ Данные автосохранены")
            else:
                logger.error("❌ Ошибка автосохранения")
        except Exception as e:
            logger.error(f"❌ Ошибка в автосохранении: {e}")
        finally:
            self._schedule_save()


# Запускаем автосохранение
auto_saver = AutoSaver()


# ===== КОМАНДЫ БОТА =====
@bot.message_handler(commands=['start'])
def start(message):
    """Обработчик команды /start"""
    try:
        user_id = message.from_user.id
        role = get_user_role(user_id)

        welcome_text = """
👋 *Добро пожаловать в PointsMaster!*
📊 Система учета баллов для учебных заведений

✨ *Возможности:*
• Учителя: создание групп, начисление баллов
• Ученики: отслеживание своих баллов, рейтинг в группе
• Автоматическая статистика и топы
        """

        if role == "teacher":
            show_teacher_main_menu(message)
        elif role == "student":
            show_student_main_menu(message)
        else:
            show_guest_menu(message)

    except Exception as e:
        logger.error(f"Ошибка в start: {e}")
        bot.send_message(message.chat.id, "❌ Произошла ошибка. Попробуйте позже.")


@bot.message_handler(commands=['help'])
def help_command(message):
    """Показывает справку"""
    help_text = """
🎓 *Команды бота:*

👋 *Основные:*
/start - Главное меню
/help - Эта справка
/mystats - Мои баллы (для учеников)
/top - Топ группы (для учеников)

👨‍🏫 *Для учителей:*
/register - Регистрация учителя
/groups - Мои группы
/stats - Статистика

🎓 *Для учеников:*
/register - Регистрация ученика

📊 *Быстрые команды:*
Просто используйте кнопки меню для быстрого доступа к функциям!
        """
    bot.send_message(message.chat.id, help_text, parse_mode='Markdown')


@bot.message_handler(commands=['mystats'])
def mystats_command(message):
    """Показывает статистику ученика"""
    try:
        show_my_points(message)
    except Exception as e:
        logger.error(f"Ошибка в mystats: {e}")
        bot.send_message(message.chat.id, "❌ Ошибка загрузки статистики")


@bot.message_handler(commands=['top'])
def top_command(message):
    """Показывает топ группы"""
    try:
        show_group_top(message)
    except Exception as e:
        logger.error(f"Ошибка в top: {e}")
        bot.send_message(message.chat.id, "❌ Ошибка загрузки топа")


@bot.message_handler(commands=['register'])
def register_command(message):
    """Регистрация пользователя"""
    try:
        user_id = message.from_user.id

        if is_teacher(user_id):
            bot.send_message(message.chat.id, "✅ Вы уже зарегистрированы как учитель!")
            show_teacher_main_menu(message)
            return

        if is_student(user_id):
            bot.send_message(message.chat.id, "✅ Вы уже зарегистрированы как ученик!")
            show_student_main_menu(message)
            return

        msg = bot.send_message(message.chat.id,
                               "👋 Вы учитель или ученик?\n\n"
                               "🔐 *Для регистрации учителя введите пароль:*",
                               parse_mode='Markdown')
        bot.register_next_step_handler(msg, process_registration_choice)

    except Exception as e:
        logger.error(f"Ошибка в register: {e}")
        bot.send_message(message.chat.id, "❌ Ошибка регистрации")


def process_registration_choice(message):
    """Обрабатывает выбор регистрации"""
    try:
        if message.text == settings.get("admin_password", Config.ADMIN_PASSWORD):
            # Регистрация учителя
            register_teacher(message)
        else:
            # Регистрация ученика
            register_student(message)
    except Exception as e:
        logger.error(f"Ошибка в process_registration_choice: {e}")


# ===== РЕГИСТРАЦИЯ УЧИТЕЛЯ =====
def register_teacher(message):
    """Регистрирует учителя"""
    try:
        user_id = str(message.from_user.id)

        teachers[user_id] = {
            "name": message.from_user.first_name,
            "username": message.from_user.username,
            "registered_date": datetime.now().isoformat(),
            "telegram_id": user_id
        }

        if save_data():
            bot.send_message(message.chat.id,
                             f"✅ *Регистрация успешна!*\n\n"
                             f"👨‍🏫 Добро пожаловать, {message.from_user.first_name}!\n"
                             f"Теперь вы можете создавать группы и управлять баллами учеников.",
                             parse_mode='Markdown')
            show_teacher_main_menu(message)
        else:
            bot.send_message(message.chat.id, "❌ Ошибка сохранения данных")

    except Exception as e:
        logger.error(f"Ошибка в register_teacher: {e}")
        bot.send_message(message.chat.id, "❌ Ошибка регистрации")


# ===== РЕГИСТРАЦИЯ УЧЕНИКА =====
def register_student(message):
    """Начинает регистрацию ученика"""
    try:
        msg = bot.send_message(message.chat.id,
                               "🎓 *Регистрация ученика*\n\n"
                               "Введите ваше полное имя (Фамилия Имя):",
                               parse_mode='Markdown')
        bot.register_next_step_handler(msg, process_student_name)
    except Exception as e:
        logger.error(f"Ошибка в register_student: {e}")


def process_student_name(message):
    """Обрабатывает имя ученика"""
    try:
        student_name = message.text.strip()
        user_id = str(message.from_user.id)

        # Проверяем, есть ли уже ученик с таким именем
        for student_id, student_info in students_data.items():
            if student_info.get("name", "").lower() == student_name.lower():
                bot.send_message(message.chat.id,
                                 "❌ Ученик с таким именем уже зарегистрирован!\n"
                                 "Пожалуйста, используйте уникальное имя.")
                return

        # Регистрируем ученика
        students_data[user_id] = {
            "name": student_name,
            "username": message.from_user.username,
            "registered_date": datetime.now().isoformat(),
            "telegram_id": user_id
        }

        if save_data():
            bot.send_message(message.chat.id,
                             f"✅ *Регистрация успешна!*\n\n"
                             f"🎓 Добро пожаловать, {student_name}!\n"
                             f"Теперь учитель может добавить вас в группу.",
                             parse_mode='Markdown')
            show_student_main_menu(message)
        else:
            bot.send_message(message.chat.id, "❌ Ошибка сохранения данных")

    except Exception as e:
        logger.error(f"Ошибка в process_student_name: {e}")
        bot.send_message(message.chat.id, "❌ Ошибка регистрации")


# ===== ГЛАВНЫЕ МЕНЮ =====
def show_guest_menu(message):
    """Показывает меню для гостя"""
    try:
        markup = types.InlineKeyboardMarkup(row_width=2)
        btn_teacher = types.InlineKeyboardButton('👨‍🏫 Я учитель', callback_data='register_teacher')
        btn_student = types.InlineKeyboardButton('🎓 Я ученик', callback_data='register_student')
        markup.add(btn_teacher, btn_student)

        bot.send_message(message.chat.id,
                         "👋 *Добро пожаловать!*\n\n"
                         "Вы учитель или ученик?",
                         reply_markup=markup,
                         parse_mode='Markdown')
    except Exception as e:
        logger.error(f"Ошибка в show_guest_menu: {e}")


def show_teacher_main_menu(message):
    """Показывает главное меню учителя"""
    try:
        markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
        btn1 = types.KeyboardButton('📚 Мои группы')
        btn2 = types.KeyboardButton('➕ Создать группу')
        btn3 = types.KeyboardButton('👥 Управление студентами')
        btn4 = types.KeyboardButton('📊 Статистика')
        btn5 = types.KeyboardButton('❓ Помощь')
        markup.add(btn1, btn2, btn3, btn4, btn5)

        teacher_name = teachers.get(str(message.from_user.id), {}).get("name", "Учитель")
        bot.send_message(message.chat.id,
                         f"👨‍🏫 *Панель учителя*\n"
                         f"Привет, {teacher_name}!\n\n"
                         f"Выберите действие:",
                         reply_markup=markup,
                         parse_mode='Markdown')
    except Exception as e:
        logger.error(f"Ошибка в show_teacher_main_menu: {e}")


def show_student_main_menu(message):
    """Показывает главное меню ученика"""
    try:
        user_id = str(message.from_user.id)
        student_name = students_data.get(user_id, {}).get("name", "Ученик")

        markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
        btn1 = types.KeyboardButton('📊 Мои баллы')
        btn2 = types.KeyboardButton('🏆 Топ группы')
        btn3 = types.KeyboardButton('📚 Мои группы')
        btn4 = types.KeyboardButton('❓ Помощь')
        markup.add(btn1, btn2, btn3, btn4)

        bot.send_message(message.chat.id,
                         f"🎓 *Панель ученика*\n"
                         f"Привет, {student_name}!\n\n"
                         f"Выберите действие:",
                         reply_markup=markup,
                         parse_mode='Markdown')
    except Exception as e:
        logger.error(f"Ошибка в show_student_main_menu: {e}")


# ===== ФУНКЦИИ УЧЕНИКА =====
@bot.message_handler(func=lambda message: message.text == '📊 Мои баллы')
def show_my_points(message):
    """Показывает баллы ученика"""
    try:
        user_id = str(message.from_user.id)

        if not is_student(user_id):
            bot.send_message(message.chat.id, "❌ Сначала зарегистрируйтесь как ученик")
            return

        student_name = students_data[user_id]["name"]
        student_groups = get_student_groups(user_id)

        if not student_groups:
            bot.send_message(message.chat.id,
                             "📭 Вы не состоите ни в одной группе\n\n"
                             "Обратитесь к учителю для добавления в группу.")
            return

        points_info = []
        total_points = 0

        for group_name in student_groups:
            points = groups[group_name].get("students", {}).get(student_name, 0)
            points_info.append(f"• *{group_name}*: {points} баллов")
            total_points += points

        response = (f"📊 *Ваши баллы:*\n\n"
                    + "\n".join(points_info)
                    + f"\n\n💰 *Всего: {total_points} баллов*")

        bot.send_message(message.chat.id, response, parse_mode='Markdown')

    except Exception as e:
        logger.error(f"Ошибка в show_my_points: {e}")
        bot.send_message(message.chat.id, "❌ Ошибка загрузки баллов")


@bot.message_handler(func=lambda message: message.text == '🏆 Топ группы')
def show_group_top(message):
    """Показывает топ группы ученика"""
    try:
        user_id = str(message.from_user.id)

        if not is_student(user_id):
            bot.send_message(message.chat.id, "❌ Сначала зарегистрируйтесь как ученик")
            return

        student_groups = get_student_groups(user_id)

        if not student_groups:
            bot.send_message(message.chat.id, "📭 Вы не состоите в группах")
            return

        if len(student_groups) == 1:
            group_name = student_groups[0]
            show_single_group_top(message.chat.id, group_name)
        else:
            markup = types.InlineKeyboardMarkup()
            for group_name in student_groups:
                btn = types.InlineKeyboardButton(f"🎓 {group_name}",
                                                 callback_data=f"student_top_{group_name}")
                markup.add(btn)

            bot.send_message(message.chat.id,
                             "🎯 Выберите группу для просмотра топа:",
                             reply_markup=markup)
    except Exception as e:
        logger.error(f"Ошибка в show_group_top: {e}")
        bot.send_message(message.chat.id, "❌ Ошибка загрузки топа")


def show_single_group_top(chat_id, group_name):
    """Показывает топ одной группы"""
    try:
        if group_name not in groups:
            bot.send_message(chat_id, "❌ Группа не найдена")
            return

        group_students = groups[group_name].get("students", {})
        if not group_students:
            bot.send_message(chat_id, "📭 В группе пока нет студентов")
            return

        sorted_students = sorted(group_students.items(),
                                 key=lambda x: x[1], reverse=True)

        top_list = []
        for i, (name, points) in enumerate(sorted_students):
            medal = ""
            if i == 0:
                medal = "🥇"
            elif i == 1:
                medal = "🥈"
            elif i == 2:
                medal = "🥉"
            else:
                medal = "🔸"

            top_list.append(f"{medal} {i + 1}. {name}: *{points}* баллов")

        response = f"🏆 *Топ группы {group_name}:*\n\n" + "\n".join(top_list)
        bot.send_message(chat_id, response, parse_mode='Markdown')

    except Exception as e:
        logger.error(f"Ошибка в show_single_group_top: {e}")


@bot.message_handler(func=lambda message: message.text == '📚 Мои группы')
def show_my_groups_student(message):
    """Показывает группы ученика"""
    try:
        user_id = str(message.from_user.id)

        if not is_student(user_id):
            bot.send_message(message.chat.id, "❌ Сначала зарегистрируйтесь как ученик")
            return

        student_groups = get_student_groups(user_id)

        if not student_groups:
            bot.send_message(message.chat.id,
                             "📭 Вы не состоите в группах\n\n"
                             "Обратитесь к учителю для добавления в группу.")
            return

        groups_list = "\n".join([f"• *{group}*" for group in student_groups])
        bot.send_message(message.chat.id,
                         f"📚 *Ваши группы:*\n\n{groups_list}",
                         parse_mode='Markdown')
    except Exception as e:
        logger.error(f"Ошибка в show_my_groups_student: {e}")


# ===== ФУНКЦИИ УЧИТЕЛЯ =====
@bot.message_handler(func=lambda message: message.text == '📚 Мои группы')
def show_my_groups(message):
    """Показывает группы учителя"""
    try:
        teacher_groups = get_teacher_groups(message.from_user.id)

        if not teacher_groups:
            bot.send_message(message.chat.id,
                             "📭 У вас пока нет групп\n\n"
                             "Создайте первую группу с помощью кнопки '➕ Создать группу'")
            return

        markup = types.InlineKeyboardMarkup()
        for group_name in teacher_groups:
            students_count = len(groups[group_name].get("students", {}))
            btn = types.InlineKeyboardButton(
                f"🎓 {group_name} ({students_count} чел.)",
                callback_data=f"group_{group_name}"
            )
            markup.add(btn)

        bot.send_message(message.chat.id,
                         f"📚 *Ваши группы ({len(teacher_groups)}):*",
                         reply_markup=markup,
                         parse_mode='Markdown')
    except Exception as e:
        logger.error(f"Ошибка в show_my_groups: {e}")


@bot.message_handler(func=lambda message: message.text == '➕ Создать группу')
def create_group(message):
    """Создание новой группы"""
    try:
        msg = bot.send_message(message.chat.id,
                               "🎯 *Создание новой группы*\n\n"
                               "Введите название группы:",
                               parse_mode='Markdown')
        bot.register_next_step_handler(msg, process_group_name)
    except Exception as e:
        logger.error(f"Ошибка в create_group: {e}")


def process_group_name(message):
    """Обрабатывает название группы"""
    try:
        group_name = message.text.strip()

        if not group_name:
            bot.send_message(message.chat.id, "❌ Название группы не может быть пустым")
            return

        if group_name in groups:
            bot.send_message(message.chat.id, "❌ Группа с таким названием уже существует")
            return

        groups[group_name] = {
            "teacher_id": str(message.from_user.id),
            "students": {},
            "created_date": datetime.now().isoformat()
        }

        if save_data():
            bot.send_message(message.chat.id,
                             f"✅ Группа *{group_name}* успешно создана!",
                             parse_mode='Markdown')
        else:
            bot.send_message(message.chat.id, "❌ Ошибка сохранения данных")

    except Exception as e:
        logger.error(f"Ошибка в process_group_name: {e}")
        bot.send_message(message.chat.id, "❌ Ошибка создания группы")


@bot.message_handler(func=lambda message: message.text == '👥 Управление студентами')
def manage_students(message):
    """Управление студентами"""
    try:
        teacher_groups = get_teacher_groups(message.from_user.id)

        if not teacher_groups:
            bot.send_message(message.chat.id, "📭 Сначала создайте группу")
            return

        markup = types.InlineKeyboardMarkup()
        for group_name in teacher_groups:
            btn = types.InlineKeyboardButton(f"👥 {group_name}",
                                             callback_data=f"manage_{group_name}")
            markup.add(btn)

        bot.send_message(message.chat.id,
                         "🎯 Выберите группу для управления студентами:",
                         reply_markup=markup)
    except Exception as e:
        logger.error(f"Ошибка в manage_students: {e}")


@bot.message_handler(func=lambda message: message.text == '📊 Статистика')
def show_teacher_stats(message):
    """Показывает статистику учителя"""
    try:
        teacher_groups = get_teacher_groups(message.from_user.id)

        if not teacher_groups:
            bot.send_message(message.chat.id, "📭 У вас нет групп")
            return

        stats_text = "📊 *Статистика по вашим группам:*\n\n"

        for group_name in teacher_groups:
            group_data = groups[group_name].get("students", {})
            total_students = len(group_data)
            total_points = sum(group_data.values())
            avg_points = total_points / total_students if total_students > 0 else 0

            stats_text += f"🎓 *{group_name}:*\n"
            stats_text += f"• 👥 Студентов: {total_students}\n"
            stats_text += f"• 💰 Всего баллов: {total_points}\n"
            stats_text += f"• 📈 Средний балл: {avg_points:.1f}\n\n"

        bot.send_message(message.chat.id, stats_text, parse_mode='Markdown')
    except Exception as e:
        logger.error(f"Ошибка в show_teacher_stats: {e}")


@bot.message_handler(func=lambda message: message.text == '❓ Помощь')
def help_button(message):
    """Показывает справку"""
    help_command(message)


# ===== CALLBACK ОБРАБОТЧИКИ =====
@bot.callback_query_handler(func=lambda call: True)
def callback_handler(call):
    """Обрабатывает все callback запросы"""
    try:
        if call.data == 'register_teacher':
            msg = bot.send_message(call.message.chat.id,
                                   "🔐 *Регистрация учителя*\n\n"
                                   "Введите пароль:",
                                   parse_mode='Markdown')
            bot.register_next_step_handler(msg, process_teacher_password)

        elif call.data == 'register_student':
            register_student(call.message)

        elif call.data.startswith('student_top_'):
            group_name = call.data[12:]
            show_single_group_top(call.message.chat.id, group_name)

        elif call.data.startswith('manage_'):
            group_name = call.data[7:]
            manage_group_students(call)

        elif call.data.startswith('addstudent_'):
            group_name = call.data[11:]
            add_student_to_group(call)

        elif call.data.startswith('selectstudent_'):
            select_student_for_group(call)

        elif call.data.startswith('editpoints_'):
            edit_points(call)

        elif call.data.startswith('student_'):
            student_actions(call)

        elif call.data.startswith('addpoints_'):
            add_points_to_student(call)

        elif call.data.startswith('removepoints_'):
            remove_points_from_student(call)

        elif call.data.startswith('resetstudent_'):
            reset_student_points(call)

        elif call.data.startswith('deletestudent_'):
            delete_student_from_group(call)

        bot.answer_callback_query(call.id)

    except Exception as e:
        logger.error(f"Ошибка в callback_handler: {e}")
        bot.answer_callback_query(call.id, "❌ Произошла ошибка")


def process_teacher_password(message):
    """Обрабатывает пароль учителя"""
    try:
        if message.text == settings.get("admin_password", Config.ADMIN_PASSWORD):
            register_teacher(message)
        else:
            bot.send_message(message.chat.id, "❌ Неверный пароль!")
    except Exception as e:
        logger.error(f"Ошибка в process_teacher_password: {e}")


def manage_group_students(call):
    """Управление студентами группы"""
    try:
        group_name = call.data[7:]

        markup = types.InlineKeyboardMarkup(row_width=2)
        btn1 = types.InlineKeyboardButton('➕ Добавить студента',
                                          callback_data=f"addstudent_{group_name}")
        btn2 = types.InlineKeyboardButton('🎯 Изменить баллы',
                                          callback_data=f"editpoints_{group_name}")
        markup.add(btn1, btn2)

        students = groups[group_name].get("students", {})
        students_list = "\n".join([f"• {name}: {points} баллов" for name, points in students.items()])

        if not students_list:
            students_list = "📭 В группе пока нет студентов"

        bot.edit_message_text(
            f"🎓 *Группа: {group_name}*\n\n{students_list}",
            call.message.chat.id,
            call.message.message_id,
            reply_markup=markup,
            parse_mode='Markdown'
        )
    except Exception as e:
        logger.error(f"Ошибка в manage_group_students: {e}")


def add_student_to_group(call):
    """Добавление студента в группу"""
    try:
        group_name = call.data[11:]

        registered_students = []
        for student_id, student_info in students_data.items():
            if student_info.get("name") not in groups[group_name].get("students", {}):
                registered_students.append(student_info.get("name"))

        if not registered_students:
            bot.send_message(call.message.chat.id,
                             "📭 Нет зарегистрированных учеников для добавления")
            return

        markup = types.InlineKeyboardMarkup()
        for student_name in registered_students:
            btn = types.InlineKeyboardButton(
                f"🎓 {student_name}",
                callback_data=f"selectstudent_{group_name}_{student_name}"
            )
            markup.add(btn)

        bot.send_message(call.message.chat.id,
                         f"👥 Выберите ученика для добавления в группу *{group_name}*:",
                         reply_markup=markup,
                         parse_mode='Markdown')
    except Exception as e:
        logger.error(f"Ошибка в add_student_to_group: {e}")


def select_student_for_group(call):
    """Выбор студента для добавления"""
    try:
        _, group_name, student_name = call.data.split('_', 2)

        if "students" not in groups[group_name]:
            groups[group_name]["students"] = {}

        groups[group_name]["students"][student_name] = 0

        if save_data():
            bot.send_message(call.message.chat.id,
                             f"✅ Ученик *{student_name}* добавлен в группу *{group_name}*!",
                             parse_mode='Markdown')
        else:
            bot.send_message(call.message.chat.id, "❌ Ошибка сохранения данных")

    except Exception as e:
        logger.error(f"Ошибка в select_student_for_group: {e}")


def edit_points(call):
    """Редактирование баллов студента"""
    try:
        group_name = call.data[11:]

        markup = types.InlineKeyboardMarkup()
        for student_name in groups[group_name].get("students", {}):
            current_points = groups[group_name]["students"][student_name]
            btn = types.InlineKeyboardButton(
                f"⭐ {student_name} ({current_points} баллов)",
                callback_data=f"student_{group_name}_{student_name}"
            )
            markup.add(btn)

        bot.edit_message_text(
            f"🎯 Выберите студента для изменения баллов в группе *{group_name}*:",
            call.message.chat.id,
            call.message.message_id,
            reply_markup=markup,
            parse_mode='Markdown'
        )
    except Exception as e:
        logger.error(f"Ошибка в edit_points: {e}")


def student_actions(call):
    """Действия со студентом"""
    try:
        _, group_name, student_name = call.data.split('_', 2)

        markup = types.InlineKeyboardMarkup(row_width=2)
        btn1 = types.InlineKeyboardButton('➕ Добавить баллы',
                                          callback_data=f"addpoints_{group_name}_{student_name}")
        btn2 = types.InlineKeyboardButton('➖ Убрать баллы',
                                          callback_data=f"removepoints_{group_name}_{student_name}")
        btn3 = types.InlineKeyboardButton('🔄 Обнулить',
                                          callback_data=f"resetstudent_{group_name}_{student_name}")
        btn4 = types.InlineKeyboardButton('❌ Удалить из группы',
                                          callback_data=f"deletestudent_{group_name}_{student_name}")
        markup.add(btn1, btn2, btn3, btn4)

        current_points = groups[group_name]["students"][student_name]

        bot.edit_message_text(
            f"👤 *{student_name}*\n📊 Баллов: *{current_points}*\n🎓 Группа: *{group_name}*",
            call.message.chat.id,
            call.message.message_id,
            reply_markup=markup,
            parse_mode='Markdown'
        )
    except Exception as e:
        logger.error(f"Ошибка в student_actions: {e}")


def add_points_to_student(call):
    """Добавление баллов студенту"""
    try:
        _, group_name, student_name = call.data.split('_', 2)

        msg = bot.send_message(call.message.chat.id,
                               f"💯 Сколько баллов добавить для *{student_name}*?",
                               parse_mode='Markdown')
        bot.register_next_step_handler(msg, process_add_points, group_name, student_name)
    except Exception as e:
        logger.error(f"Ошибка в add_points_to_student: {e}")


def process_add_points(message, group_name, student_name):
    """Обрабатывает добавление баллов"""
    try:
        points = int(message.text)

        if points <= 0:
            bot.send_message(message.chat.id, "❌ Количество баллов должно быть положительным")
            return

        if points > 1000:  # Защита от слишком больших значений
            bot.send_message(message.chat.id, "❌ Слишком большое количество баллов")
            return

        groups[group_name]["students"][student_name] += points

        if save_data():
            bot.send_message(message.chat.id,
                             f"✅ *{student_name}*: +{points} баллов\n"
                             f"Всего: *{groups[group_name]['students'][student_name]}* 🏆",
                             parse_mode='Markdown')
        else:
            bot.send_message(message.chat.id, "❌ Ошибка сохранения данных")

    except ValueError:
        bot.send_message(message.chat.id, "❌ Ошибка! Введите число")
    except Exception as e:
        logger.error(f"Ошибка в process_add_points: {e}")
        bot.send_message(message.chat.id, "❌ Произошла ошибка")


def remove_points_from_student(call):
    """Удаление баллов у студента"""
    try:
        _, group_name, student_name = call.data.split('_', 2)

        msg = bot.send_message(call.message.chat.id,
                               f"💯 Сколько баллов убрать у *{student_name}*?",
                               parse_mode='Markdown')
        bot.register_next_step_handler(msg, process_remove_points, group_name, student_name)
    except Exception as e:
        logger.error(f"Ошибка в remove_points_from_student: {e}")


def process_remove_points(message, group_name, student_name):
    """Обрабатывает удаление баллов"""
    try:
        points = int(message.text)
        current_points = groups[group_name]["students"][student_name]

        if points <= 0:
            bot.send_message(message.chat.id, "❌ Количество баллов должно быть положительным")
            return

        if points > current_points:
            bot.send_message(message.chat.id,
                             f"❌ Нельзя убрать больше баллов чем есть\n"
                             f"Текущее количество: {current_points}")
            return

        groups[group_name]["students"][student_name] -= points

        if save_data():
            bot.send_message(message.chat.id,
                             f"✅ *{student_name}*: -{points} баллов\n"
                             f"Всего: *{groups[group_name]['students'][student_name]}* 🏆",
                             parse_mode='Markdown')
        else:
            bot.send_message(message.chat.id, "❌ Ошибка сохранения данных")

    except ValueError:
        bot.send_message(message.chat.id, "❌ Ошибка! Введите число")
    except Exception as e:
        logger.error(f"Ошибка в process_remove_points: {e}")
        bot.send_message(message.chat.id, "❌ Произошла ошибка")


def reset_student_points(call):
    """Обнуление баллов студента"""
    try:
        _, group_name, student_name = call.data.split('_', 2)

        groups[group_name]["students"][student_name] = 0

        if save_data():
            bot.send_message(call.message.chat.id,
                             f"🔄 Баллы студента *{student_name}* обнулены в группе *{group_name}*",
                             parse_mode='Markdown')
        else:
            bot.send_message(call.message.chat.id, "❌ Ошибка сохранения данных")

    except Exception as e:
        logger.error(f"Ошибка в reset_student_points: {e}")


def delete_student_from_group(call):
    """Удаление студента из группы"""
    try:
        _, group_name, student_name = call.data.split('_', 2)

        del groups[group_name]["students"][student_name]

        if save_data():
            bot.send_message(call.message.chat.id,
                             f"❌ Студент *{student_name}* удален из группы *{group_name}*",
                             parse_mode='Markdown')
        else:
            bot.send_message(call.message.chat.id, "❌ Ошибка сохранения данных")

    except Exception as e:
        logger.error(f"Ошибка в delete_student_from_group: {e}")


# ===== ЗАПУСК БОТА =====
if __name__ == "__main__":
    print("=" * 50)
    print("🤖 POINTSMASTER BOT - АВТОМАТИЧЕСКАЯ НАСТРОЙКА")
    print("=" * 50)

    # Проверяем установлен ли токен
    if not Config.BOT_TOKEN or Config.BOT_TOKEN == 'your_bot_token_here':
        print("❌ Токен бота не установлен!")
        print("📝 Открой файл .env и замени 'your_bot_token_here'")
        sys.exit(1)

    logger.info("🚀 Бот PointsMaster запускается...")

    # Запускаем автосохранение
    auto_saver.start()
    logger.info("✅ Автосохранение запущено")

    try:
        logger.info("🔄 Запуск основного процесса бота...")
        bot.infinity_polling(timeout=60, long_polling_timeout=30)
    except Exception as e:
        logger.error(f"❌ Критическая ошибка: {e}")
    finally:
        auto_saver.stop()
        logger.info("🛑 Бот завершил работу")