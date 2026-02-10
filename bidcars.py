# import telebot
# from telebot import types
# import sqlite3
# import os
# from datetime import datetime

# # ========== CONFIGURATION ==========
# # Replace with your bot token before running
# TOKEN = "8228705823:AAH7JAgZI4BjjHsu_5gUQbPUceyvPwlAA3o"
# ADMIN_IDS = [8224608378]  # Put your Telegram user id(s) here as integers

# # Create uploads folder for photos
# UPLOAD_DIR = 'uploads'
# os.makedirs(UPLOAD_DIR, exist_ok=True)

# bot = telebot.TeleBot(TOKEN)

# # ========== DATABASE ==========
# DB_PATH = 'bidcars.db'

# def init_db():
#     conn = sqlite3.connect(DB_PATH)
#     cur = conn.cursor()
#     cur.execute('''
#     CREATE TABLE IF NOT EXISTS users (
#         id INTEGER PRIMARY KEY,
#         username TEXT,
#         first_name TEXT,
#         last_name TEXT
#     )
#     ''')
#     cur.execute('''
#     CREATE TABLE IF NOT EXISTS listings (
#         id INTEGER PRIMARY KEY AUTOINCREMENT,
#         owner_id INTEGER,
#         title TEXT,
#         description TEXT,
#         start_price REAL,
#         created_at TEXT,
#         active INTEGER DEFAULT 1
#     )
#     ''')
#     cur.execute('''
#     CREATE TABLE IF NOT EXISTS photos (
#         id INTEGER PRIMARY KEY AUTOINCREMENT,
#         listing_id INTEGER,
#         file_path TEXT
#     )
#     ''')
#     cur.execute('''
#     CREATE TABLE IF NOT EXISTS bids (
#         id INTEGER PRIMARY KEY AUTOINCREMENT,
#         listing_id INTEGER,
#         bidder_id INTEGER,
#         amount REAL,
#         created_at TEXT
#     )
#     ''')
#     conn.commit()
#     conn.close()

# init_db()

# # ========== HELPERS ==========

# def save_user(user):
#     conn = sqlite3.connect(DB_PATH)
#     cur = conn.cursor()
#     cur.execute('REPLACE INTO users (id, username, first_name, last_name) VALUES (?, ?, ?, ?)',
#                 (user.id, user.username, user.first_name, user.last_name))
#     conn.commit()
#     conn.close()

# # Conversation state in memory (simple approach)
# USER_STATE = {}
# # Structure example for creating listing:
# # USER_STATE[user_id] = {'flow':'creating', 'step':'title'/'description'/'price'/'photos', 'temp':{...}}

# # ========== COMMANDS ==========

# @bot.message_handler(commands=['start'])
# def cmd_start(message):
#     save_user(message.from_user)
#     markup = types.ReplyKeyboardMarkup(row_width=2, resize_keyboard=True)
#     markup.add('Продать машину ✅', 'Смотреть лоты \U0001F4E6')
#     markup.add('/mylistings', '/help')
#     bot.send_message(message.chat.id, "Добро пожаловать в BidCars-подобный бот!\nВыберите действие:", reply_markup=markup)

# @bot.message_handler(commands=['help'])
# def cmd_help(message):
#     text = (
#         "Команды:\n"
#         "/start - Главное меню\n"
#         "/sell или нажать 'Продать машину' - создать объявление\n"
#         "/listings - показать активные лоты\n"
#         "/mylistings - ваши лоты\n"
#         "/cancel - отменить текущее действие\n"
#     )
#     bot.send_message(message.chat.id, text)

# @bot.message_handler(commands=['cancel'])
# def cmd_cancel(message):
#     USER_STATE.pop(message.from_user.id, None)
#     bot.send_message(message.chat.id, 'Действие отменено.', reply_markup=types.ReplyKeyboardRemove())

# @bot.message_handler(commands=['sell'])
# def cmd_sell(message):
#     save_user(message.from_user)
#     USER_STATE[message.from_user.id] = {'flow':'creating', 'step':'title', 'temp':{}}
#     bot.send_message(message.chat.id, 'Введите заголовок объявления (например: Toyota Camry 2015)')

# @bot.message_handler(commands=['listings'])
# def cmd_listings(message):
#     send_listings(message.chat.id)

# @bot.message_handler(commands=['mylistings'])
# def cmd_mylistings(message):
#     user_id = message.from_user.id
#     conn = sqlite3.connect(DB_PATH)
#     cur = conn.cursor()
#     cur.execute('SELECT id, title, start_price, active FROM listings WHERE owner_id = ? ORDER BY created_at DESC', (user_id,))
#     rows = cur.fetchall()
#     conn.close()
#     if not rows:
#         bot.send_message(message.chat.id, 'У вас пока нет лотов.')
#         return
#     for row in rows:
#         lid, title, price, active = row
#         text = f"ID: {lid}\n{title}\nСтарт: {price} сом\nАктивный: {'Да' if active else 'Нет'}"
#         kb = types.InlineKeyboardMarkup()
#         kb.add(types.InlineKeyboardButton('Просмотр', callback_data=f'view_{lid}'))
#         if active:
#             kb.add(types.InlineKeyboardButton('Завершить лот', callback_data=f'close_{lid}'))
#         bot.send_message(message.chat.id, text, reply_markup=kb)

# # ========== MESSAGE HANDLER FOR FLOWS ==========
# @bot.message_handler(func=lambda m: True, content_types=['text'])
# def handle_texts(message):
#     user_id = message.from_user.id
#     text = message.text

#     # Quick buttons
#     if text == 'Продать машину ✅':
#         return cmd_sell(message)
#     if text == 'Смотреть лоты \U0001F4E6' or text == 'Смотреть лоты':
#         return send_listings(message.chat.id)

#     state = USER_STATE.get(user_id)
#     if not state:
#         bot.send_message(message.chat.id, "Я не понимаю. Воспользуйтесь /help или /start")
#         return

#     # Creating listing flow
#     if state['flow'] == 'creating':
#         step = state['step']
#         if step == 'title':
#             state['temp']['title'] = text
#             state['step'] = 'description'
#             bot.send_message(message.chat.id, 'Теперь введите описание объявления:')
#             return
#         if step == 'description':
#             state['temp']['description'] = text
#             state['step'] = 'price'
#             bot.send_message(message.chat.id, 'Введите стартовую цену (числом, в сомах):')
#             return
#         if step == 'price':
#             try:
#                 price = float(text.replace(',', '.'))
#             except:
#                 bot.send_message(message.chat.id, 'Неверный формат цены. Введите число, например 1200000')
#                 return
#             state['temp']['start_price'] = price
#             state['step'] = 'photos'
#             state['temp']['photos'] = []
#             bot.send_message(message.chat.id, 'Прикрепите фото (можно несколько). Когда закончите, отправьте /done')
#             return

#     bot.send_message(message.chat.id, 'Я вас не понял в этом шаге. Отправьте /cancel чтобы отменить.')

# # Handler for /done when finishing photos
# @bot.message_handler(commands=['done'])
# def cmd_done(message):
#     user_id = message.from_user.id
#     state = USER_STATE.get(user_id)
#     if not state or state.get('flow') != 'creating' or state.get('step') != 'photos':
#         bot.send_message(message.chat.id, 'Нет ожидающего создания объявления.')
#         return
#     temp = state['temp']
#     # Save listing
#     conn = sqlite3.connect(DB_PATH)
#     cur = conn.cursor()
#     cur.execute('INSERT INTO listings (owner_id, title, description, start_price, created_at) VALUES (?, ?, ?, ?, ?)',
#                 (user_id, temp['title'], temp['description'], temp['start_price'], datetime.utcnow().isoformat()))
#     listing_id = cur.lastrowid
#     for p in temp.get('photos', []):
#         cur.execute('INSERT INTO photos (listing_id, file_path) VALUES (?, ?)', (listing_id, p))
#     conn.commit()
#     conn.close()
#     USER_STATE.pop(user_id, None)
#     bot.send_message(message.chat.id, f'Объявление создано (ID {listing_id}). Спасибо!')

# # Handler for photos during flow
# @bot.message_handler(content_types=['photo'])
# def handle_photos(message):
#     user_id = message.from_user.id
#     state = USER_STATE.get(user_id)
#     if not state or state.get('flow') != 'creating' or state.get('step') != 'photos':
#         bot.send_message(message.chat.id, 'Я не жду фото сейчас. Если хотите создать лот, нажмите /sell')
#         return
#     # Save biggest size
#     photo = message.photo[-1]
#     file_info = bot.get_file(photo.file_id)
#     downloaded = bot.download_file(file_info.file_path)
#     filename = os.path.join(UPLOAD_DIR, f"{user_id}_{int(datetime.utcnow().timestamp())}_{photo.file_id}.jpg")
#     with open(filename, 'wb') as f:
#         f.write(downloaded)
#     state['temp'].setdefault('photos', []).append(filename)
#     bot.send_message(message.chat.id, 'Фото сохранено. Прикрепите ещё или отправьте /done если закончили.')

# # ========== SENDING LISTINGS ==========

# def send_listings(chat_id, limit=10):
#     conn = sqlite3.connect(DB_PATH)
#     cur = conn.cursor()
#     cur.execute('SELECT id, title, start_price FROM listings WHERE active=1 ORDER BY created_at DESC LIMIT ?', (limit,))
#     rows = cur.fetchall()
#     conn.close()
#     if not rows:
#         bot.send_message(chat_id, 'Пока нет активных лотов.')
#         return
#     for r in rows:
#         lid, title, price = r
#         kb = types.InlineKeyboardMarkup()
#         kb.add(types.InlineKeyboardButton('Просмотр', callback_data=f'view_{lid}'))
#         bot.send_message(chat_id, f"ID {lid} — {title}\nСтарт: {price} сом", reply_markup=kb)

# # ========== CALLBACKS (view, bid, close) ==========

# @bot.callback_query_handler(func=lambda call: True)
# def cb_handler(call):
#     data = call.data
#     user_id = call.from_user.id
#     save_user(call.from_user)
#     if data.startswith('view_'):
#         lid = int(data.split('_',1)[1])
#         show_listing(call.message.chat.id, lid)
#     elif data.startswith('bid_'):
#         lid = int(data.split('_',1)[1])
#         ask_bid_amount(call.message.chat.id, call.from_user.id, lid)
#     elif data.startswith('close_'):
#         lid = int(data.split('_',1)[1])
#         close_listing(call.message.chat.id, call.from_user.id, lid)
#     elif data.startswith('highest_'):
#         lid = int(data.split('_',1)[1])
#         show_highest_bid(call.message.chat.id, lid)
#     bot.answer_callback_query(call.id)


# def show_listing(chat_id, listing_id):
#     conn = sqlite3.connect(DB_PATH)
#     cur = conn.cursor()
#     cur.execute('SELECT id, owner_id, title, description, start_price, created_at, active FROM listings WHERE id = ?', (listing_id,))
#     row = cur.fetchone()
#     if not row:
#         bot.send_message(chat_id, 'Лот не найден.')
#         conn.close()
#         return
#     lid, owner_id, title, description, start_price, created_at, active = row
#     # Photos
#     cur.execute('SELECT file_path FROM photos WHERE listing_id = ?', (lid,))
#     photos = cur.fetchall()
#     # Highest bid
#     cur.execute('SELECT MAX(amount) FROM bids WHERE listing_id = ?', (lid,))
#     hb = cur.fetchone()[0]
#     conn.close()
#     text = f"{title}\n\n{description}\n\nСтарт: {start_price} сом\nТекущая лучшая ставка: {hb if hb else 'нет ставок'}\nID: {lid}"
#     kb = types.InlineKeyboardMarkup()
#     kb.add(types.InlineKeyboardButton('Сделать ставку', callback_data=f'bid_{lid}'))
#     kb.add(types.InlineKeyboardButton('Показать лучшую ставку', callback_data=f'highest_{lid}'))
#     # Send media group if photos exist
#     if photos:
#         media = []
#         for p in photos:
#             if os.path.exists(p[0]):
#                 media.append(types.InputMediaPhoto(open(p[0], 'rb')))
#         try:
#             if media:
#                 bot.send_media_group(chat_id, media)
#         except Exception:
#             # ignore media errors
#             pass
#     bot.send_message(chat_id, text, reply_markup=kb)

# # Bidding flow: we ask the user in ephemeral state to send amount, then save it

# def ask_bid_amount(chat_id, user_id, listing_id):
#     USER_STATE[user_id] = {'flow':'bidding', 'listing_id': listing_id}
#     bot.send_message(chat_id, f'Отправьте сумму ставки для лота {listing_id} (числом). Отправьте /cancel чтобы отменить.')

# @bot.message_handler(func=lambda m: USER_STATE.get(m.from_user.id,{}).get('flow') == 'bidding')
# def handle_bid_amount(message):
#     user_id = message.from_user.id
#     state = USER_STATE.get(user_id)
#     listing_id = state.get('listing_id')
#     try:
#         amount = float(message.text.replace(',', '.'))
#     except:
#         bot.send_message(message.chat.id, 'Неверный формат. Введите число, например 1500000')
#         return
#     conn = sqlite3.connect(DB_PATH)
#     cur = conn.cursor()
#     # Check current highest
#     cur.execute('SELECT MAX(amount) FROM bids WHERE listing_id = ?', (listing_id,))
#     cur_max = cur.fetchone()[0]
#     # Also consider start_price
#     cur.execute('SELECT start_price, owner_id, active FROM listings WHERE id = ?', (listing_id,))
#     row = cur.fetchone()
#     if not row:
#         bot.send_message(message.chat.id, 'Лот не найден.')
#         conn.close()
#         USER_STATE.pop(user_id, None)
#         return
#     start_price, owner_id, active = row
#     if not active:
#         bot.send_message(message.chat.id, 'Этот лот уже закрыт.')
#         conn.close()
#         USER_STATE.pop(user_id, None)
#         return
#     min_allowed = cur_max + 1 if cur_max else start_price
#     if amount < min_allowed:
#         bot.send_message(message.chat.id, f'Ставка слишком низкая. Минимально допустимая: {min_allowed} сом')
#         conn.close()
#         return
#     cur.execute('INSERT INTO bids (listing_id, bidder_id, amount, created_at) VALUES (?, ?, ?, ?)',
#                 (listing_id, user_id, amount, datetime.utcnow().isoformat()))
#     conn.commit()
#     conn.close()
#     USER_STATE.pop(user_id, None)
#     bot.send_message(message.chat.id, f'Ставка {amount} сом принята. Удачи!')
#     # Notify owner
#     try:
#         bot.send_message(owner_id, f'Поступила новая ставка {amount} сом на ваш лот ID {listing_id}.')
#     except Exception:
#         pass


# def show_highest_bid(chat_id, listing_id):
#     conn = sqlite3.connect(DB_PATH)
#     cur = conn.cursor()
#     cur.execute('SELECT MAX(amount) FROM bids WHERE listing_id = ?', (listing_id,))
#     hb = cur.fetchone()[0]
#     if not hb:
#         bot.send_message(chat_id, 'Ставок ещё нет.')
#     else:
#         cur.execute('SELECT bidder_id, amount, created_at FROM bids WHERE listing_id = ? ORDER BY amount DESC LIMIT 1', (listing_id,))
#         r = cur.fetchone()
#         bot.send_message(chat_id, f'Лучшая ставка: {r[1]} сом\nПользователь: {r[0]}\nВремя: {r[2]}')
#     conn.close()


# def close_listing(chat_id, requester_id, listing_id):
#     # Only owner or admin can close
#     conn = sqlite3.connect(DB_PATH)
#     cur = conn.cursor()
#     cur.execute('SELECT owner_id, active FROM listings WHERE id = ?', (listing_id,))
#     row = cur.fetchone()
#     if not row:
#         bot.send_message(chat_id, 'Лот не найден.')
#         conn.close()
#         return
#     owner_id, active = row
#     if requester_id != owner_id and requester_id not in ADMIN_IDS:
#         bot.send_message(chat_id, 'У вас нет прав закрыть этот лот.')
#         conn.close()
#         return
#     if not active:
#         bot.send_message(chat_id, 'Лот уже закрыт.')
#         conn.close()
#         return
#     cur.execute('UPDATE listings SET active = 0 WHERE id = ?', (listing_id,))
#     conn.commit()
#     # Notify highest bidder (if any)
#     cur.execute('SELECT bidder_id, amount FROM bids WHERE listing_id = ? ORDER BY amount DESC LIMIT 1', (listing_id,))
#     hb = cur.fetchone()
#     conn.close()
#     if hb:
#         bidder_id, amount = hb
#         try:
#             bot.send_message(bidder_id, f'Поздравляем — лот {listing_id} закрыт. Ваша лучшая ставка {amount} сом.')
#         except Exception:
#             pass
#     bot.send_message(chat_id, 'Лот закрыт.')

# # ========== START POLLING ==========

# if __name__ == '__main__':
#     print('Запуск бота...')
#     bot.infinity_polling()











import telebot
from telebot import types
import sqlite3
import os
from datetime import datetime, timedelta
import csv
import threading
import sqlite3

conn = sqlite3.connect('bidcars.db')
cur = conn.cursor()
cur.execute("ALTER TABLE listings ADD COLUMN end_at TEXT")
conn.commit()
conn.close()

# ========== CONFIGURATION ==========
TOKEN = "8228705823:AAH7JAgZI4BjjHsu_5gUQbPUceyvPwlAA3o"
ADMIN_IDS = [8224608378]

UPLOAD_DIR = 'uploads'
os.makedirs(UPLOAD_DIR, exist_ok=True)
DB_PATH = 'bidcars.db'

bot = telebot.TeleBot(TOKEN)

# ========== DATABASE ==========

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute('''
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY,
        username TEXT,
        first_name TEXT,
        last_name TEXT,
        language TEXT DEFAULT 'ru'
    )
    ''')
    cur.execute('''
    CREATE TABLE IF NOT EXISTS listings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        owner_id INTEGER,
        title TEXT,
        description TEXT,
        start_price REAL,
        created_at TEXT,
        end_at TEXT,
        active INTEGER DEFAULT 1
    )
    ''')
    cur.execute('''
    CREATE TABLE IF NOT EXISTS photos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        listing_id INTEGER,
        file_path TEXT
    )
    ''')
    cur.execute('''
    CREATE TABLE IF NOT EXISTS bids (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        listing_id INTEGER,
        bidder_id INTEGER,
        amount REAL,
        created_at TEXT
    )
    ''')
    conn.commit()
    conn.close()

init_db()

# ========== HELPERS ==========
USER_STATE = {}

LANG_TEXTS = {
    'ru': {
        'welcome': 'Добро пожаловать! Выберите действие:',
        'sell': 'Продать машину ✅',
        'view_listings': 'Смотреть лоты \U0001F4E6',
        'cancelled': 'Действие отменено.',
        'ask_title': 'Введите заголовок объявления:',
        'ask_desc': 'Введите описание объявления:',
        'ask_price': 'Введите стартовую цену (числом, в сомах):',
        'ask_photos': 'Прикрепите фото (можно несколько). Когда закончите, отправьте /done',
        'photo_saved': 'Фото сохранено. Добавьте ещё или /done',
        'listing_created': 'Объявление создано (ID {id})!',
        'invalid_price': 'Неверный формат цены. Введите число.'
    },
    'kg': {
        'welcome': 'Кош келиңиз! Иш-аракетти тандаңыз:',
        'sell': 'Машина сатуу ✅',
        'view_listings': 'Лотторду көрүү \U0001F4E6',
        'cancelled': 'Иш-аракет токтотулду.',
        'ask_title': 'Жарнаманын аталышын киргизиңиз:',
        'ask_desc': 'Жарнаманын сүрөттөмөсүн киргизиңиз:',
        'ask_price': 'Баштапкы бааны киргизиңиз (сом менен):',
        'ask_photos': 'Сүрөттөрдү тиркеңиз (көп сүрөт тиркесе болот). Аягында /done жибериңиз',
        'photo_saved': 'Сүрөт сакталды. Кошумча сүрөттөрдү тиркеңиз же /done',
        'listing_created': 'Жарнама түзүлдү (ID {id})!',
        'invalid_price': 'Баа туура эмес. Сан киргизиңиз.'
    }
}

def save_user(user, language='ru'):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute('REPLACE INTO users (id, username, first_name, last_name, language) VALUES (?, ?, ?, ?, ?)',
                (user.id, user.username, user.first_name, user.last_name, language))
    conn.commit()
    conn.close()

def get_text(user_id, key):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute('SELECT language FROM users WHERE id = ?', (user_id,))
    row = cur.fetchone()
    conn.close()
    lang = row[0] if row else 'ru'
    return LANG_TEXTS.get(lang, LANG_TEXTS['ru']).get(key, key)

# ========== FLOWS ==========

@bot.message_handler(commands=['start'])
def cmd_start(message):
    markup = types.ReplyKeyboardMarkup(row_width=2, resize_keyboard=True)
    markup.add('Русский', 'Кыргызча')
    bot.send_message(message.chat.id, 'Выберите язык / Тилди тандаңыз:', reply_markup=markup)

@bot.message_handler(func=lambda m: m.text in ['Русский', 'Кыргызча'])
def choose_language(message):
    lang = 'ru' if message.text == 'Русский' else 'kg'
    save_user(message.from_user, lang)
    markup = types.ReplyKeyboardMarkup(row_width=2, resize_keyboard=True)
    markup.add(get_text(message.from_user.id, 'sell'), get_text(message.from_user.id, 'view_listings'))
    markup.add('/mylistings', '/help')
    bot.send_message(message.chat.id, get_text(message.from_user.id, 'welcome'), reply_markup=markup)

# ========== Create Listing ==========
@bot.message_handler(commands=['sell'])
def cmd_sell(message):
    user_id = message.from_user.id
    USER_STATE[user_id] = {'flow':'creating','step':'title','temp':{}}
    bot.send_message(message.chat.id, get_text(user_id, 'ask_title'))

@bot.message_handler(func=lambda m: USER_STATE.get(m.from_user.id,{}).get('flow')=='creating', content_types=['text'])
def handle_create_listing(message):
    user_id = message.from_user.id
    state = USER_STATE[user_id]
    step = state['step']
    temp = state['temp']

    if step == 'title':
        temp['title'] = message.text
        state['step'] = 'description'
        bot.send_message(message.chat.id, get_text(user_id, 'ask_desc'))
    elif step == 'description':
        temp['description'] = message.text
        state['step'] = 'price'
        bot.send_message(message.chat.id, get_text(user_id, 'ask_price'))
    elif step == 'price':
        try:
            temp['start_price'] = float(message.text.replace(',','.'))
        except:
            bot.send_message(message.chat.id, get_text(user_id, 'invalid_price'))
            return
        state['step'] = 'duration'
        bot.send_message(message.chat.id, 'Введите длительность лота в часах / Лоттун убактысын саат менен киргизиңиз:')
    elif step == 'duration':
        try:
            hours = int(message.text)
            temp['end_at'] = (datetime.utcnow() + timedelta(hours=hours)).isoformat()
        except:
            bot.send_message(message.chat.id, 'Неверный формат. Введите число часов / Туура эмес. Саатты сан менен киргизиңиз:')
            return
        state['step'] = 'photos'
        temp['photos'] = []
        bot.send_message(message.chat.id, get_text(user_id, 'ask_photos'))

@bot.message_handler(content_types=['photo'])
def handle_photos(message):
    user_id = message.from_user.id
    state = USER_STATE.get(user_id)
    if not state or state.get('flow') != 'creating' or state.get('step') != 'photos':
        return
    photo = message.photo[-1]
    file_info = bot.get_file(photo.file_id)
    downloaded = bot.download_file(file_info.file_path)
    filename = os.path.join(UPLOAD_DIR, f"{user_id}_{int(datetime.utcnow().timestamp())}_{photo.file_id}.jpg")
    with open(filename, 'wb') as f:
        f.write(downloaded)
    state['temp']['photos'].append(filename)
    bot.send_message(message.chat.id, get_text(user_id, 'photo_saved'))

@bot.message_handler(commands=['done'])
def cmd_done(message):
    user_id = message.from_user.id
    state = USER_STATE.get(user_id)
    if not state or state.get('flow') != 'creating':
        return
    temp = state['temp']
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute('INSERT INTO listings (owner_id, title, description, start_price, created_at, end_at) VALUES (?, ?, ?, ?, ?, ?)',
                (user_id, temp['title'], temp['description'], temp['start_price'], datetime.utcnow().isoformat(), temp['end_at']))
    listing_id = cur.lastrowid
    for p in temp.get('photos', []):
        cur.execute('INSERT INTO photos (listing_id, file_path) VALUES (?, ?)', (listing_id, p))
    conn.commit()
    conn.close()
    USER_STATE.pop(user_id, None)
    bot.send_message(message.chat.id, get_text(user_id, 'listing_created').format(id=listing_id))

# ========== Automatic closing ==========
def auto_close_loop():
    while True:
        now = datetime.utcnow().isoformat()
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        cur.execute('SELECT id FROM listings WHERE active=1 AND end_at <= ?', (now,))
        rows = cur.fetchall()
        for r in rows:
            lid = r[0]
            cur.execute('UPDATE listings SET active=0 WHERE id=?', (lid,))
            # Notify highest bidder
            cur.execute('SELECT bidder_id, amount FROM bids WHERE listing_id=? ORDER BY amount DESC LIMIT 1', (lid,))
            hb = cur.fetchone()
            cur.execute('SELECT owner_id FROM listings WHERE id=?', (lid,))
            owner = cur.fetchone()[0]
            if hb:
                bidder_id, amount = hb
                try:
                    bot.send_message(bidder_id, f'Лот {lid} закрыт. Ваша лучшая ставка: {amount} сом')
                except: pass
            try:
                bot.send_message(owner, f'Ваш лот {lid} закрыт.')
            except: pass
        conn.commit()
        conn.close()
        import time
        time.sleep(60)  # Check every minute

threading.Thread(target=auto_close_loop, daemon=True).start()

# ========== START BOT ==========
if __name__ == '__main__':
    print('Запуск бота...')
    bot.infinity_polling()