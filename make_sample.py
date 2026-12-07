# بيطلّع 3 صفحات من الكتاب في ملف PDF صغير
from pathlib import Path
import fitz

BASE_DIR = Path(__file__).resolve().parent
BOOK = BASE_DIR / "backend" / "data" / "books" / "Programmingbook.pdf"
OUTPUT = BASE_DIR / "sample_pages.pdf"

book = fitz.open(BOOK)
sample = fitz.open()

for page_number in [14, 16, 23]:
    # fitz بيبدأ العد من صفر، عشان كده بنطرح 1
    sample.insert_pdf(book, from_page=page_number - 1, to_page=page_number - 1)

sample.save(OUTPUT)
print("Saved:", OUTPUT)