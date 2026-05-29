#!/usr/bin/env python3
"""
БОТ - ХРАНИТЕЛЬ ДОСЬЕ
"""

import sys
import types
import logging
import os
import csv
import uuid
from datetime import datetime
from telegram import Update, InlineKeyboardMarkup, InlineKeyboardButton
from telegram.ext import (
    Application, CommandHandler, ConversationHandler,
    MessageHandler, CallbackQueryHandler, filters
)

# Патч для Python 3.14
imghdr_module = types.ModuleType('imghdr')
imghdr_module.what = lambda x: 'jpeg'
sys.modules['imghdr'] = imghdr_module

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Токен бота
TOKEN = "8423864203:AAGIwVXng5rZdnRNnIibFFCWSYZ4iIjBbt4"

# Состояния для ConversationHandler
NAME, POSITION, COMMENT, TAGS, PHOTO = range(5)

# ========== БАЗА ДАННЫХ ==========
def init_database():
    """Инициализация базы данных"""
    try:
        os.makedirs("photos", exist_ok=True)
        
        # Основная база контактов
        if not os.path.exists("contacts.csv"):
            with open("contacts.csv", 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow([
                    'id', 'name', 'position', 'comment', 'tags', 
                    'photo_path', 'birthday', 'birthday_year', 'created_at'
                ])
        
        logger.info("✅ База данных инициализирована")
    except Exception as e:
        logger.error(f"❌ Ошибка инициализации базы: {e}")

def save_contact(name, position, comment, tags, photo_path=None, birthday="", birthday_year=""):
    """Сохранение контакта в базу"""
    try:
        contact_id = str(uuid.uuid4())[:8]
        
        with open("contacts.csv", 'a', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow([
                contact_id,
                name,
                position,
                comment,
                tags,
                photo_path or '',
                birthday or '',
                birthday_year or '',
                datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            ])
        
        logger.info(f"✅ Контакт сохранен: {name} (ID: {contact_id})")
        return contact_id
    except Exception as e:
        logger.error(f"❌ Ошибка сохранения контакта: {e}")
        return None

def find_contacts(search_query):
    """Улучшенный поиск контактов по ВСЕМ полям"""
    try:
        results = []
        search_lower = search_query.lower().strip()
        
        if not search_lower:
            return results
            
        if not os.path.exists("contacts.csv"):
            return results
            
        with open("contacts.csv", 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                # Ищем по всем полям, защита от None
                search_fields = ['name', 'position', 'comment', 'tags', 'birthday', 'birthday_year']
                found = False
                
                for field in search_fields:
                    field_value = row.get(field, '')
                    if field_value:  # Проверяем что поле не пустое
                        if search_lower in str(field_value).lower():
                            found = True
                            break
                
                if found:
                    results.append(row)
        
        logger.info(f"🔍 Поиск '{search_query}' найден {len(results)} результатов")
        return results
    except Exception as e:
        logger.error(f"❌ Ошибка поиска: {e}")
        return []

def get_all_contacts():
    """Получение всех контактов"""
    try:
        contacts = []
        if not os.path.exists("contacts.csv"):
            return contacts
            
        with open("contacts.csv", 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                contacts.append(row)
        return contacts
    except Exception as e:
        logger.error(f"❌ Ошибка получения контактов: {e}")
        return []

def get_contact_by_id(contact_id):
    """Получение контакта по ID"""
    try:
        if not os.path.exists("contacts.csv"):
            return None
            
        with open("contacts.csv", 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                if row['id'] == contact_id:
                    return row
        return None
    except Exception as e:
        logger.error(f"❌ Ошибка получения контакта: {e}")
        return None

def update_contact_field(contact_id, field, value):
    """Обновление любого поля контакта"""
    try:
        if not os.path.exists("contacts.csv"):
            return False
            
        # Читаем весь файл
        rows = []
        with open("contacts.csv", 'r', encoding='utf-8') as f:
            reader = csv.reader(f)
            try:
                header = next(reader)
            except StopIteration:
                return False
                
            rows.append(header)
            
            # Убедимся, что поле существует в заголовке
            if field not in header:
                # Если поле нет, добавляем его в конец
                header.append(field)
                rows[0] = header
                
            field_index = header.index(field)
            
            for row in reader:
                if row[0] == contact_id:  # Нашли нужный контакт
                    # Дополняем строку если нужно
                    while len(row) < len(header):
                        row.append('')
                    row[field_index] = value
                rows.append(row)
        
        # Перезаписываем файл
        with open("contacts.csv", 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerows(rows)
        
        logger.info(f"✅ Поле '{field}' обновлено для контакта {contact_id}")
        return True
    except Exception as e:
        logger.error(f"❌ Ошибка обновления контакта: {e}")
        return False

def update_contact_birthday(contact_id, birthday, birthday_year=""):
    """Обновление дня рождения контакта"""
    try:
        if not os.path.exists("contacts.csv"):
            return False
            
        # Обновляем дату
        success1 = update_contact_field(contact_id, 'birthday', birthday)
        
        # Если указан год, обновляем и его
        if birthday_year:
            success2 = update_contact_field(contact_id, 'birthday_year', birthday_year)
            return success1 and success2
            
        return success1
    except Exception as e:
        logger.error(f"❌ Ошибка обновления дня рождения: {e}")
        return False

def update_contact_comment(contact_id, comment):
    """Обновление комментария контакта"""
    return update_contact_field(contact_id, 'comment', comment)

def update_contact_tags(contact_id, tags):
    """Обновление тегов контакта"""
    return update_contact_field(contact_id, 'tags', tags)

def update_contact_photo(contact_id, photo_path):
    """Обновление фото контакта"""
    return update_contact_field(contact_id, 'photo_path', photo_path)

# ========== КНОПОЧНЫЕ МЕНЮ ==========
def get_main_menu():
    """Главное меню"""
    keyboard = [
        [InlineKeyboardButton("➕ Добавить контакт", callback_data="add_contact")],
        [InlineKeyboardButton("🔍 Поиск", callback_data="search_contact")],
        [InlineKeyboardButton("📋 Все контакты", callback_data="list_contacts")],
        [InlineKeyboardButton("✏️ Корректировать", callback_data="edit_contact")],
        [InlineKeyboardButton("❓ Помощь", callback_data="help_command")]
    ]
    return InlineKeyboardMarkup(keyboard)

def get_birthday_menu():
    """Меню для дня рождения"""
    keyboard = [
        [InlineKeyboardButton("🎂 Добавить день рождения", callback_data="add_birthday")],
        [InlineKeyboardButton("➡️ Пропустить", callback_data="skip_birthday")]
    ]
    return InlineKeyboardMarkup(keyboard)

def get_edit_menu(contact_id):
    """Меню для редактирования контакта"""
    keyboard = [
        [InlineKeyboardButton("🎂 Добавить/изменить ДР", callback_data=f"edit_birthday_{contact_id}")],
        [InlineKeyboardButton("📝 Изменить комментарий", callback_data=f"edit_comment_{contact_id}")],
        [InlineKeyboardButton("🏷️ Изменить теги", callback_data=f"edit_tags_{contact_id}")],
        [InlineKeyboardButton("📸 Изменить фото", callback_data=f"edit_photo_{contact_id}")],
        [InlineKeyboardButton("🔙 Назад", callback_data="show_main_menu")]
    ]
    return InlineKeyboardMarkup(keyboard)

def get_contact_menu(contact_id):
    """Меню под карточкой контакта"""
    keyboard = [
        [InlineKeyboardButton("✏️ Корректировать", callback_data=f"edit_this_{contact_id}")],
        [InlineKeyboardButton("🔍 Найти похожих", callback_data=f"find_similar_{contact_id}")]
    ]
    return InlineKeyboardMarkup(keyboard)

# ========== ОБРАБОТЧИКИ КНОПОК ==========
async def button_handler(update: Update, context):
    """Обработчик нажатий на кнопки"""
    query = update.callback_query
    
    try:
        await query.answer()
        
        if query.data == "add_contact":
            await query.message.reply_text(
                "📝 *ДОБАВЛЕНИЕ КОНТАКТА*\n\n"
                "Для добавления нового контакта используйте команду:\n\n`/add`",
                parse_mode='Markdown'
            )
        
        elif query.data == "search_contact":
            await query.message.reply_text(
                "🔍 *ПОИСК КОНТАКТА*\n\n"
                "Для поиска контакта используйте команду:\n\n`/find [запрос]`\n\n"
                "*Ищет по:*\n• Имени и фамилии\n• Должности\n• Комментарию\n• Ключевым словам\n• Дате рождения\n\n"
                "Примеры:\n`/find иван`\n`/find менеджер`\n`/find конференция`\n`/find 15.03`",
                parse_mode='Markdown'
            )
        
        elif query.data == "list_contacts":
            contacts = get_all_contacts()
            if not contacts:
                await query.message.reply_text(
                    "📭 *База досье пуста*\n\n"
                    "Добавьте первый контакт командой `/add`",
                    parse_mode='Markdown'
                )
            else:
                response = f"📋 *ВСЕ КОНТАКТЫ: {len(contacts)}*\n\n"
                for i, contact in enumerate(contacts[:20], 1):
                    response += f"{i}. {contact['name']} - {contact['position']}\n"
                    tags = contact.get('tags', '')
                    if tags:
                        response += f"   🏷️ {tags[:30]}...\n"
                    response += f"   🆔 {contact['id']}\n\n"
                
                if len(contacts) > 20:
                    response += f"📄 ... и еще {len(contacts) - 20} контактов\n"
                
                await query.message.reply_text(response, parse_mode='Markdown')
        
        elif query.data == "edit_contact":
            await query.message.reply_text(
                "✏️ *КОРРЕКТИРОВКА КОНТАКТА*\n\n"
                "1. Найдите контакт через поиск (`/find [имя]`)\n"
                "2. Под карточкой контакта нажмите '✏️ Корректировать'\n\n"
                "Или используйте команду:\n`/edit [ID_контакта]`",
                parse_mode='Markdown'
            )
        
        elif query.data == "help_command":
            await show_help(query.message)
        
        elif query.data == "add_birthday":
            contact_id = context.user_data.get('current_contact_id')
            if contact_id:
                context.user_data['awaiting_birthday'] = True
                await query.message.reply_text(
                    "🎂 *ДОБАВЛЕНИЕ ДНЯ РОЖДЕНИЯ*\n\n"
                    "Введите дату рождения в формате *ДД.ММ.ГГГГ* или *ДД.ММ*:\n"
                    "Пример: *15.03.1990* или *20.12*\n\n"
                    "Или отправьте /skip чтобы пропустить",
                    parse_mode='Markdown'
                )
            else:
                await query.message.reply_text("❌ Ошибка: контакт не найден.")
        
        elif query.data == "skip_birthday":
            contact_id = context.user_data.get('current_contact_id')
            if contact_id:
                contact = get_contact_by_id(contact_id)
                if contact:
                    await show_contact_card(query.message, contact, with_edit_button=True)
                else:
                    await query.message.reply_text("✅ Контакт сохранен без дня рождения.", reply_markup=get_main_menu())
            context.user_data.clear()
        
        elif query.data == "show_main_menu":
            await query.message.reply_text(
                "👑 *Главное меню*\n\nВыберите действие:",
                reply_markup=get_main_menu()
            )
        
        elif query.data.startswith("edit_"):
            parts = query.data.split('_')
            
            if len(parts) >= 3:
                action = parts[1]
                contact_id = parts[2]
                contact = get_contact_by_id(contact_id)
                
                if not contact:
                    await query.message.reply_text("❌ Контакт не найден.")
                    return
                
                if action == "this":  # Кнопка "✏️ Корректировать" под карточкой
                    await query.message.reply_text(
                        f"✏️ *РЕДАКТИРОВАНИЕ КОНТАКТА*\n\n"
                        f"👤 {contact['name']}\n"
                        f"💼 {contact['position']}\n"
                        f"🆔 ID: {contact_id}\n\n"
                        f"Выберите что отредактировать:",
                        reply_markup=get_edit_menu(contact_id)
                    )
                
                elif action == "birthday":
                    context.user_data['editing_contact_id'] = contact_id
                    context.user_data['editing_field'] = 'birthday'
                    current_date = contact.get('birthday', 'не указана')
                    current_year = contact.get('birthday_year', 'не указан')
                    
                    if current_date and current_year:
                        current = f"{current_date}.{current_year}"
                    elif current_date:
                        current = current_date
                    else:
                        current = 'не указана'
                        
                    await query.message.reply_text(
                        f"🎂 *РЕДАКТИРОВАНИЕ ДНЯ РОЖДЕНИЯ*\n\n"
                        f"Текущая дата: *{current}*\n\n"
                        f"Введите новую дату:\n"
                        f"• Формат *ДД.ММ.ГГГГ* (полная дата)\n"
                        f"• Формат *ДД.ММ* (без года)\n\n"
                        f"Или отправьте /delete чтобы удалить\n"
                        f"Или /cancel для отмены",
                        parse_mode='Markdown'
                    )
                
                elif action == "comment":
                    context.user_data['editing_contact_id'] = contact_id
                    context.user_data['editing_field'] = 'comment'
                    current = contact.get('comment', 'нет')
                    await query.message.reply_text(
                        f"📝 *РЕДАКТИРОВАНИЕ КОММЕНТАРИЯ*\n\n"
                        f"Текущий комментарий: *{current[:50]}{'...' if len(current) > 50 else ''}*\n\n"
                        f"Введите новый комментарий:\n\n"
                        f"Или /delete чтобы удалить\n"
                        f"Или /cancel для отмены",
                        parse_mode='Markdown'
                    )
                
                elif action == "tags":
                    context.user_data['editing_contact_id'] = contact_id
                    context.user_data['editing_field'] = 'tags'
                    current = contact.get('tags', 'нет')
                    await query.message.reply_text(
                        f"🏷️ *РЕДАКТИРОВАНИЕ ТЕГОВ*\n\n"
                        f"Текущие теги: *{current}*\n\n"
                        f"Введите новые теги через запятую:\n"
                        f"Пример: *IT, конференция, клиент*\n\n"
                        f"Или /delete чтобы удалить\n"
                        f"Или /cancel для отмены",
                        parse_mode='Markdown'
                    )
                
                elif action == "photo":
                    context.user_data['editing_contact_id'] = contact_id
                    context.user_data['editing_field'] = 'photo'
                    await query.message.reply_text(
                        f"📸 *ИЗМЕНЕНИЕ ФОТО*\n\n"
                        f"Отправьте новое фото для контакта:\n\n"
                        f"Или /skip чтобы оставить текущее\n"
                        f"Или /cancel для отмены"
                    )
        
        elif query.data.startswith("find_similar_"):
            contact_id = query.data.replace("find_similar_", "")
            contact = get_contact_by_id(contact_id)
            if contact:
                # Ищем контакты с похожими тегами
                tags = contact.get('tags', '').split(',')
                results = []
                for tag in tags[:3]:  # Берем первые 3 тега
                    if tag.strip():
                        found = find_contacts(tag.strip())
                        results.extend([c for c in found if c['id'] != contact_id])
                
                # Убираем дубликаты
                unique_results = []
                seen_ids = set()
                for result in results:
                    if result['id'] not in seen_ids:
                        unique_results.append(result)
                        seen_ids.add(result['id'])
                
                if unique_results:
                    response = f"🔍 *ПОХОЖИЕ КОНТАКТЫ НА {contact['name']}:*\n\n"
                    for similar in unique_results[:5]:
                        response += f"• {similar['name']} - {similar['position']}\n"
                        tags = similar.get('tags', '')
                        if tags:
                            response += f"  🏷️ {tags[:30]}...\n"
                        response += f"  🆔 {similar['id']}\n\n"
                    
                    await query.message.reply_text(response, parse_mode='Markdown')
                else:
                    await query.message.reply_text("🤷 Не найдено похожих контактов.")
    
    except Exception as e:
        logger.error(f"❌ Ошибка в обработчике кнопок: {e}")
        try:
            await query.message.reply_text("❌ Произошла ошибка. Попробуйте снова.")
        except:
            pass

# ========== ПОКАЗ СПРАВКИ ==========
async def show_help(message):
    """Показ справки"""
    help_text = (
        "📚 *ПОМОЩЬ - СПИСОК КОМАНД*\n\n"
        "*Основные команды:*\n"
        "`/start` - Главное меню\n"
        "`/add` - Добавить новый контакт\n"
        "`/find [запрос]` - Найти контакт\n"
        "`/list` - Показать все контакты\n"
        "`/edit [ID]` - Редактировать контакт\n"
        "`/cancel` - Отменить текущее действие\n\n"
        "*Что ищет `/find`:*\n"
        "• Имя и фамилия (полностью или частично)\n"
        "• Должность\n"
        "• Комментарий\n"
        "• Ключевые слова\n"
        "• Дату рождения\n"
        "*Регистр не важен!*\n\n"
        "*Процесс добавления:*\n"
        "1. Имя и фамилия\n"
        "2. Должность\n"
        "3. Комментарий (можно пропустить)\n"
        "4. Ключевые слова\n"
        "5. Фото (можно пропустить)\n"
        "6. День рождения (можно пропустить)\n\n"
        "*Формат дня рождения:*\n"
        "• Полный: ДД.ММ.ГГГГ (15.03.1990)\n"
        "• Без года: ДД.ММ (15.03)\n\n"
        "*Редактирование:*\n"
        "Найдите контакт → нажмите '✏️ Корректировать'"
    )
    await message.reply_text(help_text, parse_mode='Markdown')

# ========== ПОКАЗ ВСЕХ КОНТАКТОВ ==========
async def show_all_contacts(message):
    """Показать все контакты"""
    contacts = get_all_contacts()
    
    if not contacts:
        await message.reply_text(
            "📭 *База досье пуста*\n\n"
            "Добавьте первый контакт командой `/add`",
            parse_mode='Markdown'
        )
        return
    
    response = f"📋 *ВСЕ КОНТАКТЫ: {len(contacts)}*\n\n"
    for i, contact in enumerate(contacts[:20], 1):
        response += f"{i}. {contact['name']} - {contact['position']}\n"
        tags = contact.get('tags', '')
        if tags:
            response += f"   🏷️ {tags[:30]}...\n"
        response += f"   🆔 {contact['id']}\n\n"
    
    if len(contacts) > 20:
        response += f"📄 ... и еще {len(contacts) - 20} контактов\n"
    
    response += "\nДля подробной информации используйте `/find [имя]`"
    
    await message.reply_text(response, parse_mode='Markdown')

# ========== ПОКАЗ КАРТОЧКИ КОНТАКТА ==========
async def show_contact_card(message, contact, with_edit_button=True):
    """Показать карточку контакта"""
    card_text = f"👤 *{contact['name']}*\n"
    card_text += f"💼 {contact['position']}\n"
    
    comment = contact.get('comment', '')
    if comment:
        card_text += f"📝 {comment}\n"
    
    tags = contact.get('tags', '')
    if tags:
        card_text += f"🏷️ {tags}\n"
    
    birthday = contact.get('birthday', '')
    if birthday:
        birthday_year = contact.get('birthday_year', '')
        birthday_display = birthday
        if birthday_year:
            birthday_display += f".{birthday_year}"
        card_text += f"🎂 *День рождения:* {birthday_display}\n"
    
    card_text += f"\n🆔 ID: {contact['id']}\n"
    created_at = contact.get('created_at', '')
    if created_at:
        card_text += f"📅 Добавлен: {created_at}"
    
    # Отправляем с фото если есть
    photo_path = contact.get('photo_path', '')
    
    if photo_path and os.path.exists(photo_path):
        try:
            with open(photo_path, 'rb') as photo:
                if with_edit_button:
                    await message.reply_photo(
                        photo=photo,
                        caption=card_text,
                        parse_mode='Markdown',
                        reply_markup=get_contact_menu(contact['id'])
                    )
                else:
                    await message.reply_photo(
                        photo=photo,
                        caption=card_text,
                        parse_mode='Markdown',
                        reply_markup=get_main_menu()
                    )
        except Exception as e:
            logger.error(f"❌ Ошибка отправки фото: {e}")
            await message.reply_text(
                f"{card_text}\n\n📷 *Фото не загружено*",
                parse_mode='Markdown',
                reply_markup=get_contact_menu(contact['id']) if with_edit_button else get_main_menu()
            )
    else:
        if with_edit_button:
            await message.reply_text(
                f"{card_text}\n\n📷 *Фото отсутствует*",
                parse_mode='Markdown',
                reply_markup=get_contact_menu(contact['id'])
            )
        else:
            await message.reply_text(
                f"{card_text}\n\n📷 *Фото отсутствует*",
                parse_mode='Markdown',
                reply_markup=get_main_menu()
            )

# ========== ОСНОВНЫЕ КОМАНДЫ ==========
async def start(update: Update, context):
    """Команда /start"""
    welcome_text = (
        "👑 *Приветствую, Господин!*\n\n"
        "Я бот поддержки и хранитель досье! Готов оказать помощь.\n\n"
        "Выберите действие:"
    )
    
    await update.message.reply_text(
        welcome_text,
        parse_mode='Markdown',
        reply_markup=get_main_menu()
    )

async def help_command(update: Update, context):
    """Команда /help"""
    await show_help(update.message)

async def add_command(update: Update, context):
    """Начало добавления контакта - команда /add"""
    await update.message.reply_text(
        "📝 *СОЗДАНИЕ НОВОГО ДОСЬЕ*\n\n"
        "Шаг 1 из 5: Введите *имя и фамилию*:\n"
        "Пример: *Иван Иванов*\n\n"
        "Или отправьте /cancel для отмены",
        parse_mode='Markdown'
    )
    return NAME

async def get_name(update: Update, context):
    """Получение имени"""
    text = update.message.text.strip()
    
    if not text:
        await update.message.reply_text(
            "❌ Имя не может быть пустым. Пожалуйста, введите имя и фамилию:",
            parse_mode='Markdown'
        )
        return NAME
    
    context.user_data['name'] = text
    logger.info(f"Получено имя: {text}")
    
    await update.message.reply_text(
        "Шаг 2 из 5: Введите *должность*:\n"
        "Пример: *Менеджер по продажам*\n\n"
        "Или отправьте /cancel для отмены",
        parse_mode='Markdown'
    )
    return POSITION

async def get_position(update: Update, context):
    """Получение должности"""
    text = update.message.text.strip()
    
    if not text:
        await update.message.reply_text(
            "❌ Должность не может быть пустой. Пожалуйста, введите должность:",
            parse_mode='Markdown'
        )
        return POSITION
    
    context.user_data['position'] = text
    logger.info(f"Получена должность: {text}")
    
    await update.message.reply_text(
        "Шаг 3 из 5: Введите *комментарий*:\n"
        "Пример: *Познакомились на конференции*\n\n"
        "Или отправьте /skip чтобы пропустить\n"
        "Или /cancel для отмены",
        parse_mode='Markdown'
    )
    return COMMENT

async def get_comment(update: Update, context):
    """Получение комментария"""
    text = update.message.text.strip()
    
    if text.lower() == '/skip':
        context.user_data['comment'] = ""
        logger.info("Комментарий пропущен")
    else:
        context.user_data['comment'] = text
        logger.info(f"Получен комментарий: {text[:50]}...")
    
    await update.message.reply_text(
        "Шаг 4 из 5: Введите *ключевые слова* через запятую:\n"
        "Пример: *IT, конференция, клиент, друг*\n\n"
        "Или отправьте /cancel для отмены",
        parse_mode='Markdown'
    )
    return TAGS

async def get_tags(update: Update, context):
    """Получение ключевых слов"""
    text = update.message.text.strip()
    
    if not text:
        await update.message.reply_text(
            "❌ Ключевые слова не могут быть пустыми. Пожалуйста, введите ключевые слова:",
            parse_mode='Markdown'
        )
        return TAGS
    
    context.user_data['tags'] = text
    logger.info(f"Получены теги: {text}")
    
    await update.message.reply_text(
        "Шаг 5 из 5: Отправьте *фотографию* человека:\n\n"
        "Или отправьте /skip чтобы продолжить без фото\n"
        "Или /cancel для отмены",
        parse_mode='Markdown'
    )
    return PHOTO

async def get_photo(update: Update, context):
    """Обработка фото"""
    try:
        # Сохраняем фото
        photo_file = await update.message.photo[-1].get_file()
        photo_id = str(uuid.uuid4())[:8]
        photo_path = f"photos/{photo_id}.jpg"
        
        await photo_file.download_to_drive(photo_path)
        context.user_data['photo_path'] = photo_path
        logger.info(f"✅ Фото сохранено: {photo_path}")
        
    except Exception as e:
        logger.error(f"❌ Ошибка сохранения фото: {e}")
        await update.message.reply_text(
            "❌ Ошибка при сохранении фото. Продолжаем без фото.",
            parse_mode='Markdown'
        )
        context.user_data['photo_path'] = ""
    
    # Сохраняем контакт
    await save_and_show_contact(update.message, context)
    return ConversationHandler.END

async def skip_photo(update: Update, context):
    """Пропуск фото"""
    context.user_data['photo_path'] = ""
    logger.info("Фото пропущено")
    
    # Сохраняем контакт
    await save_and_show_contact(update.message, context)
    return ConversationHandler.END

async def save_and_show_contact(message, context):
    """Сохранение контакта и показ карточки"""
    # Сохраняем контакт в базу (пока без дня рождения)
    contact_id = save_contact(
        context.user_data.get('name', ''),
        context.user_data.get('position', ''),
        context.user_data.get('comment', ''),
        context.user_data.get('tags', ''),
        context.user_data.get('photo_path', ''),
        "",  # Пока без дня рождения
        ""   # Пока без года
    )
    
    if not contact_id:
        await message.reply_text(
            "❌ Ошибка сохранения контакта. Попробуйте снова.",
            reply_markup=get_main_menu()
        )
        context.user_data.clear()
        return
    
    # Сохраняем ID контакта для возможного добавления дня рождения
    context.user_data['current_contact_id'] = contact_id
    
    # Показываем меню для добавления дня рождения
    await message.reply_text(
        f"✅ *Основная информация сохранена!*\n\n"
        f"🆔 ID контакта: *{contact_id}*\n\n"
        f"Хотите добавить *день рождения*?",
        parse_mode='Markdown',
        reply_markup=get_birthday_menu()
    )

# ========== ПОИСК КОНТАКТОВ ==========
async def find_command(update: Update, context):
    """Улучшенный поиск контактов - команда /find"""
    if not context.args:
        await update.message.reply_text(
            "🔍 *ПОИСК КОНТАКТОВ*\n\n"
            "Введите что искать:\n"
            "`/find [запрос]`\n\n"
            "Примеры:\n"
            "`/find Иван` - поиск по имени\n"
            "`/find менеджер` - поиск по должности\n"
            "`/find 15.03` - поиск по дню рождения\n"
            "`/find конференция` - поиск по ключевым словам",
            parse_mode='Markdown'
        )
        return
    
    search_query = ' '.join(context.args)
    results = find_contacts(search_query)
    
    if not results:
        await update.message.reply_text(
            f"🔍 *Результаты поиска по запросу:* `{search_query}`\n\n"
            "😔 Ничего не найдено.\n\n"
            "Попробуйте:\n"
            "• Другое ключевое слово\n"
            "• Часть имени\n"
            "• Ключевое слово из тегов\n"
            "• Дату рождения в формате ДД.ММ",
            parse_mode='Markdown'
        )
        return
    
    if len(results) == 1:
        # Если найден один контакт - показываем полную карточку
        await show_contact_card(update.message, results[0], with_edit_button=True)
    else:
        # Если найдено несколько - показываем список
        response = f"🔍 *Результаты поиска:* `{search_query}`\n"
        response += f"*Найдено контактов:* {len(results)}\n\n"
        
        for i, contact in enumerate(results[:10], 1):
            response += f"{i}. *{contact['name']}*\n"
            response += f"   💼 {contact['position']}\n"
            tags = contact.get('tags', '')
            if tags:
                response += f"   🏷️ {tags[:30]}...\n"
            response += f"   🆔 {contact['id']}\n\n"
        
        if len(results) > 10:
            response += f"📄 ... и еще {len(results) - 10} контактов\n"
        
        response += "\nДля просмотра полной информации:\n"
        response += "• Нажмите на ID контакта для поиска\n"
        response += "• Или используйте `/find [ID]`"
        
        await update.message.reply_text(response, parse_mode='Markdown')

async def list_command(update: Update, context):
    """Команда /list - показать все контакты"""
    await show_all_contacts(update.message)

# ========== ОБРАБОТКА ДНЯ РОЖДЕНИЯ ==========
def parse_birthday_date(text):
    """Парсинг даты рождения из текста"""
    text = text.strip()
    
    # Формат ДД.ММ.ГГГГ
    if len(text) == 10 and text[2] == '.' and text[5] == '.':
        try:
            day = int(text[:2])
            month = int(text[3:5])
            year = int(text[6:])
            
            if 1 <= day <= 31 and 1 <= month <= 12 and 1900 <= year <= 2100:
                return day, month, year
        except:
            pass
    
    # Формат ДД.ММ
    elif len(text) == 5 and text[2] == '.':
        try:
            day = int(text[:2])
            month = int(text[3:])
            
            if 1 <= day <= 31 and 1 <= month <= 12:
                return day, month, None
        except:
            pass
    
    return None, None, None

async def handle_birthday_input(update: Update, context):
    """Обработка ввода дня рождения"""
    text = update.message.text.strip()
    
    if text.lower() == '/skip':
        # Пропускаем день рождения
        contact_id = context.user_data.get('current_contact_id')
        if contact_id:
            contact = get_contact_by_id(contact_id)
            if contact:
                await show_contact_card(update.message, contact, with_edit_button=True)
            else:
                await update.message.reply_text("✅ Контакт сохранен.", reply_markup=get_main_menu())
        context.user_data.clear()
        return
    
    # Парсим дату
    day, month, year = parse_birthday_date(text)
    
    if day is None or month is None:
        await update.message.reply_text(
            "❌ Неверный формат. Введите дату в формате:\n"
            "• *ДД.ММ.ГГГГ* (полная дата)\n"
            "• *ДД.ММ* (без года)\n\n"
            "Пример: *15.03.1990* или *20.12*\n\n"
            "Или отправьте /skip чтобы пропустить",
            parse_mode='Markdown'
        )
        return
    
    contact_id = context.user_data.get('current_contact_id')
    if not contact_id:
        await update.message.reply_text("❌ Ошибка: контакт не найден.", reply_markup=get_main_menu())
        context.user_data.clear()
        return
    
    # Формируем строки для сохранения
    birthday_str = f"{day:02d}.{month:02d}"
    year_str = str(year) if year else ""
    
    # Обновляем день рождения
    if update_contact_birthday(contact_id, birthday_str, year_str):
        contact = get_contact_by_id(contact_id)
        if contact:
            await show_contact_card(update.message, contact, with_edit_button=True)
        else:
            await update.message.reply_text(f"✅ День рождения сохранен.", reply_markup=get_main_menu())
    else:
        await update.message.reply_text("❌ Ошибка сохранения дня рождения.", reply_markup=get_main_menu())
    
    context.user_data.clear()

# ========== ОБРАБОТКА РЕДАКТИРОВАНИЯ ==========
async def handle_edit_input(update: Update, context):
    """Обработка ввода при редактировании"""
    text = update.message.text.strip()
    contact_id = context.user_data.get('editing_contact_id')
    field = context.user_data.get('editing_field')
    
    if not contact_id or not field:
        await update.message.reply_text("❌ Ошибка. Начните редактирование заново.")
        context.user_data.clear()
        return
    
    if text.lower() == '/cancel':
        await update.message.reply_text("❌ Редактирование отменено.", reply_markup=get_main_menu())
        context.user_data.clear()
        return
    
    if text.lower() == '/delete':
        text = ""  # Удаляем значение
    
    # Обновляем поле
    success = False
    if field == 'birthday':
        if text == "":
            # Удаляем и дату, и год
            success1 = update_contact_field(contact_id, 'birthday', '')
            success2 = update_contact_field(contact_id, 'birthday_year', '')
            success = success1 and success2
        else:
            # Парсим новую дату
            day, month, year = parse_birthday_date(text)
            if day is None or month is None:
                await update.message.reply_text(
                    "❌ Неверный формат даты. Используйте:\n"
                    "• ДД.ММ.ГГГГ (полная дата)\n"
                    "• ДД.ММ (без года)\n\n"
                    "Попробуйте снова:",
                    parse_mode='Markdown'
                )
                return
            
            birthday_str = f"{day:02d}.{month:02d}"
            year_str = str(year) if year else ""
            
            success1 = update_contact_field(contact_id, 'birthday', birthday_str)
            success2 = update_contact_field(contact_id, 'birthday_year', year_str)
            success = success1 and success2
    elif field == 'comment':
        success = update_contact_comment(contact_id, text)
    elif field == 'tags':
        success = update_contact_tags(contact_id, text)
    
    if success:
        contact = get_contact_by_id(contact_id)
        if contact:
            await update.message.reply_text(
                f"✅ Поле '{field}' обновлено!\n\n"
                f"Что еще отредактировать?",
                reply_markup=get_edit_menu(contact_id)
            )
        else:
            await update.message.reply_text("✅ Изменения сохранены.", reply_markup=get_main_menu())
    else:
        await update.message.reply_text("❌ Ошибка сохранения изменений.", reply_markup=get_main_menu())
    
    context.user_data.clear()

async def handle_edit_photo(update: Update, context):
    """Обработка нового фото при редактировании"""
    contact_id = context.user_data.get('editing_contact_id')
    
    if not contact_id:
        await update.message.reply_text("❌ Ошибка. Начните редактирование заново.")
        context.user_data.clear()
        return
    
    try:
        # Сохраняем новое фото
        photo_file = await update.message.photo[-1].get_file()
        photo_id = str(uuid.uuid4())[:8]
        photo_path = f"photos/{photo_id}.jpg"
        
        await photo_file.download_to_drive(photo_path)
        
        # Обновляем путь к фото
        if update_contact_photo(contact_id, photo_path):
            contact = get_contact_by_id(contact_id)
            if contact:
                await update.message.reply_text(
                    f"✅ Фото обновлено!\n\n"
                    f"Что еще отредактировать?",
                    reply_markup=get_edit_menu(contact_id)
                )
            else:
                await update.message.reply_text("✅ Фото обновлено.", reply_markup=get_main_menu())
        else:
            await update.message.reply_text("❌ Ошибка обновления фото.", reply_markup=get_main_menu())
    
    except Exception as e:
        logger.error(f"❌ Ошибка сохранения фото: {e}")
        await update.message.reply_text("❌ Ошибка сохранения фото.", reply_markup=get_main_menu())
    
    context.user_data.clear()

async def skip_edit_photo(update: Update, context):
    """Пропуск изменения фото"""
    contact_id = context.user_data.get('editing_contact_id')
    
    if contact_id:
        contact = get_contact_by_id(contact_id)
        if contact:
            await update.message.reply_text(
                f"✅ Фото оставлено без изменений!\n\n"
                f"Что еще отредактировать?",
                reply_markup=get_edit_menu(contact_id)
            )
        else:
            await update.message.reply_text("✅ Редактирование завершено.", reply_markup=get_main_menu())
    
    context.user_data.clear()

async def edit_command(update: Update, context):
    """Команда /edit - редактировать контакт по ID"""
    if not context.args:
        await update.message.reply_text(
            "✏️ *РЕДАКТИРОВАНИЕ КОНТАКТА*\n\n"
            "Введите ID контакта для редактирования:\n"
            "`/edit [ID_контакта]`\n\n"
            "Чтобы узнать ID контакта:\n"
            "• Используйте `/find [имя]`\n"
            "• ID указан в карточке контакта",
            parse_mode='Markdown'
        )
        return
    
    contact_id = context.args[0]
    contact = get_contact_by_id(contact_id)
    
    if not contact:
        await update.message.reply_text(
            f"❌ Контакт с ID `{contact_id}` не найден.\n\n"
            f"Проверьте правильность ID или используйте `/find [имя]`",
            parse_mode='Markdown'
        )
        return
    
    await update.message.reply_text(
        f"✏️ *РЕДАКТИРОВАНИЕ КОНТАКТА*\n\n"
        f"👤 {contact['name']}\n"
        f"💼 {contact['position']}\n"
        f"🆔 ID: {contact_id}\n\n"
        f"Выберите что отредактировать:",
        reply_markup=get_edit_menu(contact_id)
    )

async def cancel(update: Update, context):
    """Отмена любого действия"""
    context.user_data.clear()
    await update.message.reply_text(
        "❌ Действие отменено.\n\n"
        "Выберите следующее действие:",
        reply_markup=get_main_menu()
    )
    return ConversationHandler.END

# ========== ОБРАБОТКА СООБЩЕНИЙ ==========
async def handle_message(update: Update, context):
    """Обработка текстовых сообщений"""
    text = update.message.text.strip()
    
    # Проверяем, не является ли это частью ConversationHandler
    if context.user_data.get('awaiting_birthday'):
        await handle_birthday_input(update, context)
    elif context.user_data.get('editing_field'):
        if context.user_data['editing_field'] == 'photo':
            pass  # Фото обрабатывается отдельно
        else:
            await handle_edit_input(update, context)
    else:
        await update.message.reply_text(
            "🤔 Не понял команду.\n\n"
            "Используйте /help для списка команд или нажмите /start для главного меню.",
            reply_markup=get_main_menu()
        )

# ========== ГЛАВНАЯ ФУНКЦИЯ ==========
def main():
    """Основная функция"""
    # Инициализация базы данных
    init_database()
    
    # Создание приложения
    application = Application.builder().token(TOKEN).build()
    
    # ConversationHandler для добавления контакта
    conv_handler = ConversationHandler(
        entry_points=[CommandHandler('add', add_command)],
        states={
            NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_name)],
            POSITION: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_position)],
            COMMENT: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_comment),
                     CommandHandler('skip', get_comment)],
            TAGS: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_tags)],
            PHOTO: [MessageHandler(filters.PHOTO, get_photo),
                   CommandHandler('skip', skip_photo)],
        },
        fallbacks=[CommandHandler('cancel', cancel)],
        allow_reentry=True
    )
    
    # Регистрация обработчиков
    application.add_handler(CommandHandler('start', start))
    application.add_handler(CommandHandler('help', help_command))
    application.add_handler(conv_handler)
    application.add_handler(CommandHandler('find', find_command))
    application.add_handler(CommandHandler('list', list_command))
    application.add_handler(CommandHandler('edit', edit_command))
    application.add_handler(CommandHandler('cancel', cancel))
    
    # Обработчик кнопок
    application.add_handler(CallbackQueryHandler(button_handler))
    
    # Обработчик фото для редактирования
    application.add_handler(MessageHandler(filters.PHOTO, handle_edit_photo))
    
    # Обработчик команд для пропуска редактирования фото
    application.add_handler(CommandHandler('skip', skip_edit_photo))
    
    # Обработчик текстовых сообщений (должен быть последним)
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    
    # Запуск бота
    logger.info("🤖 Бот запущен...")
    application.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == '__main__':
    main()