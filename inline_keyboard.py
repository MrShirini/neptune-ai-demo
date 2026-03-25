from telethon import Button


def get_intro_markup():
    # info = Button.inline('User Information', b'info')
    # free_charge = Button.inline('Free Charge', b'free_charge')
    # charge = Button.inline('Recharge Account for Monthly Subscription', b'charge')
    language = Button.inline('Set Output Language', b'language')

    # get_info = [[language], [info, free_charge], [charge]]

    return language


def get_models_markup():
    gemini_pro = Button.inline('Google Gemini Pro', b'model_gemini-pro')
    gemini_flash = Button.inline('Google Gemini Flash', b'model_gemini-flash')

    gpt4 = Button.inline('ChatGPT 4o', b'model_gpt4o')
    search_gpt = Button.inline('Search GPT', b'model_search-gpt')
    models = [[gemini_pro, gemini_flash], [gpt4, search_gpt]]
    return models


def choose_lang_markup():
    English = Button.inline('English', b'en')
    Persian = Button.inline('فارسی', b'fa')
    lang = [English, Persian]
    return lang


def features_markup():
    features = Button.inline('مشاهده قابلیت های ربات', b'features')
    model = Button.inline('تغییر مدل هوش مصنوعی ربات', b'change_model')

    return [features], [model]


def change_model():
    model = Button.inline('تغییر مدل هوش مصنوعی ربات', b'change_model')
    return [model]


def change_model_en():
    model = Button.inline('Change AI Model', b'change_model')
    return [model]


def features_markup_en():
    features = Button.inline('View Bot Features', b'features')
    model = Button.inline('Change AI Model', b'change_model')

    return [features], [model]


def charge_markup():
    referral = Button.inline('افزایش شارژ با دعوت دوستان', 'referral')
    paid_plan = Button.inline('افزایش شارژ پولی', 'paid_plan')

    return [referral], [paid_plan]


def charge_markup_en():
    referral = Button.inline('Increase charge with friend invitations', 'referral')
    paid_plan = Button.inline('Increase charge with paid plan', 'paid_plan')

    return [referral], [paid_plan]


def info_markup():
    info = Button.inline('مشاهده حساب روزانه و دعوت دوستان', 'info')
    return info


def info_markup_en():
    info = Button.inline('View daily account and invite friends', 'info')
    return info


def support_referral_markup():
    referral = Button.inline('افزایش شارژ با دعوت دوستان', 'referral')
    support = Button.inline('پشتیبانی ربات', 'support')
    return [[referral, support]]


def support_referral_markup_en():
    referral = Button.inline('Increase charge with friend invitations', 'referral')
    support = Button.inline('Bot support', 'support')

    return [[referral, support]]


def referral_and_info_markup():
    referral = Button.inline('افزایش شارژ با دعوت دوستان', 'referral')
    info = Button.inline('مشاهده حساب روزانه', 'info')

    return [[referral], [info]]


def get_langs_markup():
    english = Button.inline('English 🏴󠁧󠁢󠁥󠁮󠁧󠁿', b'en')
    spanish = Button.inline('Español 🇪🇸', b'es')
    bulgarian = Button.inline('Български 🇧🇬', b'bg')
    portuguese = Button.inline('Português 🇵🇹', b'pt')
    russian = Button.inline('Русский 🇷🇺', b'ru')
    hindi = Button.inline('हिन्दी 🇮🇳', b'hi')
    indonesian = Button.inline('Indonesia 🇮🇩', b'id')
    turkish = Button.inline('Türkçe 🇹🇷', b'tr')
    german = Button.inline('Deutsch 🇩🇪', b'de')
    italian = Button.inline('Italiano 🇮🇹', b'it')
    french = Button.inline('Français 🇫🇷', b'fr')
    arabic = Button.inline('العربية 🇸🇦', b'ar')
    persian = Button.inline('فارسی 🇮🇷', b'fa')
    azerbaijani = Button.inline('Azərbaycan 🇦🇿', b'az')
    kazakh = Button.inline('Қазақша 🇰🇿', b'kk')
    urdu = Button.inline('اردو 🇵🇰', b'ur')
    thai = Button.inline('ไทย 🇹🇭', b'th')
    vietnamese = Button.inline('Tiếng Việt 🇻🇳', b'vi')
    japanese = Button.inline('日本語 🇯🇵', b'ja')
    korean = Button.inline('한국어 🇰🇷', b'ko')
    chinese = Button.inline('中文 🇨🇳', b'zh')
    dutch = Button.inline('Nederlands 🇳🇱', b'nl')
    swedish = Button.inline('Svenska 🇸🇪', b'sv')
    norwegian = Button.inline('Norsk 🇳🇴', b'no')
    danish = Button.inline('Dansk 🇩🇰', b'da')
    finnish = Button.inline('Suomi 🇫🇮', b'fi')
    polish = Button.inline('Polski 🇵🇱', b'pl')
    greek = Button.inline('Ελληνικά 🇬🇷', b'el')
    czech = Button.inline('Čeština 🇨🇿', b'cs')
    hungarian = Button.inline('Magyar 🇭🇺', b'hu')
    romanian = Button.inline('Română 🇷🇴', b'ro')
    malay = Button.inline('Melayu 🇲🇾', b'ms')
    uzbek = Button.inline('Oʻzbekcha 🇺🇿', b'uz')
    tagalog = Button.inline('Tagalog 🇵🇭', b'tl')
    serbian = Button.inline('Srpski 🇷🇸', b'sr')
    # main_menu = Button.inline('Main Menu', b'main_menu')

    langs = [
        [english, german, hindi],
        [russian, persian, indonesian],
        [kazakh, azerbaijani, italian],
        [turkish, bulgarian, serbian],
        [french, arabic, spanish],
        [urdu, thai, vietnamese],
        [japanese, korean, chinese],
        [dutch, swedish, norwegian],
        [danish, finnish, polish],
        [greek, czech, hungarian],
        [romanian, malay, uzbek],
        [tagalog, portuguese],
        # [main_menu]
    ]

    return langs

