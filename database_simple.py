import sqlite3
import csv
import os
import logging

logger = logging.getLogger(__name__)

# Пути к базам данных
EXCEL_DB = "people_db.csv"
REMINDERS_DB = "reminders.db"
PHOTOS_DIR = "photos"

def init_database():
    """Инициализация базы данных"""
    try:
        # Создаем папку для фото
        os.makedirs(PHOTOS_DIR, exist_ok=True)
        
        # Инициализируем CSV файл если его нет
        if not os.path.exists(EXCEL_DB):
            with open(EXCEL_DB, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow([
                    'id', 'name', 'position', 'company', 'meeting_date',
                    'meeting_place', 'birthday', 'tags', 'next_action',
                    'photo_path', 'created_at'
                ])
            logger.info(f"✅ CSV база данных создана: {EXCEL_DB}")
        
        # Инициализируем SQLite базу для напоминаний
        conn = sqlite3.connect(REMINDERS_DB)
        cursor = conn.cursor()
        
        # Создаем таблицу напоминаний
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS reminders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            person_id INTEGER,
            chat_id INTEGER,
            action TEXT,
            reminder_date TEXT,
            reminder_time TEXT,
            status TEXT DEFAULT 'pending',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (person_id) REFERENCES people_db(id)
        )
        ''')
        
        # Создаем таблицу людей в SQLite (для связей)
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS people_db (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            position TEXT,
            company TEXT,
            meeting_date TEXT,
            meeting_place TEXT,
            birthday TEXT,
            tags TEXT,
            next_action TEXT,
            photo_path TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        ''')
        
        conn.commit()
        conn.close()
        logger.info(f"✅ База напоминаний инициализирована: {REMINDERS_DB}")
        
    except Exception as e:
        logger.error(f"❌ Ошибка инициализации базы данных: {e}")
        raise

def add_person(name, position, company, meeting_date=None, meeting_place='', 
               birthday='', tags='', next_action='', photo_path=None):
    """Добавление нового человека в базу"""
    try:
        # Добавляем в CSV
        import uuid
        from datetime import datetime
        
        person_id = str(uuid.uuid4())[:8]  # Генерируем короткий ID
        
        with open(EXCEL_DB, 'a', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow([
                person_id, name, position, company,
                meeting_date or datetime.now().strftime("%Y-%m-%d"),
                meeting_place, birthday, tags, next_action,
                photo_path or '', datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            ])
        
        # Также добавляем в SQLite для связей
        conn = sqlite3.connect(REMINDERS_DB)
        cursor = conn.cursor()
        
        cursor.execute('''
        INSERT INTO people_db (name, position, company, meeting_date, 
                               meeting_place, birthday, tags, next_action, photo_path)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (name, position, company, meeting_date, meeting_place, 
              birthday, tags, next_action, photo_path))
        
        sqlite_id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        logger.info(f"✅ Человек добавлен: {name} (CSV ID: {person_id}, SQLite ID: {sqlite_id})")
        return sqlite_id  # Возвращаем SQLite ID для связей
        
    except Exception as e:
        logger.error(f"❌ Ошибка добавления человека: {e}")
        return None

def find_people(search_query):
    """Поиск людей по запросу"""
    results = []
    try:
        with open(EXCEL_DB, 'r', newline='', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                # Поиск по всем текстовым полям
                search_lower = search_query.lower()
                if (search_lower in row['name'].lower() or
                    search_lower in row['position'].lower() or
                    search_lower in row['company'].lower() or
                    search_lower in row['tags'].lower()):
                    results.append(row)
        
        logger.info(f"🔍 Найдено {len(results)} человек по запросу: '{search_query}'")
        return results
        
    except Exception as e:
        logger.error(f"❌ Ошибка поиска: {e}")
        return []

def get_person_by_id(person_id):
    """Получение человека по ID"""
    try:
        # Ищем в SQLite
        conn = sqlite3.connect(REMINDERS_DB)
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM people_db WHERE id = ?', (person_id,))
        columns = [description[0] for description in cursor.description]
        row = cursor.fetchone()
        conn.close()
        
        if row:
            person_dict = dict(zip(columns, row))
            logger.info(f"✅ Найден человек по ID {person_id}: {person_dict.get('name')}")
            return person_dict
            
        # Если не нашли в SQLite, ищем в CSV
        with open(EXCEL_DB, 'r', newline='', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                if row['id'] == str(person_id):
                    logger.info(f"✅ Найден человек по ID {person_id} в CSV: {row['name']}")
                    return row
        
        return None
        
    except Exception as e:
        logger.error(f"❌ Ошибка получения человека по ID {person_id}: {e}")
        return None

def get_all_people():
    """Получение всех людей"""
    results = []
    try:
        with open(EXCEL_DB, 'r', newline='', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                results.append(row)
        
        logger.info(f"📋 Получено {len(results)} человек из базы")
        return results
        
    except Exception as e:
        logger.error(f"❌ Ошибка получения всех людей: {e}")
        return []

def delete_person(person_id):
    """Удаление человека по ID"""
    try:
        # Удаляем из SQLite
        conn = sqlite3.connect(REMINDERS_DB)
        cursor = conn.cursor()
        cursor.execute('DELETE FROM people_db WHERE id = ?', (person_id,))
        deleted_rows = cursor.rowcount
        conn.commit()
        
        # Также удаляем связанные напоминания
        cursor.execute('DELETE FROM reminders WHERE person_id = ?', (person_id,))
        conn.commit()
        conn.close()
        
        if deleted_rows > 0:
            logger.info(f"🗑️ Человек удален из SQLite: ID {person_id}")
            
        # Удаляем из CSV
        temp_file = EXCEL_DB + '.tmp'
        deleted = False
        
        with open(EXCEL_DB, 'r', newline='', encoding='utf-8') as f_in, \
             open(temp_file, 'w', newline='', encoding='utf-8') as f_out:
            
            reader = csv.reader(f_in)
            writer = csv.writer(f_out)
            
            header = next(reader)
            writer.writerow(header)
            
            for row in reader:
                if len(row) > 0 and row[0] != str(person_id):
                    writer.writerow(row)
                else:
                    deleted = True
        
        if deleted:
            os.replace(temp_file, EXCEL_DB)
            logger.info(f"🗑️ Человек удален из CSV: ID {person_id}")
            return True
        else:
            if os.path.exists(temp_file):
                os.remove(temp_file)
            return False
            
    except Exception as e:
        logger.error(f"❌ Ошибка удаления человека ID {person_id}: {e}")
        if os.path.exists(temp_file):
            os.remove(temp_file)
        return False

def update_photo_path(person_id, photo_path):
    """Обновление пути к фото"""
    try:
        conn = sqlite3.connect(REMINDERS_DB)
        cursor = conn.cursor()
        cursor.execute(
            'UPDATE people_db SET photo_path = ? WHERE id = ?',
            (photo_path, person_id)
        )
        conn.commit()
        conn.close()
        logger.info(f"📸 Путь к фото обновлен для ID {person_id}")
        return True
    except Exception as e:
        logger.error(f"❌ Ошибка обновления фото для ID {person_id}: {e}")
        return False

# Функции для напоминаний
def add_reminder(person_id, chat_id, action, date_str, time_str):
    """Добавление напоминания"""
    try:
        conn = sqlite3.connect(REMINDERS_DB)
        cursor = conn.cursor()
        
        cursor.execute('''
        INSERT INTO reminders (person_id, chat_id, action, reminder_date, reminder_time)
        VALUES (?, ?, ?, ?, ?)
        ''', (person_id, chat_id, action, date_str, time_str))
        
        reminder_id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        logger.info(f"🔔 Напоминание добавлено: ID {reminder_id} для человека {person_id}")
        return reminder_id
        
    except Exception as e:
        logger.error(f"❌ Ошибка добавления напоминания: {e}")
        return None

def get_pending_reminders():
    """Получение ожидающих напоминаний"""
    try:
        conn = sqlite3.connect(REMINDERS_DB)
        cursor = conn.cursor()
        
        cursor.execute('''
        SELECT id, person_id, chat_id, action, reminder_date, reminder_time, status
        FROM reminders
        WHERE status = 'pending'
        AND (reminder_date || ' ' || reminder_time) <= datetime('now', 'localtime')
        ''')
        
        reminders = cursor.fetchall()
        conn.close()
        
        logger.info(f"⏰ Найдено {len(reminders)} ожидающих напоминаний")
        return reminders
        
    except Exception as e:
        logger.error(f"❌ Ошибка получения напоминаний: {e}")
        return []

def mark_reminder_sent(reminder_id):
    """Отметка напоминания как отправленного"""
    try:
        conn = sqlite3.connect(REMINDERS_DB)
        cursor = conn.cursor()
        
        cursor.execute('''
        UPDATE reminders SET status = 'sent' WHERE id = ?
        ''', (reminder_id,))
        
        conn.commit()
        conn.close()
        
        logger.info(f"✅ Напоминание {reminder_id} отмечено как отправленное")
        return True
        
    except Exception as e:
        logger.error(f"❌ Ошибка обновления напоминания {reminder_id}: {e}")
        return False