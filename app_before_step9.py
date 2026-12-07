import streamlit as st
import sys
import html
import base64
from pathlib import Path

# =====================================================
# 1. PROJECT PATHS
# =====================================================

BASE_DIR = Path(__file__).resolve().parent
BACKEND_DIR = BASE_DIR / "backend"
ASSETS_DIR = BASE_DIR / "assets"

LOGO_PATH = ASSETS_DIR / "ron_logo.jpg"

sys.path.insert(0, str(BACKEND_DIR))

from education.education_assistant import EducationAssistant

# =====================================================
# 2. PAGE CONFIGURATION
# =====================================================

st.set_page_config(
    page_title="RUNE EDUCATION",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="auto"
)

# =====================================================
# 3. SESSION STATE
# =====================================================

if "assistant" not in st.session_state:
    st.session_state.assistant = EducationAssistant()

if "messages" not in st.session_state:
    st.session_state.messages = []

if "theme" not in st.session_state:
    st.session_state.theme = "Dark Mode"

# Remove old Blue Mode selection if it exists
if st.session_state.theme not in ["Dark Mode", "Light Mode"]:
    st.session_state.theme = "Dark Mode"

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
        <div class="brand-title">RUNE EDUCATION</div>
        <div class="brand-subtitle">
            Your intelligent learning companion
        </div>
        <div class="sidebar-divider">✦</div>
        """,
        unsafe_allow_html=True
    )

    st.markdown("### 🎨 Appearance")

    col1, col2 = st.columns(2)

    with col1:
        if st.button(
            "🌙",
            key="dark_theme",
            help="Dark Mode",
            use_container_width=True
        ):
            st.session_state.theme = "Dark Mode"
            st.rerun()

    with col2:
        if st.button(
            "☀️",
            key="light_theme",
            help="Light Mode",
            use_container_width=True
        ):
            st.session_state.theme = "Light Mode"
            st.rerun()

    st.caption("Selected: " + st.session_state.theme)

    st.markdown(
        '<div class="section-line">✦</div>',
        unsafe_allow_html=True
    )

    st.markdown("### 📖 Subjects")

    subjects = st.session_state.assistant.get_subjects()

    for subject in subjects:
        st.markdown(
            f'<div class="subject-item">🔹 {html.escape(subject)}</div>',
            unsafe_allow_html=True
        )

    st.markdown(
        '<div class="section-line">✦</div>',
        unsafe_allow_html=True
    )

    st.markdown("### ⚙️ System")

    st.markdown(
        """
        <div class="system-status">
            <span class="online-dot"></span>
            Mode: DEMO
        </div>
        """,
        unsafe_allow_html=True
    )

    if st.button(
        "🗑️ Clear Conversation",
        key="clear_conversation",
        use_container_width=True
    ):
        st.session_state.messages = []
        st.session_state.assistant.clear_history()
        st.rerun()

# =====================================================
# 7. CUSTOM CSS
# =====================================================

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

    .stApp {{
        background: var(--bg);
        color: var(--text);
    }}

    section.main {{
        background: var(--bg);
    }}

    .main .block-container {{
        max-width: 100%;
        padding: 1rem 1.5rem 5rem 1.5rem;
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
        background: var(--input);
        border: 1px solid var(--border);
        border-radius: 17px;
        box-shadow: 0 0 12px rgba(0, 110, 255, 0.15);
    }}

    [data-testid="stChatInput"] textarea {{
        color: var(--text) !important;
        -webkit-text-fill-color: var(--text) !important;
        background: var(--input) !important;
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

    </style>
    """,
    unsafe_allow_html=True
)

# =====================================================
# 8. TOP HEADER
# =====================================================

st.markdown(
    """
    <div class="top-bar">
        <div class="top-brand">
            ✦ RUNE EDUCATION
        </div>
        <div class="top-tagline">
            ✦ &nbsp; Learn &nbsp; • &nbsp; Explore &nbsp; • &nbsp; Grow
        </div>
    </div>
    """,
    unsafe_allow_html=True
)

# =====================================================
# 9. CHAT DISPLAY
# =====================================================

if not st.session_state.messages:

    st.markdown(
        """
        <div class="welcome-title">
            Welcome to RUNE!
        </div>
        <div class="welcome-subtitle">
            Your intelligent learning companion
        </div>
        """,
        unsafe_allow_html=True
    )

for message in st.session_state.messages:

    content = html.escape(message["content"])
    content = content.replace("\n", "<br>")

    if message["role"] == "user":

        st.markdown(
            f"""
            <div class="chat-row user-row">
                <div class="chat-bubble user-bubble">
                    <div class="message-name">You</div>
                    {content}
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )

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
                    {content}
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )

# =====================================================
# 10. CHAT INPUT
# =====================================================

prompt = st.chat_input("✦  Message RON...")

if prompt:

    st.session_state.messages.append({
        "role": "user",
        "content": prompt
    })

    response = st.session_state.assistant.process_question(prompt)

    st.session_state.messages.append({
        "role": "assistant",
        "content": response
    })

    st.rerun()

# =====================================================
# 11. LOGO CHECK
# =====================================================

if not logo_base64:
    st.sidebar.warning(
        "Missing image file: ron_logo.jpg"
    )