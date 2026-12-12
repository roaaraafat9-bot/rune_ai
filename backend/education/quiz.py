"""
RUNE EDUCATION - وضع Quiz
RON بيسأل من كروت المادة، والطالب يشوف الإجابة ويقيّم نفسه.
من غير ذكاء اصطناعي: بيشتغل على الكروت الجاهزة بس.
"""

import random

MIN_SIZE = 5
MAX_SIZE = 50


def pool_of(cards, subject):
    return [
        n for n, card in enumerate(cards)
        if card["subject"] == subject and card["questions"]
    ]


def max_size(cards, subject):
    """أقصى عدد أسئلة تقدر الطالبة تختاره للمادة دي."""
    return min(MAX_SIZE, len(pool_of(cards, subject)))


def build_deck(cards, subject, size, seen=None, seed=None):
    """
    أرقام الكروت بترتيب عشوائي، من غير ما نكرر أسئلة اتسألت قبل كده.
    لو الأسئلة الجديدة قلت عن المطلوب، بنكمّل بأسئلة قديمة (من غير تكرار جوه الامتحان).
    """
    rng = random.Random(seed)
    pool = pool_of(cards, subject)
    size = max(0, min(size, len(pool)))
    seen = seen if seen is not None else set()
    fresh = [n for n in pool if n not in seen]
    rng.shuffle(fresh)
    deck = fresh[:size]

    if len(deck) < size:
        # خلصنا الأسئلة الجديدة: نبدأ دورة جديدة
        seen.clear()
        rest = [n for n in pool if n not in deck]
        rng.shuffle(rest)
        deck += rest[:size - len(deck)]

    seen.update(deck)
    return deck


def start(cards, subject, size, seen=None, seed=None):
    return {
        "subject": subject,
        "size": size,
        "deck": build_deck(cards, subject, size, seen, seed),
        "i": 0,
        "score": 0,
        "shown": False,
    }


def question_of(card):
    return card["questions"][0]


def answer_of(card):
    # نخفي سطر "In the exam" عن السؤال بس نسيبه في الإجابة
    return card["answer"]


def finished(quiz):
    return quiz["i"] >= len(quiz["deck"])


def mark(quiz, knew):
    quiz["score"] += 1 if knew else 0
    quiz["i"] += 1
    quiz["shown"] = False


def verdict(score, total):
    if total == 0:
        return "مفيش أسئلة في المادة دي لسه."
    rate = score / total
    if rate == 1:
        return "ممتاز! جاوبتي على كله 🌟"
    if rate >= 0.7:
        return "جميل جدًا! كمّلي كده 👏"
    if rate >= 0.4:
        return "كويس، راجعي الأسئلة اللي ماعرفتيهاش وجرّبي تاني 💪"
    return "مفيش مشكلة، اقري الشرح وجرّبي تاني، هتتحسني 🌱"
