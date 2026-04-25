import logging
import asyncio
import random
import re
from aiogram import Bot, Dispatcher, types, F
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.filters import Command
from aiogram.types import (
    ReplyKeyboardMarkup, KeyboardButton, ReplyKeyboardRemove,
    InlineKeyboardMarkup, InlineKeyboardButton
)
from aiogram.exceptions import TelegramForbiddenError

# --- НАСТРОЙКИ ---
API_TOKEN = '8694277735:AAG56ZLaYXgcHDEg861N1_PgL_CsshQ2Zt0'

logging.basicConfig(level=logging.INFO)

# Состояния
class TestStates(StatesGroup):
    language = State()
    full_name = State()
    school_class = State()
    answering = State()

# --- ТЕКСТЫ И ПЕРЕВОДЫ ---
MSG = {
    'ru': {
        'choose_class': "Выбери свой класс:",
        'enter_name': "Отлично! Как тебя зовут? (Напиши имя и фамилию):",
        'err_buttons': "Пожалуйста, используй кнопки внизу 👇",
        'err_class': "Пожалуйста, выбери класс с помощью кнопок.",
        'test_finished': "<b>{name}</b>, ты прошёл(ла) тест 🎉\n\nОсновное направление:\n<b>{title}</b>\n\n{desc}\n\n🎓 <b>Что делать после 9 класса:</b>\n{next}\n\n💼 <b>Подходящие профессии:</b>\n{professions}\n\n📚 <b>Какие предметы подтянуть:</b>\n{subjects}\n\n💡 <b>Практический совет:</b>\n{advice}",
        'restart': "🔁 Пройти заново",
        'professions': "📊 Подробнее о профессиях",
        'ask': "❓ Задать вопрос",
        'prof_info': "Узнать больше о профессиях можно на сайтах вроде profguide.io или hh.ru. Изучай рынок!",
        'ask_info': "Если у тебя есть вопросы, напиши нашему специалисту: @IHakimov8",
        'err_name': "Пожалуйста, введите имя и фамилию корректно.\nНапример: Иван Иванов",
    },
    'uz': {
        'choose_class': "Sinfingni tanla:",
        'enter_name': "Zo'r! Isming nima? (Ism va familiyangni yoz):",
        'err_buttons': "Iltimos, pastdagi tugmalardan foydalan 👇",
        'err_class': "Iltimos, tugmalar yordamida sinfingni tanla.",
        'test_finished': "<b>{name}</b>, sen testdan o'tding 🎉\n\nAsosiy yo'nalish:\n<b>{title}</b>\n\n{desc}\n\n🎓 <b>9-sinfdan keyin nima qilish kerak:</b>\n{next}\n\n💼 <b>Mos kasblar:</b>\n{professions}\n\n📚 <b>Qaysi fanlarni kuchaytirish kerak:</b>\n{subjects}\n\n💡 <b>Amaliy maslahat:</b>\n{advice}",
        'restart': "🔁 Qaytadan o'tish",
        'professions': "📊 Kasblar haqida batafsil",
        'ask': "❓ Savol berish",
        'prof_info': "Kasblar haqida ko'proq ma'lumotni profguide.io kabi saytlardan topishing mumkin. Bozorni o'rgan!",
        'ask_info': "Agar savollaring bo'lsa, mutaxassisimizga yoz: @IHakimov8",
        'err_name': "Iltimos, ismingiz va familiyangizni to'g'ri kiriting.\nMasalan: Ali Valiyev",
    }
}

QUESTIONS = {
    'ru': [
        {"q": "Что тебе больше нравится?", "a": {"text": "Общаться и помогать людям", "cat": "H"}, "b": {"text": "Разбираться в технике и компьютерах", "cat": "T"}},
        {"q": "Как бы ты провел выходной?", "a": {"text": "Ухаживал бы за растениями или животными", "cat": "N"}, "b": {"text": "Рисовал, играл на гитаре или монтировал видео", "cat": "A"}},
        {"q": "В школе тебе интереснее...", "a": {"text": "Решать сложные математические задачи", "cat": "S"}, "b": {"text": "Организовывать школьные мероприятия", "cat": "H"}},
        {"q": "Что звучит круче?", "a": {"text": "Собрать свой собственный дрон", "cat": "T"}, "b": {"text": "Вылечить заболевшего питомца", "cat": "N"}},
        {"q": "Какая задача тебе ближе?", "a": {"text": "Написать код для новой игры", "cat": "S"}, "b": {"text": "Придумать дизайн для этой игры", "cat": "A"}},
        {"q": "Если бы ты был лидером, ты бы...", "a": {"text": "Собрал крутую команду друзей", "cat": "H"}, "b": {"text": "Составил четкий план действий в таблице", "cat": "S"}},
        {"q": "Представь, что у тебя сломался телефон. Что сделаешь?", "a": {"text": "Попробую разобрать и починить сам", "cat": "T"}, "b": {"text": "Сниму про это смешной тикток/рилс", "cat": "A"}},
        {"q": "Что бы ты изучал с большим интересом?", "a": {"text": "Как устроены живые клетки и организмы", "cat": "N"}, "b": {"text": "Как работают автомобильные двигатели", "cat": "T"}},
        {"q": "Какая работа тебе кажется важнее?", "a": {"text": "Проверять тексты и находить ошибки", "cat": "S"}, "b": {"text": "Защищать права людей в суде", "cat": "H"}},
        {"q": "Что тебе дается легче?", "a": {"text": "Уговорить кого-то на безумную идею", "cat": "H"}, "b": {"text": "Красиво оформить презентацию", "cat": "A"}},
        {"q": "Твое идеальное изобретение – это...", "a": {"text": "Робот, который делает уборку", "cat": "T"}, "b": {"text": "Программа, считающая все твои расходы", "cat": "S"}},
        {"q": "Куда бы ты пошел на экскурсию?", "a": {"text": "В ботанический сад или зоопарк", "cat": "N"}, "b": {"text": "На выставку современных художников", "cat": "A"}},
        {"q": "Что тебе интереснее читать или смотреть?", "a": {"text": "Статьи про экономику и криптовалюту", "cat": "S"}, "b": {"text": "Передачи про природу и экологию", "cat": "N"}},
        {"q": "В командной игре ты обычно...", "a": {"text": "Капитан или душа компании", "cat": "H"}, "b": {"text": "Тот, кто настраивает всё оборудование", "cat": "T"}},
        {"q": "Что для тебя важнее в профессии?", "a": {"text": "Возможность изучать природу", "cat": "N"}, "b": {"text": "Работа с графиками, цифрами и кодом", "cat": "S"}}
    ],
    'uz': [
        {"q": "Qaysi biri senga ko'proq yoqadi?", "a": {"text": "Odamlar bilan muloqot qilish va yordam berish", "cat": "H"}, "b": {"text": "Texnika va kompyuterlarni o'rganish", "cat": "T"}},
        {"q": "Dam olish kuningni qanday o'tkazarding?", "a": {"text": "O'simlik yoki hayvonlarga g'amxo'rlik qilardim", "cat": "N"}, "b": {"text": "Rasm chizardim yoki video montaj qilardim", "cat": "A"}},
        {"q": "Maktabda senga qaysi biri qiziqroq...", "a": {"text": "Murakkab matematik masalalarni yechish", "cat": "S"}, "b": {"text": "Maktab tadbirlarini tashkil qilish", "cat": "H"}},
        {"q": "Qaysi biri zo'rroq eshitiladi?", "a": {"text": "O'z droningni yig'ish", "cat": "T"}, "b": {"text": "Kasal uy hayvonini davolash", "cat": "N"}},
        {"q": "Qaysi vazifa senga yaqinroq?", "a": {"text": "Yangi o'yin uchun kod yozish", "cat": "S"}, "b": {"text": "Shu o'yin uchun dizayn o'ylab topish", "cat": "A"}},
        {"q": "Agar sen yetakchi bo'lsang, sen...", "a": {"text": "Do'stlardan iborat zo'r jamoa yig'arding", "cat": "H"}, "b": {"text": "Jadvalda aniq harakatlar rejasini tuzarding", "cat": "S"}},
        {"q": "Tasavvur qil, telefoning buzildi. Nima qilasan?", "a": {"text": "O'zim qismlarga ajratib, tuzatishga urinaman", "cat": "T"}, "b": {"text": "Bu haqida kulgili reels olaman", "cat": "A"}},
        {"q": "Nimani katta qiziqish bilan o'rganarding?", "a": {"text": "Tirik hujayralar qanday ishlashini", "cat": "N"}, "b": {"text": "Avtomobil dvigatellari qanday ishlashini", "cat": "T"}},
        {"q": "Qaysi ish muhimroq tuyuladi?", "a": {"text": "Matnlarni tekshirish va xatolarni topish", "cat": "S"}, "b": {"text": "Sudda odamlarning huquqlarini himoya qilish", "cat": "H"}},
        {"q": "Senga qaysi biri osonroq?", "a": {"text": "Kimgadir ajoyib g'oyani ko'ndirish", "cat": "H"}, "b": {"text": "Taqdimotni chiroyli qilib bezash", "cat": "A"}},
        {"q": "Sening ideal kashfiyoting – bu...", "a": {"text": "Uyni tozalaydigan robot", "cat": "T"}, "b": {"text": "Barcha xarajatlarni hisoblaydigan dastur", "cat": "S"}},
        {"q": "Qayerga ekskursiyaga borgan bo'larding?", "a": {"text": "Botanika yoki hayvonot bog'iga", "cat": "N"}, "b": {"text": "Zamonaviy rassomlar ko'rgazmasiga", "cat": "A"}},
        {"q": "Nimani o'qish yoki ko'rish qiziqroq?", "a": {"text": "Iqtisodiyot va kriptovalyuta haqida maqolalar", "cat": "S"}, "b": {"text": "Tabiat va ekologiya haqida ko'rsatuvlar", "cat": "N"}},
        {"q": "Jamoaviy o'yinda sen odatda...", "a": {"text": "Kapitan yoki jamoa qalbisam", "cat": "H"}, "b": {"text": "Uskunalar va texnikani sozlaydigan odamsan", "cat": "T"}},
        {"q": "Kasbda sen uchun nima muhimroq?", "a": {"text": "Tabiat va ekologiyani o'rganish", "cat": "N"}, "b": {"text": "Grafiklar, raqamlar va kodlar bilan ishlash", "cat": "S"}}
    ]
}

REACTIONS = {
    'ru': ["Хороший выбор 👍", "Интересно 👀", "Круто! 🚀", "Понятно ✅", "Отличный ответ 🎯"],
    'uz': ["Yaxshi tanlov 👍", "Qiziq 👀", "Zo'r! 🚀", "Tushunarli ✅", "Ajoyib javob 🎯"]
}

RESULTS = {
    'ru': {
        'H': {
            "title": "Человек–Человек 🤝",
            "desc": "Тебе больше подходят задачи, где нужно общаться, понимать и помогать другим. Ты легко находишь общий язык с людьми.",
            "next": "Поступать в колледж или лицей на социальные или гуманитарные направления.",
            "professions": "• Психолог\n• Преподаватель\n• Менеджер\n• Врач\n• Юрист",
            "subjects": "• Обществознание\n• История\n• Литература\n• Биология",
            "advice": "Попробуй поучаствовать в школьном самоуправлении, стать волонтером или старостой."
        },
        'T': {
            "title": "Человек–Техника 🔧",
            "desc": "Тебе больше подходят задачи, где нужно думать логически, работать с технологиями и создавать что-то своими руками.",
            "next": "Поступать в технический колледж, техникум или профильный лицей (IT, инженерия).",
            "professions": "• Инженер\n• IT-специалист\n• Робототехник\n• Автомеханик\n• Архитектор",
            "subjects": "• Физика\n• Математика\n• Информатика",
            "advice": "Попробуй уже сейчас начать учить программирование (например, Python) или собирать конструкторы вроде Arduino."
        },
        'S': {
            "title": "Человек–Знак 📊",
            "desc": "Ты отлично справляешься с информацией, цифрами, таблицами и кодами. У тебя аналитический склад ума.",
            "next": "Выбирай направления, связанные с экономикой, IT, бухгалтерией или аналитикой.",
            "professions": "• Программист\n• Аналитик данных\n• Бухгалтер\n• Экономист\n• Логист",
            "subjects": "• Математика\n• Информатика\n• Иностранные языки",
            "advice": "Скачай приложения для тренировки логики, попробуй базовые курсы по анализу данных или Excel."
        },
        'N': {
            "title": "Человек–Природа 🌿",
            "desc": "Тебя привлекает изучение живых организмов, природы и экологии. Ты заботливый и внимательный человек.",
            "next": "Медицинские, аграрные колледжи или классы с химико-биологическим уклоном.",
            "professions": "• Ветеринар\n• Врач\n• Эколог\n• Агроном\n• Биотехнолог",
            "subjects": "• Биология\n• Химия\n• География",
            "advice": "Начни читать научно-популярные статьи о природе или заведи сложное в уходе растение."
        },
        'A': {
            "title": "Человек–Искусство 🎨",
            "desc": "У тебя творческая натура! Ты умеешь видеть красоту и хочешь создавать уникальные вещи.",
            "next": "Поступать в художественные, дизайнерские или архитектурные колледжи и лицеи.",
            "professions": "• Дизайнер\n• Художник\n• Видеомонтажер\n• Актер/Музыкант\n• Копирайтер",
            "subjects": "• ИЗО\n• Литература\n• Черчение",
            "advice": "Собери портфолио своих работ: рисунков, видео или текстов. Начни вести свой творческий блог."
        }
    },
    'uz': {
        'H': {
            "title": "Inson–Inson 🤝",
            "desc": "Senga odamlar bilan muloqot qilish, tushunish va yordam berish bilan bog'liq vazifalar ko'proq mos keladi. Sen odamlar bilan oson til topishasan.",
            "next": "Ijtimoiy yoki gumanitar yo'nalishlar bo'yicha kollej yoki litseyga kirish.",
            "professions": "• Psixolog\n• O'qituvchi\n• Menejer\n• Shifokor\n• Huquqshunos",
            "subjects": "• Tarix\n• Huquq\n• Adabiyot\n• Biologiya",
            "advice": "Maktab tadbirlarida faol qatnashib ko'r, volontyor yoki sardor bo'lishga harakat qil."
        },
        'T': {
            "title": "Inson–Texnika 🔧",
            "desc": "Senga mantiqiy fikrlash, texnologiyalar bilan ishlash va o'z qo'ling bilan nimanidir yaratish ko'proq mos keladi.",
            "next": "Texnika kolleji, texnikum yoki profilli litseyga (IT, muhandislik) kirish.",
            "professions": "• Muhandis\n• IT mutaxassis\n• Robototexnik\n• Avtomexanik\n• Arxitektor",
            "subjects": "• Fizika\n• Matematika\n• Informatika",
            "advice": "Hozirdanoq dasturlashni (masalan, Python) o'rganishni yoki Arduino kabi konstruktorlarni yig'ishni boshla."
        },
        'S': {
            "title": "Inson–Belgi 📊",
            "desc": "Sen ma'lumotlar, raqamlar, jadvallar va kodlar bilan juda yaxshi ishlaysan. Senda analitik fikrlash qobiliyati bor.",
            "next": "Iqtisodiyot, IT, buxgalteriya yoki tahlil bilan bog'liq yo'nalishlarni tanla.",
            "professions": "• Dasturchi\n• Ma'lumotlar tahlilchisi\n• Buxgalter\n• Iqtisodchi\n• Logist",
            "subjects": "• Matematika\n• Informatika\n• Chet tillari",
            "advice": "Mantiqni rivojlantiruvchi ilovalarni yuklab ol, ma'lumotlar tahlili yoki Excel bo'yicha tayanch kurslarni ko'rib chiq."
        },
        'N': {
            "title": "Inson–Tabiat 🌿",
            "desc": "Seni tirik organizmlar, tabiat va ekologiyani o'rganish o'ziga jalb qiladi. Sen g'amxo'r va e'tiborli insonsan.",
            "next": "Tibbiyot, agrar kollejlar yoki kimyo-biologiyaga ixtisoslashgan sinflar.",
            "professions": "• Veterinar\n• Shifokor\n• Ekolog\n• Agronom\n• Biotexnolog",
            "subjects": "• Biologiya\n• Kimyo\n• Geografiya",
            "advice": "Tabiat haqida ilmiy-ommabop maqolalar o'qishni boshla yoki parvarish qilish qiyin bo'lgan o'simlik o'stir."
        },
        'A': {
            "title": "Inson–San'at 🎨",
            "desc": "Senda ijodkorlik bor! Sen go'zallikni ko'ra olasan va noyob narsalarni yaratishni xohlaysan.",
            "next": "San'at, dizayn yoki arxitektura kollejlari va litseylariga kirish.",
            "professions": "• Dizayner\n• Rassom\n• Video montajchi\n• Aktyor/Musiqachi\n• Kopirayter",
            "subjects": "• Tasviriy san'at\n• Adabiyot\n• Chizmachilik",
            "advice": "O'z ishlaring (rasmlar, videolar yoki matnlar) portfoliosini yig'ishni boshla. O'z ijodiy blogingni yarat."
        }
    }
}

# --- КЛАВИАТУРЫ ---
def get_inline_keyboard(lang):
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=MSG[lang]['restart'], callback_data="restart")],
            [InlineKeyboardButton(text=MSG[lang]['professions'], callback_data="prof_info")],
            [InlineKeyboardButton(text=MSG[lang]['ask'], callback_data="ask_info")]
        ]
    )
    return keyboard

dp = Dispatcher(storage=MemoryStorage())

# --- ОБРАБОТЧИКИ СООБЩЕНИЙ ---
@dp.message(Command(commands=['start', 'test']))
async def cmd_start(message: types.Message, state: FSMContext):
    await state.clear()
    keyboard = ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text="O'zbek tili 🇺🇿"),
                KeyboardButton(text="Русский язык 🇷🇺")
            ]
        ],
        resize_keyboard=True
    )
    await message.answer("Salom! Tilni tanlang 👇\nПривет! Выбери язык 👇", reply_markup=keyboard)
    await state.set_state(TestStates.language)

@dp.message(TestStates.language)
async def process_language(message: types.Message, state: FSMContext):
    if message.text == "O'zbek tili 🇺🇿":
        lang = 'uz'
    elif message.text == "Русский язык 🇷🇺":
        lang = 'ru'
    else:
        await message.answer("Iltimos, pastdagi tugmalardan foydalan 👇\nПожалуйста, используй кнопки внизу 👇")
        return

    await state.update_data(lang=lang)
    await message.answer(MSG[lang]['enter_name'], reply_markup=ReplyKeyboardRemove())
    await state.set_state(TestStates.full_name)

def is_valid_name(name: str) -> bool:
    if not re.match(r"^[A-Za-zА-Яа-яЁё\'\`\-\s]+$", name):
        return False
    words = name.split()
    if len(words) < 2:
        return False
    vowels = set("aeiouyаеёиоуыэюя")
    for word in words:
        if len(word) < 2:
            return False
        if not any(char.lower() in vowels for char in word):
            return False
    return True

@dp.message(TestStates.full_name)
async def process_fullname(message: types.Message, state: FSMContext):
    data = await state.get_data()
    lang = data['lang']
    
    text = message.text.strip()
    
    if not is_valid_name(text):
        await message.answer(MSG[lang]['err_name'])
        return

    await state.update_data(full_name=text)
    
    keyboard = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="9а"), KeyboardButton(text="9б")],
            [KeyboardButton(text="9в"), KeyboardButton(text="9г")]
        ],
        resize_keyboard=True
    )
    await message.answer(MSG[lang]['choose_class'], reply_markup=keyboard)
    await state.set_state(TestStates.school_class)

@dp.message(TestStates.school_class)
async def process_class(message: types.Message, state: FSMContext):
    valid_classes_extended = ["9а", "9б", "9в", "9г", "9a", "9b", "9v", "9g"]
    
    data = await state.get_data()
    lang = data.get('lang', 'ru')

    if message.text.lower() not in valid_classes_extended:
        await message.answer(MSG[lang]['err_class'])
        return

    await state.update_data(school_class=message.text, step=0, scores={'H':0, 'T':0, 'S':0, 'N':0, 'A':0})
    await state.set_state(TestStates.answering)
    await send_question(message, state)

async def send_question(message: types.Message, state: FSMContext):
    data = await state.get_data()
    lang = data['lang']
    step = data['step']
    
    q_data = QUESTIONS[lang][step]
    
    keyboard = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=q_data["a"]["text"])],
            [KeyboardButton(text=q_data["b"]["text"])]
        ],
        resize_keyboard=True
    )
    text = f"❓ {step + 1}/15\n\n<b>{q_data['q']}</b>"
    await message.answer(text, reply_markup=keyboard, parse_mode="HTML")

@dp.message(TestStates.answering)
async def process_answer(message: types.Message, state: FSMContext):
    data = await state.get_data()
    lang = data['lang']
    step = data['step']
    scores = data['scores']
    
    q_data = QUESTIONS[lang][step]
    
    selected_cat = None
    if message.text == q_data["a"]["text"]:
        selected_cat = q_data["a"]["cat"]
    elif message.text == q_data["b"]["text"]:
        selected_cat = q_data["b"]["cat"]
    else:
        await message.answer(MSG[lang]['err_buttons'])
        return
        
    scores[selected_cat] += 1
    step += 1
    
    if step < len(QUESTIONS[lang]):
        await state.update_data(step=step, scores=scores)
        if random.random() < 0.3:
            reaction = random.choice(REACTIONS[lang])
            await message.answer(reaction)
        await send_question(message, state)
    else:
        full_name = data['full_name']
        best_cat = max(scores, key=scores.get)
        res_data = RESULTS[lang][best_cat]
        
        result_text = MSG[lang]['test_finished'].format(
            name=full_name,
            title=res_data['title'],
            desc=res_data['desc'],
            next=res_data['next'],
            professions=res_data['professions'],
            subjects=res_data['subjects'],
            advice=res_data['advice']
        )
        
        await message.answer("⏳", reply_markup=ReplyKeyboardRemove())
        await asyncio.sleep(1.5)
        
        inline_kb = get_inline_keyboard(lang)
        await message.answer(result_text, reply_markup=inline_kb, parse_mode="HTML")
        # Keep data but reset state so bot doesn't expect answers
        await state.set_state(None)

# --- ОБРАБОТЧИКИ INLINE КНОПОК ---
@dp.callback_query(F.data == "restart")
async def process_restart(callback_query: types.CallbackQuery, state: FSMContext):
    await state.clear()
    keyboard = ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text="O'zbek tili 🇺🇿"),
                KeyboardButton(text="Русский язык 🇷🇺")
            ]
        ],
        resize_keyboard=True
    )
    await callback_query.message.answer("Tilni tanlang / Выберите язык:", reply_markup=keyboard)
    await state.set_state(TestStates.language)
    await callback_query.answer()

@dp.callback_query(F.data == "prof_info")
async def process_prof_info(callback_query: types.CallbackQuery, state: FSMContext):
    data = await state.get_data()
    lang = data.get('lang', 'ru')
    await callback_query.message.answer(MSG[lang]['prof_info'])
    await callback_query.answer()

@dp.callback_query(F.data == "ask_info")
async def process_ask_info(callback_query: types.CallbackQuery, state: FSMContext):
    data = await state.get_data()
    lang = data.get('lang', 'ru')
    await callback_query.message.answer(MSG[lang]['ask_info'])
    await callback_query.answer()

# --- ОБРАБОТЧИКИ ОШИБОК ---
@dp.errors()
async def global_error_handler(event: types.ErrorEvent):
    if isinstance(event.exception, TelegramForbiddenError):
        logging.info("Bot was blocked by the user. Ignoring update.")
        return True
    logging.error(f"Update {event.update.update_id} caused error {type(event.exception).__name__}: {event.exception}")
    return True

# --- ЗАПУСК ---
async def main():
    bot = Bot(token=API_TOKEN)
    await dp.start_polling(bot)

if __name__ == '__main__':
    asyncio.run(main())