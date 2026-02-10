import telebot
from telebot import types
import sqlite3
import json
import os
from datetime import datetime

# ================== НАСТРОЙКИ ==================
TOKEN = "8357131985:AAFsEridXEM1fSpItQc0U4DXWWjhkPu6yZA"       
ADMIN_ID = 8224608378                     
CHANNEL_ID = -1003114705001

DATA_DIR = "data"
DB_PATH = os.path.join(DATA_DIR, "cars.db")

os.makedirs(DATA_DIR, exist_ok=True)

bot = telebot.TeleBot(TOKEN)

# ================== БАЗА ДАННЫХ ==================
def init_db():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute('''
        CREATE TABLE IF NOT EXISTS ads (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            username TEXT,
            brand TEXT,
            model TEXT,
            year TEXT,
            gearbox TEXT,
            mileage TEXT,
            price TEXT,
            city TEXT,
            description TEXT,
            photos TEXT,
            created_at TEXT,
            posted INTEGER DEFAULT 0
        )
    ''')
    conn.commit()
    conn.close()

init_db()

sessions = {}

# ================== ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ ==================
def save_ad(user_id, username, data):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        '''INSERT INTO ads (user_id, username, brand, model, year, gearbox, mileage, price, city, description, photos, created_at, posted)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0)''',
        (user_id, username, data.get('brand'), data.get('model'), data.get('year'), data.get('gearbox'), data.get('mileage'), data.get('price'), data.get('city'), data.get('description'), json.dumps(data.get('photos', [])), datetime.utcnow().isoformat())
    )
    ad_id = cur.lastrowid
    conn.commit()
    conn.close()
    return ad_id

def build_caption(ad):
    lines = [f"#{ad['id']} {ad['brand']} {ad['model']} ({ad['year']})"]
    lines.append(f"Коробка: {ad['gearbox']} | Пробег: {ad['mileage']}")
    lines.append(f"Цена: {ad['price']} | Город: {ad['city']}")
    lines.append(f"\n{ad['description']}")
    return "\n".join(lines)

def get_ads_filtered(filters):
    query = "SELECT id, brand, model, year, gearbox, mileage, price, city, description, photos FROM ads WHERE 1=1"
    params = []
    if filters.get('brand'):
        query += " AND brand LIKE ?"
        params.append(f"%{filters['brand']}%")
    if filters.get('city'):
        query += " AND city LIKE ?"
        params.append(f"%{filters['city']}%")
    if filters.get('year'):
        query += " AND year LIKE ?"
        params.append(f"%{filters['year']}%")

    query += " ORDER BY id DESC LIMIT 10"

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()

    ads = []
    for r in rows:
        ads.append({
            'id': r[0], 'brand': r[1], 'model': r[2], 'year': r[3], 'gearbox': r[4], 'mileage': r[5], 'price': r[6], 'city': r[7], 'description': r[8], 'photos': json.loads(r[9]) if r[9] else []
        })
    return ads

# ================== КОМАНДЫ ==================
@bot.message_handler(commands=['start'])
def start(message):
    bot.send_message(message.chat.id, "🚗 Добро пожаловать!\n/new — создать объявление\n/filter — найти машину по параметрам")

@bot.message_handler(commands=['new'])
def cmd_new(message):
    sessions[message.from_user.id] = {'step': 'brand', 'data': {'photos': []}}
    bot.send_message(message.chat.id, 'Введите марку автомобиля (например: Toyota):')

@bot.message_handler(commands=['filter'])
def cmd_filter(message):
    sessions[message.from_user.id] = {'step': 'filter_brand', 'filters': {}}
    bot.send_message(message.chat.id, '🔍 Введите марку (или оставьте пусто, если не важно):')

# ================== СОЗДАНИЕ ОБЪЯВЛЕНИЯ ==================
@bot.message_handler(content_types=['text'])
def handle_text(message):
    uid = message.from_user.id
    if uid not in sessions:
        return

    sess = sessions[uid]

    # Фильтрация
    if sess.get('step', '').startswith('filter_'):
        step = sess['step']
        if step == 'filter_brand':
            sess['filters']['brand'] = message.text.strip()
            sess['step'] = 'filter_city'
            bot.send_message(message.chat.id, 'Введите город (или оставьте пусто):')
            return
        if step == 'filter_city':
            sess['filters']['city'] = message.text.strip()
            sess['step'] = 'filter_year'
            bot.send_message(message.chat.id, 'Введите год (или оставьте пусто):')
            return
        if step == 'filter_year':
            sess['filters']['year'] = message.text.strip()
            ads = get_ads_filtered(sess['filters'])
            if not ads:
                bot.send_message(message.chat.id, '🚫 Объявлений не найдено.')
            else:
                for ad in ads:
                    caption = build_caption(ad)
                    photos = ad.get('photos', [])
                    if photos:
                        media = [types.InputMediaPhoto(fid) for fid in photos]
                        media[0].caption = caption
                        bot.send_media_group(message.chat.id, media)
                    else:
                        bot.send_message(message.chat.id, caption)
            del sessions[uid]
            return

    # Создание объявления
    step = sess['step']
    data = sess['data']

    if step == 'brand':
        data['brand'] = message.text.strip()
        sess['step'] = 'model'
        bot.send_message(message.chat.id, 'Введите модель:')
        return
    if step == 'model':
        data['model'] = message.text.strip()
        sess['step'] = 'year'
        bot.send_message(message.chat.id, 'Введите год выпуска:')
        return
    if step == 'year':
        data['year'] = message.text.strip()
        sess['step'] = 'gearbox'
        bot.send_message(message.chat.id, 'Тип коробки (автомат / механика):')
        return
    if step == 'gearbox':
        data['gearbox'] = message.text.strip()
        sess['step'] = 'mileage'
        bot.send_message(message.chat.id, 'Введите пробег (например: 120000 км):')
        return
    if step == 'mileage':
        data['mileage'] = message.text.strip()
        sess['step'] = 'price'
        bot.send_message(message.chat.id, 'Введите цену:')
        return
    if step == 'price':
        data['price'] = message.text.strip()
        sess['step'] = 'city'
        bot.send_message(message.chat.id, 'Введите город:')
        return
    if step == 'city':
        data['city'] = message.text.strip()
        sess['step'] = 'description'
        bot.send_message(message.chat.id, 'Добавьте описание автомобиля:')
        return
    if step == 'description':
        data['description'] = message.text.strip()
        sess['step'] = 'photos'
        bot.send_message(message.chat.id, 'Отправьте фото автомобиля. Когда закончите — /done')
        return

@bot.message_handler(content_types=['photo'])
def handle_photo(message):
    uid = message.from_user.id
    if uid not in sessions:
        return
    sess = sessions[uid]
    if sess['step'] == 'photos':
        file_id = message.photo[-1].file_id
        sess['data']['photos'].append(file_id)
        bot.send_message(message.chat.id, f"Фото добавлено ({len(sess['data']['photos'])})")

@bot.message_handler(commands=['done'])
def cmd_done(message):
    uid = message.from_user.id
    if uid not in sessions:
        return
    sess = sessions[uid]
    if sess['step'] != 'photos':
        bot.send_message(message.chat.id, 'Завершить можно только после добавления фото.')
        return

    ad_id = save_ad(uid, message.from_user.username or '', sess['data'])
    bot.send_message(message.chat.id, f"✅ Объявление #{ad_id} создано и сохранено.")
    del sessions[uid]

# ================== ЗАПУСК ==================
if __name__ == '__main__':
    print('Bot started with filters & categories...')
    bot.infinity_polling()