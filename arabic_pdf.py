"""
RUNE AI - قارئ ملفات PDF العربية

الفكرة: بدل ما ناخد النص جاهز (وبيطلع ملخبط)، بناخد كل حرف ومكانه
في الصفحة، ونرتب الحروف بنفسنا من اليمين للشمال.
"""

import unicodedata

import pdfplumber


# في السطر العربي لازم نقلب اتجاه الأقواس
MIRRORED = str.maketrans("()[]{}«»", ")(][}{»«")

# حدود رأس وذيل الصفحة (نسبة من ارتفاع الصفحة)
TOP_MARGIN = 0.045
BOTTOM_LIMIT = 0.94


def is_arabic(text):
    return any(unicodedata.bidirectional(char) == "AL" for char in text)


def is_english_or_number(text):
    return any(unicodedata.bidirectional(char) in ("L", "EN", "AN") for char in text)


def remove_marks(text):
    """يشيل التشكيل (الشدة والتنوين...) لأنه كان بيقطع الكلمات."""
    if any(unicodedata.category(char) == "Mn" for char in text):
        return "".join(
            char for char in text
            if unicodedata.category(char) != "Mn" and not char.isspace()
        )
    return text


def find_column_split(chars, page_width):
    """
    يدور على فراغ رأسي بيقسم الصفحة لعمودين.
    بيرجع مكان الفراغ، أو None لو الصفحة عمود واحد.
    """
    width = int(page_width)
    covered = [False] * (width + 1)

    for char in chars:
        start = max(0, int(char["x0"]) + 1)
        end = min(width, int(char["x1"]))
        for x in range(start, end):
            covered[x] = True

    best_gap = None
    gap_start = None

    for x in range(int(width * 0.15), int(width * 0.85)):
        if not covered[x]:
            if gap_start is None:
                gap_start = x
            gap = (x - gap_start + 1, gap_start, x)
            if best_gap is None or gap[0] > best_gap[0]:
                best_gap = gap
        else:
            gap_start = None

    if best_gap is None or best_gap[0] < 6:
        return None

    middle = (best_gap[1] + best_gap[2]) / 2
    left_count = sum(1 for char in chars if char["x1"] <= middle)
    smaller_side = min(left_count, len(chars) - left_count)

    # لازم يكون فيه كلام كفاية في الناحيتين
    if smaller_side < len(chars) * 0.05:
        return None

    return middle


def group_into_lines(chars):
    """يجمع الحروف اللي على نفس الارتفاع في سطر واحد."""
    lines = []

    for char in sorted(chars, key=lambda c: (c["top"] + c["bottom"]) / 2):
        center = (char["top"] + char["bottom"]) / 2

        if lines and abs(center - lines[-1]["center"]) <= char["size"] * 0.4:
            lines[-1]["chars"].append(char)
        else:
            lines.append({"center": center, "chars": [char]})

    return [line["chars"] for line in lines]


def build_line(chars):
    """يحول حروف سطر واحد إلى نص بالترتيب الصحيح."""
    pieces = []
    previous = None

    # الترتيب من الشمال لليمين زي ما العين شايفة الصفحة
    for char in sorted(chars, key=lambda c: (c["x0"] + c["x1"]) / 2):
        text = remove_marks(char["text"])
        if not text:
            continue

        # لو فيه مسافة كبيرة بين حرفين نحط مسافة
        if previous is not None and char["x0"] - previous["x1"] > char["size"] * 0.25:
            pieces.append(" ")

        pieces.append(text)
        previous = char

    if not any(is_arabic(piece) for piece in pieces):
        # سطر إنجليزي أو كود: ترتيبه صح من الأساس
        return " ".join("".join(pieces).split())

    # سطر عربي: نعكس الترتيب علشان يبقى من اليمين للشمال
    pieces.reverse()
    pieces = [piece.translate(MIRRORED) for piece in pieces]

    # الإنجليزي والأرقام اتعكسوا بالغلط، فنرجعهم
    index = 0
    while index < len(pieces):
        if not is_english_or_number(pieces[index]):
            index += 1
            continue

        last = index
        look = index + 1
        while look < len(pieces) and not is_arabic(pieces[look]):
            if is_english_or_number(pieces[look]):
                gap = pieces[last + 1:look]
                has_space = any(piece.isspace() for piece in gap)
                has_english = any(
                    unicodedata.bidirectional(char) == "L"
                    for char in pieces[last] + pieces[look]
                )
                # رقمين بينهم مسافة (زي 1 - 4) كل واحد لوحده
                if has_space and not has_english:
                    break
                last = look
            look += 1

        part = pieces[index:last + 1]
        part.reverse()
        # الأقواس اللي جوه الجزء الإنجليزي ترجع لأصلها
        pieces[index:last + 1] = [piece.translate(MIRRORED) for piece in part]
        index = last + 1

    line = unicodedata.normalize("NFKC", "".join(pieces))
    return " ".join(line.split())


def extract_page_text(page):
    page = page.dedupe_chars()

    # نتجاهل رأس وذيل الصفحة (عنوان متكرر ورقم الصفحة)
    # ونتجاهل أي حرف خارج عرض الصفحة
    chars = [
        char for char in page.chars
        if 0 <= char["x0"] < page.width
        and page.height * TOP_MARGIN <= char["top"] < page.height * BOTTOM_LIMIT
    ]

    if not chars:
        return ""

    split = find_column_split(chars, page.width)

    if split is None:
        columns = [chars]
    else:
        right = [c for c in chars if (c["x0"] + c["x1"]) / 2 > split]
        left = [c for c in chars if (c["x0"] + c["x1"]) / 2 <= split]
        # العمود الأكبر (الشرح الأساسي) الأول
        columns = sorted([right, left], key=len, reverse=True)

    lines = []
    for column in columns:
        lines.extend(build_line(line) for line in group_into_lines(column))

    return "\n".join(line for line in lines if line)


def extract_pages(pdf_path):
    """يقرأ الكتاب كله ويرجع (الصفحات, الصفحات اللي فشلت, العدد الكلي)."""
    pages = []
    failed_pages = []

    with pdfplumber.open(pdf_path) as pdf:
        total = len(pdf.pages)

        for number, page in enumerate(pdf.pages, start=1):
            try:
                text = extract_page_text(page)
                if text:
                    pages.append({"page": number, "text": text})
            except Exception as error:
                failed_pages.append({"page": number, "error": str(error)})

            page.close()

            if number % 20 == 0:
                print(f"Reading page {number}/{total}...")

    return pages, failed_pages, total