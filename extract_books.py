"""
RUNE AI - يحول كتب الـ PDF الكبيرة لملفات نص صغيرة

1. حطي ملفات الكتب في المجلد F:\\RUNE\\new_books
2. شغلي:  python F:\\extract_books.py
3. هتلاقي ملفات النص في F:\\RUNE\\books_text

السكريبت بيستخدم نفس القارئ العربي بتاع RUNE (arabic_pdf.py)
ومش بيغير أي حاجة في المشروع.
"""

import json
import os
import sys
from pathlib import Path

RUNE = Path(sys.argv[1] if len(sys.argv) > 1 else r"F:\RUNE")
INPUT_DIR = RUNE / "new_books"
OUTPUT_DIR = RUNE / "books_text"

# علشان اسم ملف عربي ميوقفش البرنامج في شاشة cmd
sys.stdout.reconfigure(errors="replace")
sys.dont_write_bytecode = True
sys.path.insert(0, str(RUNE / "backend"))


def open_folder(path):
    # بتشتغل على ويندوز بس
    if hasattr(os, "startfile"):
        os.startfile(str(path))


def convert(pdf_path, output_path):
    from arabic_pdf import extract_pages

    pages, failed, total = extract_pages(pdf_path)
    data = {
        "book": pdf_path.stem,
        "total_pages": total,
        "failed_pages": failed,
        "pages": pages,
    }

    with open(output_path, "w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, separators=(",", ":"))

    size = output_path.stat().st_size / 1024
    print(f"Done: {len(pages)}/{total} pages with text, {size:.0f} KB")

    # صفحات من غير نص معناها غالبًا إن الكتاب متصور
    if len(pages) < total * 0.5:
        print("WARNING: many pages have no text. This book may be scanned images.")


def main():
    INPUT_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    books = sorted(INPUT_DIR.glob("*.pdf"))

    if not books:
        print(f"Put your PDF books in: {INPUT_DIR}")
        print("Then run this command again.")
        open_folder(INPUT_DIR)
        return

    for number, pdf_path in enumerate(books, start=1):
        output_path = OUTPUT_DIR / (pdf_path.stem + ".json")
        print(f"\n[{number}/{len(books)}] {pdf_path.name}")

        if output_path.exists():
            print("Already converted, skipping.")
            continue

        try:
            print("Reading... this can take 10 minutes or more. Do not close.")
            convert(pdf_path, output_path)
        except Exception as error:
            # كتاب فيه مشكلة ميوقفش باقي الكتب
            print(f"ERROR in this book: {error}")

    print(f"\nFinished. Text files are in: {OUTPUT_DIR}")
    open_folder(OUTPUT_DIR)


if __name__ == "__main__":
    main()