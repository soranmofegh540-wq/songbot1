import os
import logging
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
import yt_dlp
import shutil
from datetime import datetime

# توکن رباتت رو اینجا بزار
TOKEN = 8537153041:AAGRXdHBzaiKYKKOoGOH2GCcS0ZMod66XIQ  

# پوشه موقت
TEMP_DIR = "temp_downloads"
os.makedirs(TEMP_DIR, exist_ok=True)

logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO)
logger = logging.getLogger(name)

# تنظیمات yt-dlp برای استخراج فقط صدا
ydl_opts_mp3 = {
    'format': 'bestaudio/best',
    'postprocessors': [{
        'key': 'FFmpegExtractAudio',
        'preferredcodec': 'mp3',
        'preferredquality': '192',
    }],
    'outtmpl': os.path.join(TEMP_DIR, '%(id)s.%(ext)s'),
    'quiet': False,
    'no_warnings': False,
    'extract_audio': True,
    'noplaylist': True,
}

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "سلام! 🎵\n"
        "به ربات تشخیص و دانلود آهنگ خوش اومدی!\n\n"
        "فقط یکی از این کارها رو بکن:\n"
        "• اسم آهنگ رو بفرست (مثلاً: shape of you)\n"
        "• لینک Reel اینستاگرام بفرست\n"
        "• لینک یوتیوب یا Shorts بفرست\n"
        "من MP3 تمیز برات میفرستم 😎"
    )

async def download_and_send_audio(update: Update, context: ContextTypes.DEFAULT_TYPE):
    message = update.message
    url_or_text = message.text.strip()
    
    await message.reply_text("در حال پردازش... ⏳")

    try:
        # اگر لینک باشه (اینستاگرام یا یوتیوب)
        if url_or_text.startswith("http"):
            with yt_dlp.YoutubeDL(ydl_opts_mp3) as ydl:
                info = ydl.extract_info(url_or_text, download=True)
                title = info.get('title', 'Unknown')
                duration = info.get('duration', 0)
                
                # پیدا کردن فایل mp3 دانلود شده
                mp3_files = [f for f in os.listdir(TEMP_DIR) if f.endswith('.mp3')]
                if not mp3_files:
                    await message.reply_text("متأسفانه نتونستم صدا رو استخراج کنم 😔")
                    return
                    
                mp3_path = os.path.join(TEMP_DIR, mp3_files[0])
                
                # اگر آهنگ خیلی طولانی بود، کوتاه کن (تلگرام محدودیت 50 مگابایت داره)
                if os.path.getsize(mp3_path) > 480 * 1024 * 1024:  # 48MB
                    await message.reply_text("آهنگ خیلی طولانیه، ۳۰ ثانیه اول رو برات میفرستم...")
                    clipped_path = mp3_path.replace(".mp3", "_clip.mp3")
                    os.system(f'ffmpeg -i "{mp3_path}" -t 30 -c copy "{clipped_path}"')
                    mp3_path = clipped_path

                with open(mp3_path, 'rb') as audio:
                    await message.reply_audio(
                        audio=audio,
                        title=title,
                        performer=info.get('uploader', 'Unknown'),
                        caption=f"🎵 {title}\n📹 از: {url_or_text[:50]}..."
                    )
                
                # پاک کردن فایل‌های موقت
                shutil.rmtree(TEMP_DIR, ignore_errors=True)
                os.makedirs(TEMP_DIR, exist_ok=True)

        else:
            # اگر فقط اسم آهنگ فرستاده شده بود (جستجو در یوتیوب)
            search_query = f"ytsearch:{url_or_text}"
            await message.reply_text(f"در حال جستجو برای: {url_or_text} 🔍")
            
            with yt_dlp.YoutubeDL(ydl_opts_mp3) as ydl:
                info = ydl.extract_info(search_query, download=True)['entries'][0]
                title = info.get('title', url_or_text)
                
                mp3_files = [f for f in os.listdir(TEMP_DIR) if f.endswith('.mp3')]
                mp3_path = os.path.join(TEMP_DIR, mp3_files[0])

                with open(mp3_path, 'rb') as audio:
                await message.reply_audio(
                        audio=audio,
                        title=title,
                        caption=f"نتایج جستجو برای: {url_or_text}"
                    )
                
                shutil.rmtree(TEMP_DIR, ignore_errors=True)
                os.makedirs(TEMP_DIR, exist_ok=True)

    except Exception as e:
        logger.error(e)
        await message.reply_text(f"خطایی رخ داد:\n{str(e)}\n\nلطفاً دوباره امتحان کن یا لینک معتبر بده.")

def main():
    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, download_and_send_audio))

    print("ربات در حال اجراست...")
    app.run_polling()

if name == 'main':
    main()