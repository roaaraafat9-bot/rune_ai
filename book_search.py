"""
RUNE AI - البحث في الكتاب

1. نقسم كل صفحة لمقاطع صغيرة.
2. نوحد شكل الكلمات (والتعلم = التعلم، الخوارزميات = الخوارزمية).
3. نتجاهل الكلمات الشائعة (ما، هي، إيه...).
4. نرتب المقاطع: الكلمة النادرة قيمتها أعلى.
"""

import math
import re
import unicodedata
from collections import Counter


def normalize(text):
    """يوحد أشكال الحروف العربية."""
    text = unicodedata.normalize("NFKC", text)
    text = "".join(
        char for char in text
        if unicodedata.category(char) != "Mn" and char != "ـ"
    )
    for old, new in zip("أإآٱىةؤئیک", "ااااي" + "هويي" + "ك"):
        text = text.replace(old, new)
    # A/B تتحول لكلمة واحدة ab علشان الحروف المنفردة متضيعش
    return re.sub(r"\b([a-z])/([a-z])\b", r"\1\2", text.lower())


def split_words(text):
    # علامات الترقيم (؟ ، ؛) مش داخلة في النمط، فبتتشال
    return re.findall(r"[ء-ي]+|[a-z]+|[0-9]+", normalize(text))


# كلمات شائعة في الأسئلة، مش بتدل على الموضوع (ضيفي براحتك)
STOP_WORDS = set(split_words("""
ما ماذا ماهو ماهي هو هي هما هم هذا هذه ذلك تلك التي الذي الذين اللي ده دي دول
من في فى على إلى الى عن مع أو او أم ثم قد لا لم لن إن أن ان أنه انه كان يكون
كل بعض بين عند بعد قبل غير حول خلال عندما حيث كما أي اي أيضا
كيف لماذا متى أين هل كم إيه ايه يعني ازاي إزاي ليه امتى فين مين
عايز عايزة عاوز عاوزة محتاج ممكن لو سمحت يا مش و ف ب ل
اشرح اشرحلي اشرحي وضح وضحي عرف عرفي قول قولي قولى لي ليا
تعريف مفهوم معنى المقصود يقصد الفرق فرق قارن مقارنة مثال أمثلة اذكر
بتاع بتاعة بتشتغل يعمل تعمل بيعمل بيحصل بتحصل يحصل تحصل
نتعامل اتعامل يتعامل اعمل نعمل وظيفة دور
what is are the a an of in on to and or how why explain define
difference between me please
"""))

# كلمات عامية أو مرادفات ومقابلها في الكتاب (ضيفي براحتك)
SYNONYMS = {
    "كمبيوتر": "حاسوب",
    "الكمبيوتر": "الحاسوب",
    "نت": "انترنت",
    "النت": "الانترنت",
    "احمي": "حماية",
    "نحمي": "حماية",
}

PREFIXES = ("وبال", "وال", "فال", "بال", "كال", "لل", "ال")
SUFFIXES = ("يات", "ات", "ية", "يه", "ها", "ون", "ين", "ان", "ه", "ي")


def stem(word):
    """يشيل الزوايد من أول وآخر الكلمة (بشكل مبسط)."""
    if word.isascii():
        if len(word) > 3 and word.endswith("s"):
            return word[:-1]
        return word

    if word.startswith("و") and len(word) > 4:
        word = word[1:]

    for prefix in PREFIXES:
        if word.startswith(prefix) and len(word) - len(prefix) >= 3:
            word = word[len(prefix):]
            break

    for _ in range(2):
        for suffix in SUFFIXES:
            if word.endswith(suffix) and len(word) - len(suffix) >= 3:
                word = word[:-len(suffix)]
                break

    return word


def is_stop_word(word):
    if word in STOP_WORDS:
        return True
    return word.startswith("و") and word[1:] in STOP_WORDS


def keywords(text):
    """الكلمات المهمة في النص بعد التوحيد."""
    result = []
    for word in split_words(text):
        if is_stop_word(word):
            continue
        word = SYNONYMS.get(word, word)
        if len(word) > 1 or word.isdigit():
            result.append(stem(word))
    return result


# علامات بداية فقرة جديدة في الكتاب
SECTION_START = re.compile(r"^(📌|✎|✓|⚙|🌍|❓|💡|📝|⭐|↻|[0-9]\. )")


def split_passages(text, target=450, limit=750):
    """يقسم نص الصفحة لمقاطع من غير ما يقطع السطر."""
    passages = []
    lines = []
    size = 0

    for line in text.split("\n"):
        new_section = SECTION_START.match(line) and size >= 150
        too_long = size + len(line) > limit

        if lines and (new_section or too_long):
            passages.append("\n".join(lines))
            lines, size = [], 0

        lines.append(line)
        size += len(line) + 1

        if size >= target and line.rstrip().endswith((".", "؟", "?")):
            passages.append("\n".join(lines))
            lines, size = [], 0

    if lines:
        passages.append("\n".join(lines))

    return passages


EXERCISE_SIGNS = [normalize(sign) for sign in (
    "اختر", "أجب عن", "ضع أمام", "طابق", "تلميح:", "أكمل", "(أ – د)", "(أ - د)"
)]

# سطر بيبدأ بحرف اختيار (أ، ب، جـ، د)
CHOICE_LINE = re.compile(r"^(أ|ب|جـ|د) ", re.MULTILINE)

# علامات مقاطع الشرح والتلخيص
SUMMARY_SIGNS = [normalize(sign) for sign in (
    "الفكرة الأساسية", "الفكرة الرئيسة", "ماهية", "مصطلحات أساسية"
)]

DEFINITION_QUESTION = re.compile(
    r"(ما هو|ما هي|ماهو|ماهي|ما معني|ما المقصود|يعني ايه|ايه هو|ايه هي|"
    r"عرف|تعريف|what is|define)"
)

# كلمات بتيجي بعد المصطلح لما الكتاب بيعرفه
DEFINITION_WORDS = {
    "هو", "هي", "مجال", "نوع", "طريقه", "مجموعه", "تقنيه", "يضم", "عباره",
    "نمط", "عمليه", "نظام", "اسلوب", "فرع"
}


class BookSearch:
    def __init__(self, pages):
        self.passages = []

        for page in pages:
            is_contents = page["text"].startswith("المحتويات")

            for text in split_passages(page["text"]):
                words = keywords(text)
                if not words:
                    continue

                clean = normalize(text)
                signs = sum(clean.count(sign) for sign in EXERCISE_SIGNS)
                signs += clean.count("؟")

                self.passages.append({
                    "page": page["page"],
                    "text": text,
                    "words": words,
                    "counts": Counter(words),
                    "all_words": split_words(text),
                    "is_exercise": signs >= 2 or len(CHOICE_LINE.findall(text)) >= 2,
                    "is_summary": any(sign in clean for sign in SUMMARY_SIGNS),
                    "is_contents": is_contents
                })

        # في كام مقطع ظهرت كل كلمة
        self.frequency = Counter()
        for passage in self.passages:
            self.frequency.update(passage["counts"].keys())

        total = sum(len(p["words"]) for p in self.passages)
        self.average_length = total / max(1, len(self.passages))

    def rarity(self, word):
        """الكلمة النادرة قيمتها أعلى."""
        found = self.frequency.get(word, 0)
        return math.log(1 + (len(self.passages) - found + 0.5) / (found + 0.5))

    def score(self, passage, query, is_definition):
        matched = [word for word in set(query) if word in passage["counts"]]
        if not matched:
            return 0

        # لازم المقطع يغطي على الأقل نص أهمية كلمات السؤال
        coverage = (
            sum(self.rarity(word) for word in matched)
            / sum(self.rarity(word) for word in set(query))
        )
        if coverage < 0.5:
            return 0

        # معادلة BM25 المشهورة لترتيب نتايج البحث
        length = len(passage["words"]) / self.average_length
        score = 0
        for word in matched:
            count = passage["counts"][word]
            score += self.rarity(word) * (count * 2.2) / (
                count + 1.2 * (0.25 + 0.75 * length)
            )

        # مكافأة لو الكلمات جت ورا بعض زي السؤال
        pairs = set(zip(passage["words"], passage["words"][1:]))
        for first, second in zip(query, query[1:]):
            if (first, second) in pairs:
                score += 0.5 * (self.rarity(first) + self.rarity(second))

        # في أسئلة التعريف نفضل مقاطع الشرح على التمارين
        if is_definition and not passage["is_exercise"]:
            if self.defines(passage, query):
                score *= 1.4
            if passage["is_summary"]:
                score *= 1.2

        score *= coverage ** 2

        if passage["is_exercise"]:
            score *= 0.55
        if passage["is_contents"]:
            score *= 0.3

        return score

    def defines(self, passage, query):
        """هل المقطع فيه المصطلح وبعده كلمة تعريف؟"""
        words = passage["all_words"]
        stems = [stem(word) for word in words]
        size = len(query)

        for start in range(len(stems) - size):
            if stems[start:start + size] == query:
                if words[start + size] in DEFINITION_WORDS:
                    return True
        return False

    def search(self, question, top_k=3):
        query = keywords(question)
        if not query or top_k <= 0:
            return []

        is_definition = bool(DEFINITION_QUESTION.search(normalize(question)))

        scored = []
        for passage in self.passages:
            value = self.score(passage, query, is_definition)
            if value > 0:
                scored.append((value, passage))

        scored.sort(key=lambda item: (-item[0], item[1]["page"]))

        results = []
        used_pages = set()

        for value, passage in scored:
            # نتيجة واحدة لكل صفحة، ونتجاهل النتايج الضعيفة
            if passage["page"] in used_pages or value < scored[0][0] * 0.55:
                continue
            used_pages.add(passage["page"])
            results.append({
                "page": passage["page"],
                "score": round(value, 2),
                "text": passage["text"]
            })
            if len(results) == top_k:
                break

        return results