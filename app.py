import os
import streamlit as st
import sys
import html
import base64
import inspect
from pathlib import Path

# =====================================================
# 1. PROJECT PATHS
# =====================================================

BASE_DIR = Path(__file__).resolve().parent
BACKEND_DIR = BASE_DIR / "backend"
ASSETS_DIR = BASE_DIR / "assets"

LOGO_PATH = ASSETS_DIR / "ron_logo.jpg"
BLUE_BG_PATH = ASSETS_DIR / "ron_blue_bg.jpg"

sys.path.insert(0, str(BACKEND_DIR))

from education.education_assistant import EducationAssistant
from education.media import (
    Attachment, MAX_FILES, classify, too_big, wants_draw, thumbnail
)
from core.mistral_engine import AIError
from education.explainer import subject_info
from core.chat_store import ChatStore
from core.accounts import (
    auth_enabled, get_accounts, sidebar_login, log_out,
    SupabaseChatStore, BrowserChatStore, guest_restore, guest_sync
)
from core import pwa
from core import notes as notes_page
from education import quiz as quiz_mode
from education.explainer import question_words

# =====================================================
# 2. PAGE CONFIGURATION
# =====================================================

st.set_page_config(
    page_title="RUNE AI",
    page_icon=pwa.page_icon(LOGO_PATH),
    layout="wide",
    initial_sidebar_state="auto"
)

# =====================================================
# 2.5 LOGIN (اختياري: الزائر بيستخدم الموقع عادي وشاتاته ليه بس)
# =====================================================

pwa.inject_icons(st, LOGO_PATH)  # أيقونة الشاشة الرئيسية على الموبايل

ACCOUNTS = get_accounts(st) if auth_enabled() else None

# =====================================================
# 3. SESSION STATE
# =====================================================

if "assistant" not in st.session_state:
    st.session_state.assistant = EducationAssistant()

# تاريخ الشاتات محفوظ في ملف جنب app.py (فاضل بعد إعادة التشغيل)
_store = st.session_state.get("store")
if ACCOUNTS is not None:
    # داخل بحساب: الشاتات من حسابه (لو كان زائر قبل كده بنبدّل)
    if not isinstance(_store, SupabaseChatStore):
        st.session_state.store = SupabaseChatStore(
            ACCOUNTS, Path(__file__).parent / "chat_history"
        )
        st.session_state.chat_id = None
elif _store is None:
    if auth_enabled():
        # زائر على السايت: شاتات محفوظة في متصفحه هو بس (محدش غيره يشوفها)
        st.session_state.store = BrowserChatStore()
    else:
        # تشغيل على جهازك: حفظ في ملف محلي
        st.session_state.store = ChatStore(Path(__file__).parent / "chat_history")

if ACCOUNTS is None and auth_enabled():
    guest_restore(st, st.session_state.store)

# الشات المفتوح دلوقتي (None = شات جديد لسه فاضي)
if "chat_id" not in st.session_state:
    st.session_state.chat_id = None

# الصفحة المختارة: الدردشة في الأول، أو مادة
if "subject" not in st.session_state:
    st.session_state.subject = "general"


def new_chat():
    st.session_state.chat_id = None


def open_chat(cid):
    st.session_state.chat_id = cid
    st.session_state.subject = st.session_state.store.subject(cid)
    st.session_state.section = (
        AI_SECTION if st.session_state.subject == "general" else EDU_SECTION
    )


def delete_chat(cid):
    st.session_state.store.delete(cid)
    if st.session_state.chat_id == cid:
        st.session_state.chat_id = None


# الامتحان (Quiz) متقفل لحد ما المنهج يخلص: غيّري False لـ True أو
# حطي RUNE_QUIZ=1 في Secrets عشان يرجع.
QUIZ_ENABLED = os.environ.get("RUNE_QUIZ", "0") == "1"

AI_SECTION = "🤖 RUNE AI"
EDU_SECTION = "🎓 RUNE EDUCATION"


def change_section():
    st.session_state.pop("quiz", None)
    st.session_state.pop("notes_open", None)
    st.session_state.chat_id = None
    if st.session_state.section == AI_SECTION:
        st.session_state.last_subject = st.session_state.subject
        st.session_state.subject = "general"
    else:
        st.session_state.subject = st.session_state.get("last_subject") or ""


def change_subject():
    st.session_state.pop("quiz", None)
    st.session_state.pop("notes_open", None)
    # تغيير المادة يفتح شات جديد للمادة دي
    st.session_state.chat_id = None

if "section" not in st.session_state:
    st.session_state.section = (
        AI_SECTION if st.session_state.subject == "general" else EDU_SECTION
    )

# كل قسم له مود أساسي: RUNE AI أزرق، وRUNE EDUCATION دارك
if "themes" not in st.session_state:
    st.session_state.themes = {
        AI_SECTION: "Blue Mode", EDU_SECTION: "Dark Mode"
    }

if st.session_state.themes.get(st.session_state.section) not in [
    "Dark Mode", "Light Mode", "Blue Mode"
]:
    st.session_state.themes[st.session_state.section] = "Blue Mode"

st.session_state.theme = st.session_state.themes[st.session_state.section]

# =====================================================
# 4. THEMES
# =====================================================

THEMES = {
    "Dark Mode": {
        "bg": "#050B18",
        "sidebar": "#081326",
        "surface": "#0D1B32",
        "user": "#124B82",
        "assistant": "#10213B",
        "text": "#F0F6FF",
        "muted": "#AFC5E5",
        "accent": "#399EFF",
        "border": "#174B83",
        "input": "#09172D"
    },

    "Blue Mode": {
        "bg": "#041033",
        "sidebar": "rgba(4, 16, 51, 0.88)",
        "surface": "rgba(8, 26, 72, 0.85)",
        "user": "rgba(20, 90, 190, 0.85)",
        "assistant": "rgba(6, 24, 66, 0.82)",
        "text": "#EAF3FF",
        "muted": "#9CC0F0",
        "accent": "#3D9BFF",
        "border": "#1B55A8",
        "input": "rgba(5, 20, 58, 0.92)"
    },

    "Light Mode": {
        "bg": "#EDF4FC",
        "sidebar": "#DCE9F8",
        "surface": "#FFFFFF",
        "user": "#D5E9FF",
        "assistant": "#FFFFFF",
        "text": "#142B49",
        "muted": "#536D8D",
        "accent": "#176FC1",
        "border": "#A9C9EB",
        "input": "#FFFFFF"
    }
}

colors = THEMES[st.session_state.theme]

# =====================================================
# 5. LOAD LOGO
# =====================================================

def load_image(path):
    if path.exists():
        with open(path, "rb") as image_file:
            return base64.b64encode(
                image_file.read()
            ).decode("utf-8")
    return ""

logo_base64 = load_image(LOGO_PATH)
blue_bg_base64 = load_image(BLUE_BG_PATH)

# =====================================================
# 6. SIDEBAR
# =====================================================

with st.sidebar:
    if logo_base64:
        st.markdown(
            f"""
            <div class="sidebar-logo">
                <img src="data:image/jpeg;base64,{logo_base64}">
            </div>
            """,
            unsafe_allow_html=True
        )
    else:
        st.markdown("## 🤖 RUNE")

    st.markdown(
        """
        <div class="brand-title">RUNE AI</div>
        <div class="brand-subtitle">
            Your intelligent learning companion
        </div>
        <div class="sidebar-divider">✦</div>
        """,
        unsafe_allow_html=True
    )

    st.markdown("### 🎨 Appearance")

    col1, col2, col3 = st.columns(3)

    with col1:
        if st.button(
            "🌙",
            key="dark_theme",
            help="Dark Mode",
            use_container_width=True
        ):
            st.session_state.themes[st.session_state.section] = "Dark Mode"
            st.rerun()

    with col2:
        if st.button(
            "☀️",
            key="light_theme",
            help="Light Mode",
            use_container_width=True
        ):
            st.session_state.themes[st.session_state.section] = "Light Mode"
            st.rerun()

    with col3:
        if st.button(
            "💙",
            key="blue_theme",
            help="Blue Mode",
            use_container_width=True
        ):
            st.session_state.themes[st.session_state.section] = "Blue Mode"
            st.rerun()

    st.caption("Selected: " + st.session_state.theme)

    st.markdown(
        '<div class="section-line">✦</div>',
        unsafe_allow_html=True
    )

    st.button(
        "＋ New chat",
        key="new_chat",
        use_container_width=True,
        on_click=new_chat
    )

    history = st.session_state.store.listing()

    if history:
        st.markdown("### 💬 Chats")

        for cid, title, chat_subject in history[:30]:
            left, right = st.columns([5, 1])
            active = cid == st.session_state.chat_id

            left.button(
                ("● " if active else "") + title,
                key=f"open_{cid}",
                use_container_width=True,
                help=" ".join(subject_info(chat_subject)[:2]),
                on_click=open_chat,
                args=(cid,)
            )
            right.button(
                "🗑",
                key=f"del_{cid}",
                help="Delete this chat",
                on_click=delete_chat,
                args=(cid,)
            )

        st.markdown(
            '<div class="section-line">✦</div>',
            unsafe_allow_html=True
        )

    if "section" not in st.session_state:
        st.session_state.section = (
            AI_SECTION if st.session_state.subject == "general"
            else EDU_SECTION
        )

    st.markdown("### 🧭 Choose")
    st.radio(
        "Choose a section",
        [AI_SECTION, EDU_SECTION],
        key="section",
        on_change=change_section,
        label_visibility="collapsed"
    )

    if st.session_state.section == EDU_SECTION:

        subjects = st.session_state.assistant.explainer.menu()

        if st.session_state.subject not in subjects:
            st.session_state.subject = subjects[0]

        st.radio(
            "Choose your subject",
            subjects,
            key="subject",
            on_change=change_subject,
            format_func=lambda s: " ".join(subject_info(s)[:2])
        )

        # الكويز تحت المواد على طول (مقفول دلوقتي لحد آخر السنة)
        if QUIZ_ENABLED and st.button(
            "🎯 Quiz",
            key="start_quiz",
            use_container_width=True
        ):
            st.session_state.pop("notes_open", None)
            st.session_state.quiz = {
                "subject": st.session_state.subject, "setup": True
            }
            st.rerun()

    else:
        st.session_state.subject = "general"

    st.markdown(
        '<div class="section-line">✦</div>',
        unsafe_allow_html=True
    )

    st.markdown("### ⚙️ System")

    # AI لو المفتاح موجود، وDEMO لو مش موجود
    mode = "AI" if st.session_state.assistant.tutor else "DEMO"

    st.markdown(
        f"""
        <div class="system-status">
            <span class="online-dot"></span>
            Mode: {mode}
        </div>
        """,
        unsafe_allow_html=True
    )

    if st.button(
        "📝 NOTES",
        key="open_notes",
        use_container_width=True
    ):
        st.session_state.pop("quiz", None)
        st.session_state.notes_open = True
        st.rerun()

    if st.button(
        "🗑️ Clear Conversation",
        key="clear_conversation",
        use_container_width=True
    ):
        # يمسح الشات المفتوح بس
        if st.session_state.chat_id:
            st.session_state.store.delete(st.session_state.chat_id)
        st.session_state.chat_id = None
        st.session_state.assistant.clear_history()
        st.rerun()

    # الحساب (اختياري) في آخر الـ sidebar تحت المواد
    if ACCOUNTS is not None:
        st.markdown(
            '<div class="section-line">✦</div>',
            unsafe_allow_html=True
        )
        st.caption("👤 " + str(ACCOUNTS.email))
        if st.button("Sign out", key="sign_out", use_container_width=True):
            log_out(st, ACCOUNTS)
            st.rerun()
    elif auth_enabled():
        st.markdown(
            '<div class="section-line">✦</div>',
            unsafe_allow_html=True
        )
        sidebar_login(st, st.session_state.accounts)

# =====================================================
# 7. CUSTOM CSS
# =====================================================

# Blue Mode: صورة RUNE كخلفية للشات (مع طبقة غامقة خفيفة عشان الكلام يتقري)
BLUE_BG_CSS = ""
if st.session_state.theme == "Blue Mode" and blue_bg_base64:
    BLUE_BG_CSS = (
        "background-image: linear-gradient(rgba(3,10,35,0.35), rgba(3,10,35,0.35)), "
        f"url('data:image/jpeg;base64,{blue_bg_base64}');"
        "background-size: cover; background-position: center; "
        "background-attachment: fixed; background-repeat: no-repeat;"
    )
    # على الموبايل والتابلت الصورة بتتحرك ناحية الشخصية (يمين) عشان ما تتقصش
    BLUE_BG_CSS_MOBILE = (
        "@media (max-width: 1024px) { .stApp { background-position: 68% center !important; } }"
        "@media (max-width: 640px) { .stApp { background-position: 70% 30% !important; "
        "background-size: auto 100vh !important; background-attachment: scroll !important; "
        "background-color: #041033 !important; } }"
    )
else:
    BLUE_BG_CSS_MOBILE = ""

st.markdown(
    f"""
    <style>

    :root {{
        --bg: {colors["bg"]};
        --sidebar: {colors["sidebar"]};
        --surface: {colors["surface"]};
        --user: {colors["user"]};
        --assistant: {colors["assistant"]};
        --text: {colors["text"]};
        --muted: {colors["muted"]};
        --accent: {colors["accent"]};
        --border: {colors["border"]};
        --input: {colors["input"]};
    }}

    {BLUE_BG_CSS_MOBILE}

    .stApp {{
        background: var(--bg);
        color: var(--text);
        {BLUE_BG_CSS}
    }}

    section.main {{
        background: {"transparent" if BLUE_BG_CSS else "var(--bg)"};
    }}

    .main .block-container {{
        max-width: 100%;
        padding: 1rem 1.5rem 5rem 1.5rem;
    }}

    /* ATTACHMENTS */

    .msg-img {{
        display: block;
        max-width: 100%;
        max-height: 320px;
        border-radius: 12px;
        margin: 6px 0;
    }}

    .file-chip {{
        display: inline-block;
        background: rgba(120, 170, 255, 0.15);
        border: 1px solid var(--border);
        border-radius: 999px;
        padding: 3px 12px;
        margin: 3px 4px 3px 0;
        font-size: 0.85rem;
    }}

    /* SIDEBAR */

    [data-testid="stSidebar"] {{
        background: var(--sidebar);
        border-right: 1px solid var(--border);
    }}

    [data-testid="stSidebar"] * {{
        color: var(--text);
    }}

    .sidebar-logo {{
        text-align: center;
        margin: 8px auto;
    }}

    .sidebar-logo img {{
        width: 190px;
        max-width: 100%;
        border-radius: 50%;
        filter: drop-shadow(0 0 10px var(--accent));
    }}

    .brand-title {{
        text-align: center;
        font-size: 21px;
        font-weight: 800;
        margin-top: 8px;
        color: var(--text);
    }}

    .brand-subtitle {{
        text-align: center;
        font-size: 13px;
        color: var(--muted);
        margin-top: 5px;
    }}

    .sidebar-divider {{
        text-align: center;
        color: var(--accent);
        font-size: 22px;
        border-top: 1px solid var(--border);
        margin: 18px 0;
        padding-top: 8px;
    }}

    .section-line {{
        text-align: center;
        color: var(--accent);
        border-top: 1px solid var(--border);
        margin: 16px 0;
        padding-top: 6px;
    }}

    .subject-item {{
        color: var(--muted);
        padding: 4px 8px;
        font-size: 15px;
    }}

    .system-status {{
        background: var(--surface);
        border: 1px solid var(--border);
        border-radius: 12px;
        padding: 12px;
    }}

    .online-dot {{
        display: inline-block;
        width: 11px;
        height: 11px;
        border-radius: 50%;
        background: #16E99A;
        margin-right: 9px;
        box-shadow: 0 0 10px #16E99A;
    }}

    /* THEME BUTTONS */

    .stButton button {{
        background: var(--surface) !important;
        color: var(--text) !important;
        border: 1px solid var(--border) !important;
        border-radius: 12px !important;
        min-height: 42px;
        transition: 0.2s;
    }}

    .stButton button:hover {{
        border-color: var(--accent) !important;
        box-shadow: 0 0 10px var(--accent);
    }}

    /* TOP BAR */

    .top-bar {{
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 12px;
        background: var(--surface);
        border: 1px solid var(--border);
        border-radius: 16px;
        padding: 16px 22px;
        margin-bottom: 24px;
        box-shadow: 0 0 12px rgba(0, 110, 255, 0.12);
    }}

    .top-brand {{
        font-size: 21px;
        font-weight: 800;
        color: var(--text);
    }}

    .top-tagline {{
        font-size: 14px;
        color: var(--muted);
    }}

    /* WELCOME */

    .welcome-title {{
        text-align: center;
        font-size: 28px;
        font-weight: 800;
        color: var(--accent);
        margin-top: 65px;
    }}

    .welcome-subtitle {{
        text-align: center;
        color: var(--muted);
        margin-bottom: 35px;
    }}

    /* CHAT */

    .chat-area {{
        min-height: 52vh;
        padding: 12px 5px;
    }}

    .chat-row {{
        display: flex;
        width: 100%;
        align-items: flex-end;
        gap: 12px;
        margin: 22px 0;
    }}

    .user-row {{
        justify-content: flex-end;
    }}

    .ai-row {{
        justify-content: flex-start;
    }}

    .chat-bubble {{
        max-width: 75%;
        padding: 14px 18px;
        border-radius: 18px;
        color: var(--text);
        font-size: 15px;
        line-height: 1.8;
        overflow-wrap: anywhere;
        border: 1px solid var(--border);
        box-shadow: 0 3px 12px rgba(0,0,0,0.12);
    }}

    .user-bubble {{
        background: var(--user);
        border-bottom-right-radius: 5px;
    }}

    .ai-bubble {{
        background: var(--assistant);
        border-bottom-left-radius: 5px;
    }}

    .message-name {{
        font-size: 13px;
        font-weight: bold;
        color: var(--accent);
        margin-bottom: 6px;
    }}

    .ron-avatar {{
        width: 55px;
        height: 55px;
        border-radius: 50%;
        object-fit: cover;
        border: 2px solid var(--accent);
        box-shadow: 0 0 10px var(--accent);
        flex-shrink: 0;
    }}

    /* CHAT INPUT */

    [data-testid="stChatInput"] {{
        background: rgba(120, 140, 170, 0.10) !important;
        -webkit-backdrop-filter: blur(6px);
        backdrop-filter: blur(6px);
        border: 1px solid var(--border);
        border-radius: 17px;
        box-shadow: 0 0 12px rgba(0, 110, 255, 0.15);
    }}

    [data-testid="stChatInput"] > div,
    [data-testid="stChatInput"] div[data-baseweb],
    [data-testid="stChatInput"] div[data-baseweb] > div {{
        background: transparent !important;
    }}

    [data-testid="stBottom"],
    [data-testid="stBottom"] > div,
    [data-testid="stBottomBlockContainer"] {{
        background: transparent !important;
    }}

    [data-testid="stChatInput"] textarea {{
        color: var(--text) !important;
        -webkit-text-fill-color: var(--text) !important;
        background: transparent !important;
    }}

    [data-testid="stChatInput"] textarea::placeholder {{
        color: var(--muted) !important;
        opacity: 1;
    }}

    [data-testid="stChatInput"] button {{
        color: var(--accent) !important;
    }}

    header[data-testid="stHeader"] {{
        background: transparent;
    }}

    /* FORMS: خطوط واضحة في كل المودات (مدخلات، أزرار الفورم، تابات، قوايم) */

    [data-testid="stWidgetLabel"] p,
    [data-testid="stWidgetLabel"] label,
    .stRadio label p,
    .stCheckbox label p,
    .stTextInput label p,
    .stTextArea label p,
    .stSelectbox label p,
    .stMultiSelect label p,
    .stSlider label p {{
        color: var(--text) !important;
    }}

    .stTextInput [data-baseweb="input"],
    .stTextInput [data-baseweb="base-input"],
    .stTextInput [data-testid="stTextInputRootElement"],
    .stTextArea [data-baseweb="textarea"],
    .stTextArea [data-baseweb="base-input"],
    .stNumberInput [data-baseweb="input"],
    .stNumberInput [data-baseweb="base-input"],
    .stSelectbox [data-baseweb="select"] > div,
    .stMultiSelect [data-baseweb="select"] > div {{
        background: var(--input) !important;
        border-color: var(--border) !important;
    }}

    .stTextInput input,
    .stTextArea textarea,
    .stNumberInput input,
    .stSelectbox input,
    .stMultiSelect input {{
        color: var(--text) !important;
        -webkit-text-fill-color: var(--text) !important;
        caret-color: var(--accent) !important;
        background: transparent !important;
    }}

    .stTextInput input::placeholder,
    .stTextArea textarea::placeholder,
    .stNumberInput input::placeholder {{
        color: var(--muted) !important;
        -webkit-text-fill-color: var(--muted) !important;
        opacity: 1;
    }}

    .stTextInput button,
    .stTextInput button svg,
    .stSelectbox svg,
    .stMultiSelect svg {{
        color: var(--text) !important;
        fill: var(--text) !important;
    }}

    .stSelectbox [data-baseweb="select"] *,
    .stMultiSelect [data-baseweb="select"] span {{
        color: var(--text) !important;
        -webkit-text-fill-color: var(--text) !important;
    }}

    [data-baseweb="popover"] ul,
    [data-baseweb="popover"] li,
    [data-baseweb="popover"] [role="listbox"],
    [data-baseweb="popover"] [role="option"] {{
        background: var(--bg) !important;
        color: var(--text) !important;
    }}

    [data-testid="stFormSubmitButton"] button,
    [data-testid="stBaseButton-secondaryFormSubmit"],
    [data-testid="stBaseButton-secondary"],
    [data-testid="stDownloadButton"] button {{
        background: var(--surface) !important;
        color: var(--text) !important;
        -webkit-text-fill-color: var(--text) !important;
        border: 1px solid var(--border) !important;
        border-radius: 12px !important;
    }}

    [data-testid="stFormSubmitButton"] button p,
    [data-testid="stBaseButton-secondaryFormSubmit"] p,
    [data-testid="stBaseButton-secondary"] p,
    .stButton button p {{
        color: var(--text) !important;
    }}

    [data-testid="stFormSubmitButton"] button:hover {{
        border-color: var(--accent) !important;
        box-shadow: 0 0 10px var(--accent);
    }}

    [data-testid="stForm"] {{
        border-color: var(--border) !important;
    }}

    button[data-baseweb="tab"],
    button[data-baseweb="tab"] p {{
        color: var(--muted) !important;
    }}

    button[data-baseweb="tab"][aria-selected="true"],
    button[data-baseweb="tab"][aria-selected="true"] p {{
        color: var(--text) !important;
    }}

    [data-testid="stExpander"] summary,
    [data-testid="stExpander"] summary p,
    [data-testid="stExpander"] summary span {{
        color: var(--text) !important;
    }}

    [data-testid="stCaptionContainer"],
    [data-testid="stCaptionContainer"] p {{
        color: var(--muted) !important;
    }}

    [data-testid="stAlert"] p,
    [data-testid="stAlert"] div {{
        color: inherit;
    }}

    /* TABLET */

    @media (max-width: 1024px) {{

        .main .block-container {{
            padding-left: 1rem;
            padding-right: 1rem;
        }}

        .chat-bubble {{
            max-width: 85%;
        }}

        .sidebar-logo img {{
            width: 150px;
        }}
    }}

    /* MOBILE */

    @media (max-width: 640px) {{

        .main .block-container {{
            padding: 0.6rem 0.7rem 4.5rem 0.7rem;
        }}

        .top-bar {{
            padding: 12px;
            border-radius: 12px;
            flex-direction: column;
            align-items: flex-start;
            gap: 4px;
            margin-bottom: 15px;
        }}

        .top-brand {{
            font-size: 17px;
        }}

        .top-tagline {{
            font-size: 11px;
        }}

        .welcome-title {{
            font-size: 22px;
            margin-top: 35px;
        }}

        .welcome-subtitle {{
            font-size: 13px;
        }}

        .chat-area {{
            min-height: 55vh;
            padding: 5px 0;
        }}

        .chat-row {{
            gap: 7px;
            margin: 16px 0;
        }}

        .chat-bubble {{
            max-width: 88%;
            padding: 11px 13px;
            font-size: 14px;
            line-height: 1.7;
        }}

        .ron-avatar {{
            width: 37px;
            height: 37px;
        }}

        .message-name {{
            font-size: 12px;
        }}

        [data-testid="stChatInput"] {{
            border-radius: 13px;
        }}
    }}

    /* كل الشاشات */

    .chat-bubble {{
        overflow-wrap: anywhere;
        word-break: break-word;
        unicode-bidi: plaintext;
        text-align: start;
    }}

    [data-testid="stSidebar"] .stButton button {{
        text-align: start;
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
    }}

    img {{
        max-width: 100%;
    }}

    @media (max-width: 1024px) {{
        [data-testid="stSidebar"] {{
            min-width: 260px;
        }}
    }}

    @media (max-width: 640px) {{
        [data-testid="stSidebar"] {{
            min-width: 82vw;
            max-width: 88vw;
        }}

        [data-testid="stSidebar"] .stButton button {{
            min-height: 44px;
        }}

        [data-testid="stChatInput"] textarea {{
            font-size: 16px;
        }}
    }}

    </style>
    """,
    unsafe_allow_html=True
)

# =====================================================
# 8. TOP HEADER
# =====================================================

_top_brand = "RUNE AI" if st.session_state.subject == "general" else "RUNE EDUCATION"

st.markdown(
    f"""
    <div class="top-bar">
        <div class="top-brand">
            ✦ {_top_brand}
        </div>
        <div class="top-tagline">
            ✦ &nbsp; Learn &nbsp; • &nbsp; Explore &nbsp; • &nbsp; Grow
        </div>
    </div>
    """,
    unsafe_allow_html=True
)

# =====================================================
# 8.4 NOTES (دفتر رسم وكتابة، بيحل مكان الشات لحد ما الطالبة ترجع)
# =====================================================

if st.session_state.get("notes_open"):
    st.markdown("### 📝 NOTES")
    notes_page.render(st, colors)
    if st.button("⬅️ Back to chat", key="notes_exit"):
        st.session_state.pop("notes_open", None)
        st.rerun()
    st.stop()

# =====================================================
# 8.5 EXAM (بيحل مكان الشات لحد ما الطالبة تخرج منه)
# =====================================================

_quiz = st.session_state.get("quiz")

if _quiz is not None:

    _cards = st.session_state.assistant.explainer.exam_cards
    _subject = _quiz["subject"]
    _L = quiz_mode.labels(_subject)
    _tutor = st.session_state.assistant.tutor
    _engine = _tutor.engine if _tutor is not None else None
    _seen = st.session_state.setdefault("quiz_seen", {}).setdefault(
        _subject, set()
    )

    def _box(text):
        st.markdown(
            '<div class="chat-bubble ai-bubble">'
            + html.escape(str(text)).replace("\n", "<br>")
            + "</div>",
            unsafe_allow_html=True
        )

    def _begin(size, kinds):
        new = quiz_mode.start(
            _cards, _subject, size, kinds, _seen, words=question_words
        )
        new["uid"] = st.session_state.get("quiz_uid", 0) + 1
        st.session_state.quiz_uid = new["uid"]
        st.session_state.quiz = new

    st.markdown(
        "### 🎯 " + _L["title"] + " — "
        + " ".join(subject_info(_subject)[:2])
    )

    if _quiz.get("setup"):
        _kinds_all = quiz_mode.available_kinds(_cards, _subject)
        if not _kinds_all:
            st.info(_L["empty"])
        else:
            _kinds = st.multiselect(
                _L["types"],
                _kinds_all,
                default=_kinds_all,
                format_func=lambda k: _L[k],
                key="quiz_kinds"
            ) or _kinds_all
            _most = quiz_mode.max_size(_cards, _subject, _kinds)
            if _most > quiz_mode.MIN_SIZE:
                _size = st.slider(
                    _L["count"], quiz_mode.MIN_SIZE, _most,
                    min(10, _most), key="quiz_size"
                )
            else:
                _size = _most
            if st.button(_L["start"], key="quiz_start"):
                _begin(_size, _kinds)
                st.rerun()

    elif not _quiz["items"]:
        st.info(_L["empty"])

    elif quiz_mode.finished(_quiz):
        _count = len(_quiz["items"])
        _score = quiz_mode.total(_quiz)
        st.success(f"{_L['score']}: {_score} {_L['of']} {_count}")
        st.write(quiz_mode.verdict(_score, _count, _subject))
        with st.expander(_L["review"]):
            for _n, _r in enumerate(_quiz["results"], 1):
                _box(
                    f"{_n}. {_r['question']}\n\n"
                    f"{_L['yours']}: {_r['yours'] or '—'}\n"
                    f"{_L['model']}: {_r['model']}\n"
                    f"{_L['grade']}: {round(_r['score'] * 10, 1)} / 10"
                )
        if st.button(_L["again"], key="quiz_again"):
            _begin(_quiz["size"], _quiz["kinds"])
            st.rerun()

    else:
        _count = len(_quiz["items"])
        _item = _quiz["items"][_quiz["i"]]
        _card = _cards[_item["card"]]
        _uid = f"{_quiz['uid']}_{_quiz['i']}"
        st.progress(_quiz["i"] / _count)
        st.caption(_L["question"].format(i=_quiz["i"] + 1, n=_count))
        st.caption(_L[_item["kind"]])
        _qtext, _hint = quiz_mode.phrase(_card, _item["kind"])
        _box(_qtext)
        if _hint and _quiz["current"] is None:
            st.caption(_hint)

        if _quiz["current"] is None:
            if _item["kind"] == quiz_mode.MCQ:
                _pick = st.radio(
                    _L["choose"],
                    list(range(len(_item["options"]))),
                    index=None,
                    format_func=lambda k: _item["options"][k],
                    key=f"quiz_pick_{_uid}"
                )
                _answer = _pick
                _shown = (
                    _item["options"][_pick] if _pick is not None else ""
                )
            else:
                _answer = st.text_area(
                    _L["write"], key=f"quiz_text_{_uid}", height=160
                )
                _shown = _answer
            if st.button(_L["submit"], key="quiz_submit"):
                with st.spinner("..."):
                    _res = quiz_mode.grade(
                        _item, _card, _answer, _engine, question_words
                    )
                _res.update(
                    question=_qtext,
                    yours=_shown,
                    model=(
                        _item["options"][_item["correct"]]
                        if _item["kind"] == quiz_mode.MCQ
                        else _card["answer"]
                    )
                )
                _quiz["current"] = _res
                st.rerun()
        else:
            _res = _quiz["current"]
            if _item["kind"] == quiz_mode.MCQ:
                st.write(_L["correct"] if _res["score"] else _L["wrong"])
            else:
                st.write(
                    f"{_L['grade']}: {round(_res['score'] * 10, 1)} / 10"
                    + "  ·  "
                    + _L["ai_note" if _res["by"] == "ai" else "kw_note"]
                    if _res["by"] != "empty" else _L["empty_answer"]
                )
                if _res["note"]:
                    _box(_res["note"])
            _box(_L["model"] + ":\n" + _res["model"])
            _last = _quiz["i"] + 1 >= _count
            if st.button(
                _L["finish"] if _last else _L["next"], key="quiz_next"
            ):
                _quiz["results"].append(_res)
                _quiz["i"] += 1
                _quiz["current"] = None
                st.rerun()

    if st.button(_L["back"], key="quiz_exit"):
        st.session_state.pop("quiz", None)
        st.rerun()

    st.stop()

# =====================================================
# 9. CHAT DISPLAY
# =====================================================

subject = st.session_state.subject

store = st.session_state.store
chat_id = st.session_state.chat_id

if chat_id not in store.chats:
    chat_id = st.session_state.chat_id = None

messages = store.messages(chat_id) if chat_id else []

if subject == "general":
    subtitle = "Say hi to RON 👋 or choose a subject from the sidebar"
else:
    subtitle = html.escape("Subject: " + " ".join(subject_info(subject)[:2]))

if not messages:

    st.markdown(
        f"""
        <div class="welcome-title">
            Welcome to {"RUNE AI" if subject == "general" else "RUNE EDUCATION"}!
        </div>
        <div class="welcome-subtitle">
            {subtitle}
        </div>
        """,
        unsafe_allow_html=True
    )

else:

    st.markdown(
        f'<div class="welcome-subtitle">{subtitle}</div>',
        unsafe_allow_html=True
    )

def media_html(message):
    """صور مصغّرة وأسماء الملفات جوه الفقاعة."""
    parts = []
    for item in message.get("media", []):
        kind = item.get("kind")
        name = html.escape(str(item.get("name", "")))
        if kind == "image":
            key = "thumb_" + str(item.get("file"))
            if key not in st.session_state:
                try:
                    data = store.media_path(item["file"]).read_bytes()
                    st.session_state[key] = base64.b64encode(
                        thumbnail(data)
                    ).decode("ascii")
                except (OSError, AIError, KeyError):
                    st.session_state[key] = ""
            if st.session_state[key]:
                parts.append(
                    '<img class="msg-img" '
                    f'src="data:image/jpeg;base64,{st.session_state[key]}">'
                )
                continue
        icon = {"audio": "🎤", "video": "🎬", "image": "🖼️"}.get(kind, "📄")
        parts.append(f'<span class="file-chip">{icon} {name}</span>')
    return "".join(parts)


def media_players(message, index):
    """مشغّل الصوت والفيديو وزر تحميل الصور المولّدة."""
    for n, item in enumerate(message.get("media", [])):
        path = store.media_path(item.get("file", ""))
        kind = item.get("kind")
        if not path.exists():
            continue
        try:
            if kind == "audio" and hasattr(st, "audio"):
                st.audio(path.read_bytes())
            elif kind == "video" and hasattr(st, "video"):
                st.video(path.read_bytes())
            elif (
                kind == "image" and message["role"] == "assistant"
                and hasattr(st, "download_button")
            ):
                st.download_button(
                    "⬇️ Download image",
                    data=path.read_bytes(),
                    file_name=item.get("name") or "rune_image.jpg",
                    mime="image/jpeg",
                    key=f"dl_{chat_id}_{index}_{n}"
                )
        except Exception:
            pass


for index, message in enumerate(messages):

    content = html.escape(message["content"])
    content = content.replace("\n", "<br>")
    attached = media_html(message)

    if message["role"] == "user":

        st.markdown(
            f"""
            <div class="chat-row user-row">
                <div class="chat-bubble user-bubble">
                    <div class="message-name">You</div>
                    {content}{attached}
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )
        media_players(message, index)

    else:

        avatar = ""

        if logo_base64:
            # صورة RON في سطر واحد، من غير أسطر فاضية
            avatar = (
                '<img class="ron-avatar" '
                f'src="data:image/jpeg;base64,{logo_base64}">'
            )

        st.markdown(
            f"""
            <div class="chat-row ai-row">{avatar}
                <div class="chat-bubble ai-bubble">
                    <div class="message-name">RON</div>
                    {content}{attached}
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )
        media_players(message, index)

# =====================================================
# 10. CHAT INPUT
# =====================================================

# دعم المرفقات: النسخ الجديدة من Streamlit فيها زرار 📎 جوه خانة الكتابة،
# والنسخ القديمة بنديها قائمة "Attach" فوق الخانة.
_params = inspect.signature(st.chat_input).parameters
NATIVE_FILES = "accept_file" in _params

if "attach_n" not in st.session_state:
    st.session_state.attach_n = 0

extra_files = []

if NATIVE_FILES:
    _options = {"accept_file": "multiple"}
    if "accept_audio" in _params:
        _options["accept_audio"] = True
    entry = st.chat_input("✦  Message RON...", **_options)
    if entry is None or isinstance(entry, str):
        prompt, files = entry, []
    else:
        prompt = (getattr(entry, "text", None) or "").strip()
        files = list(getattr(entry, "files", None) or [])
        _voice = getattr(entry, "audio", None)
        if _voice is not None:
            files.append(_voice)
else:
    with st.expander("📎 Attach photos, files, video or voice"):
        st.caption("Pick your files, then type a message and press Enter.")
        picked = st.file_uploader(
            "Files",
            accept_multiple_files=True,
            key=f"attach_files_{st.session_state.attach_n}",
            label_visibility="collapsed"
        )
        extra_files = list(picked or [])
        if hasattr(st, "audio_input"):
            voice = st.audio_input(
                "🎤 Record a voice message",
                key=f"attach_voice_{st.session_state.attach_n}"
            )
            if voice is not None:
                extra_files.append(voice)
    prompt = st.chat_input("✦  Message RON...")
    files = extra_files

if prompt or files:

    prompt = prompt or ""

    if chat_id is None:
        chat_id = st.session_state.chat_id = store.create(subject)

    # ذاكرة RON تبقى بتاعة الشات ده بس
    tutor = st.session_state.assistant.tutor
    if tutor is not None:
        tutor.history[subject] = [
            {"role": m["role"], "content": m["content"]}
            for m in store.messages(chat_id)[-6:]
            if m["content"]
        ]

    # نحفظ المرفقات على الجهاز ونجهزها
    saved, attachments, skipped = [], [], []

    for upload in files[:MAX_FILES]:
        name = getattr(upload, "name", None) or "voice.wav"
        data = upload.getvalue()
        kind = classify(name, getattr(upload, "type", "") or "")
        if too_big(kind, len(data)):
            skipped.append(name)
            continue
        file_id = store.save_media(name, data)
        if file_id:
            saved.append({"kind": kind, "name": name, "file": file_id})
            attachments.append(Attachment(name, data, getattr(upload, "type", "") or ""))

    if len(files) > MAX_FILES:
        skipped.extend(["(more than %d files)" % MAX_FILES])

    store.add(chat_id, "user", prompt, media=saved)

    assistant = st.session_state.assistant
    generated = []

    if attachments or (
        wants_draw(prompt) and assistant.media_ready()
    ):
        from education.chat import danger_reply

        danger = danger_reply(prompt) if prompt else None

        if danger:
            response = danger
        else:
            try:
                with st.spinner("RON is working on it..."):
                    result = assistant.handle_media(
                        prompt, attachments, subject
                    )
                response = result.text
                for data, name in result.images:
                    file_id = store.save_media(name, data)
                    if file_id:
                        generated.append(
                            {"kind": "image", "name": name, "file": file_id}
                        )
            except AIError as error:
                response = f"مقدرتش أعالج الطلب ده: {error}"
    else:
        response = assistant.process_question(prompt, subject)

    if skipped:
        response += (
            "\n\n(المرفقات دي اتجاهلت لأنها كبيرة أو كتير: "
            + "، ".join(skipped) + ")"
        )

    store.add(chat_id, "assistant", response, media=generated)

    st.session_state.attach_n += 1  # يفضّي خانة المرفقات

    st.rerun()

# =====================================================
# 11. LOGO CHECK
# =====================================================

if not logo_base64:
    st.sidebar.warning(
        "Missing image file: ron_logo.jpg"
    )

# حفظ شاتات الزائر في متصفحه (لو مش داخل بحساب)
if ACCOUNTS is None and auth_enabled():
    guest_sync(st, st.session_state.store)
