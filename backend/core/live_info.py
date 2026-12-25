"""
RUNE AI - معلومات حيّة وموثوقة:
- الطقس ودرجات الحرارة من Open-Meteo (بيانات أرصاد مجانية ومفتوحة).
- الأماكن والمحطات والمعالم والمحلات من OpenStreetMap (Nominatim).

بيشتغل في صفحة RUNE AI بس (مش داخل المواد الدراسية)، ولو الإنترنت أو
الخدمة مش متاحة بيرد برسالة واضحة بدل ما يألّف إجابة.
"""

import json
import re
import urllib.parse
import urllib.request

USER_AGENT = "RUNE-AI/1.0 (educational student project; contact via GitHub)"
TIMEOUT = 7


def http_get_json(url, params):
    full = url + "?" + urllib.parse.urlencode(params)
    request = urllib.request.Request(full, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
        return json.loads(response.read().decode("utf-8"))


# ---------- فهم السؤال ----------

WEATHER_WORDS = (
    "درجة الحرارة", "درجات الحرارة", "درجه الحراره", "درجات الحراره",
    "الطقس", "حالة الجو", "حاله الجو", "الجو ", "حرارة", "حراره",
    "مطر", "ممطر", "weather", "temperature", "forecast", "raining",
)
STRONG_WEATHER = (
    "الطقس", "weather", "forecast", "حالة الجو", "حاله الجو",
)

PLACE_TRIGGERS = (
    "فين", "أين", "اين", "مكان", "اماكن", "أماكن", "عنوان", "اقرب", "أقرب",
    "محطة", "محطات", "محلات", "معالم", "where", "nearest", "nearby",
    "find", "address", "location",
)

CATEGORIES = (
    ("محطة مترو", "metro station"), ("محطات المترو", "metro station"),
    ("محطات مترو", "metro station"), ("المترو", "metro station"),
    ("مترو", "metro station"), ("metro", "metro station"),
    ("محطة قطار", "railway station"), ("محطات القطار", "railway station"),
    ("محطة السكة", "railway station"), ("القطار", "railway station"),
    ("train station", "railway station"), ("railway", "railway station"),
    ("محطة اتوبيس", "bus station"), ("محطة أتوبيس", "bus station"),
    ("موقف", "bus station"), ("bus station", "bus station"),
    ("محطة بنزين", "fuel station"), ("بنزينة", "fuel station"),
    ("مطعم", "restaurant"), ("مطاعم", "restaurant"), ("restaurant", "restaurant"),
    ("كافيه", "cafe"), ("كافيهات", "cafe"), ("قهوة", "cafe"), ("cafe", "cafe"),
    ("صيدلية", "pharmacy"), ("صيدليات", "pharmacy"), ("pharmacy", "pharmacy"),
    ("مستشفى", "hospital"), ("مستشفيات", "hospital"), ("hospital", "hospital"),
    ("بنك", "bank"), ("بنوك", "bank"), ("bank", "bank"),
    ("مول", "shopping mall"), ("مركز تجاري", "shopping mall"),
    ("mall", "shopping mall"),
    ("سوبر ماركت", "supermarket"), ("سوبرماركت", "supermarket"),
    ("هايبر", "supermarket"), ("supermarket", "supermarket"),
    ("مسجد", "mosque"), ("جامع", "mosque"), ("mosque", "mosque"),
    ("كنيسة", "church"), ("church", "church"),
    ("فندق", "hotel"), ("فنادق", "hotel"), ("hotel", "hotel"),
    ("متحف", "museum"), ("متاحف", "museum"), ("museum", "museum"),
    ("حديقة", "park"), ("حدائق", "park"), ("park", "park"),
    ("مدرسة", "school"), ("مدارس", "school"), ("school", "school"),
    ("جامعة", "university"), ("جامعات", "university"), ("university", "university"),
    ("مطار", "airport"), ("airport", "airport"),
    ("معالم", "tourist attraction"), ("سياحية", "tourist attraction"),
    ("سياحي", "tourist attraction"), ("اماكن سياحة", "tourist attraction"),
    ("tourist", "tourist attraction"), ("landmark", "tourist attraction"),
    ("محلات", "shop"), ("محل", "shop"), ("shop", "shop"), ("store", "shop"),
)

TIME_WORDS = {
    "النهاردة", "النهارده", "دلوقتي", "دلوقت", "بكرة", "بكره", "غدا", "غدًا",
    "اليوم", "الآن", "حاليا", "حاليًا", "today", "tomorrow", "now", "tonight",
    "الأسبوع", "الاسبوع", "week", "كام", "ايه", "إيه", "؟", "?",
}

AREA_RE = re.compile(
    r"(?:\bفي\b|\bفى\b|\bب(?=[^\s]{3,})|\bعند\b|\bحوالين\b|\bحول\b|\bقرب\b|"
    r"\bin\b|\bat\b|\bnear\b|\baround\b|\bfor\b)\s*"
    r"([^\s؟?,،.!]+(?:\s+[^\s؟?,،.!]+){0,2})",
    re.IGNORECASE,
)

TOMORROW_WORDS = ("بكرة", "بكره", "غدا", "غدًا", "tomorrow")


def _clean(text):
    return re.sub(r"\s+", " ", str(text or "")).strip()


def _area(text):
    """المدينة/المنطقة من 'في القاهرة' أو 'in Paris' (من غير كلمات الوقت)."""
    for found in AREA_RE.finditer(text):
        words = [
            w for w in found.group(1).split()
            if w.lower() not in TIME_WORDS
        ]
        # نوقف عند أول كلمة وقت/سؤال
        kept = []
        for word in found.group(1).split():
            if word.lower() in TIME_WORDS:
                break
            kept.append(word)
        if kept:
            return " ".join(kept)
        if words:
            return " ".join(words)
    return None


def _has(text, words):
    low = text.lower()
    return any(w in low for w in words)


def wants_weather(text):
    if not _has(text, WEATHER_WORDS):
        return False
    return _has(text, STRONG_WEATHER) or _area(text) is not None


def _category(text):
    low = text.lower()
    best = None
    for word, english in CATEGORIES:
        if word in low and (best is None or len(word) > len(best[0])):
            best = (word, english)
    return best


def wants_places(text):
    """سؤال عن مكان: فيه نوع مكان (محطة/صيدلية/...) أو «فين + معلم»."""
    if wants_weather(text):
        return False
    low = text.lower()
    if _category(text) and _has(text, PLACE_TRIGGERS + ("في", "in ")):
        return True
    return bool(re.search(r"(^|\s)(فين|أين|اين)\s+\S{3,}|where is |where's ", low))


# ---------- الطقس ----------

WMO = {
    0: "سماء صافية ☀️", 1: "صافي غالبًا 🌤️", 2: "غيوم متفرقة ⛅",
    3: "غائم ☁️", 45: "ضباب 🌫️", 48: "ضباب كثيف 🌫️",
    51: "رذاذ خفيف 🌦️", 53: "رذاذ 🌦️", 55: "رذاذ كثيف 🌦️",
    61: "مطر خفيف 🌧️", 63: "مطر 🌧️", 65: "مطر غزير 🌧️",
    71: "ثلج خفيف 🌨️", 73: "ثلج 🌨️", 75: "ثلج كثيف 🌨️",
    80: "زخات مطر 🌦️", 81: "زخات مطر 🌧️", 82: "زخات مطر قوية ⛈️",
    95: "عاصفة رعدية ⛈️", 96: "عاصفة رعدية وبرد ⛈️", 99: "عاصفة رعدية قوية ⛈️",
}

DAYS_AR = ["الاتنين", "التلات", "الأربع", "الخميس", "الجمعة", "السبت", "الأحد"]


def _weather_text(code):
    return WMO.get(code, "حالة جو متغيرة")


def weather_answer(text, fetch):
    city = _area(text)
    if not city and not re.search("[\u0600-\u06FF]", text):
        return None  # سؤال إنجليزي من غير مدينة: يكمل على المعالجة العادية
    if not city:
        return (
            "عايزة أعرف الطقس في أنهي مدينة؟ 🌍\n"
            "اكتبي مثلًا: «الطقس في القاهرة» أو «درجة الحرارة في الإسكندرية»."
        )
    try:
        geo = fetch(
            "https://geocoding-api.open-meteo.com/v1/search",
            {"name": city, "count": 1, "language": "ar", "format": "json"},
        )
        results = geo.get("results") or []
        if not results:
            return (
                "ملقيتش مدينة اسمها «%s» 🤔\n"
                "جرّبي تكتبي اسم المدينة بشكل أوضح." % city
            )
        place = results[0]
        data = fetch(
            "https://api.open-meteo.com/v1/forecast",
            {
                "latitude": place["latitude"],
                "longitude": place["longitude"],
                "current": "temperature_2m,apparent_temperature,"
                           "relative_humidity_2m,wind_speed_10m,weather_code",
                "daily": "temperature_2m_max,temperature_2m_min,"
                         "precipitation_probability_max,weather_code",
                "timezone": "auto",
                "forecast_days": 4,
            },
        )
        now = data["current"]
        daily = data["daily"]
    except Exception:
        return (
            "معرفتش أجيب بيانات الطقس دلوقتي 😕\n"
            "ممكن يكون الإنترنت أو خدمة الأرصاد واقفة، جرّبي بعد شوية."
        )

    name = place.get("name", city)
    country = place.get("country")
    title = "%s، %s" % (name, country) if country else name

    lines = [
        "🌡️ **الطقس في %s**" % title,
        "",
        "دلوقتي: **%d°C**، %s" % (round(now["temperature_2m"]),
                                  _weather_text(now.get("weather_code"))),
        "الإحساس الفعلي: %d°C، الرطوبة %d%%، الرياح %d كم/س" % (
            round(now["apparent_temperature"]),
            round(now["relative_humidity_2m"]),
            round(now["wind_speed_10m"]),
        ),
        "",
        "**الأيام الجاية:**",
    ]
    tomorrow_first = any(w in text.lower() for w in TOMORROW_WORDS)
    shown = [1, 2] if tomorrow_first else [0, 1, 2, 3]
    for i in shown:
        if i >= len(daily["time"]):
            continue
        rain = daily.get("precipitation_probability_max", [None] * 9)[i]
        extra = " · احتمال مطر %d%%" % rain if rain is not None else ""
        label = "النهاردة" if i == 0 else ("بكرة" if i == 1 else daily["time"][i])
        lines.append(
            "• %s: %d° إلى %d°، %s%s" % (
                label,
                round(daily["temperature_2m_min"][i]),
                round(daily["temperature_2m_max"][i]),
                _weather_text(daily["weather_code"][i]),
                extra,
            )
        )
    lines += ["", "_المصدر: Open-Meteo (بيانات أرصاد مباشرة)_"]
    return "\n".join(lines)


# ---------- الأماكن ----------

def places_answer(text, fetch):
    category = _category(text)
    area = _area(text)

    if category:
        english = category[1]
        query = "%s in %s" % (english, area) if area else english
        if not area:
            return (
                "في أنهي مدينة أو منطقة بدوّر على %s؟ 📍\n"
                "اكتبي مثلًا: «%s في القاهرة»." % (category[0], category[0])
            )
    else:
        # معلم مشهور: «فين الأهرامات؟» / «where is the Eiffel Tower»
        stripped = re.sub(
            r"\b(فين|أين|اين|عنوان|مكان|where|is|the|find|address|of)\b",
            " ", text, flags=re.IGNORECASE,
        )
        query = _clean(re.sub(r"[؟?!.,،]", " ", stripped))
        if len(query) < 3:
            return None

    try:
        rows = fetch(
            "https://nominatim.openstreetmap.org/search",
            {
                "q": query, "format": "jsonv2", "limit": 5,
                "accept-language": "ar", "addressdetails": 0,
            },
        )
    except Exception:
        return (
            "معرفتش أوصل لخدمة الخرايط دلوقتي 😕\n"
            "جرّبي بعد شوية."
        )

    if not rows:
        return (
            "ملقيتش نتايج عن «%s» 🤔\n"
            "جرّبي تكتبي اسم المكان أو المنطقة بشكل تاني." % query
        )

    lines = ["📍 **نتايج البحث عن: %s**" % (
        "%s في %s" % (category[0], area) if category else query), ""]
    for row in rows[:5]:
        parts = [p.strip() for p in str(row.get("display_name", "")).split("،")]
        name = row.get("name") or (parts[0] if parts else "")
        where = "، ".join(parts[1:4]) if len(parts) > 1 else ""
        link = "https://www.openstreetmap.org/?mlat=%s&mlon=%s#map=17/%s/%s" % (
            row["lat"], row["lon"], row["lat"], row["lon"],
        )
        lines.append("• **%s**%s — [الخريطة](%s)" % (
            name, (" — " + where) if where else "", link))
    lines += [
        "",
        "_المصدر: OpenStreetMap. البيانات من متطوعين، فتأكدي من المواعيد "
        "والعنوان قبل ما تروحي._",
    ]
    return "\n".join(lines)


# ---------- الواجهة ----------

def answer(question, fetch=http_get_json):
    """رد جاهز لسؤال طقس أو أماكن، أو None لو السؤال مش من النوع ده."""
    text = _clean(question)
    if not text:
        return None
    if wants_weather(text):
        return weather_answer(text, fetch)
    if wants_places(text):
        return places_answer(text, fetch)
    return None
