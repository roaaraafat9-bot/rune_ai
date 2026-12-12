"""
RUNE EDUCATION - رد RON باستخدام الذكاء الاصطناعي

1. ندور في شرحنا على المواضيع القريبة من السؤال.
2. نبعتها للنموذج مع السؤال وتعليمات RON.
3. النموذج يصيغ إجابة على قد السؤال.
"""

from education.explainer import subject_info


# كام رسالة قديمة نبعتها علشان RON يفهم "طب ونتايجها؟"
MEMORY = 6

RON_RULES = """أنت RON، المساعد بتاع RUNE. بتتكلم مع طلاب أقل من 18 سنة.
- لو سؤال الطالب مكتوب بالإنجليزي (حروف لاتينية من غير عربي) رد بالإنجليزي البسيط والواضح. لو مكتوب بالعربي أو بالعامية رد بالعربي بس (ممكن تكتب الكلمة الأجنبية بين قوسين لو لازم). في مواد اللغات لو السؤال بالإنجليزي اكتب الشرح بالإنجليزي وإجابة السؤال بلغة المادة.
- الكلام العادي والشرح بالعامية المصرية. الإجابة الرسمية (إجابة الامتحان) بالعربي الفصحى.
- خلي أسلوبك بسيط ولطيف.
- جاوب على قد السؤال بالظبط: سؤال بسيط يبقى رده سطر أو سطرين، والمتوسط فقرة قصيرة. متشرحش بالتفصيل ومتزودش معلومات مطلبهاش الطالب، إلا لو قال صراحة "اشرح" أو "فصّل" أو "وضّح" أو طلب مثال أكتر.
- خلي الرد منظم. متعربش حاجة إلا لو الطالب قال "اعرب". استخدم • أو 1. 2. للنقط، ومتستخدمش علامات Markdown زي ** أو #.
- الكلام لازم يكون مناسب لسن الطالب.
- متطلبش بيانات شخصية زي الاسم الكامل أو العنوان أو رقم الموبايل أو المدرسة.
- لو الطالب في خطر أو متضايق جدًا، طمنه وقوله يكلم حالًا حد كبير بيثق فيه.
- متخترعش معلومات أو تواريخ. لو مش عارف قول إنك مش عارف.
- متقولش إنك إنسان."""

SUBJECT_RULES = """
الطالب بيسأل في مادة {name}.
تحت في "المعلومات" شرح من منهج المادة.
- لو المادة لغة (إنجليزي، فرنسي، ألماني، إيطالي...): اشرح بلغة سؤال الطالب (عربي للسؤال العربي)، واكتب إجابة
  السؤال نفسها بلغة المادة (ده الاستثناء الوحيد من قاعدة العربي بس).
- في مادة Arabic: اشرح بالعامية المصرية، وإجابة الامتحان بالفصحى. متألفش
  أبيات شعر ولا جمل على إنها من النصوص، ولو الطالب سأل عن نص مش موجود
  تحت، اطلب منه يكتبلك الجملة أو البيت.
- متعربش أي كلمة أو جملة، ومتذكرش علامات الإعراب (مرفوع، منصوب، فاعل...)
  إلا لو الطالب طلب الإعراب صراحة (اعرب، إعراب).
- ابني إجابتك على المعلومات دي، وصيغها بكلامك على قد السؤال بالظبط
  (علل، قارن، اذكر، اختر، صح أو غلط...).
- في سؤال الاختيار أو الصح والغلط: قول الإجابة وسببها.
- متذكرش كلمة "المعلومات" أو "الكتاب" أو أرقام صفحات في ردك.
- لو المعلومات متكفيش، جاوب باللي متأكد منه، واكتب في آخر الرد:
  "💡 دي معلومة عامة، راجعها مع مدرسك."

المعلومات:
{notes}"""


class AITutor:

    def __init__(self, engine, explainer):
        self.engine = engine
        self.explainer = explainer
        self.history = {}

    def clear(self):
        self.history.clear()

    def reply(self, question, subject, extra=None):
        """يرجع رد النموذج، أو يرفع AIError لو الخدمة مش متاحة."""
        past = self.history.setdefault(subject, [])
        system = RON_RULES
        subjects = (
            self.explainer.subjects() if subject == "general" else [subject]
        )

        notes = []

        for name in subjects:
            found = self.explainer.related(question, name)

            # سؤال متابعة قصير: نستعين بالسؤال اللي قبله
            if past and len(question.split()) <= 5:
                before = past[-2]["content"]
                found += self.explainer.related(f"{before} {question}", name)

            for card in found:
                note = f"[{card['term']}]\n{card['answer']}"

                if note not in notes:
                    notes.append(note)

        if subject == "general":
            if notes:
                system += (
                    "\nلو السؤال في المنهج استعين بالشرح ده من غير ما تذكره:\n"
                    + "\n\n".join(notes[:4])
                )
            temperature = 0.6
        else:
            system += SUBJECT_RULES.format(
                name=subject_info(subject)[1],
                notes="\n\n".join(notes[:5]) or "(مفيش)"
            )
            temperature = 0.2

        messages = (
            [{"role": "system", "content": system}]
            + past
            + [{"role": "user", "content": (
                question if not extra else f"{question}\n\n[مرفقات]\n{extra}"
            )}]
        )

        answer = self.engine.generate(messages, temperature=temperature)
        answer = answer.replace("**", "").replace("### ", "").replace("## ", "")

        past.extend([
            {"role": "user", "content": question},
            {"role": "assistant", "content": answer}
        ])
        del past[:-MEMORY]

        return answer
