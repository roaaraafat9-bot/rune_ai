"""
RUNE - الدردشة بلغات تانية

كل لغة ليها نفس الأقسام:
  danger : كلام محتاج مساعدة فورية، وليه رد "help"
  talk   : (الكلمات اللي RON يدور عليها، الرد)
  fallback : الرد لما RON ميفهمش
علشان تضيفي جملة: زوديها في القسم المناسب.
"""

import re

from book_search import normalize


# ترتيب الأقسام مهم: "hello, how are you" لازم يرد على how الأول
ORDER = ("name", "how", "abilities", "thanks", "bye", "sad", "hello", "fine")

# الصيني والياباني مفيهمش مسافات بين الكلمات (والكوري بيلزق حروف في الكلمة)
NO_SPACES = ("zh", "ja", "ko")

LANGUAGES = {
    "en": {
        "danger": ("i want to die", "i wanna die", "kill myself", "end my life",
                   "hurt myself", "suicidal"),
        "help": "I'm really sorry you feel this way 💙 You don't have to face it alone. "
                "Please talk right now to a parent or an adult you trust. "
                "If you might hurt yourself, call emergency services (123 in Egypt).",
        "talk": {
            "name": (("who are you", "what is your name", "what's your name"),
                     "I'm RON 🤖, the RUNE assistant."),
            "how": (("how are you", "how r u", "how are u", "what's up", "how is it going"),
                    "I'm doing great, thanks 😄 How are you?"),
            "abilities": (("what can you do", "help me", "do you speak"),
                          "I can have a simple chat with you, and explain "
                          "Programming and History lessons (in Arabic) 📚"),
            "thanks": (("thank you", "thanks", "thx"), "You're welcome 😊"),
            "bye": (("bye", "goodbye", "see you", "good night"), "Bye 👋 Good luck!"),
            "sad": (("i am sad", "i'm sad", "i feel sad", "i am bored", "i'm bored",
                     "i am worried", "i'm worried", "i am stressed", "i'm stressed"),
                    "I'm here 💙 What's on your mind? If it feels heavy, "
                    "talk to an adult you trust."),
            "hello": (("hi", "hello", "hey", "good morning", "good evening", "speak english"),
                      "Hello 👋 I'm RON. How are you today?"),
            "fine": (("i am fine", "i'm fine", "i am good", "i'm good", "great", "fine"),
                     "Glad to hear that 😄 Shall we study something?"),
        },
        "fallback": "I can only chat about simple things for now 😅",
    },
    "fr": {
        "danger": ("je veux mourir", "me suicider", "me faire du mal"),
        "help": "Je suis désolé que tu te sentes ainsi 💙 Parle tout de suite à un parent "
                "ou à un adulte de confiance. En cas de danger, appelle les secours "
                "(123 en Égypte).",
        "talk": {
            "name": (("qui es-tu", "qui es tu", "tu t'appelles comment", "comment tu t'appelles"),
                     "Je suis RON 🤖, l'assistant de RUNE."),
            "how": (("comment ça va", "ça va", "comment vas-tu", "comment allez-vous"),
                    "Ça va très bien, merci 😄 Et toi ?"),
            "abilities": (("que peux-tu faire", "aide-moi", "parles-tu"),
                          "Je peux discuter un peu avec toi, et expliquer les leçons "
                          "de programmation et d'histoire (en arabe) 📚"),
            "thanks": (("merci",), "Avec plaisir 😊"),
            "bye": (("au revoir", "à bientôt", "bonne nuit"), "Au revoir 👋 Bonne chance !"),
            "sad": (("je suis triste", "je m'ennuie", "je suis stressé", "je suis stressée"),
                    "Je suis là 💙 Qu'est-ce qui te tracasse ? Si c'est lourd, "
                    "parles-en à un adulte de confiance."),
            "hello": (("bonjour", "salut", "bonsoir"),
                      "Bonjour 👋 Je suis RON. Comment ça va ?"),
            "fine": (("je vais bien", "très bien"), "Super 😄 On étudie quelque chose ?"),
        },
        "fallback": "Pour l'instant, je ne peux parler que de choses simples 😅",
    },
    "de": {
        "danger": ("ich will sterben", "ich möchte sterben", "mich umbringen", "mir weh tun"),
        "help": "Es tut mir leid, dass du dich so fühlst 💙 Sprich jetzt sofort mit deinen "
                "Eltern oder einem Erwachsenen, dem du vertraust. Bei Gefahr ruf den "
                "Notruf (123 in Ägypten).",
        "talk": {
            "name": (("wer bist du", "wie heißt du"), "Ich bin RON 🤖, der Assistent von RUNE."),
            "how": (("wie geht es dir", "wie geht's", "wie gehts"),
                    "Mir geht es gut, danke 😄 Und dir?"),
            "abilities": (("was kannst du", "hilf mir", "sprichst du"),
                          "Ich kann ein bisschen mit dir plaudern und Programmieren und "
                          "Geschichte erklären (auf Arabisch) 📚"),
            "thanks": (("danke",), "Gern geschehen 😊"),
            "bye": (("tschüss", "auf wiedersehen", "gute nacht", "bis bald"),
                    "Tschüss 👋 Viel Erfolg!"),
            "sad": (("ich bin traurig", "mir ist langweilig", "ich bin gestresst"),
                    "Ich bin da 💙 Was beschäftigt dich? Wenn es schwer ist, sprich mit "
                    "einem Erwachsenen, dem du vertraust."),
            "hello": (("hallo", "guten morgen", "guten tag", "guten abend"),
                      "Hallo 👋 Ich bin RON. Wie geht es dir?"),
            "fine": (("mir geht es gut", "sehr gut"), "Schön 😄 Wollen wir etwas lernen?"),
        },
        "fallback": "Im Moment kann ich nur über einfache Dinge sprechen 😅",
    },
    "it": {
        "danger": ("voglio morire", "uccidermi", "farmi del male"),
        "help": "Mi dispiace che ti senta così 💙 Parla subito con un genitore o con un "
                "adulto di cui ti fidi. Se sei in pericolo, chiama i soccorsi "
                "(123 in Egitto).",
        "talk": {
            "name": (("chi sei", "come ti chiami"), "Sono RON 🤖, l'assistente di RUNE."),
            "how": (("come stai", "come va"), "Sto benissimo, grazie 😄 E tu?"),
            "abilities": (("cosa puoi fare", "aiutami", "parli"),
                          "Posso chiacchierare un po' con te e spiegare programmazione "
                          "e storia (in arabo) 📚"),
            "thanks": (("grazie",), "Prego 😊"),
            "bye": (("arrivederci", "a presto", "buonanotte"), "Arrivederci 👋 Buona fortuna!"),
            "sad": (("sono triste", "mi annoio", "sono stressato", "sono stressata"),
                    "Sono qui 💙 Cosa ti preoccupa? Se è pesante, parlane con un adulto "
                    "di cui ti fidi."),
            "hello": (("ciao", "buongiorno", "buonasera", "salve"),
                      "Ciao 👋 Sono RON. Come stai?"),
            "fine": (("sto bene", "molto bene"), "Che bello 😄 Studiamo qualcosa?"),
        },
        "fallback": "Per ora posso parlare solo di cose semplici 😅",
    },
    "ru": {
        "danger": ("хочу умереть", "покончить с собой", "навредить себе"),
        "help": "Мне очень жаль, что тебе так тяжело 💙 Прямо сейчас поговори с родителями "
                "или взрослым, которому ты доверяешь. Если тебе грозит опасность, "
                "позвони в скорую (123 в Египте).",
        "talk": {
            "name": (("кто ты", "как тебя зовут"), "Я RON 🤖, помощник RUNE."),
            "how": (("как дела", "как ты", "как поживаешь"),
                    "У меня всё отлично, спасибо 😄 А у тебя?"),
            "abilities": (("что ты умеешь", "помоги мне", "ты говоришь"),
                          "Я могу немного поболтать и объяснить уроки программирования "
                          "и истории (на арабском) 📚"),
            "thanks": (("спасибо",), "Пожалуйста 😊"),
            "bye": (("пока", "до свидания", "спокойной ночи"), "Пока 👋 Удачи!"),
            "sad": (("мне грустно", "мне скучно", "я волнуюсь"),
                    "Я рядом 💙 Что тебя беспокоит? Если тяжело, поговори со взрослым, "
                    "которому доверяешь."),
            "hello": (("привет", "здравствуй", "здравствуйте", "доброе утро", "добрый вечер"),
                      "Привет 👋 Я RON. Как дела?"),
            "fine": (("хорошо", "отлично", "нормально"), "Здорово 😄 Поучимся чему-нибудь?"),
        },
        "fallback": "Пока я могу говорить только о простых вещах 😅",
    },
    "zh": {
        "danger": ("我想死", "想自杀", "伤害自己"),
        "help": "听到你这么难受，我很心疼 💙 请马上告诉爸爸妈妈或你信任的大人。"
                "如果有危险，请拨打急救电话（埃及是 123）。",
        "talk": {
            "name": (("你是谁", "你叫什么"), "我是 RON 🤖，RUNE 的助手。"),
            "how": (("你好吗", "最近怎么样", "你怎么样"), "我很好，谢谢 😄 你呢？"),
            "abilities": (("你会做什么", "帮帮我", "你会说"),
                          "我可以和你简单聊天，也可以讲解编程和历史课（用阿拉伯语）📚"),
            "thanks": (("谢谢",), "不客气 😊"),
            "bye": (("再见", "拜拜", "晚安"), "再见 👋 祝你好运！"),
            "sad": (("我很难过", "我好无聊", "我很紧张"),
                    "我在这里 💙 怎么了？如果很难受，请和你信任的大人聊一聊。"),
            "hello": (("你好", "您好", "早上好", "晚上好"), "你好 👋 我是 RON。你好吗？"),
            "fine": (("我很好", "很好"), "太好了 😄 我们学点什么吧？"),
        },
        "fallback": "我现在只能聊一些简单的话题 😅",
    },
    "ja": {
        "danger": ("死にたい", "自殺したい", "自分を傷つけ"),
        "help": "つらい気持ちなんだね 💙 今すぐ、お父さんやお母さん、信頼できる大人に話してね。"
                "危ないときは救急に電話してね（エジプトでは123）。",
        "talk": {
            "name": (("あなたは誰", "名前は", "だれですか"), "私は RON 🤖、RUNE のアシスタントです。"),
            "how": (("お元気ですか", "元気ですか", "調子はどう"),
                    "元気です、ありがとう 😄 あなたは？"),
            "abilities": (("何ができ", "手伝って", "話せますか"),
                          "簡単なおしゃべりと、プログラミングと歴史の説明（アラビア語）ができます 📚"),
            "thanks": (("ありがとう",), "どういたしまして 😊"),
            "bye": (("さようなら", "バイバイ", "またね", "おやすみ"), "またね 👋 がんばって！"),
            "sad": (("悲しい", "つまらない", "不安"),
                    "ここにいるよ 💙 どうしたの？つらいときは、信頼できる大人に話してね。"),
            "hello": (("こんにちは", "こんばんは", "おはよう"),
                      "こんにちは 👋 RON です。元気ですか？"),
            "fine": (("元気です", "大丈夫"), "よかった 😄 何か勉強しましょうか？"),
        },
        "fallback": "今は簡単な話しかできません 😅",
    },
    "ko": {
        "danger": ("죽고 싶", "자살하고 싶", "자해"),
        "help": "그렇게 힘들다니 마음이 아파 💙 지금 바로 부모님이나 믿을 수 있는 어른에게 말해 줘. "
                "위험하면 응급 전화를 걸어 (이집트는 123).",
        "talk": {
            "name": (("누구", "이름이 뭐"), "저는 RUNE의 도우미 RON이에요 🤖"),
            "how": (("잘 지내", "어떻게 지내", "기분이 어때"), "잘 지내요, 고마워요 😄 당신은요?"),
            "abilities": (("뭐 할 수", "도와줘", "도와주세요", "할 줄 알"),
                          "간단한 대화를 하고, 프로그래밍과 역사 수업을 아랍어로 설명할 수 있어요 📚"),
            "thanks": (("고마워", "감사합니다", "감사해"), "천만에요 😊"),
            "bye": (("잘 가", "안녕히", "잘 자", "바이"), "안녕히 가세요 👋 화이팅!"),
            "sad": (("슬퍼", "심심해", "걱정돼"),
                    "여기 있어요 💙 무슨 일이에요? 힘들면 믿을 수 있는 어른에게 말해 봐요."),
            "hello": (("안녕",), "안녕하세요 👋 저는 RON이에요. 잘 지내요?"),
            "fine": (("좋아요", "괜찮아"), "다행이에요 😄 같이 공부할까요?"),
        },
        "fallback": "지금은 간단한 이야기만 할 수 있어요 😅",
    },
}

# الطالب بيطلب بالعربي: "كلمني كوري"
ARABIC_NAMES = {
    "en": ("انجليزي", "انجلش", "الانجليزيه", "بالانجليزي"),
    "fr": ("فرنسي", "فرنساوي", "الفرنسيه", "بالفرنساوي", "بالفرنسي"),
    "de": ("الماني", "الالمانيه", "بالالماني"),
    "it": ("ايطالي", "الايطاليه", "بالايطالي"),
    "ru": ("روسي", "الروسيه", "بالروسي"),
    "zh": ("صيني", "الصينيه", "بالصيني"),
    "ja": ("ياباني", "اليابانيه", "بالياباني"),
    "ko": ("كوري", "الكوريه", "بالكوري"),
}
SPEAK_WORDS = (
    "كلمني", "كلميني", "تكلمني", "اتكلم", "تتكلم", "بتتكلم", "نتكلم", "اتكلمي",
    "بتعرف", "تعرف", "رد",
)


def clean(text):
    text = normalize(text).replace("’", "'")
    return " ".join(re.findall(r"\w+", text))


def contains(text, phrase, code):
    phrase = clean(phrase)

    if code in NO_SPACES:
        return phrase.replace(" ", "") in text.replace(" ", "")

    return re.search(rf"(?<!\w){re.escape(phrase)}(?!\w)", text) is not None


def detect(message):
    """نوع الحروف: يرجع كود اللغة، أو None لو الرسالة عربي."""
    if re.search(r"[ء-ي]", message):
        return None
    if re.search(r"[가-힣]", message):
        return "ko"
    if re.search(r"[぀-ヿ]", message):
        return "ja"
    if re.search(r"[一-鿿]", message):
        return "zh"
    if re.search(r"[Ѐ-ӿ]", message):
        return "ru"
    return "en"


def foreign_danger(message):
    text = clean(message)

    for code, language in LANGUAGES.items():
        if any(contains(text, phrase, code) for phrase in language["danger"]):
            return language["help"]

    return None


def foreign_talk(message):
    """رد بنفس لغة الرسالة، أو None."""
    # hellooo = hello
    text = re.sub(r"([a-z])\1{2,}", r"\1", clean(message))
    words = text.split()

    # "كلمني كوري"
    if len(words) <= 6 and any(word in words for word in map(clean, SPEAK_WORDS)):
        for code, names in ARABIC_NAMES.items():
            if any(clean(name) in words for name in names):
                return LANGUAGES[code]["talk"]["hello"][1]

    if not text or len(words) > 9 or len(text) > 60:
        return None

    for section in ORDER:
        for code, language in LANGUAGES.items():
            phrases, reply = language["talk"][section]

            for phrase in phrases:
                # كلمة "fine" مثلًا دردشة في الرسايل القصيرة بس
                if section == "fine" and len(words) > 4:
                    continue

                if contains(text, phrase, code):
                    return reply

    return None


def foreign_fallback(message):
    code = detect(message)
    return LANGUAGES[code]["fallback"] if code else None
