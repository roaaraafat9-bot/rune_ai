"""
RUNE EDUCATION - وضع Quiz
RON بيسأل من كروت المادة، والطالب يشوف الإجابة ويقيّم نفسه.
من غير ذكاء اصطناعي: بيشتغل على الكروت الجاهزة بس.
"""

import random

QUIZ_SIZE = 10


def build_deck(cards, subject, size=QUIZ_SIZE, seed=None):
    """أرقام كروت المادة بترتيب عشوائي (لحد size كارت)."""
    pool = [
        n for n, card in enumerate(cards)
        if card["subject"] == subject and card["questions"]
    ]
    random.Random(seed).shuffle(pool)
    return pool[:size]


def start(cards, subject, seed=None):
    return {
        "subject": subject,
        "deck": build_deck(cards, subject, seed=seed),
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
