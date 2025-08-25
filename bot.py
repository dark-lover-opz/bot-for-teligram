import telebot
import subprocess
import os
import shutil
from telebot import types
import threading

# Replace with your actual bot token
BOT_TOKEN = "8348438110:AAH3czFZ55NwFBbvSKgySBUYf-dNpN8jHn8"

bot = telebot.TeleBot(BOT_TOKEN)

# Directory to store downloaded files temporarily
DOWNLOAD_DIR = "downloads"

if not os.path.exists(DOWNLOAD_DIR):
    os.makedirs(DOWNLOAD_DIR)

def download_media(chat_id, url, audio_only=False):
    """
    Downloads media using yt-dlp and sends it to the user.
    """
    bot.send_message(chat_id, "⏳ I'm processing your request. This may take a moment...")
    
    try:
        # Generate a unique filename for the downloaded media
        output_filename = os.path.join(DOWNLOAD_DIR, f"{chat_id}_%(title)s.%(ext)s")
        
        # Build the yt-dlp command
        cmd = ["yt-dlp"]
        
        if audio_only:
            # Download audio only and convert to mp3
            cmd.extend(["-x", "--audio-format", "mp3"])
        
        # Set output template and verbosity
        cmd.extend(["-o", output_filename, "--ignore-errors", "--no-warnings", url])

        # Execute the command
        result = subprocess.run(cmd, capture_output=True, text=True)

        if result.returncode != 0:
            bot.send_message(chat_id, f"❌ An error occurred during download: {result.stderr}")
            return

        # Find the downloaded file
        downloaded_files = os.listdir(DOWNLOAD_DIR)
        media_file = None
        for file in downloaded_files:
            if str(chat_id) in file:
                media_file = os.path.join(DOWNLOAD_DIR, file)
                break

        if not media_file or not os.path.exists(media_file):
            bot.send_message(chat_id, "❌ I couldn't find the downloaded file. It might be due to an unsupported link or a temporary error.")
            return

        # Send the file to the user
        with open(media_file, "rb") as f:
            if audio_only:
                bot.send_audio(chat_id, f)
                bot.send_message(chat_id, "✅ Audio downloaded successfully!")
            else:
                # Determine if it's a video or image
                file_ext = os.path.splitext(media_file)[1].lower()
                if file_ext in [".mp4", ".mkv", ".mov", ".avi"]:
                    bot.send_video(chat_id, f)
                elif file_ext in [".jpg", ".jpeg", ".png", ".gif"]:
                    bot.send_photo(chat_id, f)
                else:
                    bot.send_document(chat_id, f)
                
                bot.send_message(chat_id, "✅ Media downloaded successfully!")

    except Exception as e:
        bot.send_message(chat_id, f"❌ An unexpected error occurred: {e}")

    finally:
        # Clean up the downloaded file to save disk space
        if media_file and os.path.exists(media_file):
            os.remove(media_file)

def handle_media_request(message, url):
    """
    Handles the main media download logic and provides a button for audio download.
    """
    markup = types.InlineKeyboardMarkup()
    audio_button = types.InlineKeyboardButton("🎧 Download a song", callback_data=f"audio_{url}")
    markup.add(audio_button)

    bot.send_message(message.chat.id, "Click 'Download a song' to get the audio in MP3 format.", reply_markup=markup)

    # Start a new thread for the video download to prevent blocking
    thread = threading.Thread(target=download_media, args=(message.chat.id, url))
    thread.start()

# --- Bot Handlers ---

@bot.message_handler(commands=['start'])
def send_welcome(message):
    bot.reply_to(message, "Hello! Send me a link from YouTube, Instagram, X (Twitter), or another site, and I'll download the media for you.")

@bot.message_handler(func=lambda message: True)
def handle_links(message):
    # This is a simple check, a more robust regex would be better for production
    if "http" in message.text or "www." in message.text:
        handle_media_request(message, message.text)
    else:
        bot.send_message(message.chat.id, "Please send a valid URL to download media.")

@bot.callback_query_handler(func=lambda call: call.data.startswith('audio_'))
def callback_handler(call):
    # Extract the URL from the callback data
    url = call.data.replace("audio_", "", 1)
    
    # Start a new thread for the audio download
    thread = threading.Thread(target=download_media, args=(call.message.chat.id, url, True))
    thread.start()
    
    # Acknowledge the callback query
    bot.answer_callback_query(call.id, text="Downloading audio...")

print("Bot is running...")
bot.infinity_polling()
