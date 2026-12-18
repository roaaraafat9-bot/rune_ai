"""حسابات المستخدمين (إيميل + باسورد) وحفظ الشاتات لكل حساب لوحده.

بنستخدم Supabase: الباسوردات والبيانات عندهم مش عندنا، وكل صف شات
مربوط بصاحبه وبتحميه قواعد قاعدة البيانات (RLS) فمحدش يشوف شات غيره.
لو مفاتيح Supabase مش موجودة (زي التشغيل على جهازك) التطبيق بيشتغل
عادي بحفظ محلي من غير تسجيل دخول.
"""

import os
import re
from pathlib import Path

from core.chat_store import ChatStore

MIN_PASSWORD = 6
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _secret(name):
    value = os.getenv(name)
    if value:
        return value.strip()
    try:
        import streamlit as st
        value = st.secrets.get(name)
        return str(value).strip() if value else None
    except Exception:
        return None


def _clean_url(url):
    """بيرجّع https://xxx.supabase.co بس (من غير أي مسار أو شرطة في الآخر)."""
    from urllib.parse import urlparse
    url = (url or "").strip().strip("\"'")
    if "://" not in url:
        url = "https://" + url
    parts = urlparse(url)
    return "%s://%s" % (parts.scheme, parts.netloc)


def auth_enabled():
    return bool(_secret("SUPABASE_URL") and _secret("SUPABASE_ANON_KEY"))


def friendly_error(error):
    """Short English message for the user (details kept brief, no secrets)."""
    text = str(error).lower()
    if "invalid login" in text or "invalid credentials" in text:
        return "Wrong email or password."
    if "already" in text and "regist" in text:
        return "This email is already registered. Try signing in."
    if "confirm" in text:
        return "Please confirm your email first (check your inbox)."
    if "password" in text:
        return "Password too weak, use at least %d characters." % MIN_PASSWORD
    if "rate" in text or "too many" in text:
        return "Too many attempts, please wait a bit and try again."
    if "api key" in text or "apikey" in text:
        return "Invalid Supabase key in the app settings."
    return "Could not connect (%s). Please try again." % str(error)[:100]


class Accounts:
    """جلسة مستخدم واحد. كل متصفح له نسخة خاصة (متشاركش بين الناس!)."""

    def __init__(self, client=None):
        if client is None:
            from supabase import create_client
            client = create_client(
                _clean_url(_secret("SUPABASE_URL")), _secret("SUPABASE_ANON_KEY")
            )
        self.client = client
        self.user_id = None
        self.email = None
        self.refresh_token = None
        self.last_error = None

    def _adopt(self, response):
        session = getattr(response, "session", None)
        user = getattr(response, "user", None)
        if session is None or user is None:
            return False
        self.client.postgrest.auth(session.access_token)
        self.user_id = str(user.id)
        self.email = getattr(user, "email", None)
        self.refresh_token = getattr(session, "refresh_token", None)
        return True

    def restore(self, refresh_token):
        """يرجّع الجلسة من التوكن المحفوظ في المتصفح (من غير باسورد)."""
        if not refresh_token:
            return False
        try:
            response = self.client.auth.refresh_session(refresh_token)
        except Exception as error:
            self.last_error = str(error)[:120]
            return False
        return self._adopt(response)

    def sign_in(self, email, password):
        email = (email or "").strip().lower()
        if not EMAIL_RE.match(email) or not password:
            return False, "Enter your email and password."
        try:
            response = self.client.auth.sign_in_with_password(
                {"email": email, "password": password}
            )
        except Exception as error:
            return False, friendly_error(error)
        if self._adopt(response):
            return True, ""
        return False, "Wrong email or password."

    def sign_up(self, email, password):
        email = (email or "").strip().lower()
        if not EMAIL_RE.match(email):
            return False, "Invalid email address."
        if len(password or "") < MIN_PASSWORD:
            return False, "Password must be at least %d characters." % MIN_PASSWORD
        try:
            response = self.client.auth.sign_up(
                {"email": email, "password": password}
            )
        except Exception as error:
            return False, friendly_error(error)
        if self._adopt(response):
            return True, ""
        return False, "Account created! Confirm the email we sent you, then sign in."

    def refresh(self):
        """بيجدد التوكن لو خلص (ساعة). بيرجع True لو نجح."""
        try:
            response = self.client.auth.refresh_session()
        except Exception:
            return False
        session = getattr(response, "session", None)
        if session is None:
            return False
        self.client.postgrest.auth(session.access_token)
        return True

    def sign_out(self):
        try:
            self.client.auth.sign_out()
        except Exception:
            pass
        self.user_id = None
        self.email = None
        self.refresh_token = None


class SupabaseChatStore(ChatStore):
    """نفس ChatStore بس الشاتات في جدول chats على Supabase لكل مستخدم."""

    TABLE = "chats"

    def __init__(self, accounts, folder):
        self.accounts = accounts
        # المرفقات في فولدر خاص بالمستخدم
        super().__init__(Path(folder) / "users" / accounts.user_id)

    # --- الاتصال بقاعدة البيانات ---
    def _run(self, build):
        try:
            return build().execute()
        except Exception as error:
            if "jwt" in str(error).lower() and self.accounts.refresh():
                return build().execute()
            raise

    def _table(self):
        return self.accounts.client.table(self.TABLE)

    def _load(self):
        try:
            rows = self._run(
                lambda: self._table().select("id,subject,title,updated,messages")
            ).data or []
        except Exception:
            return {}
        chats = {}
        for row in rows:
            if isinstance(row.get("messages"), list):
                chats[row["id"]] = {
                    "subject": row.get("subject") or "general",
                    "title": row.get("title") or "",
                    "updated": row.get("updated") or 0,
                    "messages": row["messages"],
                }
        return chats

    def _save(self):
        pass  # الحفظ بيتم لكل شات لوحده (add/delete)

    def _push(self, cid):
        chat = self.chats.get(cid)
        if chat is None:
            return
        row = {
            "id": cid,
            "user_id": self.accounts.user_id,
            "subject": chat["subject"],
            "title": chat["title"],
            "updated": chat["updated"],
            "messages": chat["messages"],
        }
        try:
            self._run(lambda: self._table().upsert(row))
        except Exception:
            pass  # لو الحفظ فشل الشات يكمل في الجلسة

    def _remove_remote(self, cid):
        try:
            self._run(lambda: self._table().delete().eq("id", cid))
        except Exception:
            pass

    # --- نفس واجهة ChatStore ---
    def add(self, cid, role, content, media=None):
        super().add(cid, role, content, media=media)
        self._push(cid)

    def delete(self, cid):
        super().delete(cid)
        self._remove_remote(cid)

    def _trim(self):
        before = set(self.chats)
        super()._trim()
        for cid in before - set(self.chats):
            self._remove_remote(cid)


class MemoryChatStore(ChatStore):
    """شاتات الزائر (من غير حساب): في ذاكرة الجلسة بس، ومحدش غيره يشوفها.
    بتختفي لما يقفل الصفحة. المرفقات في فولدر مؤقت خاص بالجلسة."""

    def __init__(self):
        import tempfile
        super().__init__(tempfile.mkdtemp(prefix="rune_guest_"))

    def _load(self):
        return {}

    def _save(self):
        pass


COOKIE = "rune_rt"
COOKIE_DAYS = 30


def _read_cookie(st):
    try:
        return st.context.cookies.get(COOKIE)
    except Exception:
        return None


def _write_cookie(st, value):
    """بيكتب/يمسح الكوكي في المتصفح (value=None يعني مسح)."""
    import json
    import streamlit.components.v1 as components
    if value:
        cookie = "%s=%s; max-age=%d; path=/; SameSite=None; Secure" % (
            COOKIE, value, COOKIE_DAYS * 86400
        )
    else:
        cookie = "%s=; max-age=0; path=/; SameSite=None; Secure" % COOKIE
    script = (
        "<script>try{window.parent.document.cookie=%s;}catch(e){}</script>"
    ) % json.dumps(cookie)
    components.html(script, height=0)


BOX_LABEL = "rune_rt_box"


def _probe(st, key, label, js_value):
    """من غير ما نوقف الصفحة: المتصفح بيحسب js_value ويحطها في خانة مخفية
    (key/label)، فيعمل Streamlit rerun ونقرا القيمة من session_state[key]."""
    import streamlit.components.v1 as components
    st.markdown(
        "<style>.st-key-%s{position:absolute!important;left:-9999px;"
        "height:0;overflow:hidden}</style>" % key,
        unsafe_allow_html=True,
    )
    st.text_input(label, key=key, label_visibility="collapsed")
    components.html(
        "<script>(function(){var p=window.parent,d;try{d=p.document;}"
        "catch(e){return;}try{var val;try{val=%s;}catch(e2){val='none';}"
        "var n=0;"
        "var t=setInterval(function(){n++;"
        "var el=d.querySelector('input[aria-label=\"%s\"]');"
        "if(!el&&n<50)return;clearInterval(t);if(!el)return;"
        "var box=el.closest('[data-testid=\"stElementContainer\"]')||"
        "el.closest('.element-container')||el.parentElement;"
        "box.style.cssText='position:absolute;left:-9999px;height:0;"
        "overflow:hidden;opacity:0';"
        "var set=Object.getOwnPropertyDescriptor("
        "p.HTMLInputElement.prototype,'value').set;"
        "el.focus();set.call(el,val);"
        "el.dispatchEvent(new p.Event('input',{bubbles:true}));"
        "el.dispatchEvent(new p.KeyboardEvent('keydown',"
        "{key:'Enter',code:'Enter',keyCode:13,bubbles:true}));"
        "el.blur();},100);}catch(e){}})();</script>" % (js_value, label),
        height=0,
    )


def _cookie_probe(st):
    _probe(
        st, "rt_box", BOX_LABEL,
        "(function(){var c=d.cookie.match(/%s=([^;]+)/);"
        "return c?c[1]:'none';})()" % COOKIE,
    )


GUEST_KEY = "rune_guest_chats"
GUEST_BOX_LABEL = "rune_chats_box"


class BrowserChatStore(MemoryChatStore):
    """شاتات الزائر بتتحفظ في متصفح الجهاز نفسه (localStorage)، من غير حساب.
    النصوص بس بتتحفظ، والمرفقات (صور/ملفات) بتفضل في الجلسة الحالية."""

    def to_json(self):
        import json
        data = {}
        for cid, chat in self.chats.items():
            messages = [
                {"role": m.get("role"), "content": m.get("content", "")}
                for m in chat.get("messages", [])
                if m.get("content")
            ]
            if messages:
                data[cid] = {
                    "subject": chat.get("subject", "general"),
                    "title": chat.get("title", ""),
                    "updated": chat.get("updated", 0),
                    "messages": messages,
                }
        return json.dumps(data, ensure_ascii=False)

    def load_json(self, text):
        """بيدمج الشاتات المحفوظة (من غير ما يمسح اللي اتعمل في الجلسة)."""
        import json
        try:
            data = json.loads(text)
        except (TypeError, ValueError):
            return 0
        if not isinstance(data, dict):
            return 0
        added = 0
        for cid, chat in data.items():
            if cid in self.chats or not isinstance(chat, dict):
                continue
            messages = chat.get("messages")
            if not isinstance(messages, list):
                continue
            clean = [
                {"role": str(m.get("role", "user")), "content": str(m.get("content", ""))}
                for m in messages if isinstance(m, dict)
            ]
            if not clean:
                continue
            self.chats[str(cid)] = {
                "subject": str(chat.get("subject", "general")),
                "title": str(chat.get("title", "")),
                "updated": float(chat.get("updated", 0) or 0),
                "messages": clean,
            }
            added += 1
        return added


def guest_restore(st, store):
    """مرة واحدة: بيرجّع شاتات الزائر المحفوظة في متصفحه."""
    if st.session_state.get("_guest_loaded"):
        return
    if not (st.session_state.get("_rt_skip") or st.session_state.get("_clear_cookie")):
        return  # لسه بنشوف لو فيه تسجيل دخول محفوظ
    box = st.session_state.get("chats_box")
    if box is None:
        _probe(
            st, "chats_box", GUEST_BOX_LABEL,
            "(localStorage.getItem('%s')||'none')" % GUEST_KEY,
        )
        return
    if box != "none":
        store.load_json(box)
    st.session_state["_guest_loaded"] = True


def guest_sync(st, store):
    """بيكتب الشاتات في متصفح الزائر لما تتغير (بعد ما الاسترجاع يخلص)."""
    import json
    import streamlit.components.v1 as components
    if not st.session_state.get("_guest_loaded"):
        return
    data = store.to_json()
    if data == st.session_state.get("_guest_saved"):
        return
    st.session_state["_guest_saved"] = data
    # json.dumps مرتين: نص JS آمن جوه <script>
    literal = json.dumps(data).replace("</", "<\\/")
    components.html(
        "<script>try{localStorage.setItem(%s,%s);}catch(e){}</script>"
        % (json.dumps(GUEST_KEY), literal),
        height=0,
    )


def log_out(st, accounts):
    """تسجيل خروج: بيمسح الجلسة والكوكي."""
    accounts.sign_out()
    for key in list(st.session_state.keys()):
        del st.session_state[key]
    st.session_state["_clear_cookie"] = True


def get_accounts(st):
    """الدخول اختياري: بيرجّع Accounts لو المستخدم داخل (أو عنده كوكي صالح)،
    وإلا بيرجّع None ويكمل كزائر من غير ما يوقف الصفحة."""
    if "accounts" not in st.session_state:
        st.session_state.accounts = Accounts()
    accounts = st.session_state.accounts

    if not accounts.user_id:
        if st.session_state.get("_clear_cookie"):
            # بعد تسجيل خروج: امسحي الكوكي مرة واحدة ومترجعيش تدخلي أوتوماتيك
            if not st.session_state.get("_cookie_cleared"):
                _write_cookie(st, None)
                st.session_state["_cookie_cleared"] = True
        elif not st.session_state.get("_rt_skip"):
            token = _read_cookie(st) or st.session_state.get("rt_box")
            if token == "none":
                st.session_state["_rt_skip"] = True
            elif token:
                if not accounts.restore(str(token).strip()):
                    st.session_state["_rt_skip"] = True
                    _write_cookie(st, None)  # توكن قديم/منتهي
            else:
                _cookie_probe(st)

    if accounts.user_id:
        st.session_state.pop("_clear_cookie", None)
        st.session_state.pop("_cookie_cleared", None)
        # التوكن بيتجدد، فنحفظ آخر نسخة في المتصفح
        if st.session_state.get("_cookie_rt") != accounts.refresh_token:
            _write_cookie(st, accounts.refresh_token)
            st.session_state["_cookie_rt"] = accounts.refresh_token
        return accounts
    return None


def sidebar_login(st, accounts):
    """مربع تسجيل الدخول الاختياري (بيتحط في الـ sidebar)."""
    with st.expander("👤 Account (optional)"):
        st.caption(
            "You are using RUNE AI as a guest. Your chats are private to this "
            "page and disappear when you close it. Sign in to keep them saved."
        )
        sign_in_tab, sign_up_tab = st.tabs(["Sign in", "Create account"])

        with sign_in_tab:
            with st.form("sb_sign_in_form"):
                email = st.text_input("Email", key="sb_si_email")
                password = st.text_input(
                    "Password", type="password", key="sb_si_pw"
                )
                submitted = st.form_submit_button("Sign in")
            if submitted:
                ok, message = accounts.sign_in(email, password)
                if ok:
                    st.rerun()
                st.error(message)

        with sign_up_tab:
            with st.form("sb_sign_up_form"):
                email = st.text_input("Email", key="sb_su_email")
                password = st.text_input(
                    "Password (6+ characters)", type="password", key="sb_su_pw"
                )
                submitted = st.form_submit_button("Create account")
            if submitted:
                ok, message = accounts.sign_up(email, password)
                if ok:
                    st.rerun()
                if "Account created" in message:
                    st.info(message)
                else:
                    st.error(message)
