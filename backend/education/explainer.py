"""
RUNE EDUCATION - الشرح الجاهز بأسلوب RON

كل درس له ملف في data/explanations.
كل مادة ليها مجلد لوحدها جوه نفس المكان (زي history)،
والملفات اللي برا المجلدات هي دروس البرمجة.
RON يقارن كلمات سؤال الطالب بصيغ الأسئلة اللي في الملفات،
ويرجع الشرح المكتوب مسبقًا.
"""

import json
import random
import re
from pathlib import Path

from book_search import keywords, normalize
from education.smart_search import SmartSearch


EXPLANATIONS_DIR = Path(__file__).resolve().parent.parent / "data" / "explanations"

# المواد: اسم المجلد -> (الرمز، الاسم، سؤال كمثال)
SUBJECTS = {
    "general": ("💬", "Chat", ""),
    "arabic": ("📖", "Arabic", "اشرحلي قصيدة العلم نور"),
    "english": ("🔤", "English", "what is a gerund"),
    "history": ("🏛️", "History", "يعني ايه الدولة؟"),
    "math": ("➗", "Math", "مبرهنة ذات الحدين"),
    "physics": ("⚛️", "Physics", "قانون كولوم"),
    "programming": ("💻", "Programming", "يعني ايه الحوسبة السحابية؟"),
    "chemistry": ("🧪", "Chemistry", "قانون هس"),
    "accounting": ("🧮", "Accounting", "المعادلة المحاسبية"),
    "business": ("💼", "Business", "تحليل SWOT"),
    "psychology": ("🧠", "Psychology", "الذكاءات المتعددة"),
    "italian": ("🍕", "Italian", "تصريف الفعل essere"),
    "french": ("🥐", "French", "الماضي المركب في الفرنسي"),
    "german": ("🥨", "German", "الحالات الإعرابية في الألماني"),
}

# ترتيب البحث (غير ترتيب القايمة): المواد دي بندور فيها الأول
SEARCH_FIRST = ["programming", "history"]

# الملفات اللي مش جوه مجلد تبع المادة دي
MAIN_SUBJECT = "programming"


def subject_info(subject):
    # مجلد جديد مش في القايمة يظهر باسمه
    return SUBJECTS.get(subject, ("📚", subject, ""))


# لازم 75% تطابق على الأقل، علشان RON ميردش على سؤال تاني بالغلط
MINIMUM_MATCH = 0.75

# كلمات زيادة في السؤال مش بتغير معناه
EXTRA_WORDS = set(keywords(
    "ببساطة بسيط بسيطة شوية كده بقى شرح رون ron هوه هيا إيه اديني هات هاتلي ال تشرحلي تشرح تشرحي"
))


# طرق كتابة مختلفة لنفس الكلمة (بعد التوحيد)
SPELLINGS = (
    ("التاني", "الثاني"),       # التانية = الثانية
    ("التالت", "الثالث"),
    ("العالميه الاولي", "عالميهاولي"),    # علشان الترتيب ميتلخبطش:
    ("العالميه الثانيه", "عالميهتانيه"),  # المرحلة الأولى من الحرب التانية غير العكس
    ("مصر قبل", "مصر قبيل"),    # "قبل" بتتشال، و"مصر قبل الحرب" غير "مصر في الحرب"
    ("العمل عن بعد", "العملعنبعد"),   # "عن" و"بعد" بتتشال والمعنى بيضيع
    ("تعلم الي", "التعلم الالي"),
    ("الالكترون", "الكترون"),   # الإلكترونية = إلكترونية
    ("مسيول", "مسوول"),         # مسئول = مسؤول
    ("مسايل", "مساءل"),         # المسائلة = المساءلة
    ("https", "httpsecure"),     # علشان HTTPS ميتلخبطش مع HTTP
    ("r2", "rsquared"),          # علشان R2 متتقراش رقم 2 بس
    ("اختبار t", "اختبار tstudent"),
    ("t-test", "tstudent"),
    ("غير ال", "لا"),            # غير المتماثل عكس المتماثل
    ("غير متماثل", "لامتماثل"),
    ("البسيط", "الاحادي"),       # الانحدار البسيط مصطلح، مش "اشرح ببساطة"
    ("محمد علي", "محمدعلي"),     # علشان "علي" متتشالش زي حرف الجر "على"
    ("اسكندريه", "اسكندريا"),     # الإسكندرية (المدينة) غير الإسكندر (القائد)
)


# علامات أسئلة الاختيار والصح والغلط
CHOICE_QUESTION = re.compile(
    r"(?<!\w)(اختر|اختاري|صواب|صح ولا غلط|صح ام خطا|صح او خطا|علامه صح)(?!\w)"
)
# أول اختيار: أ) أو أ-
FIRST_CHOICE = re.compile(r"(?<!\w)[أا]\s*[\)\-]")
COMPARE_QUESTION = re.compile(r"(?<!\w)(قارن|قارني|الفرق|فرق)(?!\w).*?(?<!\w)بين\s+(.+)")


# الأرقام المكتوبة بالعربي تتحول علشان متضيعش
ARABIC_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")


def question_words(text):
    text = normalize(text.translate(ARABIC_DIGITS))
    for old, new in SPELLINGS:
        text = text.replace(old, new)
    # "اشرح بالعربي" طلب، لكن "العرب" و"العربية" كلمات مهمة
    text = re.sub(r"(?<!\w)بالعربي(?!\w)", " ", text)
    words = set(keywords(text)) - EXTRA_WORDS

    # طلب "أمثلة" معناه مختلف عن طلب التعريف
    if "امثله" in text:
        words.add("#examples")

    return words


EXAM_DIR = Path(__file__).resolve().parent.parent / "data" / "exam"


def _load_bank(folder):
    """أسئلة الامتحان الجاهزة: exam/<المادة>/*.json -> كروت للامتحان."""
    bank = []
    folder = Path(folder)
    if not folder.exists():
        return bank
    for path in sorted(folder.rglob("*.json")):
        subject = path.relative_to(folder).parts[0].lower()
        try:
            with open(path, "r", encoding="utf-8-sig") as file:
                items = json.load(file)
            for item in items:
                kind = item["type"]
                question = item["q"].strip()
                card = {
                    "subject": subject,
                    "term": question[:60],
                    "questions": [question],
                    "group": "bank",
                    "bank": True,
                    "kind": kind,
                }
                if kind == "mcq":
                    options = list(item["options"])
                    card["options"] = options
                    card["correct"] = int(item["answer"])
                    card["answer"] = options[card["correct"]]
                else:
                    card["answer"] = item["answer"]
                bank.append(card)
        except (OSError, ValueError, KeyError, TypeError, IndexError) as error:
            print(f"Exam bank error in {path.name}: {error}")
    return bank


class Explainer:
    def __init__(self, folder=EXPLANATIONS_DIR):
        self.entries = []
        cards = []
        self.cards = cards
        folder = Path(folder)

        for path in sorted(folder.rglob("*.json")):
            # اسم المادة = اسم المجلد اللي جواه الملف
            parts = path.relative_to(folder).parts
            subject = parts[0].lower() if len(parts) > 1 else MAIN_SUBJECT

            try:
                with open(path, "r", encoding="utf-8-sig") as file:
                    items = json.load(file)

                for item in items:
                    patterns = [question_words(q) for q in item["questions"]]
                    self.entries.append((subject, patterns, item["answer"]))
                    cards.append({
                        "subject": subject,
                        "term": item["term"],
                        "questions": item["questions"],
                        "answer": item["answer"],
                        "group": path.stem
                    })

            except (OSError, ValueError, KeyError, TypeError) as error:
                # ملف فيه غلطة ميوقفش البرنامج كله
                print(f"Explanation file error in {path.name}: {error}")

        self.smart = SmartSearch(cards, question_words)

        # بنك أسئلة الامتحان (أسئلة جاهزة بإجاباتها) بيتحط جنب الكروت للامتحان بس
        self.bank = _load_bank(EXAM_DIR)
        self.exam_cards = cards + self.bank

    def subjects(self):
        """المواد اللي ليها شرح جاهز، بالترتيب."""
        found = {subject for subject, _, _ in self.entries}
        order = SEARCH_FIRST + list(SUBJECTS)
        return sorted(
            found,
            key=lambda s: (order.index(s) if s in order else len(order), s)
        )

    def menu(self):
        """كل المواد اللي في القايمة، بنفس ترتيب SUBJECTS."""
        names = [name for name in SUBJECTS if name != "general"]
        # مجلد مادة جديدة مش في القايمة يظهر في الآخر
        return names + [s for s in self.subjects() if s not in names]

    def find(self, question, subject=None):
        """يرجع أنسب شرح من المادة المختارة، أو None لو مفيش."""
        words = question_words(question)
        best_score = 0
        best_answer = None

        for entry_subject, patterns, answer in self.entries:
            # لو الطالب مختار مادة، نتجاهل باقي المواد
            if subject and entry_subject != subject:
                continue

            for pattern in patterns:
                if not pattern:
                    continue

                # عدد الكلمات المشتركة مقسوم على كل الكلمات
                score = len(words & pattern) / len(words | pattern)

                if score > best_score:
                    best_score = score
                    best_answer = answer

        if best_score >= MINIMUM_MATCH:
            return best_answer

        return None

    def answer(self, question, subject):
        """
        رد RON على السؤال من المادة المختارة:
        شرح مطابق، أو مقارنة، أو أقرب شرح، أو None.
        """
        exact = self.find(question, subject)

        if exact is not None:
            return exact

        return (
            self.compare(question, subject)
            or self.several(question, subject)
            or self.closest(question, subject)
        )

    def several(self, question, subject):
        """سؤال طويل فيه موضوع أو أكتر بالاسم: يجيب شرحهم كلهم."""
        if len(question.split()) < 6 or FIRST_CHOICE.search(question):
            return None

        cards = self.smart.named_topics(question, subject)

        if not cards:
            return None

        # موضوع واحد بس: نسيب البحث العادي يختار لو لقى حاجة
        if len(cards) == 1 and self.smart.search(question, subject):
            return None

        return "\n\n".join(
            f"📌 {card['term']}:\n{card['answer']}" for card in cards
        )

    def closest(self, question, subject):
        """للأسئلة المكتوبة بطريقة جديدة."""
        text = question
        is_choice = bool(CHOICE_QUESTION.search(normalize(question)))

        # في سؤال الاختيار ندور بنص السؤال من غير الاختيارات
        choice = FIRST_CHOICE.search(question)
        if choice and question[:choice.start()].strip():
            text = question[:choice.start()]
            is_choice = True

        card = self.smart.search(text, subject, is_choice)

        if card is None:
            return None

        if is_choice:
            title = "📌 المعلومة دي هتساعدك تختار الإجابة"
        else:
            title = "📌 عن"

        return f"{title} ({card['term']}):\n\n{card['answer']}"

    def compare(self, question, subject):
        """"الفرق بين كذا وكذا": يجيب شرح الاتنين ورا بعض."""
        match = COMPARE_QUESTION.search(question)

        if not match:
            return None

        parts = re.split(r"\s+و\s*(?=ال)|\s+و\s+", re.split(r"\s+من حيث\s", match.group(2))[0].strip(" ؟?.،"))

        if len(parts) != 2:
            return None

        found = []
        for part in parts:
            answer = self.find(part, subject)
            if answer is None:
                card = self.smart.search(part, subject)
                answer = card and card["answer"]
            if not answer or answer in [a for _, a in found]:
                return None
            found.append((part, answer))

        return "\n\n".join(f"🔹 {part}:\n{answer}" for part, answer in found)

    def guess(self, question, subject):
        """أقرب موضوع للسؤال، واسمه مكتوب فوق علشان الطالب يعرف الكلام عن ايه."""
        cards = self.smart.guess(question, subject)

        if not cards:
            return None

        response = f"📌 عن ({cards[0]['term']}):\n\n{cards[0]['answer']}"

        if len(cards) > 1:
            others = "، ".join(card["term"] for card in cards[1:])
            response += f"\n\n🔸 وممكن تسألني كمان عن: {others}"

        return response

    def topics(self, subject, count=3):
        """كام موضوع من المادة نقترحهم على الطالب."""
        terms = [c["term"] for c in self.smart.cards if c["subject"] == subject]
        return random.sample(terms, min(count, len(terms)))

    def related(self, question, subject, limit=6):
        """المواضيع القريبة من السؤال (بنبعتها للذكاء الاصطناعي)."""
        found = []
        exact = self.find(question, subject)

        if exact is not None:
            found += [
                c for c in self.smart.cards
                if c["subject"] == subject and c["answer"] == exact
            ]

        found += self.smart.named_topics(question, subject, limit=4)
        best = self.smart.search(question, subject)

        if best:
            found.append(best)

        found += self.smart.guess(question, subject, limit=4)

        unique = []

        for card in found:
            if card not in unique:
                unique.append(card)

        return unique[:limit]
