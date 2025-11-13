import logging
import os
import random
import subprocess
import tiktoken
import re
import openai
import ffmpeg
import traceback
import gdown
import glob
import re
import asyncio
import gspread
import io
import random
import shutil
from datetime import datetime
from pathlib import Path
from html import escape
from telegram import Update, ReplyKeyboardMarkup, KeyboardButton, ReplyKeyboardRemove
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, filters, ConversationHandler, ContextTypes
from dotenv import load_dotenv
from oauth2client.service_account import ServiceAccountCredentials
from googleapiclient.discovery import build
from openai import OpenAI
from googleapiclient.http import MediaFileUpload
from google.oauth2.service_account import Credentials
from googleapiclient.http import MediaIoBaseUpload


load_dotenv()
BOT_TOKEN = os.getenv("BOT_TOKEN")
SPREADSHEET_ID_RU = os.getenv("SPREADSHEET_ID_RU")
SPREADSHEET_ID_EN = os.getenv("SPREADSHEET_ID_EN")
SPREADSHEET_ID_MOCK = os.getenv("SPREADSHEET_ID_MOCK")
DRIVE_FOLDER_ID_RU = os.getenv("DRIVE_FOLDER_ID_RU")
DRIVE_FOLDER_ID_EN = os.getenv("DRIVE_FOLDER_ID_EN")
CHANNEL_ID_RU = int(os.getenv("CHANNEL_ID_RU"))
CHANNEL_ID_EN = int(os.getenv("CHANNEL_ID_EN"))
DISCUSSION_CHAT_ID_RU = int(os.getenv("DISCUSSION_CHAT_ID_RU"))
DISCUSSION_CHAT_ID_EN = int(os.getenv("DISCUSSION_CHAT_ID_EN"))
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
(AUDIO_LINK, VIDEO_LINK) = range(12, 14)

logging.basicConfig(level=logging.INFO)
(COMPANY, POSITION, LINK, STAGE, LANGS, SALARY, RESULT, DATE, THEORY, LIVECODE_BOOL, LIVECODE_TASKS, AUDIO) = range(12)
MOCK_WAITING_ANSWER = "MOCK_WAITING_ANSWER"

MESSAGES = {
    "start_prompt": {
        "ru": "Пожалуйста, выберите язык:",
        "en": "Please choose your language:"
    },
    "language_set": {
        "ru": "Язык установлен: Русский",
        "en": "Language set to: English"
    },
    "choose_language": {
        "ru": "Выберите язык:",
        "en": "Choose your language:"
    },
    "settings": {
        "ru": "Настройки",
        "en": "Settings"
    },
    "submit_button": {
        "ru": "Отправить собес",
        "en": "Submit Interview"
    },
    "company_prompt": {
        "ru": "Компания [Текст]:",
        "en": "Company [Text]:"
    },
    "position_prompt": {
        "ru": "Позиция [Текст]:",
        "en": "Position [Text]:"
    },
    "link_prompt": {
        "ru": "Ссылка на вакансию [Текст]:",
        "en": "Job link [Text]:"
    },
    "stage_prompt": {
        "ru": "Этап собеса [Кнопка]:",
        "en": "Interview stage [Button]:"
    },
    "stage_options": {
        "ru": [["Техсобес", "HR скрининг", "Командный собес"]],
        "en": [["Tech interview", "HR screening", "Team interview"]]
    },
    "langs_prompt": {
        "ru": "ЯП (через запятую)  [Текст]:",
        "en": "Programming languages (comma separated) [Text]:"
    },
    "salary_prompt": {
        "ru": "Озвученная ЗП (пример: 4000 USD) [Текст]:",
        "en": "Stated salary (e.g. 4000 USD) [Text]:"
    },
    "result_prompt": {
        "ru": "Исход собеса [Кнопка]:",
        "en": "Interview outcome [Button]:"
    },
    "result_options": {
        "ru": [["следующий этап", "отказ", "оффер", "неизвестно"]],
        "en": [["next stage", "rejected", "offer", "unknown"]]
    },
    "date_prompt": {
        "ru": "Дата (например, май 2025) [Текст]:",
        "en": "Date (e.g. May 2025) [Text]:"
    },
    "theory_prompt": {
        "ru": "Теоретические вопросы [Текст]:",
        "en": "Theoretical questions [Text]:"
    },
    "livecode_bool_prompt": {
        "ru": "Был ли лайвкодинг? [Кнопка]",
        "en": "Was there livecoding? [Button]"
    },
    "yes_no_options": {
        "ru": [["да", "нет"]],
        "en": [["yes", "no"]]
    },
    "livecode_tasks_prompt": {
        "ru": "Задачи с лайвкодинга [Текст]:",
        "en": "Tasks from livecoding [Text]:"
    },
    "audio_link_prompt": {
        "ru": "Пожалуйста, отправьте ссылку на АУДИОФАЙЛ собеседования (Google Диск, .mp3/.mp4/.mov):",
        "en": "Please send the link to the INTERVIEW AUDIO FILE (Google Drive, .mp3/.mp4/.mov):"
    },
    "video_link_prompt": {
        "ru": "Пожалуйста, отправьте ссылку на ВИДЕОФАЙЛ лайвкодинга (Google Диск, .mp4/.mov/.mkv)",
        "en": "Please send the link to the LIVE CODING VIDEO FILE (Google Drive, .mp4/.mov/.mkv)"
    },
    "invalid_audio_link": {
        "ru": "Ссылка должна вести на аудиофайл (.mp3/.mp4/.mov) в Google Диске. Пожалуйста, отправьте корректную ссылку.",
        "en": "The link must point to an audio file (.mp3/.mp4/.mov) on Google Drive. Please send a valid link."
    },
    "invalid_video_link": {
        "ru": "Ссылка должна вести на видеофайл (mp4 / mov / mkv) в Google Диске. Пожалуйста, отправьте корректную ссылку.",
        "en": "The link must point to a video file (mp4 / mov / mkv) on Google Drive. Please send a valid link."
    },
    "processing_files": {
        "ru": "Обрабатываем файлы собеседования. Примерное время обработки — 15 минут.",
        "en": "Processing the interview files. Estimated time — 15 minutes."
    },
    "too_large_audio": {
        "ru": "Аудиофайл слишком большой даже после сжатия.",
        "en": "The audio file is too large even after compression."
    },
    "feedback_header": {
        "ru": "🗣️Фидбек по собеседованию:",
        "en": "🗣️Interview feedback:"
    },
    "interview_ready": {
        "ru": "Готово. Собеседование обработано. Сообщение с результатами отправлено в Телеграм-канал.",
        "en": "Done. The interview has been processed. Results sent to the Telegram channel."
    },
    "next_prompt": {
        "ru": "Вы можете отправить следующее собеседование.",
        "en": "You can submit the next interview."
    },
    "interview_title": {
        "ru": "Собеседование",
        "en": "Interview"
    },
    "tasks_link": {
        "ru": "Смотреть задачи",
        "en": "View tasks"
    },
    "interview_continue_note": {
        "ru": "...(продолжение в комментариях)",
        "en": "...(continued in comments)"
    },
    "comment_header": {
        "ru": "Продолжение собеседования",
        "en": "Interview continuation"
    },
    "field_company": {"ru": "Компания", "en": "Company"},
    "field_position": {"ru": "Позиция", "en": "Position"},
    "field_link": {"ru": "Ссылка", "en": "Job link"},
    "field_stage": {"ru": "Этап", "en": "Stage"},
    "field_langs": {"ru": "ЯП", "en": "Languages"},
    "field_salary": {"ru": "ЗП", "en": "Salary"},
    "field_result": {"ru": "Итог", "en": "Outcome"},
    "field_date": {"ru": "Дата", "en": "Date"},
    "field_questions_input": {"ru": "Вопросы", "en": "Input questions"},
    "field_livecode": {"ru": "Лайвкодинг", "en": "Livecoding"},
    "field_materials": {"ru": "Материалы собеса", "en": "Interview materials"},
    "mock_start": {
        "ru": "🧠 Рады приветствовать тебя на мок собесе. Тебя ждут 27 вопросов, как в среднем и на реальном интервью. Все вопросы взяты из реальных собесов клиентов. Твоя задача: либо записать ответ, либо сказать “Не знаю ответа” и попробовать переответить снова. Не сдавайся, не останавливайся и получай баллы за успешное прохождение!\nДавай начнем!",
        "en": "🧠 Welcome to your mock interview. You’ll be asked 27 real questions, just like in an actual job interview. All of them are based on real client interviews. Your task is to either record your answer or click “I don’t know” and try again after reviewing the sample answer. Don’t give up — push through and earn points for completing it!\nLet's begin!"
    },
    "mock_instruction": {
        "ru": "🎤 Отправь голосовой ответ или нажми 'Не знаю ответа'.",
        "en": "🎤 Send a voice reply or press 'I don’t know'."
    },
    "mock_finish_button": {
        "ru": "Закончить МОК собес",
        "en": "Finish MOCK Interview"
    },
    "mock_no_answer": {
        "ru": "🧾 Ожидаемый ответ:\n\n{answer}\n\nТеперь ты знаешь, что ожидалось. Попробуй ответить голосом.",
        "en": "🧾 Expected answer:\n\n{answer}\n\nNow you know what was expected. Try answering with a voice message."
    },
    "mock_done": {
        "ru": "🎉 Поздравляю! Ты завершил мок-собес. Мы сгенерируем фидбек по твоим ответам.",
        "en": "🎉 Congrats! You finished the mock interview. Let's generate feedback on your answers."
    },
    "mock_question_prefix": {
        "ru": "❓Вопрос {n}/27:\n",
        "en": "❓Question {n}/27:\n"
    },
    "mock_motivation_1": {
        "ru": "🔥 Ты на полпути, знаю, что тянет бросить, но продолжай, мы тут ради заветного оффера!",
        "en": "🔥 You're halfway there! I know it's tempting to quit, but keep going — we’re here for that dream offer!"
    },
    "mock_motivation_2": {
        "ru": "🚀 Осталось всего 5 вопросов, давай вперёд!",
        "en": "🚀 Only 5 questions left — let’s finish strong!"
    },
    "mock_dont_know": {
        "ru": "Не знаю ответа",
        "en": "I don’t know"
    },
    "mock_interview": {
        "ru": "МОК СОБЕС",
        "en": "MOCK INTERVIEW"
    },
    "cancel_interview": {
        "ru": "❌ Отменить собеседование",
        "en": "❌ Cancel Interview"
    },
    "interview_cancelled": {
        "ru": "Собеседование отменено. Вы в главном меню.",
        "en": "Interview cancelled. You are back in the main menu."
    }    

}



def tr(key, lang):
    return MESSAGES.get(key, {}).get(lang) or MESSAGES.get(key, {}).get("ru") or key

ENABLE_THEORY_INPUT = False

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [KeyboardButton("🇷🇺 Русский"), KeyboardButton("🇬🇧 English")]
    ]
    reply_markup = ReplyKeyboardMarkup(keyboard, resize_keyboard=True)

    reply_markup = ReplyKeyboardMarkup(keyboard, resize_keyboard=True)
    await update.message.reply_text(
        tr("start_prompt", "en"), 
        reply_markup=reply_markup
    )
    return "LANG_SELECT"

    
async def set_language(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = 'ru' if "Русск" in update.message.text else 'en'
    context.user_data['lang'] = lang

    # Сообщение об установке языка
    await update.message.reply_text(
        tr('language_set', lang),
        reply_markup=ReplyKeyboardMarkup([
            [KeyboardButton(tr("submit_button", lang))],
            [KeyboardButton(tr("mock_interview", lang))],
            [KeyboardButton(tr("settings", lang))]
        ], resize_keyboard=True)
    )
    
    return ConversationHandler.END


async def open_settings(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = context.user_data.get('lang', 'en')
    keyboard = [[KeyboardButton("🇷🇺 Русский"), KeyboardButton("🇬🇧 English")]]
    reply_markup = ReplyKeyboardMarkup(keyboard, resize_keyboard=True)
    await update.message.reply_text(tr("choose_language", lang), reply_markup=reply_markup)
    return "LANG_SELECT"


def is_valid_google_drive_link(url, expected_extensions):
    if "drive.google.com" not in url or "/file/d/" not in url:
        return False

    match = re.search(r'/file/d/([^/]+)', url)
    if not match:
        return False

    file_id = match.group(1)
    try:
        # Получаем метаданные о файле через API Google Drive
        service = get_drive_service()
        file = service.files().get(fileId=file_id, fields="name", supportsAllDrives=True).execute()
        filename = file["name"]
        return any(filename.lower().endswith(ext) for ext in expected_extensions)
    except Exception as e:
        print(f"❌ Ошибка при проверке расширения файла: {e}")
        return False

def connect_sheet(context):
    lang = context.user_data.get("lang", "ru")
    sheet_id = SPREADSHEET_ID_EN if lang == "en" else SPREADSHEET_ID_RU
    scope = ['https://spreadsheets.google.com/feeds', 'https://www.googleapis.com/auth/drive']
    creds = ServiceAccountCredentials.from_json_keyfile_name('credentials.json', scope)
    client = gspread.authorize(creds)
    return client.open_by_key(sheet_id).sheet1

def get_drive_service():
    creds = ServiceAccountCredentials.from_json_keyfile_name('credentials.json', ['https://www.googleapis.com/auth/drive'])
    return build('drive', 'v3', credentials=creds)

def create_drive_folder(folder_name, context):
    lang = context.user_data.get("lang", "ru")
    folder_id = DRIVE_FOLDER_ID_EN if lang == "en" else DRIVE_FOLDER_ID_RU

    service = get_drive_service()
    file_metadata = {
        'name': folder_name,
        'mimeType': 'application/vnd.google-apps.folder',
        'parents': [folder_id]
    }
    folder = service.files().create(body=file_metadata, fields='id', supportsAllDrives=True).execute()
    folder_id = folder.get('id')

    # Для Shared Drive не назначаем права через permissions().create()
    # service.permissions().create(fileId=folder_id, body={'type': 'anyone', 'role': 'reader'}).execute()

    return folder_id
    
    print("Загружаем видео:", final_video_path)
    print("Существует ли файл:", os.path.exists(final_video_path))


def upload_to_drive(file_path, filename, folder_id):
    service = get_drive_service()

    file_metadata = {
        'name': filename,
        'parents': [folder_id]
    }

    media = MediaFileUpload(file_path, resumable=True)

    uploaded_file = service.files().create(
        body=file_metadata,
        media_body=media,
        fields='id',
        supportsAllDrives=True
    ).execute()

    return uploaded_file.get('id')
    
def compress_audio_to_limit(input_path, output_path, max_size_mb=24.5):
    bitrate = "16k"

    subprocess.run([
        "ffmpeg", "-y", "-i", input_path,
        "-ar", "16000", "-ac", "1",
        "-b:a", bitrate,
        output_path
    ], check=True)

    size_mb = os.path.getsize(output_path) / 1024 / 1024
    print(f"🎧 Compressed at {bitrate}: {size_mb:.2f} MB")

    if size_mb <= max_size_mb:
        print(f"Файл уложился в лимит ({size_mb:.2f} MB)")
        return True

    print("Даже при 16k файл слишком большой")
    return False
 
def convert_mp3_to_wav_for_pitching(input_mp3_path, output_wav_path):
    subprocess.run([
        "ffmpeg", "-y",
        "-i", input_mp3_path,
        "-ac", "1",
        "-ar", "22050",
        output_wav_path
    ], check=True)
    
def pitch_wav_ffmpeg(input_wav_path, output_wav_path):
    semitones = random.choice([-8, -7, -6, -5, -4, 4, 5, 6, 7, 8])
    factor = round(2 ** (semitones / 12), 5)

    print(f"Применяем питчинг через pitch_wav_ffmpeg: {semitones} полутон(а) → коэффициент: {factor}")

    subprocess.run([
        "ffmpeg", "-y",
        "-i", input_wav_path,
        "-filter:a", f"rubberband=pitch={factor}",
        "-ar", "22050",
        "-ac", "1",
        output_wav_path
    ], check=True)

    return f"{'+' if semitones > 0 else ''}{semitones} semitones"

def transcribe_audio(audio_path, lang=None):
    print("Отправляем аудио в OpenAI Whisper API...")

    with open(audio_path, "rb") as audio_file:
        transcript = client.audio.transcriptions.create(
            model="whisper-1",
            file=audio_file,
            response_format="text"
        )

    print("Транскрипция завершена")
    return transcript

    subprocess.run([
        "ffmpeg", "-y",
        "-i", input_wav_path,
        "-filter:a", f"rubberband=pitch={factor}",
        "-ar", "22050",
        "-ac", "1",
        output_wav_path
    ], check=True)

    return f"{'+' if semitones > 0 else ''}{semitones} semitones"
 
    
def stable_pitch_shift_ffmpeg(input_wav_path, output_wav_path):
    semitones = random.choice([-4, -3, -2, -1, 1, 2, 3, 4])
    pitch_factor = round(2 ** (semitones / 12), 5)

    print(f"Применяем питчинг: {semitones} полутон(а) → множитель: {pitch_factor}")

    subprocess.run([
        "ffmpeg", "-y", "-i", input_wav_path,
        "-filter:a", f"rubberband=pitch={pitch_factor}",
        "-ar", "44100", "-ac", "1",
        output_wav_path
    ], check=True)

    return f"{'+' if semitones > 0 else ''}{semitones} semitones"

    
def convert_wav_to_aac(input_wav_path, output_aac_path):
    subprocess.run([
        "ffmpeg", "-y",
        "-i", input_wav_path,
        "-c:a", "aac",
        "-b:a", "128k",
        "-ar", "44100",
        output_aac_path
    ], check=True)

def merge_with_ffmpeg_python(video_path, audio_path, output_path):
    print(f"Объединение видео и аудио через ffmpeg-python...")
    print(f"Видео: {video_path}")
    print(f"Аудио: {audio_path}")
    print(f"Результат: {output_path}")
    try:
        if os.path.exists(output_path):
            os.remove(output_path)

        input_video = ffmpeg.input(video_path)
        input_audio = ffmpeg.input(audio_path)

        (
            ffmpeg
            .output(
                input_video.video,
                input_audio.audio,
                output_path,
                vcodec="copy",
                acodec="aac",
                shortest=None,
                loglevel="info"
            )
            .overwrite_output()
            .run()
        )

        print("Успешно объединено без рассинхрона!")
    except ffmpeg.Error as e:
        print("Ошибка при объединении:")
        if e.stderr:
            print(e.stderr.decode())
        else:
            print("ffmpeg error without stderr output")
        return output_path    
    


def split_text_by_tokens(text, max_tokens=7000, model_name="gpt-4-1106-preview"):
    enc = tiktoken.encoding_for_model(model_name)
    tokens = enc.encode(text)
    chunks = []
    while tokens:
        chunk = tokens[:max_tokens]
        chunks.append(enc.decode(chunk))
        tokens = tokens[max_tokens:]
    return chunks

PROMPTS = {
    "questions_system": {
        "ru": (
            "Ты эксперт по техническим собеседованиям. "
            "В транскрипте собеседования перемешаны реплики интервьюера и кандидата. "
            "Нет явных указаний, кто говорит. Но ты должен **угадать и извлечь только вопросы**, которые мог задать интервьюер. "
            "Вопросы могут быть прямыми или завуалированными, но должны быть настоящими вопросами (смысловая нагрузка — узнать что-то у кандидата). "
            "Игнорируй реплики вроде «угу», «ок», «продолжай» и всё, что не является настоящим вопросом. "
            "Не включай ответы кандидата, утверждения, реакции, уточнения и бессмысленные реплики. "
            "Формат вывода:\n1. Вопрос...\n2. Вопрос..."
        ),
        "en": (
            "You are a technical interview expert. "
            "The transcript includes mixed replies from both interviewer and candidate. "
            "There are no speaker labels, but you must **guess and extract only real questions** likely asked by the interviewer. "
            "Ignore utterances like 'ok', 'hmm', 'continue', and anything that isn’t a meaningful question. "
            "Do not include candidate’s replies, reactions or meaningless lines. "
            "Output format:\n1. Question...\n2. Question..."
        )
    },
    "questions_user": {
        "ru": "Вот часть транскрипта:\n\n{chunk}\n\nВыдели только вопросы интервьюера.",
        "en": "Here’s a transcript chunk:\n\n{chunk}\n\nExtract only the interviewer’s questions."
    },
    "filter_questions": {
        "ru": (
            "Ты эксперт по техническим собеседованиям. "
            "Сейчас тебе передан список вопросов. "
            "Удалите короткие и бессмысленные вопросы: 'Сложно?', 'Ну да?', 'Кто-то ответил?'. "
            "Оставь только настоящие, информативные вопросы."
        ),
        "en": (
            "You are a technical interview expert. "
            "You received a list of possible interview questions. "
            "Remove vague or trivial ones: 'Was it hard?', 'Right?', 'Did someone reply?'. "
            "Keep only clear, meaningful questions."
        )
    },
    "feedback_intro": {
        "ru": (
            "Ты опытный технический интервьюер. "
            "Сейчас ты получишь по частям полную транскрипцию собеседования. "
            "На основе текста составь фидбек кандидату: что хорошо, что улучшить, и рекомендации."
        ),
        "en": (
            "You are an experienced technical interviewer. "
            "You will receive the full transcript of an interview in chunks. "
            "Based on it, write feedback to the candidate: strengths, areas to improve, and suggestions."
        )
    },
    "feedback_final": {
        "ru": (
            "Теперь, на основе всей транскрипции, составь фидбек кандидату в формате:\n\n"
            "Хорошо: ...\nУлучшить: ...\nРекомендации: ..."
        ),
        "en": (
            "Now, based on the entire transcript, write feedback to the candidate in this format:\n\n"
            "Good: ...\nImprove: ...\nSuggestions: ..."
        )
    },    
    "mock_feedback": {
        "ru": (
            "Ты технический интервьюер. Пользователь прошёл мок-собеседование.\n"
            "У тебя есть список вопросов, правильных ответов и пользовательских ответов.\n\n"
            "Для каждого вопроса оцени ответ пользователя и дай краткий комментарий: что верно, что упущено, как можно улучшить.\n"
            "Используй строго следующую структуру для каждого пункта и не отклоняйся от нее ни при каких обстоятельствах:\n\n"
            "1. ❓ Вопрос: ...\n"
            "✅ Правильный ответ: ...\n"
            "🎤 Ответ пользователя: ...\n"
            "💬 Фидбек: ...\n"
            "В конце интервью поставь балл от 1 до 10 по совокупности правильности всех ответов и коротко обьясни, почему такая оценка в 2-3 предложения. Пример: ✅ 5/10 <объяснение>"
        ),
        "en": (
            "You are a technical interviewer. The user has completed a mock interview.\n"
            "You have a list of questions, correct answers, and the user's answers.\n\n"
            "For each question, evaluate the user's answer and give a brief comment on what was good, what was missing, and how it could be improved.\n"
            "Use exactly the following structure for each item and don't deviate from it under any circumstances.:\n\n"
            "1. ❓ Question: ...\n"
            "✅ Correct answer: ...\n"
            "🎤 User's answer: ...\n"
            "💬 Feedback: ...\n"
            "At the end of the interview, give a score between 1 and 10 on the aggregate of the correctness of all answers and briefly explain why this score in 2-3 sentences. Example: ✅ 5/10 <explanation>"
        )
    }
}


def generate_questions_chunked(transcript_text, lang="ru", model="gpt-4-1106-preview", max_tokens_per_chunk=5000):
    enc = tiktoken.encoding_for_model(model)

    tokens = enc.encode(transcript_text)
    chunks = []
    while tokens:
        chunk = tokens[:max_tokens_per_chunk]
        chunks.append(enc.decode(chunk))
        tokens = tokens[max_tokens_per_chunk:]

    all_questions_raw = []

    for i, chunk in enumerate(chunks):
        messages = [
            {
                "role": "system",
                "content": PROMPTS["questions_system"][lang]
            },
            {
                "role": "user",
                "content": PROMPTS["questions_user"][lang].format(chunk=chunk)
            }
        ]

        try:
            response = client.chat.completions.create(
                model=model,
                messages=messages,
                temperature=0.3,
            )
            result = response.choices[0].message.content.strip()
            all_questions_raw.extend(re.findall(r"\d+\.\s+(.+)", result))  # только сами вопросы
        except Exception as e:
            print(f"Ошибка при обработке чанка {i+1}: {e}")
            continue

    # Перенумеровываем
    numbered_result = "\n".join([f"{i + 1}. {q}" for i, q in enumerate(all_questions_raw)])
    return numbered_result
  
def filter_questions_with_gpt(questions_text, lang="ru", model="gpt-4-1106-preview"):
    messages = [
        {
            "role": "system",
            "content": PROMPTS["filter_questions"][lang]
        },
        {
            "role": "user",
            "content": questions_text
        }
    ]

    try:
        response = client.chat.completions.create(
            model=model,
            messages=messages,
            temperature=0.2,
        )
        raw_output = response.choices[0].message.content.strip()
        questions = re.findall(r"(?:\d+[\.\)]\s*)?(.+)", raw_output)
        questions = [q.strip() for q in questions if q.strip()]
        return questions
    except Exception as e:
        print("Ошибка при фильтрации вопросов:", e)
        return questions_text.split("\n")
     
def generate_feedback_chunked(transcript_text, lang="ru", model="gpt-4-1106-preview", max_tokens_per_chunk=8000):
    enc = tiktoken.encoding_for_model(model)

    tokens = enc.encode(transcript_text)
    chunks = []
    while tokens:
        chunk = tokens[:max_tokens_per_chunk]
        chunks.append(enc.decode(chunk))
        tokens = tokens[max_tokens_per_chunk:]

    messages = [{
        "role": "system",
        "content": PROMPTS["feedback_intro"][lang]
    }]

    for i, chunk in enumerate(chunks):
        messages.append({
            "role": "user",
            "content": f"Часть {i+1} транскрипта:\n{chunk}"
        })

    messages.append({
        "role": "user",
        "content": PROMPTS["feedback_final"][lang]
    })

    # Запрос к GPT
    response = client.chat.completions.create(
        model=model,
        messages=messages,
        temperature=0.4,
    )

    result = response.choices[0].message.content.strip()
    return result
    
def clean_feedback(text: str) -> str:
    # Убираем "### Фидбек" и "**"
    text = text.replace("### Фидбек", "")
    text = re.sub(r"\*{1,2}(Хорошо|Улучшить|Рекомендации)\*{1,2}", r"\1", text)
    return text.strip()

def clean_questions(text: str) -> str:
    # Убираем "### Вопросы"
    return text.replace("### Вопросы", "").strip()    

def html_pre_code_block(text: str) -> str:
    return f"<pre><code>{escape(text)}</code></pre>"

async def cancel_interview(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = context.user_data.get("lang", "ru")
    context.user_data.clear()
    await update.message.reply_text(
        tr("interview_cancelled", lang),
        reply_markup=ReplyKeyboardMarkup([
            [KeyboardButton(tr("submit_button", lang))],
            [KeyboardButton(tr("mock_interview", lang))],
            [KeyboardButton(tr("settings", lang))]
        ], resize_keyboard=True)
    )
    return ConversationHandler.END

async def begin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = context.user_data.get("lang", "ru")
    await update.message.reply_text(tr("company_prompt", lang))
    return COMPANY

async def get_company(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["Компания"] = extract_html_formatted_text(update.message)
    lang = context.user_data.get("lang", "ru")
    await update.message.reply_text(
        tr("position_prompt", lang),
        reply_markup=ReplyKeyboardMarkup([[tr("cancel_interview", lang)]], resize_keyboard=True)
    )
    return POSITION

async def get_position(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["Позиция"] = extract_html_formatted_text(update.message)
    lang = context.user_data.get("lang", "ru")
    await update.message.reply_text(
        tr("link_prompt", lang),
        reply_markup=ReplyKeyboardMarkup([[tr("cancel_interview", lang)]], resize_keyboard=True)
    )
    return LINK

async def get_link(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["Ссылка"] = extract_html_formatted_text(update.message)
    lang = context.user_data.get("lang", "ru")
    reply_keyboard = MESSAGES["stage_options"][lang] + [[tr("cancel_interview", lang)]]
    await update.message.reply_text(
        tr("stage_prompt", lang),
        reply_markup=ReplyKeyboardMarkup(reply_keyboard, resize_keyboard=True)
    )
    return STAGE

async def get_stage(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["Этап"] = extract_html_formatted_text(update.message)
    lang = context.user_data.get("lang", "ru")
    await update.message.reply_text(
        tr("langs_prompt", lang),
        reply_markup=ReplyKeyboardMarkup([[tr("cancel_interview", lang)]], resize_keyboard=True)
    )
    return LANGS

async def get_langs(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["ЯП"] = extract_html_formatted_text(update.message)
    lang = context.user_data.get("lang", "ru")
    await update.message.reply_text(
        tr("salary_prompt", lang),
        reply_markup=ReplyKeyboardMarkup([[tr("cancel_interview", lang)]], resize_keyboard=True)
    )
    return SALARY

async def get_salary(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["ЗП"] = extract_html_formatted_text(update.message)
    lang = context.user_data.get("lang", "ru")
    reply_keyboard = MESSAGES["result_options"][lang] + [[tr("cancel_interview", lang)]]
    await update.message.reply_text(
        tr("result_prompt", lang),
        reply_markup=ReplyKeyboardMarkup(reply_keyboard, resize_keyboard=True)
    )
    return RESULT


async def get_result(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["Исход"] = extract_html_formatted_text(update.message)
    lang = context.user_data.get("lang", "ru")
    await update.message.reply_text(
        tr("date_prompt", lang),
        reply_markup=ReplyKeyboardMarkup([[tr("cancel_interview", lang)]], resize_keyboard=True)
    )
    return DATE


async def get_date(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["Дата"] = extract_html_formatted_text(update.message)
    lang = context.user_data.get("lang", "ru")
    if ENABLE_THEORY_INPUT:
        await update.message.reply_text(
            tr("theory_prompt", lang),
            reply_markup=ReplyKeyboardMarkup([[tr("cancel_interview", lang)]], resize_keyboard=True)
        )
        return THEORY
    else:
        context.user_data["Вопросы"] = "-"
        reply_keyboard = MESSAGES["yes_no_options"][lang] + [[tr("cancel_interview", lang)]]
        await update.message.reply_text(
            tr("livecode_bool_prompt", lang),
            reply_markup=ReplyKeyboardMarkup(reply_keyboard, resize_keyboard=True)
        )
        return LIVECODE_BOOL


async def get_theory(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["Вопросы"] = extract_html_formatted_text(update.message)
    lang = context.user_data.get("lang", "ru")
    reply_keyboard = MESSAGES["yes_no_options"][lang] + [[tr("cancel_interview", lang)]]
    await update.message.reply_text(
        tr("livecode_bool_prompt", lang),
        reply_markup=ReplyKeyboardMarkup(reply_keyboard, resize_keyboard=True)
    )
    return LIVECODE_BOOL
    
async def get_livecode_bool(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = context.user_data.get("lang", "ru")
    user_answer = update.message.text.lower()
    yes_value = "да" if lang == "ru" else "yes"
    no_value = "нет" if lang == "ru" else "no"

    if user_answer == yes_value:
        context.user_data["Лайвкодинг"] = yes_value
        await update.message.reply_text(
            tr("livecode_tasks_prompt", lang),
            reply_markup=ReplyKeyboardRemove()
        )
        return LIVECODE_TASKS
    elif user_answer == no_value:
        context.user_data["Лайвкодинг"] = no_value
        context.user_data["Задачи"] = "-"
        await update.message.reply_text(
            tr("audio_link_prompt", lang),
            reply_markup=ReplyKeyboardRemove()
        )
        return AUDIO_LINK
    else:
        reply_keyboard = MESSAGES["yes_no_options"][lang] + [[tr("cancel_interview", lang)]]
        await update.message.reply_text(
            tr("livecode_bool_prompt", lang),
            reply_markup=ReplyKeyboardMarkup(reply_keyboard, resize_keyboard=True)
        )
        return LIVECODE_BOOL


async def get_livecode_tasks(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["Задачи"] = extract_html_formatted_text(update.message)
    lang = context.user_data.get("lang", "ru")
    await update.message.reply_text(
        tr("audio_link_prompt", lang),
        reply_markup=ReplyKeyboardMarkup([[tr("cancel_interview", lang)]], resize_keyboard=True)
    )
    return AUDIO_LINK


async def get_audio_link(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = context.user_data.get("lang", "ru")
    message = update.message

    # Отклоняем вложения
    if any([
        message.audio, message.voice, message.document, message.video,
        message.video_note, message.photo, message.sticker,
        message.contact, message.location
    ]):
        await message.reply_text(tr("invalid_audio_link", lang))
        return AUDIO_LINK

    url = extract_html_formatted_text(message).strip() if extract_html_formatted_text(message) else ""

    if url and is_valid_google_drive_link(url, [".mp3", ".mp4", ".mov", ".mkv"]):
        context.user_data["audio_link"] = url

        # если лайвкодинг был, то ждём видеофайл
        user_said_yes = context.user_data.get("Лайвкодинг", "").strip().lower()
        yes_value = "да" if lang == "ru" else "yes"

        if user_said_yes == yes_value:
            context.user_data["video_link"] = "pending"
            reply_keyboard = [[tr("cancel_interview", lang)]]
            await message.reply_text(
                tr("video_link_prompt", lang),
                reply_markup=ReplyKeyboardMarkup(reply_keyboard, resize_keyboard=True)
            )
            return VIDEO_LINK
        else:
            context.user_data["video_link"] = None
            return await get_video_link(update, context)

    await message.reply_text(tr("invalid_audio_link", lang))
    return AUDIO_LINK



async def get_video_link(update: Update, context: ContextTypes.DEFAULT_TYPE):
    message = update.message

    lang = context.user_data.get("lang", "ru")
    
    #Отклоняем любые вложения: видео, документы, фото, стикеры и т.д.
    if any([
        message.video,
        message.document,
        message.video_note,
        message.photo,
        message.sticker,
        message.audio,
        message.voice,
        message.contact,
        message.location
    ]):
        reply_markup = ReplyKeyboardMarkup([[tr("cancel_interview", lang)]], resize_keyboard=True)
        await message.reply_text(tr("video_link_prompt", lang), reply_markup=reply_markup)
        return VIDEO_LINK

    #Если video_link уже установлен как None — видео не требуется
    if context.user_data.get("video_link", "pending") == None:
        print("🔕 Видео не требуется, продолжаем без него")

    # Если video_link ещё не задан, но пришло текстовое сообщение
    elif "video_link" not in context.user_data or context.user_data["video_link"] == "pending":
        url = message.text.strip() if message.text else ""
        if url.lower() == "нет":
            context.user_data["video_link"] = None
        elif is_valid_google_drive_link(url, [".mp4", ".mov", ".mkv"]):
            context.user_data["video_link"] = url
        else:
            reply_markup = ReplyKeyboardMarkup([[tr("cancel_interview", lang)]], resize_keyboard=True)
            await message.reply_text(tr("invalid_video_link", lang), reply_markup=reply_markup)
            return VIDEO_LINK

    await update.message.reply_text(tr("processing_files", lang))
    
    # Проверка свободного места
    import shutil
    total, used, free = shutil.disk_usage("/")
    free_gb = free // (1024**3)
    if free_gb < 5:  # Меньше 5 ГБ свободного места
        # Попытка очистки перед отказом
        try:
            for folder in ["Audio", "Video", "Audio_TG"]:
                if os.path.exists(folder):
                    for file_path in glob.glob(f"{folder}/*"):
                        try:
                            os.remove(file_path)
                            print(f"Очистка: удален {file_path}")
                        except:
                            pass
        except:
            pass
        
        await update.message.reply_text(f"❌ Недостаточно места на диске. Свободно: {free_gb} ГБ. Очистите временные файлы.")
        return ConversationHandler.END
    
    short_id = datetime.now().strftime("%y%m%d%H%M%S")
    interview_id = f"ID{short_id}"

    folder_name = f"Собес {interview_id}"
    folder_id = create_drive_folder(folder_name, context)
    folder_url = f"https://drive.google.com/drive/folders/{folder_id}"

    os.makedirs("Audio", exist_ok=True)
    os.makedirs("Video", exist_ok=True)

    # === 1. Аудио ===
    audio_path = os.path.join("Audio", f"questions_{interview_id}.mp3")
    gdown.download(url=context.user_data['audio_link'], output=audio_path, fuzzy=True)
    # Расширение файла
    ext = os.path.splitext(audio_path)[1].lower()

    if ext != ".mp3":
        converted_path = audio_path.replace(ext, ".mp3")
        try:
            # Конвертация в mp3 с вырезкой аудио
            subprocess.run([
                "ffmpeg", "-y", "-i", audio_path,
                "-vn", "-acodec", "libmp3lame", "-ar", "44100", "-ac", "1",
                converted_path
            ], check=True)
            print(f"🎧 Файл сконвертирован в {converted_path}")
            audio_path = converted_path
        except Exception as e:
            await update.message.reply_text("❌ Не удалось обработать видеофайл. Убедитесь, что в нем есть звук.")
            return ConversationHandler.END


    compressed_audio_path = audio_path.replace(".mp3", "_compressed.mp3")
    ok = compress_audio_to_limit(audio_path, compressed_audio_path)
    if not ok:
        await update.message.reply_text("Аудиофайл слишком большой даже после сжатия.")
        return ConversationHandler.END

    transcript = transcribe_audio(compressed_audio_path)
    transcript_text = transcript if isinstance(transcript, str) else transcript.text
    transcript_txt_path = os.path.join("Audio", f"questions_{interview_id}_transcript.txt")
    with open(transcript_txt_path, "w", encoding="utf-8") as f:
        f.write(transcript_text)
        
    with open(transcript_txt_path, "r", encoding="utf-8") as f:
        transcript_text = f.read()    
    
    
    lang = context.user_data.get("lang", "ru")

    raw_questions = clean_questions(generate_questions_chunked(transcript_text, lang=lang))
    filtered_list = filter_questions_with_gpt(raw_questions, lang=lang)
    questions = "\n".join([f"{i + 1}. {q.strip()}" for i, q in enumerate(filtered_list) if q.strip()])
    feedback = clean_feedback(generate_feedback_chunked(transcript_text, lang=lang))


    # Обработка аудио
    downsampled_wav = audio_path.replace(".mp3", "_downsampled.wav")
    convert_mp3_to_wav_for_pitching(audio_path, downsampled_wav)

    pitched_wav = audio_path.replace(".mp3", "_pitched.wav")
    pitch_factor = pitch_wav_ffmpeg(downsampled_wav, pitched_wav)

    pitched_mp3 = audio_path.replace(".mp3", "_pitched.mp3")
    subprocess.run([
        "ffmpeg", "-y", "-i", pitched_wav,
        "-codec:a", "libmp3lame", "-b:a", "96k",
        pitched_mp3
    ], check=True)

    if os.path.exists(pitched_mp3):
        file_id_audio = upload_to_drive(pitched_mp3, f"questions_{interview_id}_pitched.mp3", folder_id)
        print("Аудиофайл загружен:", pitched_mp3)
    else:
        print("Аудиофайл не найден:", pitched_mp3)

    # Очистка промежуточных файлов
    os.remove(downsampled_wav)
    os.remove(pitched_wav)

    # === 2. Видео (если есть) ===
    if context.user_data["video_link"]:
        original_video_path = os.path.join("Video", f"livecoding_{interview_id}_original.mp4")
        gdown.download(url=context.user_data["video_link"], output=original_video_path, fuzzy=True)

        extracted_audio = os.path.join("Video", f"livecoding_{interview_id}_extracted.wav")
        optimized_audio = os.path.join("Video", f"livecoding_{interview_id}_optimized.wav")

        subprocess.run([
            "ffmpeg", "-y", "-i", original_video_path,
            "-vn", "-acodec", "pcm_s16le", "-ar", "44100", "-ac", "2",
            extracted_audio
        ], check=True)

        subprocess.run([
            "ffmpeg", "-y", "-i", extracted_audio,
            "-ar", "22050", "-ac", "1",
            optimized_audio
        ], check=True)

        pitched_wav_video = os.path.join("Video", f"livecoding_{interview_id}_pitched.wav")
        stable_pitch_shift_ffmpeg(optimized_audio, pitched_wav_video)

        encoded_audio = pitched_wav_video.replace(".wav", ".aac")
        convert_wav_to_aac(pitched_wav_video, encoded_audio)

        final_video_path = os.path.join("Video", f"livecoding_{interview_id}_final.mp4")
        merge_with_ffmpeg_python(original_video_path, encoded_audio, final_video_path)

        if os.path.exists(final_video_path):
            file_id_video = upload_to_drive(final_video_path, f"livecoding_{interview_id}_final.mp4", folder_id)
            final_drive_url = f"https://drive.google.com/file/d/{file_id_video}/view"
            print("Видео загружено:", final_video_path)
        else:
            print("Финальный видеофайл не найден:", final_video_path)
    else:
        final_drive_url = f"https://drive.google.com/drive/folders/{folder_id}"
    tasks_raw = context.user_data.get('Задачи') or "-"
    md_file_url = None

    if tasks_raw and isinstance(tasks_raw, str) and tasks_raw.strip() and tasks_raw.strip() != "-":
        print("tasks_raw repr:", repr(tasks_raw))
        md_file = io.BytesIO(tasks_raw.encode("utf-8"))
        md_file_name = f"tasks_{interview_id}.md"
        media = MediaIoBaseUpload(md_file, mimetype='text/markdown')
        md_file_metadata = {
            "name": md_file_name,
            "parents": [folder_id]
        }
        print("md_file_metadata:", md_file_metadata)
        try:
            md_uploaded = get_drive_service().files().create(
                body=md_file_metadata,
                media_body=media,
                fields="id",
                supportsAllDrives=True
            ).execute()
            md_file_id = md_uploaded.get("id")
            print("Файл задач создан, id:", md_file_id)
            md_file_url = f"https://drive.google.com/file/d/{md_file_id}/view?usp=sharing"
        except Exception as e:
            print("Ошибка при создании файла задач:", e)
            md_file_url = None
    else:
        print("tasks_raw пустой или невалидный, файл не создаём.")
        md_file_url = None
    
    return await send_interview_to_channel(update, context, interview_id, questions, folder_url, feedback=feedback, pitch_factor=pitch_factor, final_drive_url=final_drive_url, tasks_file_url=md_file_url)


def extract_html_formatted_text(message):
    if not message.text or not message.entities:
        return escape(message.text or "")

    text = message.text
    result = ""
    last_offset = 0

    for entity in message.entities:
        # обычный текст между entity
        result += escape(text[last_offset:entity.offset])

        entity_text = escape(text[entity.offset:entity.offset + entity.length])

        if entity.type == "code":
            result += f"<code>{entity_text}</code>"
        elif entity.type == "pre":
            result += f"<pre>{entity_text}</pre>"
        elif entity.type == "bold":
            result += f"<b>{entity_text}</b>"
        elif entity.type == "italic":
            result += f"<i>{entity_text}</i>"
        elif entity.type == "underline":
            result += f"<u>{entity_text}</u>"
        elif entity.type == "strikethrough":
            result += f"<s>{entity_text}</s>"
        else:
            result += entity_text  # fallback

        last_offset = entity.offset + entity.length

    # оставшийся текст
    result += escape(text[last_offset:])
    return result

    # === 3. Отправка в канал
async def send_interview_to_channel(update, context, interview_id, questions, folder_url, feedback=None, pitch_factor="-", final_drive_url="-", tasks_file_url=None):
    lang = context.user_data.get("lang", "ru")
    company = escape(context.user_data.get('Компания') or "")
    position = escape(context.user_data.get('Позиция') or "")
    link = escape(context.user_data.get('Ссылка') or "")
    stage = escape(context.user_data.get('Этап') or "")
    langs = escape(context.user_data.get('ЯП') or "")
    salary = escape(context.user_data.get('ЗП') or "")
    result = escape(context.user_data.get('Исход') or "")
    date = escape(context.user_data.get('Дата') or "")
    questions_input = escape(context.user_data.get('Вопросы') or "")
    livecode = escape(context.user_data.get('Лайвкодинг') or "")
    tasks_raw = context.user_data.get('Задачи') or "-"
    tasks_block = f'📎 <a href="{tasks_file_url}">{tr("tasks_link", lang)}</a>'
    folder_url = escape(folder_url)

    
    message_text = (
        f"<b>{tr('interview_title', lang)}</b>\n"
        f"🆔 {interview_id}\n"
        f"{tr('field_company', lang)}: {company}\n"
        f"{tr('field_position', lang)}: {position}\n"
        f"{tr('field_link', lang)}: {link}\n"
        f"{tr('field_stage', lang)}: {stage}\n"
        f"{tr('field_langs', lang)}: {langs}\n"
        f"{tr('field_salary', lang)}: {salary}\n"
        f"{tr('field_result', lang)}: {result}\n"
        f"{tr('field_date', lang)}: {date}\n"
        f"{tr('field_questions_input', lang)}: {questions_input}\n"
        f"{tr('field_livecode', lang)}: {livecode}\n"
        f"<b>{tr('field_materials', lang)}:</b> {folder_url}"
    )

    
   
    full_message = (
        message_text +
        (f"\n\n{tasks_block}" if tasks_file_url else "") +
        f"\n\n<b>{tr('field_questions_input', lang)}:</b>\n" + questions
    )
    MAX_LEN = 4000  # реальный лимит Telegram

    lang = context.user_data.get("lang", "ru")
    channel_id = CHANNEL_ID_EN if lang == "en" else CHANNEL_ID_RU
    discussion_id = DISCUSSION_CHAT_ID_EN if lang == "en" else DISCUSSION_CHAT_ID_RU


    if len(full_message) <= MAX_LEN:
        await context.bot.send_message(chat_id=channel_id, text=full_message, parse_mode="HTML")
    else:
        lines = full_message.split("\n")
        main_part = ""
        remainder = ""
        for line in lines:
            if len(main_part) + len(line) + 1 < MAX_LEN - 200:
                main_part += line + "\n"
            else:
                remainder += line + "\n"

        main_part = full_message[:MAX_LEN - 200] + f"\n{tr('interview_continue_note', lang)}"


        # 1. Отправка основного поста в канал
        msg = await context.bot.send_message(
            chat_id=channel_id,
            text=main_part,
            parse_mode="HTML"
        )

        # 2. Ждём, чтобы Telegram успел продублировать в обсуждение
        await asyncio.sleep(10)

        # 3. Отправляем якорное сообщение в обсуждение
        anchor_msg = await context.bot.send_message(
            chat_id=discussion_id,
            text=f"[meta:{interview_id}]"
        )

        reply_target_id = anchor_msg.message_id - 1

        # 4. Пытаемся отправить продолжение как комментарий
        MAX_REPLY_LEN = 4000
        continuation_header = f"<b>{tr('comment_header', lang)} {interview_id}:</b>\n"

        # Разбиваем на чанки
        chunks = [remainder[i:i + MAX_REPLY_LEN - len(continuation_header)] for i in range(0, len(remainder), MAX_REPLY_LEN - len(continuation_header))]

        for i, chunk in enumerate(chunks):
            try:
                await context.bot.send_message(
                    chat_id=discussion_id,
                    text=continuation_header + chunk,
                    parse_mode="HTML",
                    reply_to_message_id=reply_target_id
                )
                await asyncio.sleep(0.5)
            except Exception as e:
                print(f"Ошибка при отправке чанка {i+1}: {e}")
                await context.bot.send_message(
                    chat_id=discussion_id,
                    text=continuation_header + chunk,
                    parse_mode="HTML"
                )

    if feedback:
        try:
            await update.message.reply_text(
                f"<b>{tr('feedback_header', lang)}</b>\n{feedback}",
                parse_mode="HTML"
            )
        except Exception as e:
            print("Ошибка при отправке фидбека пользователю:", e)

    # === 4. Запись в таблицу
    try:
        sheet = connect_sheet(context)
        sheet.append_row([
            interview_id,
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            context.user_data.get("Компания"),
            context.user_data.get("Позиция"),
            context.user_data.get("Ссылка"),
            context.user_data.get("Этап"),
            context.user_data.get("ЯП"),
            context.user_data.get("ЗП"),
            context.user_data.get("Исход"),
            context.user_data.get("Дата"),
            context.user_data.get("Вопросы"),
            context.user_data.get("Лайвкодинг"),
            context.user_data.get("Задачи"),
            pitch_factor,
            folder_url,
            questions,
            feedback,
            final_drive_url or "-"
        ])
    except Exception as e:
        print("Ошибка при записи в таблицу:")
        traceback.print_exc()

    lang = context.user_data.get('lang', 'ru')

    await update.message.reply_text(tr("interview_ready", lang))
    await update.message.reply_text(
        tr("next_prompt", lang),
        reply_markup=ReplyKeyboardMarkup([
            [KeyboardButton(tr('submit_button', lang))],
            [KeyboardButton(tr('mock_interview', lang))],
            [KeyboardButton(tr('settings', lang))]
        ], resize_keyboard=True)
    )


    def cleanup_temp_folders():
        """Очистка всех временных файлов"""
        folders_to_clean = ["Audio", "Video", "Audio_TG"]
        for folder in folders_to_clean:
            if os.path.exists(folder):
                for file_path in glob.glob(f"{folder}/*"):
                    try:
                        os.remove(file_path)
                        print(f"Удален временный файл: {file_path}")
                    except Exception as e:
                        print(f"Ошибка при удалении файла {file_path}: {e}")
    
    # Очистка в любом случае (успех или ошибка)
    try:
        cleanup_temp_folders()
    except Exception as e:
        print(f"Ошибка при очистке временных файлов: {e}")
                
    return ConversationHandler.END

def load_mock_questions(lang):
    sheet_id = "1vVOLnCTSGqdY9s8m4LK1hb1sjklJTII7hxiac_p0X0c"  # RU
    if lang == "en":
        sheet_id = "1T6zw0MFVlgGtNmabE9WzVyeQwxbfE8EQPt1s4O5HKCw"

    creds = ServiceAccountCredentials.from_json_keyfile_name('credentials.json', [
        'https://spreadsheets.google.com/feeds',
        'https://www.googleapis.com/auth/drive'
    ])
    client = gspread.authorize(creds)
    sheet = client.open_by_key(sheet_id).sheet1

    # Загружаем все строки (вопрос, ответ) из строк 2–62
    all_rows = sheet.get_all_values()[1:62]  # пропускаем заголовки
    selected = random.sample(all_rows, 27)

    return selected  # список из 27 пар

async def start_mock_interview(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = context.user_data.get("lang", "ru")
    context.user_data["mock_lang"] = lang
    context.user_data["mock_step"] = 0
    context.user_data["mock_questions"] = load_mock_questions(lang)
    context.user_data["mock_answers"] = []
    context.user_data["mock_retry_flags"] = []
    context.user_data["mock_start_time"] = datetime.now()

    await update.message.reply_text(
        tr( "mock_start", lang ),
        reply_markup=ReplyKeyboardMarkup(
            [[KeyboardButton(tr("mock_dont_know", lang))]],
            resize_keyboard=True
        )
    )
    return await ask_mock_question(update, context)

async def ask_mock_question(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = context.user_data["mock_lang"]
    step = context.user_data["mock_step"]
    total = len(context.user_data["mock_questions"])
    
    if step == 14:
        await update.message.reply_text(tr( "mock_motivation_1", lang ))
    elif step == 22:
        await update.message.reply_text(tr( "mock_motivation_2", lang ))

    if step >= total:
        await update.message.reply_text(tr( "mock_done", lang ))
        # TODO: здесь можно запустить генерацию фидбека
        return ConversationHandler.END

    question, _ = context.user_data["mock_questions"][step]

    await update.message.reply_text(
        tr("mock_question_prefix", lang ).format(n=step+1) + question,
        reply_markup=ReplyKeyboardMarkup(
            [[KeyboardButton(tr("mock_dont_know", lang))],
            [KeyboardButton(tr("mock_finish_button", lang))]],
            resize_keyboard=True
        )
    )
    await update.message.reply_text(tr("mock_instruction", lang))
    return "MOCK_ANSWER"

AUDIO_DIR = "Audio_TG"
os.makedirs(AUDIO_DIR, exist_ok=True)

async def handle_mock_answer(update: Update, context: ContextTypes.DEFAULT_TYPE):
    step = context.user_data.get("mock_step", 0)
    total = len(context.user_data.get("mock_questions", []))
    lang = context.user_data.get("mock_lang", "ru")

    if update.message.text and update.message.text.strip() == tr("mock_finish_button", lang):
        return await finish_mock_interview(update, context)
    
    if "mock_answers" not in context.user_data:
        context.user_data["mock_answers"] = []
    if "mock_retry_flags" not in context.user_data:
        context.user_data["mock_retry_flags"] = []

    question, correct_answer = context.user_data["mock_questions"][step]

    # обработка текста "не знаю"
    if update.message.text and update.message.text.strip().lower() in tr("mock_dont_know", lang).lower():
        context.user_data["mock_answers"].append("Не знаю" if lang == "ru" else "Don't know")
        context.user_data["mock_retry_flags"].append(True)

        await update.message.reply_text(
            tr("mock_no_answer", lang).format(answer=correct_answer),
            reply_markup=ReplyKeyboardRemove()
        )
        return MOCK_WAITING_ANSWER

    # обработка повторного голосового ответа
    if context.user_data.get("mock_retry_flags") and len(context.user_data["mock_retry_flags"]) > step:
        if update.message.voice:
            await update.message.reply_text("🔄 Обрабатываем ваш ответ, подождите немного..." if lang == "ru" else "🔄 Processing your answer, please wait...")
            
            file = await context.bot.get_file(update.message.voice.file_id)
            ogg_path = os.path.join(AUDIO_DIR, f"mock_retry_{step+1}.ogg")
            await file.download_to_drive(ogg_path)
            transcript = transcribe_audio(ogg_path, lang)
            context.user_data["mock_answers"][step] += f"\n➡️ {transcript}"
        elif update.message.text:
            context.user_data["mock_answers"][step] += f"\n➡️ {update.message.text.strip()}"

        step += 1
        context.user_data["mock_step"] = step

        if step >= total:
            return await finish_mock_interview(update, context)
        else:
            return await ask_mock_question(update, context)


    # обычный ответ (голосом или текстом с первого раза)
    if update.message.voice:
        await update.message.reply_text("🔄 Обрабатываем ваш ответ, подождите немного..." if lang == "ru" else "🔄 Processing your answer, please wait...")
        
        file = await context.bot.get_file(update.message.voice.file_id)
        ogg_path = os.path.join(AUDIO_DIR, f"mock_answer_{step+1}.ogg")
        await file.download_to_drive(ogg_path)
        transcript = transcribe_audio(ogg_path, lang)
        context.user_data["mock_answers"].append(transcript)
        context.user_data["mock_retry_flags"].append(False)

    elif update.message.text:
        context.user_data["mock_answers"].append(update.message.text.strip())
        context.user_data["mock_retry_flags"].append(False)

    else:
        await update.message.reply_text("Пожалуйста, ответьте голосом или текстом.")
        return MOCK_WAITING_ANSWER

    step += 1
    context.user_data["mock_step"] = step

    if step >= total:
        return await finish_mock_interview(update, context)
    else:
        return await ask_mock_question(update, context)


    # формируем текст для GPT
    questions = context.user_data["mock_questions"]
    answers = context.user_data["mock_answers"]

    blocks = []
    for i, (question, correct) in enumerate(questions):
        user_answer = answers[i] if i < len(answers) else ""
        blocks.append(
            f"{i+1}. ❓ Вопрос: {question}\n"
            f"✅ Правильный ответ: {correct}\n"
            f"🎤 Ответ пользователя: {user_answer}"
        )

    text_for_gpt = "\n\n".join(blocks)

    await update.message.reply_text(
        "🎉 Поздравляю! Ты завершил мок-собес. Мы сгенерируем фидбек по твоим ответам" if lang == "ru" else "🎉 Congrats! You finished the mock interview. Let's generate feedback on your answers."
    )

    feedback = await generate_mock_feedback(text_for_gpt, lang)

    await update.message.reply_text(feedback)

    await update.message.reply_text(
        tr("next_prompt", lang),
        reply_markup=ReplyKeyboardMarkup([
            [KeyboardButton(tr("submit_button", lang))],
            [KeyboardButton(tr("mock_interview", lang))],
            [KeyboardButton(tr("settings", lang))]
        ], resize_keyboard=True)
    )

    # удалить содержимое папки
    try:
        for file in os.listdir(AUDIO_DIR):
            os.remove(os.path.join(AUDIO_DIR, file))
    except Exception as e:
        print(f"Ошибка при удалении файлов из {AUDIO_DIR}: {e}")

    return ConversationHandler.END
    

async def generate_mock_feedback(text, lang):
    messages = [
        {"role": "system", "content": PROMPTS["mock_feedback"][lang]},
        {"role": "user", "content": text}
    ]

    response = client.chat.completions.create(
        model="gpt-4-1106-preview",
        messages=messages,
        temperature=0.3
    )

    return response.choices[0].message.content.strip()

def connect_mock_sheet():
    scopes = [
        "https://www.googleapis.com/auth/spreadsheets",
        "https://www.googleapis.com/auth/drive"
    ]
    credentials = Credentials.from_service_account_file(
        "credentials.json",
        scopes=scopes
    )
    gc = gspread.authorize(credentials)

    spreadsheet_id = os.getenv("SPREADSHEET_ID_MOCK")
    spreadsheet = gc.open_by_key(spreadsheet_id)
    sheet = spreadsheet.worksheet("Sheet1")
    return sheet

def format_duration(td):
    seconds = int(td.total_seconds())
    hours = seconds // 3600
    minutes = (seconds % 3600) // 60
    sec = seconds % 60
    return f"{hours:02}:{minutes:02}:{sec:02}"


async def finish_mock_interview(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = context.user_data.get("mock_lang", "ru")
    questions = context.user_data["mock_questions"]
    answers = context.user_data["mock_answers"]
    retry_flags = context.user_data.get("mock_retry_flags", [])

    blocks = []
    for i in range(len(answers)):
        question, correct = questions[i]
        user_answer = answers[i]
        retry = retry_flags[i] if i < len(retry_flags) else False

        block = (
            f"{i+1}. ❓ Вопрос: {question}\n"
            f"✅ Правильный ответ: {correct}\n"
            f"🎤 Ответ пользователя: {user_answer}"
        )
        if retry:
            block += "\n🟥 Я не знаю"
        blocks.append(block)

    text_for_gpt = "\n\n".join(blocks)


    await update.message.reply_text(
        "🎉 Поздравляю! Ты завершил мок-собес. Мы сгенерируем фидбек по твоим ответам" if lang == "ru" else "🎉 Congrats! You finished the mock interview. Let's generate feedback on your answers."
    )

    feedback = await generate_mock_feedback(text_for_gpt, lang)

    MAX_LEN = 4000
    chunks = [feedback[i:i + MAX_LEN] for i in range(0, len(feedback), MAX_LEN)]
    for chunk in chunks:
        await update.message.reply_text(chunk)


    try:
        sheet = connect_mock_sheet()
        sheet.append_row([
            update.effective_user.id,
            context.user_data.get("mock_start_time").strftime("%d-%m-%Y %H:%M"),
            datetime.now().strftime("%d-%m-%Y %H:%M"),
            format_duration(datetime.now() - context.user_data["mock_start_time"]),
            feedback,
            "да" if context.user_data["mock_step"] == 27 else "нет"
        ])
    except Exception as e:
        print("Ошибка при записи в Google Таблицу:", e)


    await update.message.reply_text(
        tr("next_prompt", lang),
        reply_markup=ReplyKeyboardMarkup([
            [KeyboardButton(tr("submit_button", lang))],
            [KeyboardButton(tr("mock_interview", lang))],
            [KeyboardButton(tr("settings", lang))]
        ], resize_keyboard=True)
    )

    try:
        for file in os.listdir(AUDIO_DIR):
            os.remove(os.path.join(AUDIO_DIR, file))
    except Exception as e:
        print(f"Ошибка при удалении файлов из {AUDIO_DIR}: {e}")

    share_message = {
        "ru": "💬 Если было полезно — сделай скрин и поделись в чатах с другими QA Auto. Пусть тоже прокачаются!",
        "en": "💬 If this was useful — take a screenshot and share it with other QA Auto folks. Let’s grow together!"
    }
    await update.message.reply_text(share_message.get(lang, share_message["ru"]))
    
    return ConversationHandler.END


def main():
    app = ApplicationBuilder().token(BOT_TOKEN).build()

    conv = ConversationHandler(
        entry_points=[
            CommandHandler("start", start),
            MessageHandler(filters.Regex("Отправить собес|Submit Interview"), begin),
            MessageHandler(filters.Regex("Настройки|Settings"), open_settings),
        ],
        states={
            "LANG_SELECT": [
                MessageHandler(filters.Regex("Отменить собеседование|Cancel Interview"), cancel_interview),
                MessageHandler(filters.TEXT & ~filters.COMMAND, set_language)
            ],
            COMPANY: [
                MessageHandler(filters.Regex("Отменить собеседование|Cancel Interview"), cancel_interview),
                MessageHandler(filters.TEXT & ~filters.COMMAND, get_company)
            ],
            POSITION: [
                MessageHandler(filters.Regex("Отменить собеседование|Cancel Interview"), cancel_interview),
                MessageHandler(filters.TEXT & ~filters.COMMAND, get_position)
            ],
            LINK: [
                MessageHandler(filters.Regex("Отменить собеседование|Cancel Interview"), cancel_interview),
                MessageHandler(filters.TEXT & ~filters.COMMAND, get_link)
            ],
            STAGE: [
                MessageHandler(filters.Regex("Отменить собеседование|Cancel Interview"), cancel_interview),
                MessageHandler(filters.TEXT & ~filters.COMMAND, get_stage)
            ],
            LANGS: [
                MessageHandler(filters.Regex("Отменить собеседование|Cancel Interview"), cancel_interview),
                MessageHandler(filters.TEXT & ~filters.COMMAND, get_langs)
            ],
            SALARY: [
                MessageHandler(filters.Regex("Отменить собеседование|Cancel Interview"), cancel_interview),
                MessageHandler(filters.TEXT & ~filters.COMMAND, get_salary)
            ],
            RESULT: [
                MessageHandler(filters.Regex("Отменить собеседование|Cancel Interview"), cancel_interview),
                MessageHandler(filters.TEXT & ~filters.COMMAND, get_result)
            ],
            DATE: [
                MessageHandler(filters.Regex("Отменить собеседование|Cancel Interview"), cancel_interview),
                MessageHandler(filters.TEXT & ~filters.COMMAND, get_date)
            ],
            THEORY: [
                MessageHandler(filters.Regex("Отменить собеседование|Cancel Interview"), cancel_interview),
                MessageHandler(filters.TEXT & ~filters.COMMAND, get_theory)
            ],
            LIVECODE_BOOL: [
                MessageHandler(filters.Regex("Отменить собеседование|Cancel Interview"), cancel_interview),
                MessageHandler(filters.TEXT & ~filters.COMMAND, get_livecode_bool)
            ],
            LIVECODE_TASKS: [
                MessageHandler(filters.Regex("Отменить собеседование|Cancel Interview"), cancel_interview),
                MessageHandler(filters.TEXT & ~filters.COMMAND, get_livecode_tasks)
            ],
            AUDIO_LINK: [
                MessageHandler(filters.Regex("Отменить собеседование|Cancel Interview"), cancel_interview),
                MessageHandler(~filters.COMMAND, get_audio_link)
            ],
            VIDEO_LINK: [
                MessageHandler(filters.Regex("Отменить собеседование|Cancel Interview"), cancel_interview),
                MessageHandler(~filters.COMMAND, get_video_link)
            ],
        },
        fallbacks=[]
    )

    mock_conv = ConversationHandler(
        entry_points=[MessageHandler(filters.Regex("МОК СОБЕС|MOCK INTERVIEW"), start_mock_interview)],
        states={
            "MOCK_ANSWER": [MessageHandler(filters.VOICE | filters.TEXT, handle_mock_answer)],
            "MOCK_WAITING_ANSWER": [MessageHandler(filters.VOICE | filters.TEXT, handle_mock_answer)],
        },
        fallbacks=[],
        name="mock_conversation",
        persistent=False
    )

    app.add_handler(mock_conv)
    app.add_handler(conv)
    app.run_polling()


if __name__ == "__main__":
    main()
