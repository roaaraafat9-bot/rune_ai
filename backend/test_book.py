from pathlib import Path
import fitz

pdf_path = (
    Path(__file__).parent
    / "data"
    / "books"
    / "Programmingbook.pdf"
)

doc = fitz.open(pdf_path)

pages_to_test = [1, 96]

for page_number in pages_to_test:
    page = doc[page_number - 1]

    text = page.get_text("text", sort=False)

    print("\n" + "=" * 50)
    print(f"PAGE {page_number}")
    print("=" * 50)
    print(text[:2000])

doc.close()

print("\nAll tests completed!")