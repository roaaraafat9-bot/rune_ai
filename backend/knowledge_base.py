from pathlib import Path
import json
import unicodedata

from arabic_pdf import extract_pages
from book_search import BookSearch


# غيّري الرقم ده لو طريقة القراءة اتعدلت، علشان الكتاب يتقري من جديد
READER_VERSION = 1


class KnowledgeBase:
    def __init__(self, pdf_path=None):
        if pdf_path is None:
            pdf_path = (
                Path(__file__).parent
                / "data"
                / "books"
                / "Programmingbook.pdf"
            )

        self.pdf_path = Path(pdf_path)
        self.pages = []
        self.failed_pages = []

        self.load_book()
        self.index = BookSearch(self.pages)

    def normalize_text(self, text):
        text = unicodedata.normalize("NFKC", text)

        # Remove Arabic diacritics and tatweel
        text = "".join(
            char for char in text
            if unicodedata.category(char) != "Mn"
            and char != "ـ"
        )

        # Normalize common Arabic letter variations
        replacements = {
            "أ": "ا",
            "إ": "ا",
            "آ": "ا",
            "ٱ": "ا",
            "ى": "ي",
        }

        for old, new in replacements.items():
            text = text.replace(old, new)

        return text.lower()

    def load_book(self):
        if not self.pdf_path.exists():
            raise FileNotFoundError(
                f"لم يتم العثور على الكتاب: {self.pdf_path}"
            )

        print("Loading RUNE knowledge base...")

        data = self.read_cache()

        if data is None:
            print("Reading the PDF (first time only, please wait)...")
            pages, failed_pages, total = extract_pages(self.pdf_path)
            data = {
                "signature": self.book_signature(),
                "total": total,
                "pages": pages,
                "failed_pages": failed_pages
            }

            # لو فيه صفحات فشلت منحفظش، علشان نحاول تاني المرة الجاية
            if pages and not failed_pages:
                self.write_cache(data)

        self.pages = [
            {
                "page": page["page"],
                "text": page["text"],
                "normalized": self.normalize_text(page["text"])
            }
            for page in data["pages"]
        ]
        self.failed_pages = data["failed_pages"]

        print("Knowledge base loaded!")
        print(f"Total PDF pages: {data['total']}")
        print(f"Pages with text: {len(self.pages)}")
        print(f"Failed pages: {len(self.failed_pages)}")

    def book_signature(self):
        # لو الكتاب أو طريقة القراءة اتغيروا، البصمة بتتغير
        info = self.pdf_path.stat()
        return f"v{READER_VERSION}-{info.st_size}-{int(info.st_mtime)}"

    def cache_path(self):
        return (
            Path(__file__).parent
            / "data"
            / "processed"
            / f"{self.pdf_path.stem}_pages.json"
        )

    def read_cache(self):
        try:
            with open(self.cache_path(), "r", encoding="utf-8") as file:
                data = json.load(file)
        except (OSError, ValueError):
            return None

        if data.get("signature") != self.book_signature():
            return None

        return data

    def write_cache(self, data):
        path = self.cache_path()
        path.parent.mkdir(parents=True, exist_ok=True)

        with open(path, "w", encoding="utf-8") as file:
            json.dump(data, file, ensure_ascii=False)

    def search(self, question, top_k=3):
        # منطق البحث كله في ملف book_search.py
        return self.index.search(question, top_k)

    def get_context(self, question, top_k=3):
        results = self.search(question, top_k)

        if not results:
            return (
                "لم يتم العثور على معلومات مرتبطة "
                "بالسؤال في النص المستخرج من الكتاب."
            )

        context_parts = []

        for result in results:
            context_parts.append(
                f"[صفحة {result['page']}]\n{result['text']}"
            )

        return "\n\n".join(context_parts)