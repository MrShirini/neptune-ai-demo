import asyncio
import pytz
import datetime
import traceback
import os
import logging
from telethon.tl.types import MessageMediaPhoto
import base64
from telethon import TelegramClient, events
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from log import setup_logging
import database as db
from audio_process import ffmpeg_convert
from config import ADMIN, ADMIN2
from config import API_ID, API_HASH, TOKEN, SESSION, HOME
from inline_keyboard import *
from models import conversation, remove_session, remove_all_sessions
from speech_to_text import SpeechToText
from telethon.errors import ChatAdminRequiredError, ChatWriteForbiddenError, ChannelPrivateError
from telethon import types
from telethon.tl import functions
from telethon.tl.types import InputMediaInvoice, DataJSON, LabeledPrice, Invoice

client = TelegramClient(SESSION, API_ID, API_HASH).start(bot_token=TOKEN)
timezone = pytz.timezone('UTC')
current_date = datetime.datetime.now(timezone).date()
admin_panel = [
    [Button.inline("Send data base", 'db')],
    [Button.inline("Broadcast Ad", 'broadcast'), Button.inline("Broadcast recharge", 'broadcast_charge')],
    [Button.inline("Total Users", 'total_users')]
]

speech_to_text_instances = {}
user_message_states = {}
dir_path = os.path.dirname(os.path.realpath(__file__))


async def start(event):
    user_id = event.chat_id
    referral_token_gain = 20000

    referred = None
    try:
        payload = event.message.message.split(' ')[1]
        deep_linked_userid = int(payload)
        if not db.user_exists(user_id):
            db.add_usage(deep_linked_userid, referral_token_gain)
            db.add_referral_number(deep_linked_userid)
            referred = True
            await client.send_message(
                deep_linked_userid,
                "همین الان یک نفر با لینک شما وارد شد و شارژ شما 20000 توکن افزایش یافت!"
                if db.get_language(deep_linked_userid) == 'fa'
                else "Someone just joined using your link, and your balance has been increased by 20,000 tokens!"
            )

    except IndexError:
        pass
    except Exception as e:
        logging.error(e)
        pass
    finally:
        try:
            chat = await event.get_chat()
            chat_id = chat.id
            username = chat.username
            firstname = chat.first_name
            lastname = chat.last_name
            try:
                db.add_user(chat_id, username, firstname, lastname)
                # await client.send_message(log_channel,
                #                           f"Bot started by chat_id: {chat_id}\nName: {firstname} {lastname}\nUsername: @{username}")
            except:
                db.add_user(chat_id, 'username', 'channel', 'channel', total_usage=2000, limiter=2000)
            if referred:
                db.add_usage(user_id, 10000)

            await event.respond(
                f"\n\nبه ربات هوش مصنوعی رایگان نپتون خوش اومدی زبانت رو انتخاب کن و هر سوالی داری بپرس."
                f"\n\nWelcome to the free ChatGPT Bot NeptuneAI! Choose your language and ask any questions you have.",
                buttons=choose_lang_markup())
        except Exception as error:
            logging.error(error)
        finally:
            try:
                remove_session(str(event.chat_id))
            except KeyError:
                pass


async def create_speech_to_text_instance(chat_id: int, voice_path=None):
    userid = int(chat_id)
    user_language = db.get_language(chat_id)
    speech_to_text_instance = SpeechToText()
    speech_to_text_instance.user_id = userid
    speech_to_text_instance.audio = voice_path
    speech_to_text_instance.language = user_language
    speech_to_text_instances[userid] = speech_to_text_instance
    return speech_to_text_instance


async def voice_prompt_handler(event):
    if event.message.document.mime_type.split('/')[0] == 'application' or \
            event.message.document.mime_type.split('/')[0] == 'image' or \
            event.message.document.mime_type.split('/')[1] == 'webm':
        return

    maximum_duration = 2 * 60
    user_id = int(event.chat_id)  # Use a local variable
    str_userid = str(user_id)
    user_files = os.path.join(HOME, 'UsersFiles', str_userid)
    file_id = event.message.file.id
    os.makedirs(user_files, exist_ok=True)
    try:
        try:
            usage = db.get_usage(user_id)
            if usage <= 0:
                user_language = db.get_language(event.chat_id)

                if user_language == 'fa':
                    message = 'شما تعداد توکن روزانه خود را استفاده کردید.\n با دکمه زیر میتوانید شارژ روزانه رو افزایش بدید یا صبر کنید تا فردا شارژ روزانه شما پر شود.'
                else:
                    message = 'You have used up your daily token allowance.\nYou can increase your daily tokens with the button below or wait until your allowance resets tomorrow.'

                return await event.reply(
                    message=message,
                    buttons=support_referral_markup()
                )
        except:
            chat = await event.get_chat()
            chat_id = chat.id
            usage = db.get_usage(user_id)
            try:
                if usage is None or usage <= 0:
                    return
            except:
                db.add_user(chat_id, 'username', 'channel', 'channel', total_usage=2000, limiter=2000)

        try:
            async with client.action(user_id, 'typing'):
                duration = event.message.file.duration
                if duration > maximum_duration:
                    user_language = db.get_language(event.chat_id)

                    if user_language == 'fa':
                        message = 'محدودیت ویس ورودی 120 ثانیه است.'
                    else:
                        message = 'The voice input limit is 120 seconds.'

                    return await event.reply(message=message)

                file_type = event.message.file.ext[1:]

                voice_path = f'{user_files}/{file_id}.{file_type}'

                if not os.path.exists(voice_path):
                    file_type = event.message.file.ext[1:]
                    voice_path = f'{user_files}/{file_id}.{file_type}'
                    final_audio = f'{HOME}/UsersFiles/{user_id}/{file_id}.mp3'

                    await client.download_media(file_id, voice_path)
                    try:
                        await asyncio.wait_for(ffmpeg_convert(voice_path, final_audio), timeout=20)
                    except Exception as e:
                        pass

                    speech_to_text_instance = await create_speech_to_text_instance(user_id, voice_path)
                    result_text = await speech_to_text_instance.process_audio_with_multiprocessing(file_id, user_id,
                                                                                                   voice_path)

                    user_lang = db.get_language(user_id)
                    if user_lang == 'en':
                        await event.reply(result_text)

                    used_tokens = await ai_response(event=event, prompt=result_text, chat_id=user_id)
                    db.decrease_total_usage(user_id, used_tokens)

                    if len(result_text) == 0:
                        await event.reply(
                            'The file is not understandable by the bot. Please use clear and noise-free words.')
        except Exception as e:
            logging.error(e)
        finally:

            await remove_files_starting_with('UsersFiles/' + str_userid, file_id)

    except (ChatAdminRequiredError, ChatWriteForbiddenError, ChannelPrivateError):
        channel = await client.get_input_entity(user_id)
        await client.delete_dialog(channel)


async def new_conversation(event):
    try:
        remove_session(str(event.chat_id))
        user_language = db.get_language(event.chat_id)

        if user_language == 'fa':
            message = "مکالمه قبلی پاک شد. درخواستت رو بفرست تا صحبت جدید شروع کنیم!"
        else:
            message = "The previous conversation has been cleared. Send your request to start a new conversation!"

        await client.send_message(event.chat_id, message)

    except KeyError:
        user_language = db.get_language(event.chat_id)

        if user_language == 'fa':
            message = "مکالمه قبلی پاک شد. درخواستت رو بفرست تا صحبت جدید شروع کنیم!"
        else:
            message = "The previous conversation has been cleared. Send your request to start a new conversation!"

        await client.send_message(event.chat_id, message)


async def set_model(event):
    user_id = event.chat_id
    current_model = db.get_model(user_id)

    if current_model == 'gemini':
        current_model_display = 'Google Gemini'
    elif current_model == 'gemini-pro':
        current_model_display = 'Google Gemini Pro'
    elif current_model == 'gemini-flash':
        current_model_display = 'Google Gemini Flash'
    elif current_model == 'search-gpt':
        current_model_display = 'Search GPT'
    elif current_model == 'gpt4o':
        current_model_display = 'ChatGPT 4o'

    user_language = db.get_language(user_id)

    if user_language == 'fa':
        text = (
            'ویژگی های هر مدل:\n\n'
            'مدل Google Gemini برای مکالمه و مشاوره و کارهای روزمره بهتره!\n\n'
            'مدل ChatGPT 4o برای سوالات سخت و پیچیده و سوالاتی که نیاز به جواب طولانی و دقیق دارند و یادگیری مناسب تره!\n\n'
            'مدل Search GPT به اینترنت دسترسی داره و تنها برای سوالاتی که نیاز به سرچ و اطلاعات به روز دارند مناسبه!\n\n'
            f'مدل فعلی: {current_model_display}\n\n'
            'با دکمه های زیر مدل هوش مصنوعی ربات رو تغییر بده\n\n'
        )
    else:
        text = (
            'Features of each model:\n\n'
            'The Google Gemini model is better for conversation, advice, and everyday tasks!\n\n'
            'The ChatGPT 4o model is more suitable for difficult and complex questions, especially those requiring long and precise answers or learning.\n\n'
            "The Search GPT model has internet access and is only suitable for questions that require searching!\n\n"
            f'Current model: {current_model_display}\n\n'
            'Use the buttons below to change the AI model of the bot.\n\n'
        )
    try:
        await event.edit(text, buttons=get_models_markup())
    except:
        await event.respond(text, buttons=get_models_markup())


async def features(event):
    user_language = db.get_language(event.chat_id)

    if user_language == 'fa':
        message = '''
        برخی از قابلیت‌های من عبارتند از:

1. مشاوره: می‌توانم در زمینه‌های مختلف مانند دوستی, تحصیل، شغل، و زندگی روزمره مشاوره دهم.
2. توضیحات و تفسیر: می‌توانم مفاهیم را توضیح دهم و تفسیر کنم.
3. کمک در نوشتن: می‌توانم در نوشتن تحقیق, مقالات، نامه‌ها، داستان‌ها و ... کمک کنم.
4. ترجمه: می‌توانم متون را از یک زبان به زبان دیگر ترجمه کنم.
5. پاسخ به سوالات: می‌توانم به سوالات عمومی، علمی، تاریخی و ... پاسخ دهم.

هم با متن میتونی درخواستت رو بفرستی هم با ویس👌
        '''
    else:
        message = '''
        Some of my features include:

1. Advice: I can provide advice on various topics like friendships, studies, jobs, and daily life.

2. Explanations and Interpretations: I can explain and interpret concepts.

3. Writing Assistance: I can help with writing research papers, articles, letters, stories, and more.

4. Translation: I can translate texts from one language to another.

5. Answering Questions: I can answer general, scientific, historical, and other types of questions.

You can send your request either by text or voice👌
        '''

    await event.respond(message)


async def set_language_keyboard(event):
    user_id = event.chat_id

    text = 'Please select your desired AI language:'
    await client.send_message(user_id, text, buttons=get_langs_markup())


async def remove_files_starting_with(directory, prefix):
    loop = asyncio.get_event_loop()
    for filename in os.listdir(directory):
        if filename.startswith(prefix):
            file_path = os.path.join(directory, filename)
            if os.path.isfile(file_path):
                await loop.run_in_executor(None, os.remove, file_path)
            elif os.path.isdir(file_path):
                await loop.run_in_executor(None, os.rmdir, file_path)


def split_text(text, limit):
    """
    Splits text into chunks based on the character limit,
    ensuring words are not cut in the middle.
    """
    chunks = []
    while len(text) > limit:
        last_space_idx = text.rfind(' ', 0, limit)  # Find the last space within the limit
        if last_space_idx == -1:
            chunks.append(text[:limit])  # No space found, cut at the limit
            text = text[limit:]
        else:
            chunks.append(text[:last_space_idx])  # Append text until the last space
            text = text[last_space_idx + 1:]  # Move to text after the space
    if text:
        chunks.append(text)
    return chunks


async def ai_response(event, prompt: str, chat_id: int, image=None):
    # try:
    #     await client.forward_messages(log_channel, event.message)
    # finally:
    #     await asyncio.sleep(0.3)

    text_limit = 4000
    # Use chat_id instead of event.chat_id
    user_model = db.get_model(chat_id)
    response, total_tokens = await conversation(session_id=str(chat_id), prompt=prompt, user_model=user_model)
    user_language = db.get_language(event.chat_id)

    if user_language == 'fa':
        keyboard = info_markup()
    else:
        keyboard = info_markup_en()
    chunks = split_text(response, text_limit)
    for i, chunk in enumerate(chunks):
        if i == len(chunks) - 1:
            await event.reply(chunk, buttons=keyboard, parse_mode='md')
        else:
            await event.reply(chunk, parse_mode='md')
        # try:
        #     await client.send_message(log_channel, chunk, parse_mode='md')
        # finally:
        #     await asyncio.sleep(0.3)

    return total_tokens


async def download_photo(message):
    try:
        if hasattr(message, 'media') and isinstance(message.media, MessageMediaPhoto):
            photo = message.media.photo
            path = await message.download_media(file="temp_")
            with open(path, "rb") as image_file:
                encoded_string = base64.b64encode(image_file.read()).decode('utf-8')
            os.remove(path)  # Clean up the temporary file
            return f"data:image/jpeg;base64,{encoded_string}"
        return None
    except Exception as e:
        logging.error(f"An error occurred: {e}")
        return None


async def text_prompt_handler(event):
    chat_id = event.chat_id
    try:
        message = event.message
        prompt = message.message or ""  # Use an empty string if there's no text

        # If the message starts with '/', return early
        if prompt.startswith('/'):
            return

        # Check the user's daily usage
        try:
            usage = db.get_usage(chat_id)
            if usage <= 0:
                user_language = db.get_language(event.chat_id)

                if user_language == 'fa':
                    message = 'شما تعداد توکن روزانه خود را استفاده کردید.\n با دکمه زیر میتوانید شارژ روزانه رو افزایش بدید یا صبر کنید تا فردا شارژ روزانه شما پر شود.'
                    keyboard = support_referral_markup()
                else:
                    message = 'You have used up your daily token allowance.\nYou can increase your daily tokens with the button below or wait until your allowance resets tomorrow.'
                    keyboard = support_referral_markup_en()
                return await event.reply(
                    message=message,
                    buttons=keyboard
                )
        except:
            chat = await event.get_chat()
            chat_id = chat.id
            usage = db.get_usage(chat_id)
            try:
                if usage is None or usage <= 0:
                    return
            except:
                db.add_user(chat_id, 'username', 'channel', 'channel', total_usage=2000, limiter=2000)

        # Download and encode the photo if it exists
        photo_data = await download_photo(message)

        # Combine caption and photo information
        if photo_data:
            prompt = f"Image: [Base64 encoded image]\nCaption: {prompt}"

        # Perform the action and handle response
        async with client.action(chat_id, 'typing'):
            used_tokens = await ai_response(event, prompt, chat_id, photo_data)

        # Update the usage in the database
        db.decrease_total_usage(chat_id, used_tokens)
    except (ChatAdminRequiredError, ChatWriteForbiddenError, ChannelPrivateError):
        channel = await client.get_input_entity(chat_id)
        await client.delete_dialog(channel)
    except Exception as e:
        # Log the exception or handle it as necessary
        logging.error(f"An error occurred: {e}")
        logging.error(traceback.format_exc())


async def help_(event):
    await event.reply("")


async def call_back_query(event):
    query = event.query
    query_data = event.data.decode('utf-8')
    chat_id = event.chat_id

    if query.data.startswith(b"model"):
        model = query.data[len(b"model_"):].decode('utf-8')
        db.set_model(event.chat_id, model)
        user_language = db.get_language(chat_id)

        if user_language == 'fa':
            if model == 'gemini-pro':
                await event.edit('مدل هوش مصنوعی به Google Gemini Pro تغییر کرد! درخواستت رو بفرست.',
                                 buttons=change_model())
            elif model == 'gemini-flash':
                await event.edit('مدل هوش مصنوعی به Google Gemini Flash تغییر کرد! درخواستت رو بفرست.',
                                 buttons=change_model())
            elif model == 'search-gpt':
                await event.edit('مدل هوش مصنوعی به Search GPT تغییر کرد! درخواستت رو بفرست.', buttons=change_model())
            elif model == 'gpt4o':
                await event.edit('مدل هوش مصنوعی به ChatGPT 4o تغییر کرد! درخواستت رو بفرست.', buttons=change_model())

        else:
            if model == 'gemini-pro':
                await event.edit('The AI model has been switched to Google Gemini Pro! Please send your request.',
                                 buttons=change_model_en())
            elif model == 'gemini-flash':
                await event.edit('The AI model has been switched to Google Gemini Flash! Please send your request.',
                                 buttons=change_model_en())
            elif model == 'search-gpt':
                await event.edit('The AI model has been switched to Search GPT! Please send your request.',
                                 buttons=change_model_en())
            elif model == 'gpt4o':
                await event.edit('The AI model has been switched to ChatGPT 4o! Please send your request.',
                                 buttons=change_model_en())


    elif query_data == 'language':
        await event.answer()
        await set_language_keyboard(event)

    elif query_data == 'paid_plan':
        await event.answer()
        await paid_plan(event)


    elif query_data in ['en', 'es', 'pt', 'ru', 'hi', 'id', 'tr', 'de', 'it',
                        'fr', 'ar', 'ur', 'th', 'vi', 'ja', 'ko', 'zh', 'nl', 'sv',
                        'no', 'da', 'fi', 'pl', 'el', 'cs', 'hu', 'ro', 'ms', 'uz',
                        'tl', 'he', 'sr', 'sk']:
        await event.respond('The output language has been set! Now send your prompts.'
                            f"\n\n🔥 The bot understands and responds to voice messages in any language, but you must first configure your voice language using /langs."
                            f"\n\nThe best use of the bot is with voice and text in the field of learning whatever you like!",
                            buttons=features_markup_en()
                            )

        db.set_language(event.chat_id, query_data)
        await event.delete()

    elif query_data == 'fa':
        await event.respond('زبان فارسی انتخاب شد. حالا هر درخواستی داری بفرست.\n'
                            f"\n🔥با ویس هم میتونی با ربات حرف بزنی!"
                            f"\nبهترین استفاده از ربات با ویس و متن تو زمینه یادگیری هرچی دوست داریه!"
                            , buttons=features_markup())

        db.set_language(event.chat_id, query_data)
        await event.delete()

    elif query_data == 'features':
        await features(event)

    elif query_data == 'info':
        await show_user_info(event)

    elif query_data == 'referral':
        await handle_get_deep_link_callback(event)

    elif query_data == 'change_model':
        await event.answer()
        await set_model(event)

    elif chat_id == ADMIN:
        await event.answer()

        if query_data == "db":
            # await event.handle_get_deep_link_callback()
            await client.send_file(ADMIN, HOME + 'db.sqlite')
        elif query_data == "broadcast":
            await broadcast_paid_plan()
        elif query_data == 'broadcast_charge':
            await broadcast_recharge()
        elif query_data == 'total_users':
            await send_total_users(ADMIN)


async def send_total_users(ADMIN):
    users = db.get_all_users()
    total = 0
    for user in users:
        total += 1
    await client.send_message(ADMIN, f'Total Users: {total}')


async def broadcast_recharge():
    db.reset_total_limit_to_20()
    users = db.reset_total_usage_to_limiter_all()

    total = 0
    for user_id in users:
        try:
            user_language = db.get_language(user_id)
            if user_language == 'fa':
                message = 'سلام نپتونم👋 مثل هر روز شارژ روزانه به حسابت تعلق گرفته. من اینجا هستم هر درخواستی داشتی بفرست☺️'
                await client.send_message(
                    user_id,
                    message,
                    buttons=info_markup()
                )
            else:
                message = 'Hello, this is Neptune👋 Your daily recharge has been added to your account as usual. I’m here, send any request you have☺️'
                await client.send_message(
                    user_id,
                    message,
                    buttons=info_markup_en()
                )

            total += 1
        except Exception as e:
            logging.error(f"Error sending message to {user_id}: {e}")
        await asyncio.sleep(0.3)

    await client.send_message(6322932712, f'Broadcast message sent to {total} users.')
    await send_total_users(6322932712)
    await client.send_file(6322932712, HOME + 'db.sqlite')


async def broadcast_paid_plan():
    users = db.get_all_users()
    total = 0
    for user in users:
        chat_id = user.chat_id
        try:
            await client.send_message(
                chat_id,
                'شارژ بیشتر توکن ها با هزینه خیلی کم اضافه شده. و چون تازه اضافه شده یک تخفیف خیلی خوب داره👌\n\n'
                '🔥تعداد 300 هزار توکن به جای 80 هزارتومن فقط 50 هزارتومنه با محدودیت زمانی 3 ماهه! برای خرید به @NeptuneAISupport پیام بدید.')
            total += 1
        except Exception as e:
            logging.error(f"Error sending message to {chat_id}: {e}")
        await asyncio.sleep(0.3)
    await client.send_message(ADMIN, f'Advertisement Broadcast message sent to {total} users.')


async def handle_get_deep_link_callback(event):
    user_id = event.chat_id
    user_language = db.get_language(user_id)  # Fetch the user's language preference

    bot_username = 'NeptuneAIBot'
    await event.answer()
    deep_link = f"https://t.me/{bot_username}?start={user_id}"

    if user_language == 'fa':  # If the user's language is Farsi
        sponsor_text_1 = 'با دعوت هر یک نفر 20000 توکن به شما و 25000 توکن اولیه به فردی که با لینک شما وارد شود تعلق میگیرد! پیام زیر دارای لینک شخصی شماست. برای دعوت داخل گروه ها یا چت شخصی به اشتراک بگذارش.👇'
        sponsor_text_2 = (
                'ربات هوش مصنوعی ChatGPT 4o کاملا رایگان که هم با ویس هم با متن کار میکنه چه فارسی چه انگلیسی\n\n'
                + '''برخی از قابلیت‌های ربات عبارتند از:

    1. مشاوره: می‌توانم در زمینه‌های مختلف مانند دوستی, تحصیل، شغل، و زندگی روزمره مشاوره دهم.
    2. توضیحات و تفسیر: می‌توانم مفاهیم را توضیح دهم و تفسیر کنم.
    3. کمک در نوشتن: می‌توانم در نوشتن تحقیق, مقالات، نامه‌ها، داستان‌ها و ... کمک کنم.
    4. ترجمه: می‌توانم متون را از یک زبان به زبان دیگر ترجمه کنم.
    5. پاسخ به سوالات: می‌توانم به سوالات عمومی، علمی، تاریخی و ... پاسخ دهم.

    با گزینه آبی زیر وارد شوید تا 25000 توکن شارژ اولیه دریافت کنید!'''
        )
        link_text = 'بزن اینجا و استفاده کن'
    else:  # Default to English
        sponsor_text_1 = 'Invite one person and get 20,000 tokens! The person you invite will receive 25,000 initial tokens! The message below contains your personal link. Share it in groups or private chats.👇'
        sponsor_text_2 = (
            'The AI bot ChatGPT 4o is completely free and works both with voice and text, whether in Farsi or English.\n\n'
            'Some of the bot\'s features include:\n\n'
            '1. Consulting: I can provide advice on various topics such as friendships, studies, jobs, and daily life.\n'
            '2. Explanation and Interpretation: I can explain and interpret concepts.\n'
            '3. Writing Assistance: I can help with writing research, articles, letters, stories, etc.\n'
            '4. Translation: I can translate texts from one language to another.\n'
            '5. Answering Questions: I can answer general, scientific, historical, and other questions.\n\n'
            'Click the blue button below to receive 25,000 initial tokens!'
        )
        link_text = 'Click here to use it'

    await client.send_message(user_id, sponsor_text_1)
    await client.send_message(
        user_id,
        sponsor_text_2 + '\n' + f"[{link_text}]({deep_link})",
        parse_mode='Markdown'
    )


async def show_user_info(event):
    user_id = event.chat_id
    user_language = db.get_language(user_id)  # Fetch the user's language preference

    referral_number = db.get_referral_number(user_id)
    daily_usage = db.get_usage(user_id)
    if daily_usage < 0:
        daily_usage = 0

    if user_language == 'fa':  # If the user's language is Farsi
        message = (
            f'شارژ باقی مانده امروز: {daily_usage} توکن\n'
            f'تعداد افرادی که دعوت کردید: {referral_number} نفر\n'
        )
        await event.respond(message, buttons=charge_markup())

    else:  # Default to English
        message = (
            f"Today's remaining balance: {daily_usage} tokens\n"
            f'Number of people you invited: {referral_number}\n'
        )
        await event.respond(message, buttons=charge_markup_en())


async def admin_(event):
    if event.chat_id == ADMIN:
        await event.reply('Welcome admin', buttons=admin_panel)


async def users_(event):
    if event.chat_id == ADMIN:
        await send_total_users(ADMIN)


async def support(event):
    chat_id = event.chat_id
    user_language = db.get_language(chat_id)
    if user_language == 'fa':
        await event.respond('اگر مشکل یا ایرادی از بات مشاهده کردید به @NeptuneAISupport پیام بدید.')
    else:
        await event.respond('If you encounter any issues with the bot, please message @NeptuneAISupport.')


async def charge_(event):
    if event.chat_id in [ADMIN, ADMIN2]:
        _, target_user_id, tokens_amount = event.message.raw_text.split(' ')
        tokens_amount_int = int(tokens_amount)
        if db.add_usage(target_user_id, tokens_amount_int):
            new_token = db.get_usage(target_user_id)
            await event.respond(f'The {target_user_id} now has {new_token} tokens.')
            await client.send_message(int(target_user_id),
                                      f'اکانت شما {tokens_amount} توکن شارژ شد با دکمه زیر کل شارژت رو ببین.',
                                      buttons=Button.inline('مشاهده حساب', 'info'))


async def paid_plan(event):
    chat_id = event.chat_id

    user_language = db.get_language(chat_id)
    if user_language == 'fa':
        await event.respond(
            'شارژ بیشتر توکن ها با هزینه خیلی کم اضافه شده. و چون تازه اضافه شده یک تخفیف خیلی خوب داره👌\n\n'
            '🔥تعداد 200 هزار توکن به جای 80 هزارتومن فقط 50 هزارتومنه با محدودیت زمانی 3 ماهه! برای خرید به @NeptuneAISupport پیام بدید.')
    else:
        user_id = event.chat_id
        prices = [LabeledPrice(label='300,000 Tokens for 3 Months', amount=100)]

        # Send a message about the invoice
        await event.respond(
            'Please use the invoice below to charge your account. '
            'If you face any issues, feel free to contact support at @NeptuneAISupport.'
        )
        # Create the invoice
        invoice = Invoice(
            currency='XTR',
            prices=prices,
            test=False
        )
        description = (
            'Charge your account for 300,000 Tokens premium service.\n'
            'Valid for 3 Months from purchase date.'
        )
        # Send the invoice
        await event.client(functions.messages.SendMediaRequest(
            peer=user_id,
            media=InputMediaInvoice(
                title='300,000 Tokens',
                description=description,
                provider_data=DataJSON('{}'),
                invoice=invoice,
                payload=str(300000).encode(),
                provider=TOKEN,
                start_param='start_parameter'
            ),
            message=''
        ))


client.add_event_handler(set_language_keyboard, events.NewMessage(pattern='/lang'))
client.add_event_handler(set_model, events.NewMessage(pattern='/model'))
client.add_event_handler(support, events.NewMessage(pattern='/support'))
client.add_event_handler(new_conversation, events.NewMessage(pattern='/new'))
client.add_event_handler(start, events.NewMessage(pattern='/start'))
client.add_event_handler(help_, events.NewMessage(pattern='/help'))
client.add_event_handler(users_, events.NewMessage(pattern='/u'))
client.add_event_handler(admin_, events.NewMessage(pattern='/admin'))
client.add_event_handler(charge_, events.NewMessage(pattern='/a'))
client.add_event_handler(show_user_info, events.NewMessage(pattern='/info'))
client.add_event_handler(paid_plan, events.NewMessage(pattern='/charge'))

client.add_event_handler(voice_prompt_handler,
                         events.NewMessage(incoming=True,
                                           func=lambda e: e.voice or e.audio or e.document))
client.add_event_handler(
    text_prompt_handler,
    # events.NewMessage(incoming=True, func=lambda e: (e.text and not e.text.startswith('/')) or e.photo)
    events.NewMessage(incoming=True, func=lambda e: (e.text and not e.text.startswith('/')))
)


@client.on(events.Raw(types.UpdateBotPrecheckoutQuery))
async def payment_pre_checkout_handler(event: types.UpdateBotPrecheckoutQuery):
    # In Telethon, you answer the pre_checkout_query by returning True
    await client(
        functions.messages.SetBotPrecheckoutResultsRequest(
            query_id=event.query_id,
            success=True,
            error=None
        ))


@client.on(events.Raw(types.UpdateNewMessage))
async def payment_received_handler(event):
    customer_id = event.message.peer_id.user_id
    if isinstance(event.message.action, types.MessageActionPaymentSentMe):
        payment: types.MessageActionPaymentSentMe = event.message.action
        if payment.payload.decode('UTF-8') == '300000':
            tokens_amount_int = 300_000

            if db.add_usage(customer_id, tokens_amount_int):
                new_token = db.get_usage(customer_id)
                await client.send_message(customer_id,
                                          "Thanks for your purchase! 🎉\n"
                                          f"Your account has been successfully charged. Now your account has {new_token} tokens.\n"
                                          )
        raise events.StopPropagation


# db.reset_all_to_gemini()

client.add_event_handler(call_back_query, events.CallbackQuery())
scheduler = AsyncIOScheduler(timezone=timezone)
scheduler.add_job(broadcast_recharge, 'cron', hour=0, minute=0)
scheduler.add_job(remove_all_sessions, 'interval', hours=6)
logger = setup_logging(dir_path + '/logfile.log')

scheduler.start()
client.run_until_disconnected()
