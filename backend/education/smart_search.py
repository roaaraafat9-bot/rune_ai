"""
RUNE EDUCATION - البحث الذكي

بيشتغل لما سؤال الطالب مكتوب بطريقة جديدة ملهاش صيغة جاهزة.
1. يوحد الكلمات اللي ليها نفس المعنى (أسباب = عوامل = دوافع).
2. يدور في عناوين الشرح وفي الكلام نفسه.
3. الكلمة النادرة قيمتها أعلى من الكلمة المنتشرة.
4. لو مش واثق كفاية يرجع None بدل ما يجاوب غلط.
"""

import difflib
import math
import re

from book_search import normalize, split_words, stem


# كلمات ليها نفس المعنى، كل سطر مجموعة (ضيفي براحتك)
SAME_MEANING = (
    "أسباب سبب الأسباب عوامل عامل دوافع دافع مبررات",
    "نتائج نتيجة نتايج آثار أثر ترتب يترتب المترتبة انعكاسات خسائر",
    "تأسيس تأسست اتأسست أسست إنشاء أنشئت قيام قامت نشأة نشأت ظهرت ظهور",
    "دعم دعمت ساندت مساندة ساعدت مساعدة",
    "احتلال احتلت احتل",
    "مقاومة قاومت قاوم كفاح نضال",
    "تأميم أمم اتأممت يؤمم",
    "إنجازات إصلاحات مشروع",
    "فوائد أهمية مميزات",
    "تعاون التعاون التنسيق تنسيق",
    "أهداف هدف",
    "خصائص سمات صفات",
    "أنواع صور أشكال",
    "وسائل وسيلة أساليب طرق",
    "زعيم قائد",
    "تقليل الحد نقلل تقلل",
    "صحة صحي طبي الطب",
    "تدريب تتدرب يتدرب",
    "تحديات تباطؤ معوقات",
    "مجال المجال",
    "تقييم نقيم يقيم تقيم",
    "انسحاب انسحبت انسحب",
    "مضاد عكس",
)

# كلمات في السؤال بتوضح المطلوب بس مش بتدل على الموضوع
QUESTION_FILLERS = """
اعرف عارف عارفة علل دلل فسر تفسر بم تحدث اتكلم كلمني احكيلي اكتب حدد ناقش
عدد برهن استنتج رأيك ذكر اذكري وضحي ماذا حصل حصلت كانت كان أبرز أهم
بالتفصيل تفصيل مختصرة مختصر باختصار صح غلط صواب اختر اختاري الإجابة الصحيحة العبارة التالية يلي
سنة عام كام حاجة تعرفه تعرفينه نبذة معلومات موضوع سؤال جاوب جاوبني
تكلمي مبينا مبينة موضحا موضحة شارحا ذاكرا يساعد تساعد تعد يعد مهم مهمة ينص تنص حدوث يحدث تحدث نحتاج يحتاج نحن يتكون تتكون يظهر تظهر
تستخدم يستخدم نستخدم استخدم فيم مما متى يتم تتم تقوم يقوم نقصد يقصد أن
قام قاموا اتعمل اتعملت صدر جعلت خلت قتل بنود مظاهر المجيد به بها له لها فيه فيها عليه عليها منها منه
"""

CAUSE_QUESTION = re.compile(r"(?<!\w)(ليه|لماذا|علل|بم تفسر|فسر)(?!\w)")

# كلمات بتحدد نوع السؤال: لو مش مكتوبة في الشرح متبقاش مشكلة كبيرة
QUESTION_TYPES = (
    "أسباب نتائج أهداف أهمية أنواع وسائل خصائص دور "
    "استخدامات مجال لغة مكتبة بروتوكول طلب مشكلة تأثير فائدة"
)

# أقل نسبة من أهمية كلمات السؤال لازم تكون موجودة في الشرح
MINIMUM_COVERAGE = 0.7


def build_groups():
    groups = {}
    for line in SAME_MEANING:
        words = [stem(word) for word in split_words(line)]
        for word in words:
            groups[word] = words[0]
    return groups


GROUPS = build_groups()
FILLERS = {stem(word) for word in split_words(QUESTION_FILLERS)}
TYPE_WORDS = {
    GROUPS.get(stem(word), stem(word)) for word in split_words(QUESTION_TYPES)
}

# عبارات بنبدلها قبل البحث
PHRASES = (
    ("مع ذكر السبب", " "),
    ("ما سبق", " "),
    ("صح ام خطا", " "),
    ("صح او خطا", " "),
    ("صواب ام خطا", " "),
    ("فرونت اند", "الواجهه الاماميه"),
    ("باك اند", "الواجهه الخلفيه"),
    ("التعليم الالكتروني", "التعلم عبر الانترنت"),
    ("تعلم الاله", "التعلم الالي"),
    ("توكنات", "الرمز النصي"),
    ("توكن", "رمز نصي"),
    ("انتصار اكتوبر", "حرب اكتوبر"),
    ("نصر اكتوبر", "حرب اكتوبر"),
)


class SmartSearch:
    def __init__(self, cards, tokenize):
        # tokenize: نفس الدالة اللي بتطلع كلمات السؤال في explainer
        self.tokenize = tokenize
        self.cards = []

        for card in cards:
            names = [card["term"]] + card["questions"]
            patterns = [self.words(name) for name in names]
            title = set().union(*patterns)

            self.cards.append(dict(
                card,
                patterns=patterns,
                title=title,
                lines=[self.words(line) for line in card["answer"].split("\n")],
                everything=title | self.words(card["answer"])
            ))

        # كل الكلمات الموجودة في كل المواد
        self.vocabulary = set().union(*(c["everything"] for c in self.cards))

    def words(self, text):
        text = normalize(text)
        for old, new in PHRASES:
            text = text.replace(old, new)
        found = self.tokenize(text) - {"#examples"}
        return {GROUPS.get(word, word) for word in found} - FILLERS

    def prepare(self, question, subject):
        """يرجع شروحات المادة، وكلمات السؤال، وحساب أهمية كل كلمة."""
        cards = [c for c in self.cards if c["subject"] == subject]
        query = self.words(question)

        if not cards or not query:
            return cards, set(), None

        # في كام شرح ظهرت كل كلمة
        counts = {}
        for card in cards:
            for word in card["everything"]:
                counts[word] = counts.get(word, 0) + 1

        # تصليح الأخطاء الإملائية البسيطة
        fixed = set()
        for word in query:
            # "بمعدل" = "معدل"
            if word not in counts and word.startswith("ب") and stem(word[1:]) in counts:
                word = stem(word[1:])
            # كلمة موجودة في مادة تانية مش غلطة إملائية
            if word not in self.vocabulary and len(word) >= 4 and word.isalpha():
                close = difflib.get_close_matches(word, counts, n=1, cutoff=0.82)
                if close and close[0][0] == word[0]:
                    word = close[0]
            fixed.add(word)
        query = fixed

        def rarity(word):
            value = math.log(1 + len(cards) / (1 + counts.get(word, 0)))
            return value * 0.35 if word in TYPE_WORDS else value

        return cards, query, rarity

    def guess(self, question, subject, limit=3):
        """
        لما البحث العادي ميبقاش واثق: يرتب أقرب الشروحات،
        ويدور كمان جوه سطور الشرح علشان التفاصيل.
        """
        cards, query, rarity = self.prepare(question, subject)
        meaningful = query - TYPE_WORDS

        if not meaningful:
            return []

        total = sum(rarity(word) for word in meaningful)
        causes = GROUPS[stem(normalize("أسباب"))]
        wants_causes = bool(CAUSE_QUESTION.search(normalize(question)))

        def share(words):
            return sum(rarity(word) for word in meaningful & words) / total

        scored = []

        for number, card in enumerate(cards):
            coverage = share(card["everything"])

            # لازم تلت أهمية كلمات السؤال على الأقل تكون موجودة
            if coverage < 0.34:
                continue

            score = coverage + share(card["title"])
            score += max(share(line) for line in card["lines"])

            if wants_causes and causes in card["title"]:
                score += 0.25

            scored.append((-score, number, card))

        scored.sort()

        return [card for _, _, card in scored[:limit]]

    def search(self, question, subject, is_choice=False):
        """يرجع أقرب شرح، أو None لو مفيش حاجة مناسبة."""
        cards, query, rarity = self.prepare(question, subject)

        if not query:
            return None

        total = sum(rarity(word) for word in query)
        causes = GROUPS[stem(normalize("أسباب"))]
        wants_causes = bool(CAUSE_QUESTION.search(normalize(question)))

        best, best_score = None, 0

        for card in cards:
            matched = query & card["everything"]
            in_title = query & card["title"]

            # لازم كلمة على الأقل تكون في العنوان، والأرقام (السنين) لازم تتطابق
            if not in_title:
                continue
            if any(w.isdigit() and w not in card["everything"] for w in query):
                continue

            # سؤال قصير (كلمة أو اتنين): لازم كلماته تكون في العنوان
            if len(query - TYPE_WORDS) <= 2 and query - TYPE_WORDS - card["title"]:
                continue

            coverage = sum(rarity(w) for w in matched) / total
            if coverage < MINIMUM_COVERAGE:
                continue

            # سؤال من كلمة واحدة لازم تكون هي نفسها الموضوع تقريبًا
            closeness = max(
                len(query & p) / len(query | p) for p in card["patterns"] if p
            )
            if len(query) == 1 and closeness < 0.5:
                continue

            title_share = sum(rarity(w) for w in in_title) / total
            if title_share < 0.35:
                continue

            score = coverage + title_share + closeness
            if wants_causes and causes in card["title"]:
                score += 0.25

            if score > best_score:
                best, best_score = card, score

        if best:
            return best

        # جملة الصح والغلط بتبقى طويلة، فنكتفي بنسبة أقل
        minimum = 0.2 if is_choice else 0.35

        return self.named_topic(query, cards, rarity, minimum)

    def named_topics(self, question, subject, limit=3):
        """
        كل المواضيع اللي اسمها الكامل (كلمتين أو أكتر) مكتوب في السؤال.
        مفيد للأسئلة الطويلة اللي بتطلب أكتر من حاجة.
        """
        cards, query, _ = self.prepare(question, subject)

        if not query:
            return []

        found = []

        for number, card in enumerate(cards):
            names = [
                p for p in card["patterns"]
                if p <= query and len(p - TYPE_WORDS) >= 2
            ]
            if names:
                # كل كلمات الأسماء اللي اتلقت للموضوع ده
                found.append((set().union(*names), number, card))

        # لو اسم جزء من اسم أطول ("قناة السويس" جوه "تأميم قناة السويس") نسيبه
        found = [
            item for item in found
            if not any(
                item[0] - TYPE_WORDS < other[0] - TYPE_WORDS for other in found
            )
        ]
        found.sort(key=lambda item: (-len(item[0]), item[1]))

        return [card for _, _, card in found[:limit]]

    def named_topic(self, query, cards, rarity, minimum):
        """
        لو السؤال طويل وفيه كلام زيادة، بس مكتوب فيه اسم موضوع كامل
        (كلمتين على الأقل، أو اختصار إنجليزي زي VPN).
        """
        total = sum(rarity(word) for word in query)
        best, best_share = None, minimum

        for card in cards:
            for pattern in card["patterns"]:
                if not pattern or not pattern <= query:
                    continue

                long_enough = len(pattern - TYPE_WORDS) >= 2
                code = all(word.isascii() for word in pattern)

                if not (long_enough or code):
                    continue

                share = sum(rarity(word) for word in pattern) / total

                if share > best_share:
                    best, best_share = card, share

        return best
