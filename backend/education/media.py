"""
RUNE AI - المرفقات (صور، فيديو، صوت، ملفات) وتوليد الصور وتعديلها.

الفكرة:
1. الطالب يبعت أي مرفقات مع بعض (مع كلام أو من غير).
2. كل نوع يتحول لنص يفهمه RON:
   صورة -> نموذج الرؤية | صوت -> تفريغ لكلام | ملف -> استخراج النص
   فيديو -> كام لقطة + صوته (لو ffmpeg موجود)
3. لو الطالب طلب رسم صورة أو تعديل صورة، نستخدم نموذج الرسم/التعديل.
"""

import io
import re
import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path
from xml.etree import ElementTree

from core.mistral_engine import AIError

# الحدود (بالميجا) وعدد المرفقات في الرسالة الواحدة
MAX_FILES = 5
LIMITS_MB = {"image": 8, "audio": 12, "video": 30, "file": 10}

IMAGE_EXT = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp", ".jfif"}
AUDIO_EXT = {".mp3", ".wav", ".m4a", ".ogg", ".oga", ".opus", ".webm", ".aac", ".flac"}
VIDEO_EXT = {".mp4", ".mov", ".avi", ".mkv", ".webm", ".m4v", ".3gp"}
TEXT_EXT = {".txt", ".md", ".csv", ".py", ".js", ".html", ".css", ".json", ".java", ".c", ".cpp", ".sql"}

MAX_TEXT_CHARS = 6000


def classify(name, mime=""):
    ext = Path(name or "").suffix.lower()
    mime = (mime or "").lower()
    if ext in IMAGE_EXT or mime.startswith("image/"):
        return "image"
    if ext == ".webm":  # ممكن يبقى صوت أو فيديو
        return "video" if mime.startswith("video/") else "audio"
    if ext in AUDIO_EXT or mime.startswith("audio/"):
        return "audio"
    if ext in VIDEO_EXT or mime.startswith("video/"):
        return "video"
    return "file"


def too_big(kind, size):
    return size > LIMITS_MB[kind] * 1024 * 1024


# ----------------------------------------------------------
# تجهيز الصور
# ----------------------------------------------------------

def prepare_image(data, max_side=1024):
    """يصغّر الصورة ويحولها JPEG (أسرع وأوفر). يرجع (bytes, mime)."""
    try:
        from PIL import Image, ImageOps
        image = Image.open(io.BytesIO(data))
        image = ImageOps.exif_transpose(image)
        if image.mode not in ("RGB", "L"):
            background = Image.new("RGB", image.size, (255, 255, 255))
            image = image.convert("RGBA")
            background.paste(image, mask=image.split()[-1])
            image = background
        else:
            image = image.convert("RGB")
        image.thumbnail((max_side, max_side))
        out = io.BytesIO()
        image.save(out, "JPEG", quality=88)
        return out.getvalue(), "image/jpeg"
    except Exception:
        raise AIError("مقدرتش أفتح الصورة دي، جربي صورة تانية") from None


def thumbnail(data, max_side=720):
    """نسخة صغيرة للعرض في الشات."""
    return prepare_image(data, max_side)[0]


# ----------------------------------------------------------
# استخراج النص من الملفات
# ----------------------------------------------------------

def file_text(name, data):
    ext = Path(name).suffix.lower()
    text = ""
    try:
        if ext in TEXT_EXT:
            text = data.decode("utf-8", errors="ignore")
        elif ext == ".pdf":
            from pypdf import PdfReader
            reader = PdfReader(io.BytesIO(data))
            parts = []
            for page in reader.pages[:15]:
                parts.append(page.extract_text() or "")
                if sum(map(len, parts)) > MAX_TEXT_CHARS:
                    break
            text = "\n".join(parts)
        elif ext == ".docx":
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                root = ElementTree.fromstring(z.read("word/document.xml"))
            ns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
            text = "\n".join(
                "".join(t.text or "" for t in p.iter(ns + "t"))
                for p in root.iter(ns + "p")
            )
    except Exception:
        text = ""
    return " ".join(text.split())[:MAX_TEXT_CHARS] if text else ""


# ----------------------------------------------------------
# الفيديو (محتاج ffmpeg على الجهاز)
# ----------------------------------------------------------

def ffmpeg_path():
    return shutil.which("ffmpeg")


def video_parts(data, frames=3):
    """يرجع (لقطات JPEG, صوت mp3 أو None). لو ffmpeg مش موجود يرجع ([], None)."""
    exe = ffmpeg_path()
    if not exe:
        return [], None
    with tempfile.TemporaryDirectory() as tmp:
        source = Path(tmp) / "in.bin"
        source.write_bytes(data)
        shots = []
        try:
            for i in range(frames):
                # لقطات على مدى أول 30 ثانية
                out = Path(tmp) / f"f{i}.jpg"
                subprocess.run(
                    [exe, "-y", "-ss", str(i * 5), "-i", str(source),
                     "-frames:v", "1", "-vf", "scale=768:-2", str(out)],
                    capture_output=True, timeout=60, check=False
                )
                if out.exists() and out.stat().st_size > 0:
                    shots.append(out.read_bytes())
            audio = Path(tmp) / "a.mp3"
            subprocess.run(
                [exe, "-y", "-i", str(source), "-t", "120", "-vn",
                 "-ac", "1", "-ar", "16000", "-b:a", "32k", str(audio)],
                capture_output=True, timeout=120, check=False
            )
            sound = audio.read_bytes() if audio.exists() and audio.stat().st_size > 1000 else None
        except (OSError, subprocess.SubprocessError):
            return shots, None
    return shots, sound


# ----------------------------------------------------------
# نية الطالب: رسم؟ تعديل؟ سؤال؟
# ----------------------------------------------------------

DRAW_WORDS = re.compile(
    r"(ارسم|ارسمي|رسمة|رسمه|اعمل(ي)?\s*(لي|لى)?\s*(صورة|صوره|رسمة|رسمه|لوجو|بوستر)"
    r"|صمم(ي)?\s*(لي|لى)?\s*(صورة|صوره|لوجو|بوستر)|ولّد(ي)?\s*صورة|ولد(ي)?\s*صورة"
    r"|عايز(ة)?\s*صورة|عاوز(ة)?\s*صورة|هات(ي)?\s*(لي|لى)?\s*صورة"
    r"|\bdraw\b|generate (an? )?(image|picture)|create (an? )?(image|picture)"
    r"|make (me )?(an? )?(image|picture))",
    re.IGNORECASE
)

EDIT_WORDS = re.compile(
    r"(عدل|عدّل|عدلي|غير|غيّر|غيري|شيل|شيلي|احذف|امسح|ضيف|ضيفي|حول|حوّل|لوّن|لون|خلي|خليها|خليه|"
    r"كبّر|صغّر|نضف|حسّن|حسن|اقطع|قص|"
    r"\bedit\b|\bchange\b|\bremove\b|\badd\b|\bmake it\b|\bturn\b|\bcolorize\b|\bcrop\b|\bretouch\b)",
    re.IGNORECASE
)

QUESTION_START = re.compile(
    r"^\s*(ايه|إيه|ما|ماذا|مين|ليه|لماذا|كيف|ازاي|إزاي|اشرح|اشرحي|وضح|وضّح|حل|حلي|"
    r"what|why|how|who|explain|solve)",
    re.IGNORECASE
)

UNSAFE = re.compile(
    r"(عاري|عارية|عريان|سكس|اباحي|إباحي|جنس|دم\b|دماء|قتل|ذبح|سلاح|مخدرات|تعذيب|"
    r"nude|naked|sex|porn|gore|blood|kill|weapon|drugs|torture)",
    re.IGNORECASE
)

UNSAFE_REPLY = (
    "مش هقدر أعمل ولا أعدّل الصورة دي 🙅\n"
    "ممكن أرسم لك حاجة تانية مناسبة، زي منظر طبيعي أو رسمة علمية أو شخصية كرتونية."
)

NO_VIDEO_EDIT = (
    "تعديل الفيديوهات مش متاح دلوقتي 🎬\n"
    "أقدر أوصفلك الفيديو، أو أفرّغ كلامه، أو أعدّل صورة منه لو بعتيها."
)


def wants_draw(text):
    return bool(text and DRAW_WORDS.search(text))


def wants_edit(text):
    return bool(
        text and EDIT_WORDS.search(text) and not QUESTION_START.search(text)
    )


def unsafe(text):
    return bool(text and UNSAFE.search(text))


# ----------------------------------------------------------
# المنسّق الرئيسي
# ----------------------------------------------------------

VISION_SYSTEM = """أنت RON، مساعد تعليمي لطلاب أقل من 18 سنة.
- رد بالعربي بس (العامية المصرية للشرح)، وبسيط ولطيف وعلى قد السؤال.
- لو الصورة فيها سؤال أو مسألة (واجب مثلًا) حلّها واشرح الخطوات باختصار.
- لو الصورة فيها شخص، متحاولش تعرف مين هو، وصف اللي ظاهر بس.
- متستخدمش علامات Markdown زي ** أو #.
- لو الصورة مش مناسبة لسن الطالب قول إنك مش هتعلق عليها وانصحه يكلم حد كبير."""

TRANSLATE_SYSTEM = (
    "Convert the user's request into one clear English image prompt "
    "(max 60 words). Keep it child-friendly. Output only the prompt."
)


class Attachment:
    def __init__(self, name, data, mime=""):
        self.name = name
        self.data = data
        self.mime = mime
        self.kind = classify(name, mime)


class Result:
    def __init__(self, text, images=None):
        self.text = text                # رد RON
        self.images = images or []      # [(bytes, اسم الملف)] صور مولّدة


class MediaTutor:

    def __init__(self, engine, tutor):
        self.engine = engine
        self.tutor = tutor

    def available(self):
        return hasattr(self.engine, "see") and self.engine.ready()

    def handle(self, text, attachments, subject, subject_name=""):
        """يرجع Result. يرفع AIError لو الخدمة مش متاحة."""
        text = (text or "").strip()

        if not self.available():
            return Result(
                "المرفقات والصور محتاجة الاتصال بالذكاء الاصطناعي (Cloudflare). "
                "راجعي ملف .env ثم جربي تاني."
            )

        images = [a for a in attachments if a.kind == "image"]
        audios = [a for a in attachments if a.kind == "audio"]
        videos = [a for a in attachments if a.kind == "video"]
        files = [a for a in attachments if a.kind == "file"]

        # 1) الصوت: نفرّغه لكلام
        spoken = []
        for a in audios:
            spoken.append(self._transcribe(a.data, a.name))

        # 2) الفيديو: لقطات + صوت
        frames = []
        notes = []
        for a in videos:
            shots, sound = video_parts(a.data)
            if not shots and sound is None:
                notes.append(
                    f"({a.name}: مقدرتش أقرأ الفيديو لأن ffmpeg مش متثبت على الجهاز)"
                )
                continue
            frames.extend((s, "image/jpeg") for s in shots)
            if sound:
                spoken.append(self._transcribe(sound, "video.mp3"))

        # لو الطالب بعت صوت بس، الكلام ده هو سؤاله
        voice_only = bool(spoken) and not text
        question = text or " ".join(t for t in spoken if t)

        # 3) رسم صورة جديدة
        if not images and not videos and wants_draw(question):
            return self._draw(question)

        # 4) تعديل صورة
        if images and wants_edit(text or question):
            if unsafe(question):
                return Result(UNSAFE_REPLY)
            return self._edit(question, images[0])
        if videos and wants_edit(text):
            return Result(NO_VIDEO_EDIT)

        # 5) فهم المرفقات والإجابة
        context = []
        for a in files:
            body = file_text(a.name, a.data)
            if body:
                context.append(f"[ملف: {a.name}]\n{body}")
            else:
                notes.append(f"({a.name}: مقدرتش أقرأ محتوى الملف ده)")
        if spoken and not voice_only:
            context.append("[كلام الصوت]\n" + "\n".join(t for t in spoken if t))
        if videos and spoken:
            context.append("[الفيديو: ده صوته، واللقطات مرفقة]")

        pictures = [prepare_image(a.data) for a in images] + frames

        if pictures:
            prompt = question or "اشرح الصورة دي وقولي إيه المهم فيها."
            if subject != "general" and subject_name:
                prompt = f"(الطالب في مادة {subject_name})\n" + prompt
            if context:
                prompt += "\n\n" + "\n\n".join(context)
            answer = self.engine.see(VISION_SYSTEM, prompt, pictures[:4])
            answer = answer.replace("**", "").replace("### ", "").replace("## ", "")
        else:
            if not question and not context:
                return Result(
                    "استلمت المرفقات بس مفيش فيها حاجة قدرت أقراها 🤔 "
                    + " ".join(notes)
                )
            asked = question or "لخّصلي الملف ده."
            answer = self.tutor.reply(
                asked, subject,
                extra="\n\n".join(context) if context else None
            ) if self.tutor else self.engine.generate(
                [{"role": "system", "content": VISION_SYSTEM},
                 {"role": "user", "content": asked + "\n\n" + "\n\n".join(context)}]
            )

        if notes:
            answer += "\n\n" + " ".join(notes)
        return Result(answer)

    # ------------------------------------------------------

    def _transcribe(self, audio, name):
        try:
            return self.engine.transcribe(audio)
        except AIError:
            raise
        except Exception:
            raise AIError("مقدرتش أفهم الصوت") from None

    def _english_prompt(self, request):
        try:
            return self.engine.generate(
                [{"role": "system", "content": TRANSLATE_SYSTEM},
                 {"role": "user", "content": request}],
                temperature=0.3, max_tokens=200
            )
        except AIError:
            return request  # لو الترجمة فشلت نبعت الوصف زي ما هو

    def _draw(self, request):
        if unsafe(request):
            return Result(UNSAFE_REPLY)
        prompt = self._english_prompt(request)
        image = self.engine.draw(prompt)
        return Result("اتفضلي الصورة 🎨 لو عايزة تعديل قوليلي.", [(image, "rune_image.jpg")])

    def _edit(self, request, attachment):
        source, mime = prepare_image(attachment.data)
        prompt = self._english_prompt(
            "Edit the given image as follows: " + request
        )
        image = self.engine.edit(prompt, source, mime)
        return Result("اتفضلي الصورة بعد التعديل ✨ لو عايزة تغيير تاني قوليلي.", [(image, "rune_edit.jpg")])
