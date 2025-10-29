import telebot
from telebot import types
import json
import os
import time
import logging
from datetime import datetime

# Настройка логирования
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

bot = telebot.TeleBot("8483445188:AAE9AGoUVpDFSxsEskRPASmN514F0aISbuc")


def load_data():
    try:
        if os.path.exists('data.json'):
            with open('data.json', 'r', encoding='utf-8') as f:
                return json.load(f)
        return {
            "teachers": {},
            "groups": {},
            "students": {},
            "admin_password": "school123"
        }
    except Exception as e:
        logger.error(f"Ошибка загрузки данных: {e}")
        return {
            "teachers": {},
            "groups": {},
            "students": {},
            "admin_password": "school123"
        }


def save_data():
    try:
        with open('data.json', 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception as e:
        logger.error(f"Ошибка сохранения данных: {e}")


data = load_data()
teachers = data["teachers"]
groups = data["groups"]
students_data = data["students"]


def is_teacher(user_id):
    return str(user_id) in teachers


def is_student(user_id):
    return str(user_id) in students_data


def get_teacher_groups(teacher_id):
    return [group for group, info in groups.items() if info["teacher_id"] == teacher_id]


def get_student_groups(student_id):
    student_groups = []
    for group_name, group_info in groups.items():
        student_name = students_data.get(str(student_id), {}).get("name")
        if student_name and student_name in group_info["students"]:
            student_groups.append(group_name)
    return student_groups


# ===== КОМАНДЫ БОТА =====
@bot.message_handler(commands=['start', 'help'])
def start(message):
    try:
        user_id = str(message.from_user.id)

        if is_teacher(user_id):
            show_teacher_main_menu(message)
        elif is_student(user_id):
            show_student_main_menu(message)
        else:
            show_guest_menu(message)
    except Exception as e:
        logger.error(f"Ошибка в start: {e}")
        bot.send_message(message.chat.id, "❌ Произошла ошибка. Попробуйте позже.")


@bot.message_handler(commands=['mystats'])
def mystats_command(message):
    try:
        show_my_points(message)
    except Exception as e:
        logger.error(f"Ошибка в mystats: {e}")
        bot.send_message(message.chat.id, "❌ Ошибка загрузки статистики")


@bot.message_handler(commands=['top'])
def top_command(message):
    try:
        show_group_top(message)
    except Exception as e:
        logger.error(f"Ошибка в top: {e}")
        bot.send_message(message.chat.id, "❌ Ошибка загрузки топа")


@bot.message_handler(commands=['register'])
def register_command(message):
    try:
        if is_teacher(message.from_user.id):
            bot.send_message(message.chat.id, "✅ Вы уже учитель!")
            show_teacher_main_menu(message)
            return

        msg = bot.send_message(message.chat.id, "🔐 Введите пароль для регистрации учителя:")
        bot.register_next_step_handler(msg, process_teacher_password)
    except Exception as e:
        logger.error(f"Ошибка в register: {e}")
        bot.send_message(message.chat.id, "❌ Ошибка регистрации")


# ===== ОСНОВНЫЕ ФУНКЦИИ =====
def show_guest_menu(message):
    try:
        markup = types.InlineKeyboardMarkup(row_width=2)
        btn_teacher = types.InlineKeyboardButton('👨‍🏫 Я учитель', callback_data='register_teacher')
        btn_student = types.InlineKeyboardButton('🎓 Я ученик', callback_data='register_student')
        markup.add(btn_teacher, btn_student)

        bot.send_message(message.chat.id,
                         "👋 Привет! Вы учитель или ученик?",
                         reply_markup=markup)
    except Exception as e:
        logger.error(f"Ошибка в show_guest_menu: {e}")


def process_teacher_password(message):
    try:
        if message.text == data["admin_password"]:
            teachers[str(message.from_user.id)] = {
                "name": message.from_user.first_name,
                "username": message.from_user.username,
                "registered_date": datetime.now().isoformat()
            }
            save_data()
            bot.send_message(message.chat.id, f"✅ Регистрация успешна, {message.from_user.first_name}!")
            show_teacher_main_menu(message)
        else:
            bot.send_message(message.chat.id, "❌ Неверный пароль!")
    except Exception as e:
        logger.error(f"Ошибка в process_teacher_password: {e}")


def show_teacher_main_menu(message):
    try:
        markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
        btn1 = types.KeyboardButton('📚 Мои группы')
        btn2 = types.KeyboardButton('➕ Создать группу')
        btn3 = types.KeyboardButton('👥 Управление студентами')
        btn4 = types.KeyboardButton('📊 Статистика')
        btn5 = types.KeyboardButton('❓ Помощь')
        markup.add(btn1, btn2, btn3, btn4, btn5)

        bot.send_message(message.chat.id,
                         f"👨‍🏫 *Панель учителя*\nВыберите действие:",
                         reply_markup=markup, parse_mode='Markdown')
    except Exception as e:
        logger.error(f"Ошибка в show_teacher_main_menu: {e}")


# ===== РЕГИСТРАЦИЯ УЧЕНИКОВ =====
@bot.callback_query_handler(func=lambda call: call.data == 'register_student')
def register_student_callback(call):
    try:
        register_student(call.message)
    except Exception as e:
        logger.error(f"Ошибка в register_student_callback: {e}")


def register_student(message):
    try:
        if is_student(message.from_user.id):
            bot.send_message(message.chat.id, "✅ Вы уже зарегистрированы как ученик!")
            show_student_main_menu(message)
            return

        msg = bot.send_message(message.chat.id, "🎓 Введите ваше полное имя (Фамилия Имя):")
        bot.register_next_step_handler(msg, process_student_name)
    except Exception as e:
        logger.error(f"Ошибка в register_student: {e}")


def process_student_name(message):
    try:
        student_name = message.text.strip()
        user_id = str(message.from_user.id)

        for student_id, student_info in students_data.items():
            if student_info["name"].lower() == student_name.lower():
                bot.send_message(message.chat.id, "❌ Ученик с таким именем уже зарегистрирован")
                return

        students_data[user_id] = {
            "name": student_name,
            "username": message.from_user.username,
            "registered_date": datetime.now().isoformat(),
            "telegram_id": user_id
        }
        save_data()

        bot.send_message(message.chat.id,
                         f"✅ Регистрация успешна, {student_name}!\n"
                         f"Теперь учитель может добавить вас в группу.")
        show_student_main_menu(message)
    except Exception as e:
        logger.error(f"Ошибка в process_student_name: {e}")


def show_student_main_menu(message):
    try:
        user_id = str(message.from_user.id)
        student_name = students_data[user_id]["name"]

        markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
        btn1 = types.KeyboardButton('📊 Мои баллы')
        btn2 = types.KeyboardButton('🏆 Топ группы')
        btn3 = types.KeyboardButton('📚 Мои группы')
        btn4 = types.KeyboardButton('❓ Помощь')
        markup.add(btn1, btn2, btn3, btn4)

        bot.send_message(message.chat.id,
                         f"🎓 *Панель ученика*\n"
                         f"Привет, {student_name}!",
                         reply_markup=markup,
                         parse_mode='Markdown')
    except Exception as e:
        logger.error(f"Ошибка в show_student_main_menu: {e}")


@bot.message_handler(func=lambda message: message.text == '📊 Мои баллы')
def show_my_points(message):
    try:
        if not is_student(message.from_user.id):
            bot.send_message(message.chat.id, "❌ Сначала зарегистрируйтесь как ученик")
            return

        user_id = str(message.from_user.id)
        student_name = students_data[user_id]["name"]
        student_groups = get_student_groups(user_id)

        points_info = []
        total_points = 0

        for group_name in student_groups:
            points = groups[group_name]["students"][student_name]
            points_info.append(f"• {group_name}: {points} баллов")
            total_points += points

        if not points_info:
            bot.send_message(message.chat.id, "📭 Вас нет ни в одной группе")
            return

        response = f"📊 *Ваши баллы:*\n\n" + "\n".join(points_info) + f"\n\n💰 *Всего: {total_points} баллов*"
        bot.send_message(message.chat.id, response, parse_mode='Markdown')
    except Exception as e:
        logger.error(f"Ошибка в show_my_points: {e}")
        bot.send_message(message.chat.id, "❌ Ошибка загрузки баллов")


@bot.message_handler(func=lambda message: message.text == '🏆 Топ группы')
def show_group_top(message):
    try:
        if not is_student(message.from_user.id):
            bot.send_message(message.chat.id, "❌ Сначала зарегистрируйтесь как ученик")
            return

        user_id = str(message.from_user.id)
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
                btn = types.InlineKeyboardButton(f"🎓 {group_name}", callback_data=f"student_top_{group_name}")
                markup.add(btn)

            bot.send_message(message.chat.id, "🎯 Выберите группу для просмотра топа:", reply_markup=markup)
    except Exception as e:
        logger.error(f"Ошибка в show_group_top: {e}")
        bot.send_message(message.chat.id, "❌ Ошибка загрузки топа")


def show_single_group_top(chat_id, group_name):
    try:
        if group_name not in groups:
            bot.send_message(chat_id, "❌ Группа не найдена")
            return

        group_students = groups[group_name]["students"]
        sorted_students = sorted(group_students.items(), key=lambda x: x[1], reverse=True)

        top_list = []
        for i, (name, points) in enumerate(sorted_students):
            medal = ""
            if i == 0:
                medal = "🥇"
            elif i == 1:
                medal = "🥈"
            elif i == 2:
                medal = "🥉"

            top_list.append(f"{medal} {i + 1}. {name}: {points} баллов")

        response = f"🏆 *Топ группы {group_name}:*\n\n" + "\n".join(top_list)
        bot.send_message(chat_id, response, parse_mode='Markdown')
    except Exception as e:
        logger.error(f"Ошибка в show_single_group_top: {e}")


@bot.message_handler(func=lambda message: message.text == '📚 Мои группы')
def show_my_groups_student(message):
    try:
        if not is_student(message.from_user.id):
            bot.send_message(message.chat.id, "❌ Сначала зарегистрируйтесь как ученик")
            return

        user_id = str(message.from_user.id)
        student_groups = get_student_groups(user_id)

        if not student_groups:
            bot.send_message(message.chat.id, "📭 Вы не состоите в группах")
            return

        groups_list = "\n".join([f"• {group}" for group in student_groups])
        bot.send_message(message.chat.id, f"📚 *Ваши группы:*\n\n{groups_list}", parse_mode='Markdown')
    except Exception as e:
        logger.error(f"Ошибка в show_my_groups_student: {e}")


@bot.message_handler(func=lambda message: message.text == '❓ Помощь')
def help_button(message):
    try:
        help_text = """
🎓 *Команды для всех:*
/start - Главное меню
/help - Помощь

👨‍🏫 *Для учителей:*
/register - Регистрация учителя

🎓 *Для учеников:*
/mystats - Мои баллы
/top - Топ моей группы
        """
        bot.send_message(message.chat.id, help_text, parse_mode='Markdown')
    except Exception as e:
        logger.error(f"Ошибка в help_button: {e}")


# ===== CALLBACK ОБРАБОТЧИКИ =====
@bot.callback_query_handler(func=lambda call: True)
def callback_handler(call):
    try:
        if call.data == 'register_teacher':
            # ФИКС: прямой вызов вместо register_teacher_command
            msg = bot.send_message(call.message.chat.id, "🔐 Введите пароль для регистрации учителя:")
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

    except Exception as e:
        logger.error(f"Ошибка в callback_handler: {e}")
        bot.answer_callback_query(call.id, "❌ Произошла ошибка")


# ===== ФУНКЦИИ УЧИТЕЛЕЙ =====
@bot.message_handler(func=lambda message: message.text == '📚 Мои группы')
def show_my_groups(message):
    try:
        teacher_groups = get_teacher_groups(str(message.from_user.id))

        if not teacher_groups:
            bot.send_message(message.chat.id, "📭 У вас пока нет групп")
            return

        markup = types.InlineKeyboardMarkup()
        for group_name in teacher_groups:
            students_count = len(groups[group_name]["students"])
            btn = types.InlineKeyboardButton(
                f"🎓 {group_name} ({students_count} чел.)",
                callback_data=f"group_{group_name}"
            )
            markup.add(btn)

        bot.send_message(message.chat.id, "📚 Ваши группы:", reply_markup=markup)
    except Exception as e:
        logger.error(f"Ошибка в show_my_groups: {e}")


@bot.message_handler(func=lambda message: message.text == '➕ Создать группу')
def create_group(message):
    try:
        msg = bot.send_message(message.chat.id, "🎯 Введите название новой группы:")
        bot.register_next_step_handler(msg, process_group_name)
    except Exception as e:
        logger.error(f"Ошибка в create_group: {e}")


def process_group_name(message):
    try:
        group_name = message.text.strip()

        if group_name in groups:
            bot.send_message(message.chat.id, "❌ Группа с таким названием уже существует")
            return

        groups[group_name] = {
            "teacher_id": str(message.from_user.id),
            "students": {},
            "created_date": datetime.now().isoformat()
        }
        save_data()

        bot.send_message(message.chat.id, f"✅ Группа *{group_name}* создана!", parse_mode='Markdown')
    except Exception as e:
        logger.error(f"Ошибка в process_group_name: {e}")


@bot.message_handler(func=lambda message: message.text == '👥 Управление студентами')
def manage_students(message):
    try:
        teacher_groups = get_teacher_groups(str(message.from_user.id))

        if not teacher_groups:
            bot.send_message(message.chat.id, "📭 Сначала создайте группу")
            return

        markup = types.InlineKeyboardMarkup()
        for group_name in teacher_groups:
            btn = types.InlineKeyboardButton(f"👥 {group_name}", callback_data=f"manage_{group_name}")
            markup.add(btn)

        bot.send_message(message.chat.id, "🎯 Выберите группу:", reply_markup=markup)
    except Exception as e:
        logger.error(f"Ошибка в manage_students: {e}")


def manage_group_students(call):
    try:
        group_name = call.data[7:]

        markup = types.InlineKeyboardMarkup(row_width=2)
        btn1 = types.InlineKeyboardButton('➕ Добавить студента', callback_data=f"addstudent_{group_name}")
        btn2 = types.InlineKeyboardButton('📊 Баллы группы', callback_data=f"groupstats_{group_name}")
        btn3 = types.InlineKeyboardButton('🎯 Изменить баллы', callback_data=f"editpoints_{group_name}")
        markup.add(btn1, btn2, btn3)

        students_list = "\n".join(
            [f"• {name}: {points} баллов" for name, points in groups[group_name]["students"].items()])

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
    try:
        group_name = call.data[11:]

        registered_students = []
        for student_id, student_info in students_data.items():
            if student_info["name"] not in groups[group_name]["students"]:
                registered_students.append(student_info["name"])

        if not registered_students:
            bot.send_message(call.message.chat.id, "📭 Нет зарегистрированных учеников для добавления")
            return

        markup = types.InlineKeyboardMarkup()
        for student_name in registered_students:
            btn = types.InlineKeyboardButton(f"🎓 {student_name}",
                                             callback_data=f"selectstudent_{group_name}_{student_name}")
            markup.add(btn)

        bot.send_message(call.message.chat.id,
                         f"👥 Выберите ученика для добавления в группу *{group_name}*:",
                         reply_markup=markup,
                         parse_mode='Markdown')
    except Exception as e:
        logger.error(f"Ошибка в add_student_to_group: {e}")


def select_student_for_group(call):
    try:
        _, group_name, student_name = call.data.split('_', 2)

        groups[group_name]["students"][student_name] = 0
        save_data()

        bot.send_message(call.message.chat.id,
                         f"✅ Ученик *{student_name}* добавлен в группу *{group_name}*!",
                         parse_mode='Markdown')
    except Exception as e:
        logger.error(f"Ошибка в select_student_for_group: {e}")


def edit_points(call):
    try:
        group_name = call.data[11:]

        markup = types.InlineKeyboardMarkup()
        for student_name in groups[group_name]["students"]:
            btn = types.InlineKeyboardButton(
                f"⭐ {student_name} ({groups[group_name]['students'][student_name]} баллов)",
                callback_data=f"student_{group_name}_{student_name}"
            )
            markup.add(btn)

        bot.edit_message_text(
            f"🎯 Выберите студента для изменения баллов:",
            call.message.chat.id,
            call.message.message_id,
            reply_markup=markup
        )
    except Exception as e:
        logger.error(f"Ошибка в edit_points: {e}")


def student_actions(call):
    try:
        _, group_name, student_name = call.data.split('_', 2)

        markup = types.InlineKeyboardMarkup(row_width=2)
        btn1 = types.InlineKeyboardButton('➕ Добавить баллы', callback_data=f"addpoints_{group_name}_{student_name}")
        btn2 = types.InlineKeyboardButton('➖ Убрать баллы', callback_data=f"removepoints_{group_name}_{student_name}")
        btn3 = types.InlineKeyboardButton('🔄 Обнулить', callback_data=f"resetstudent_{group_name}_{student_name}")
        btn4 = types.InlineKeyboardButton('❌ Удалить из группы',
                                          callback_data=f"deletestudent_{group_name}_{student_name}")
        markup.add(btn1, btn2, btn3, btn4)

        current_points = groups[group_name]["students"][student_name]

        bot.edit_message_text(
            f"👤 *{student_name}*\n📊 Баллов: {current_points}",
            call.message.chat.id,
            call.message.message_id,
            reply_markup=markup,
            parse_mode='Markdown'
        )
    except Exception as e:
        logger.error(f"Ошибка в student_actions: {e}")


def add_points_to_student(call):
    try:
        _, group_name, student_name = call.data.split('_', 2)

        msg = bot.send_message(call.message.chat.id, f"💯 Сколько баллов добавить для *{student_name}*?",
                               parse_mode='Markdown')
        bot.register_next_step_handler(msg, process_add_points, group_name, student_name)
    except Exception as e:
        logger.error(f"Ошибка в add_points_to_student: {e}")


def process_add_points(message, group_name, student_name):
    try:
        points = int(message.text)
        groups[group_name]["students"][student_name] += points
        save_data()

        bot.send_message(message.chat.id,
                         f"✅ *{student_name}*: +{points} баллов\n"
                         f"Всего: *{groups[group_name]['students'][student_name]}* 🏆",
                         parse_mode='Markdown')
    except:
        bot.send_message(message.chat.id, "❌ Ошибка! Введите число")


def remove_points_from_student(call):
    try:
        _, group_name, student_name = call.data.split('_', 2)

        msg = bot.send_message(call.message.chat.id, f"💯 Сколько баллов убрать у *{student_name}*?",
                               parse_mode='Markdown')
        bot.register_next_step_handler(msg, process_remove_points, group_name, student_name)
    except Exception as e:
        logger.error(f"Ошибка в remove_points_from_student: {e}")


def process_remove_points(message, group_name, student_name):
    try:
        points = int(message.text)
        current_points = groups[group_name]["students"][student_name]

        if points > current_points:
            bot.send_message(message.chat.id, "❌ Нельзя убрать больше баллов чем есть")
            return

        groups[group_name]["students"][student_name] -= points
        save_data()

        bot.send_message(message.chat.id,
                         f"✅ *{student_name}*: -{points} баллов\n"
                         f"Всего: *{groups[group_name]['students'][student_name]}* 🏆",
                         parse_mode='Markdown')
    except:
        bot.send_message(message.chat.id, "❌ Ошибка! Введите число")


def reset_student_points(call):
    try:
        _, group_name, student_name = call.data.split('_', 2)

        groups[group_name]["students"][student_name] = 0
        save_data()

        bot.send_message(call.message.chat.id,
                         f"🔄 Баллы студента *{student_name}* обнулены в группе *{group_name}*",
                         parse_mode='Markdown')
    except Exception as e:
        logger.error(f"Ошибка в reset_student_points: {e}")


def delete_student_from_group(call):
    try:
        _, group_name, student_name = call.data.split('_', 2)

        del groups[group_name]["students"][student_name]
        save_data()

        bot.send_message(call.message.chat.id,
                         f"❌ Студент *{student_name}* удален из группы *{group_name}*",
                         parse_mode='Markdown')
    except Exception as e:
        logger.error(f"Ошибка в delete_student_from_group: {e}")


@bot.message_handler(func=lambda message: message.text == '📊 Статистика')
def show_teacher_stats(message):
    try:
        teacher_groups = get_teacher_groups(str(message.from_user.id))

        if not teacher_groups:
            bot.send_message(message.chat.id, "📭 У вас нет групп")
            return

        stats_text = "📊 *Статистика по вашим группам:*\n\n"

        for group_name in teacher_groups:
            group_data = groups[group_name]["students"]
            total_students = len(group_data)
            total_points = sum(group_data.values())
            avg_points = total_points / total_students if total_students > 0 else 0

            stats_text += f"🎓 *{group_name}:*\n"
            stats_text += f"• Студентов: {total_students}\n"
            stats_text += f"• Всего баллов: {total_points}\n"
            stats_text += f"• Средний балл: {avg_points:.1f}\n\n"

        bot.send_message(message.chat.id, stats_text, parse_mode='Markdown')
    except Exception as e:
        logger.error(f"Ошибка в show_teacher_stats: {e}")


# ===== ЗАПУСК БОТА С ОБРАБОТКОЙ ОШИБОК =====
if __name__ == "__main__":
    logger.info("🚀 Бот PointsMaster запускается...")
    print("=" * 50)
    print("🤖 POINTSMASTER BOT")
    print("📊 Система учета баллов для школ")
    print("🔑 Пароль учителя: school123")
    print("=" * 50)

    while True:
        try:
            logger.info("🔄 Запуск бота...")
            bot.polling(none_stop=True, interval=1, timeout=60)
        except Exception as e:
            logger.error(f"❌ Ошибка бота: {e}")
            logger.info("🔄 Перезапуск через 10 секунд...")
            time.sleep(10)