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
        "<div id='m' style='font:11px sans-serif;color:#888'></div><script>"
        "var m=document.getElementById('m');try{var d=window.parent.document;"
        "d.cookie=%s;m.textContent='debug cookie write: '+"
        "(d.cookie.indexOf('%s=')>=0?'ok':'blocked');}"
        "catch(e){m.textContent='debug cookie write error: '+e;}</script>"
    ) % (json.dumps(cookie), COOKIE)
    components.html(script, height=20)


def _bounce_cookie(st):
    """لو الكوكي موجود في المتصفح، بنعيد تحميل الصفحة بالتوكن (مرة واحدة)."""
    import streamlit.components.v1 as components
    components.html(
        "<div id='m' style='font:11px sans-serif;color:#888'></div><script>"
        "var m=document.getElementById('m');try{var p=window.parent;"
        "var c=p.document.cookie.match(/%s=([^;]+)/);"
        "m.textContent='debug browser cookie: '+(c?'yes':'no');"
        "if(c){p.location.replace(p.location.pathname+'?rt='+c[1]);}}"
        "catch(e){m.textContent='debug read error: '+e;}</script>" % COOKIE,
        height=20,
    )


def log_out(st, accounts):
    """تسجيل خروج: بيمسح الجلسة والكوكي."""
    accounts.sign_out()
    for key in list(st.session_state.keys()):
        del st.session_state[key]
    st.session_state["_clear_cookie"] = True


def require_login(st):
    """بيعرض شاشة الدخول ويوقف الصفحة لحد ما المستخدم يسجل. بيرجع Accounts."""
    if "accounts" not in st.session_state:
        st.session_state.accounts = Accounts()
    accounts = st.session_state.accounts

    # بعد تسجيل خروج: امسحي الكوكي ومترجعيش تدخلي أوتوماتيك
    if st.session_state.get("_clear_cookie") and not accounts.user_id:
        _write_cookie(st, None)
    elif not accounts.user_id:
        token = _read_cookie(st)
        try:
            token = token or st.query_params.get("rt")
            if st.query_params.get("rt"):
                st.query_params.clear()
        except Exception:
            pass
        if token:
            if accounts.restore(token):
                st.session_state["_save_cookie"] = True
            else:
                _write_cookie(st, None)  # توكن قديم/منتهي
        else:
            _bounce_cookie(st)  # JS بيقرا الكوكي ويرجع بالتوكن في اللينك

    if accounts.user_id:
        st.session_state.pop("_clear_cookie", None)
        if st.session_state.pop("_save_cookie", False):
            _write_cookie(st, accounts.refresh_token)
        return accounts
    st.markdown(
        """
        <style>
        .stApp { background: #07142b; }
        .stApp, .stApp label, .stApp p, .stApp h1, .stApp h2, .stApp h3,
        .stApp span, .stApp div { color: #e8f1ff; }
        </style>
        """,
        unsafe_allow_html=True
    )
    st.markdown("## ✦ RUNE AI")
    st.caption("Sign in to keep your chats private.")
    st.caption("debug: cookie=%s restore_error=%s" % (
        "yes" if _read_cookie(st) else "no", accounts.last_error))

    sign_in_tab, sign_up_tab = st.tabs(["Sign in", "Create account"])

    with sign_in_tab:
        with st.form("sign_in_form"):
            email = st.text_input("Email", key="si_email")
            password = st.text_input("Password", type="password", key="si_pw")
            submitted = st.form_submit_button("Sign in")
        if submitted:
            ok, message = accounts.sign_in(email, password)
            if ok:
                st.session_state["_save_cookie"] = True
                st.rerun()
            st.error(message)

    with sign_up_tab:
        with st.form("sign_up_form"):
            email = st.text_input("Email", key="su_email")
            password = st.text_input(
                "Password (6+ characters)", type="password", key="su_pw"
            )
            submitted = st.form_submit_button("Create account")
        if submitted:
            ok, message = accounts.sign_up(email, password)
            if ok:
                st.session_state["_save_cookie"] = True
                st.rerun()
            st.info(message) if "Account created" in message else st.error(message)

    st.stop()
