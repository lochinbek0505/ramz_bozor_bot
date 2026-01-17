import logging
from telegram import Update, ReplyKeyboardMarkup, KeyboardButton, ReplyKeyboardRemove, InlineKeyboardMarkup, InlineKeyboardButton
from telegram.ext import Application, CommandHandler, MessageHandler, ConversationHandler, ContextTypes, filters, CallbackQueryHandler
import sqlite3
from datetime import datetime

# Logging sozlash
logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO)
logger = logging.getLogger(__name__)

# ADMIN IDlar - BU YERGA O'Z TELEGRAM ID INGIZNI QOYING!
ADMIN_IDS = [5987753740]  # O'z Telegram ID ingizni yozing

# Conversation states
CATEGORY, PHOTO, DESCRIPTION, PRICE, CONTACT = range(5)
BROADCAST_MESSAGE = 100

# Kategoriyalar
CATEGORIES = {
    "🌾 Meva-sabzavot": "meva_sabzavot",
    "🐄 Chorva mollari": "chorva",
    "🚜 Texnika va asboblar": "texnika",
    "🏠 Uy-joy va qurilish": "uy_joy",
    "👕 Kiyim-kechak": "kiyim",
    "📱 Elektronika": "elektronika",
    "🪑 Uy-ro'zg'or buyumlari": "uy_rozgor",
    "🚗 Transport": "transport",
    "💼 Xizmatlar": "xizmatlar",
    "🎯 Boshqalar": "boshqalar"
}

# Database yaratish
def init_db():
    import os
    
    # Agar eski database mavjud bo'lsa, zaxiralab o'chirish
    if os.path.exists('elonlar.db'):
        try:
            os.rename('elonlar.db', f'elonlar_backup_{datetime.now().strftime("%Y%m%d_%H%M%S")}.db')
            print("[+] Eski database zaxiralandi")
        except:
            pass
    
    conn = sqlite3.connect('elonlar.db')
    c = conn.cursor()
    
    # E'lonlar jadvali
    c.execute('''CREATE TABLE IF NOT EXISTS elonlar
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  user_id INTEGER,
                  username TEXT,
                  category TEXT,
                  photo_id TEXT,
                  description TEXT,
                  price TEXT,
                  contact TEXT,
                  date TEXT,
                  status TEXT DEFAULT 'active')''')
    
    # Foydalanuvchilar jadvali
    c.execute('''CREATE TABLE IF NOT EXISTS users
                 (user_id INTEGER PRIMARY KEY,
                  username TEXT,
                  first_name TEXT,
                  join_date TEXT,
                  is_blocked INTEGER DEFAULT 0)''')
    
    conn.commit()
    conn.close()
    print("[+] Yangi database yaratildi!")

# Foydalanuvchini bazaga qo'shish
def add_user(user_id, username, first_name):
    conn = sqlite3.connect('elonlar.db')
    c = conn.cursor()
    try:
        c.execute('''INSERT OR IGNORE INTO users (user_id, username, first_name, join_date)
                     VALUES (?, ?, ?, ?)''',
                  (user_id, username, first_name, datetime.now().strftime("%Y-%m-%d %H:%M")))
        conn.commit()
    except:
        pass
    conn.close()

# Admin tekshirish
def is_admin(user_id):
    return user_id in ADMIN_IDS

# Asosiy menyu tugmalari
def main_menu_keyboard(user_id):
    keyboard = [
        [KeyboardButton("📝 Yangi e'lon")],
        [KeyboardButton("👀 E'lonlarni ko'rish")],
        [KeyboardButton("📋 Mening e'lonlarim")]
    ]
    
    # Admin bo'lsa qo'shimcha tugma
    if is_admin(user_id):
        keyboard.append([KeyboardButton("🔧 Admin Panel")])
    
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)

# Admin panel tugmalari
def admin_panel_keyboard():
    keyboard = [
        [KeyboardButton("📊 Statistika")],
        [KeyboardButton("👥 Foydalanuvchilar")],
        [KeyboardButton("📋 Barcha e'lonlar")],
        [KeyboardButton("📢 Xabar yuborish")],
        [KeyboardButton("🚫 Bloklangan foydalanuvchilar")],
        [KeyboardButton("🏠 Bosh menyu")]
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)

# Kategoriya tugmalari
def category_keyboard():
    keyboard = []
    cats = list(CATEGORIES.keys())
    for i in range(0, len(cats), 2):
        row = cats[i:i+2]
        keyboard.append([KeyboardButton(cat) for cat in row])
    keyboard.append([KeyboardButton("❌ Bekor qilish")])
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)

# Kategoriya tugmalari (ko'rish uchun)
def view_category_keyboard():
    keyboard = []
    cats = list(CATEGORIES.keys())
    for i in range(0, len(cats), 2):
        row = cats[i:i+2]
        keyboard.append([KeyboardButton(cat) for cat in row])
    keyboard.append([KeyboardButton("🌐 Hammasi")])
    keyboard.append([KeyboardButton("🏠 Bosh menyu")])
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)

# /start komandasi
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    add_user(user.id, user.username, user.first_name)
    
    welcome_text = (
        "🏘 Qishloq E'lon Botiga xush kelibsiz!\n\n"
        "Bu yerda siz:\n"
        "✅ O'z mahsulotlaringizni sotishingiz\n"
        "✅ Kerakli narsalarni sotib olishingiz mumkin\n\n"
        "Quyidagi tugmalardan birini tanlang:"
    )
    
    await update.message.reply_text(welcome_text, reply_markup=main_menu_keyboard(user.id))

# Tugma bosilganda
async def button_text_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    user_id = update.effective_user.id
    
    if text == "📝 Yangi e'lon":
        await update.message.reply_text(
            "📂 Qaysi kategoriyaga e'lon qo'yasiz?\n"
            "Kategoriyani tanlang:",
            reply_markup=category_keyboard()
        )
        return CATEGORY
    
    elif text == "👀 E'lonlarni ko'rish":
        await update.message.reply_text(
            "📂 Qaysi kategoriyadan e'lonlarni ko'rmoqchisiz?",
            reply_markup=view_category_keyboard()
        )
        return ConversationHandler.END
    
    elif text == "📋 Mening e'lonlarim":
        await show_my_ads(update, context)
        return ConversationHandler.END
    
    elif text == "🔧 Admin Panel" and is_admin(user_id):
        await update.message.reply_text(
            "🔧 Admin Panel\n\n"
            "Quyidagi bo'limlardan birini tanlang:",
            reply_markup=admin_panel_keyboard()
        )
        return ConversationHandler.END
    
    elif text == "📊 Statistika" and is_admin(user_id):
        await show_statistics(update, context)
        return ConversationHandler.END
    
    elif text == "👥 Foydalanuvchilar" and is_admin(user_id):
        await show_users(update, context)
        return ConversationHandler.END
    
    elif text == "📋 Barcha e'lonlar" and is_admin(user_id):
        await show_all_ads_admin(update, context)
        return ConversationHandler.END
    
    elif text == "📢 Xabar yuborish" and is_admin(user_id):
        await update.message.reply_text(
            "📢 Barcha foydalanuvchilarga yubormoqchi bo'lgan xabaringizni yozing:\n\n"
            "❌ Bekor qilish uchun /cancel",
            reply_markup=ReplyKeyboardRemove()
        )
        return BROADCAST_MESSAGE
    
    elif text == "🚫 Bloklangan foydalanuvchilar" and is_admin(user_id):
        await show_blocked_users(update, context)
        return ConversationHandler.END
    
    elif text == "🏠 Bosh menyu":
        await update.message.reply_text(
            "Bosh menyu:",
            reply_markup=main_menu_keyboard(user_id)
        )
        return ConversationHandler.END

# Kategoriya tanlash (yangi e'lon)
async def category_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    user_id = update.effective_user.id
    
    if text == "❌ Bekor qilish":
        await update.message.reply_text(
            "❌ Bekor qilindi.",
            reply_markup=main_menu_keyboard(user_id)
        )
        context.user_data.clear()
        return ConversationHandler.END
    
    if text in CATEGORIES:
        context.user_data['category'] = text
        await update.message.reply_text(
            f"✅ Kategoriya: {text}\n\n"
            "📸 Endi mahsulot rasmini yuboring:",
            reply_markup=ReplyKeyboardRemove()
        )
        return PHOTO
    else:
        await update.message.reply_text(
            "❌ Noto'g'ri kategoriya. Iltimos, tugmalardan tanlang:",
            reply_markup=category_keyboard()
        )
        return CATEGORY

# Kategoriya tanlash (ko'rish uchun)
async def view_category_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    user_id = update.effective_user.id
    
    if text == "🏠 Bosh menyu":
        await update.message.reply_text(
            "Bosh menyu:",
            reply_markup=main_menu_keyboard(user_id)
        )
        return
    
    if text == "🌐 Hammasi":
        await show_all_ads(update, context, category=None)
    elif text in CATEGORIES:
        await show_all_ads(update, context, category=text)
    else:
        await update.message.reply_text(
            "❌ Noto'g'ri kategoriya. Qaytadan tanlang:",
            reply_markup=view_category_keyboard()
        )

# Rasm qabul qilish
async def photo_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.message.photo:
        photo = update.message.photo[-1]
        context.user_data['photo_id'] = photo.file_id
        
        skip_keyboard = ReplyKeyboardMarkup(
            [[KeyboardButton("❌ Bekor qilish")]], 
            resize_keyboard=True
        )
        
        await update.message.reply_text(
            "✍️ Mahsulot haqida ma'lumot kiriting:\n"
            "(nomi, holati va boshqa ma'lumotlar)",
            reply_markup=skip_keyboard
        )
        return DESCRIPTION
    else:
        await update.message.reply_text(
            "❌ Iltimos, faqat RASM yuboring!\n\n"
            "📸 Mahsulot rasmini tashlang:"
        )
        return PHOTO

# Rasm o'rniga matn kelganda
async def photo_text_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "❌ Iltimos, RASM yuboring, matn emas!\n\n"
        "📸 Mahsulotingizning rasmini tashlang:"
    )
    return PHOTO

# Tavsif qabul qilish
async def description_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    
    if update.message.text == "❌ Bekor qilish":
        await update.message.reply_text(
            "❌ E'lon qo'shish bekor qilindi.",
            reply_markup=main_menu_keyboard(user_id)
        )
        context.user_data.clear()
        return ConversationHandler.END
    
    context.user_data['description'] = update.message.text
    
    skip_keyboard = ReplyKeyboardMarkup(
        [[KeyboardButton("❌ Bekor qilish")]], 
        resize_keyboard=True
    )
    
    await update.message.reply_text(
        "💰 Narxini kiriting:\n"
        "(masalan: 50000 so'm yoki kelishiladi)",
        reply_markup=skip_keyboard
    )
    return PRICE

# Narx qabul qilish
async def price_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    
    if update.message.text == "❌ Bekor qilish":
        await update.message.reply_text(
            "❌ E'lon qo'shish bekor qilindi.",
            reply_markup=main_menu_keyboard(user_id)
        )
        context.user_data.clear()
        return ConversationHandler.END
    
    context.user_data['price'] = update.message.text
    
    skip_keyboard = ReplyKeyboardMarkup(
        [[KeyboardButton("❌ Bekor qilish")]], 
        resize_keyboard=True
    )
    
    await update.message.reply_text(
        "📱 Telefon raqamingizni kiriting:\n"
        "(Faqat 9 xonali raqam, masalan: 901234567)\n\n"
        "Avtomatik +998 qo'shiladi",
        reply_markup=skip_keyboard
    )
    return CONTACT

# Kontakt qabul qilish va saqlash
async def contact_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    
    if update.message.text == "❌ Bekor qilish":
        await update.message.reply_text(
            "❌ E'lon qo'shish bekor qilindi.",
            reply_markup=main_menu_keyboard(user_id)
        )
        context.user_data.clear()
        return ConversationHandler.END
    
    # Telefon raqamni olish
    phone = update.message.text.strip()
    phone_digits = ''.join(c for c in phone if c.isdigit())
    
    if len(phone_digits) < 9:
        skip_keyboard = ReplyKeyboardMarkup(
            [[KeyboardButton("❌ Bekor qilish")]], 
            resize_keyboard=True
        )
        await update.message.reply_text(
            "❌ Noto'g'ri raqam!\n\n"
            "📱 Iltimos, telefon raqamingizni kiriting:\n"
            "Masalan: 901234567",
            reply_markup=skip_keyboard
        )
        return CONTACT
    
    # Telefon raqamni formatlash
    if len(phone_digits) == 9:
        full_phone = f"+998{phone_digits}"
    elif len(phone_digits) == 12 and phone_digits.startswith('998'):
        full_phone = f"+{phone_digits}"
    else:
        full_phone = f"+998{phone_digits[-9:]}"
    
    context.user_data['contact'] = full_phone
    
    try:
        # Ma'lumotlarni bazaga saqlash
        conn = sqlite3.connect('elonlar.db')
        c = conn.cursor()
        c.execute('''INSERT INTO elonlar (user_id, username, category, photo_id, description, price, contact, date)
                     VALUES (?, ?, ?, ?, ?, ?, ?, ?)''',
                  (update.effective_user.id,
                   update.effective_user.username or update.effective_user.first_name,
                   context.user_data.get('category', '🎯 Boshqalar'),
                   context.user_data.get('photo_id', ''),
                   context.user_data.get('description', ''),
                   context.user_data.get('price', ''),
                   context.user_data['contact'],
                   datetime.now().strftime("%Y-%m-%d %H:%M")))
        conn.commit()
        conn.close()
        
        await update.message.reply_text(
            f"✅ E'loningiz muvaffaqiyatli qo'shildi!\n"
            f"📂 Kategoriya: {context.user_data.get('category', '🎯 Boshqalar')}\n"
            f"📱 Telefon: {full_phone}\n\n"
            "Barcha foydalanuvchilar uni ko'rishlari mumkin.",
            reply_markup=main_menu_keyboard(user_id)
        )
    except Exception as e:
        logger.error(f"Xatolik: {e}")
        await update.message.reply_text(
            f"❌ Xatolik yuz berdi: {e}\n\n"
            "Iltimos, qaytadan urinib ko'ring.",
            reply_markup=main_menu_keyboard(user_id)
        )
    
    context.user_data.clear()
    return ConversationHandler.END

# Barcha e'lonlarni ko'rsatish
async def show_all_ads(update, context, category=None):
    user_id = update.effective_user.id
    conn = sqlite3.connect('elonlar.db')
    c = conn.cursor()
    
    if category and category != "🌐 Hammasi":
        c.execute('SELECT * FROM elonlar WHERE category = ? AND status = "active" ORDER BY id DESC LIMIT 50', (category,))
        ads = c.fetchall()
        title = f"📂 {category} kategoriyasidan"
    else:
        c.execute('SELECT * FROM elonlar WHERE status = "active" ORDER BY id DESC LIMIT 50')
        ads = c.fetchall()
        title = "🌐 Barcha kategoriyalardan"
    
    conn.close()
    
    if not ads:
        await update.message.reply_text(
            "Hozircha bu kategoriyada e'lonlar yo'q.",
            reply_markup=main_menu_keyboard(user_id)
        )
        return
    
    await update.message.reply_text(
        f"📋 {title} {len(ads)} ta e'lon topildi.\n"
        "Yuborilmoqda...",
        reply_markup=main_menu_keyboard(user_id)
    )
    
    for ad in ads:
        ad_id, user_id_ad, username, cat, photo_id, description, price, contact, date, status = ad
        
        caption = (
            f"📂 Kategoriya: {cat}\n"
            f"👤 Sotuvchi: @{username}\n"
            f"📝 Ma'lumot: {description}\n"
            f"💰 Narx: {price}\n"
            f"📱 Telefon: {contact}\n"
            f"📅 Sana: {date}"
        )
        
        await update.message.reply_photo(photo=photo_id, caption=caption)

# Mening e'lonlarimni ko'rsatish
async def show_my_ads(update, context):
    user_id = update.effective_user.id
    
    conn = sqlite3.connect('elonlar.db')
    c = conn.cursor()
    c.execute('SELECT * FROM elonlar WHERE user_id = ? AND status = "active" ORDER BY id DESC', (user_id,))
    ads = c.fetchall()
    conn.close()
    
    if not ads:
        await update.message.reply_text(
            "Sizda hali e'lonlar yo'q.",
            reply_markup=main_menu_keyboard(user_id)
        )
        return
    
    await update.message.reply_text(
        f"📋 Sizning {len(ads)} ta e'loningiz:",
        reply_markup=main_menu_keyboard(user_id)
    )
    
    for ad in ads:
        ad_id, user_id_ad, username, cat, photo_id, description, price, contact, date, status = ad
        
        caption = (
            f"📂 Kategoriya: {cat}\n"
            f"📝 Ma'lumot: {description}\n"
            f"💰 Narx: {price}\n"
            f"📱 Telefon: {contact}\n"
            f"📅 Sana: {date}\n\n"
            f"🗑 O'chirish uchun: /delete_{ad_id}"
        )
        
        await update.message.reply_photo(photo=photo_id, caption=caption)

# Admin: Statistika
async def show_statistics(update, context):
    conn = sqlite3.connect('elonlar.db')
    c = conn.cursor()
    
    # Jami foydalanuvchilar
    c.execute('SELECT COUNT(*) FROM users')
    total_users = c.fetchone()[0]
    
    # Jami e'lonlar
    c.execute('SELECT COUNT(*) FROM elonlar WHERE status = "active"')
    total_ads = c.fetchone()[0]
    
    # Bugungi e'lonlar
    today = datetime.now().strftime("%Y-%m-%d")
    c.execute('SELECT COUNT(*) FROM elonlar WHERE date LIKE ? AND status = "active"', (f"{today}%",))
    today_ads = c.fetchone()[0]
    
    # Kategoriyalar bo'yicha
    category_stats = ""
    for cat_name in CATEGORIES.keys():
        c.execute('SELECT COUNT(*) FROM elonlar WHERE category = ? AND status = "active"', (cat_name,))
        count = c.fetchone()[0]
        if count > 0:
            category_stats += f"{cat_name}: {count} ta\n"
    
    conn.close()
    
    stats_text = (
        "📊 Bot Statistikasi\n\n"
        f"👥 Jami foydalanuvchilar: {total_users}\n"
        f"📋 Jami e'lonlar: {total_ads}\n"
        f"📅 Bugungi e'lonlar: {today_ads}\n\n"
        f"📂 Kategoriyalar bo'yicha:\n{category_stats}"
    )
    
    await update.message.reply_text(stats_text, reply_markup=admin_panel_keyboard())

# Admin: Foydalanuvchilar
async def show_users(update, context):
    conn = sqlite3.connect('elonlar.db')
    c = conn.cursor()
    c.execute('SELECT * FROM users ORDER BY join_date DESC LIMIT 20')
    users = c.fetchall()
    conn.close()
    
    if not users:
        await update.message.reply_text(
            "Hozircha foydalanuvchilar yo'q.",
            reply_markup=admin_panel_keyboard()
        )
        return
    
    users_text = f"👥 Oxirgi 20 ta foydalanuvchi:\n\n"
    for user in users:
        user_id, username, first_name, join_date, is_blocked = user
        status = "🚫" if is_blocked else "✅"
        users_text += f"{status} {first_name} (@{username})\n"
        users_text += f"   ID: {user_id}\n"
        users_text += f"   Sana: {join_date}\n"
        users_text += f"   Bloklash: /block_{user_id}\n\n"
    
    await update.message.reply_text(users_text, reply_markup=admin_panel_keyboard())

# Admin: Barcha e'lonlar
async def show_all_ads_admin(update, context):
    conn = sqlite3.connect('elonlar.db')
    c = conn.cursor()
    c.execute('SELECT * FROM elonlar WHERE status = "active" ORDER BY id DESC LIMIT 20')
    ads = c.fetchall()
    conn.close()
    
    if not ads:
        await update.message.reply_text(
            "Hozircha e'lonlar yo'q.",
            reply_markup=admin_panel_keyboard()
        )
        return
    
    await update.message.reply_text(
        f"📋 Oxirgi 20 ta e'lon:\n"
        "Yuborilmoqda...",
        reply_markup=admin_panel_keyboard()
    )
    
    for ad in ads:
        ad_id, user_id, username, cat, photo_id, description, price, contact, date, status = ad
        
        caption = (
            f"🆔 E'lon #{ad_id}\n"
            f"📂 Kategoriya: {cat}\n"
            f"👤 Sotuvchi: @{username} (ID: {user_id})\n"
            f"📝 Ma'lumot: {description}\n"
            f"💰 Narx: {price}\n"
            f"📱 Telefon: {contact}\n"
            f"📅 Sana: {date}\n\n"
            f"🗑 O'chirish: /admindel_{ad_id}"
        )
        
        await update.message.reply_photo(photo=photo_id, caption=caption)

# Admin: Bloklangan foydalanuvchilar
async def show_blocked_users(update, context):
    conn = sqlite3.connect('elonlar.db')
    c = conn.cursor()
    c.execute('SELECT * FROM users WHERE is_blocked = 1')
    users = c.fetchall()
    conn.close()
    
    if not users:
        await update.message.reply_text(
            "Bloklangan foydalanuvchilar yo'q.",
            reply_markup=admin_panel_keyboard()
        )
        return
    
    users_text = f"🚫 Bloklangan foydalanuvchilar:\n\n"
    for user in users:
        user_id, username, first_name, join_date, is_blocked = user
        users_text += f"👤 {first_name} (@{username})\n"
        users_text += f"   ID: {user_id}\n"
        users_text += f"   Blokdan chiqarish: /unblock_{user_id}\n\n"
    
    await update.message.reply_text(users_text, reply_markup=admin_panel_keyboard())

# Admin: Xabar yuborish
async def broadcast_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    
    if not is_admin(user_id):
        await update.message.reply_text("Sizda admin huquqi yo'q!")
        return ConversationHandler.END
    
    message = update.message.text
    
    # Barcha foydalanuvchilarga xabar yuborish
    conn = sqlite3.connect('elonlar.db')
    c = conn.cursor()
    c.execute('SELECT user_id FROM users WHERE is_blocked = 0')
    users = c.fetchall()
    conn.close()
    
    success = 0
    failed = 0
    
    for user in users:
        try:
            await context.bot.send_message(
                chat_id=user[0],
                text=f"📢 Admin xabari:\n\n{message}"
            )
            success += 1
        except:
            failed += 1
    
    await update.message.reply_text(
        f"✅ Xabar yuborildi!\n\n"
        f"Muvaffaqiyatli: {success}\n"
        f"Xatolik: {failed}",
        reply_markup=admin_panel_keyboard()
    )
    
    return ConversationHandler.END

# E'lonni o'chirish
async def delete_ad_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        ad_id = int(update.message.text.split('_')[1])
        user_id = update.effective_user.id
        
        conn = sqlite3.connect('elonlar.db')
        c = conn.cursor()
        c.execute('UPDATE elonlar SET status = "deleted" WHERE id = ? AND user_id = ?', (ad_id, user_id))
        deleted = c.rowcount
        conn.commit()
        conn.close()
        
        if deleted:
            await update.message.reply_text(
                "✅ E'lon o'chirildi!",
                reply_markup=main_menu_keyboard(user_id)
            )
        else:
            await update.message.reply_text(
                "❌ E'lon topilmadi yoki o'chirishga ruxsat yo'q.",
                reply_markup=main_menu_keyboard(user_id)
            )
    except:
        await update.message.reply_text(
            "❌ Xatolik yuz berdi.",
            reply_markup=main_menu_keyboard(user_id)
        )

# Admin: E'lonni o'chirish
async def admin_delete_ad_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    
    if not is_admin(user_id):
        await update.message.reply_text("Sizda admin huquqi yo'q!")
        return
    
    try:
        ad_id = int(update.message.text.split('_')[1])
        
        conn = sqlite3.connect('elonlar.db')
        c = conn.cursor()
        c.execute('UPDATE elonlar SET status = "deleted" WHERE id = ?', (ad_id,))
        conn.commit()
        conn.close()
        
        await update.message.reply_text(
            "✅ E'lon o'chirildi!",
            reply_markup=admin_panel_keyboard()
        )
    except:
        await update.message.reply_text(
            "❌ Xatolik yuz berdi.",
            reply_markup=admin_panel_keyboard()
        )

# Admin: Foydalanuvchini bloklash
async def block_user_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    admin_id = update.effective_user.id
    
    if not is_admin(admin_id):
        await update.message.reply_text("Sizda admin huquqi yo'q!")
        return
    
    try:
        user_id = int(update.message.text.split('_')[1])
        
        conn = sqlite3.connect('elonlar.db')
        c = conn.cursor()
        c.execute('UPDATE users SET is_blocked = 1 WHERE user_id = ?', (user_id,))
        conn.commit()
        conn.close()
        
        await update.message.reply_text(
            f"✅ Foydalanuvchi (ID: {user_id}) bloklandi!",
            reply_markup=admin_panel_keyboard()
        )
    except:
        await update.message.reply_text(
            "❌ Xatolik yuz berdi.",
            reply_markup=admin_panel_keyboard()
        )

# Admin: Foydalanuvchini blokdan chiqarish
async def unblock_user_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    admin_id = update.effective_user.id
    
    if not is_admin(admin_id):
        await update.message.reply_text("Sizda admin huquqi yo'q!")
        return
    
    try:
        user_id = int(update.message.text.split('_')[1])
        
        conn = sqlite3.connect('elonlar.db')
        c = conn.cursor()
        c.execute('UPDATE users SET is_blocked = 0 WHERE user_id = ?', (user_id,))
        conn.commit()
        conn.close()
        
        await update.message.reply_text(
            f"✅ Foydalanuvchi (ID: {user_id}) blokdan chiqarildi!",
            reply_markup=admin_panel_keyboard()
        )
    except:
        await update.message.reply_text(
            "❌ Xatolik yuz berdi.",
            reply_markup=admin_panel_keyboard()
        )

# Bekor qilish
async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    await update.message.reply_text(
        "❌ Bekor qilindi.",
        reply_markup=main_menu_keyboard(user_id)
    )
    context.user_data.clear()
    return ConversationHandler.END

# Asosiy funksiya
def main():
    # Database yaratish
    init_db()
    
    # BU YERGA O'Z BOT TOKENINGIZNI QOYING!
    TOKEN = "8553626613:AAE3qXtDn5s79aJYPZ1HVFy_k2GHjv901W0"
    
    # Application yaratish
    app = Application.builder().token(TOKEN).build()
    
    # Conversation handler (yangi e'lon qo'shish)
    conv_handler = ConversationHandler(
        entry_points=[
            MessageHandler(filters.Regex("^📝 Yangi e'lon$"), button_text_handler)
        ],
        states={
            CATEGORY: [MessageHandler(filters.TEXT & ~filters.COMMAND, category_handler)],
            PHOTO: [
                MessageHandler(filters.PHOTO, photo_handler),
                MessageHandler(filters.TEXT & ~filters.COMMAND, photo_text_handler)
            ],
            DESCRIPTION: [MessageHandler(filters.TEXT & ~filters.COMMAND, description_handler)],
            PRICE: [MessageHandler(filters.TEXT & ~filters.COMMAND, price_handler)],
            CONTACT: [MessageHandler(filters.TEXT & ~filters.COMMAND, contact_handler)],
        },
        fallbacks=[CommandHandler('cancel', cancel)],
    )
    
    # Broadcast conversation handler
    broadcast_handler_conv = ConversationHandler(
        entry_points=[
            MessageHandler(filters.Regex("^📢 Xabar yuborish$"), button_text_handler)
        ],
        states={
            BROADCAST_MESSAGE: [MessageHandler(filters.TEXT & ~filters.COMMAND, broadcast_handler)],
        },
        fallbacks=[CommandHandler('cancel', cancel)],
    )
    
    # Handlerlarni qo'shish
    app.add_handler(CommandHandler("start", start))
    app.add_handler(conv_handler)
    app.add_handler(broadcast_handler_conv)
    
    # Asosiy tugmalar
    app.add_handler(MessageHandler(filters.Regex("^👀 E'lonlarni ko'rish$"), button_text_handler))
    app.add_handler(MessageHandler(filters.Regex("^📋 Mening e'lonlarim$"), button_text_handler))
    app.add_handler(MessageHandler(filters.Regex("^🔧 Admin Panel$"), button_text_handler))
    app.add_handler(MessageHandler(filters.Regex("^🏠 Bosh menyu$"), button_text_handler))
    
    # Admin panel tugmalar
    app.add_handler(MessageHandler(filters.Regex("^📊 Statistika$"), button_text_handler))
    app.add_handler(MessageHandler(filters.Regex("^👥 Foydalanuvchilar$"), button_text_handler))
    app.add_handler(MessageHandler(filters.Regex("^📋 Barcha e'lonlar$"), button_text_handler))
    app.add_handler(MessageHandler(filters.Regex("^🚫 Bloklangan foydalanuvchilar$"), button_text_handler))
    
    # Kategoriya ko'rish uchun
    category_pattern = "|".join([f"^{cat}$" for cat in CATEGORIES.keys()])
    app.add_handler(MessageHandler(filters.Regex(f"{category_pattern}|^🌐 Hammasi$"), view_category_handler))
    
    # E'lon o'chirish
    app.add_handler(MessageHandler(filters.Regex("^/delete_"), delete_ad_handler))
    app.add_handler(MessageHandler(filters.Regex("^/admindel_"), admin_delete_ad_handler))
    
    # Bloklash va blokdan chiqarish
    app.add_handler(MessageHandler(filters.Regex("^/block_"), block_user_handler))
    app.add_handler(MessageHandler(filters.Regex("^/unblock_"), unblock_user_handler))
    
    # Botni ishga tushirish
    print("Bot ishga tushdi...")
    print(f"Admin ID: {ADMIN_IDS}")
    app.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == '__main__':
    main()