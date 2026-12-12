"""أيقونة الموبايل: لما حد يضيف السايت على الشاشة الرئيسية (Add to Home screen)
بتظهر أيقونة RUNE (من assets/ron_logo.jpg) بدل أيقونة عامة.

بنعمل الأيقونات وقت التشغيل من اللوجو نفسه ونحطها كـ data URI، فمفيش ملفات
إضافية ولا إعدادات سيرفر. لو اللوجو مش موجود كل ده بيتخطى بهدوء."""

import base64
import io
import json
from functools import lru_cache
from pathlib import Path

SIZES = {"apple": 180, "small": 192, "large": 512}
BACKGROUND = "#07142b"


def _square(logo_path, size, fmt="PNG"):
    """يقص اللوجو مربع من النص ويصغّره (PNG bytes) أو None."""
    try:
        from PIL import Image
        im = Image.open(logo_path).convert("RGB")
        side = min(im.size)
        left = (im.width - side) // 2
        top = (im.height - side) // 2
        im = im.crop((left, top, left + side, top + side))
        im = im.resize((size, size), Image.LANCZOS)
        buf = io.BytesIO()
        if fmt == "JPEG":
            im.save(buf, format="JPEG", quality=85, optimize=True)
        else:
            im.save(buf, format="PNG", optimize=True)
        return buf.getvalue()
    except Exception:
        return None


@lru_cache(maxsize=2)
def icon_uris(logo_path):
    """{apple, small, large} كـ data URIs، أو {} لو اللوجو مش موجود."""
    logo_path = str(logo_path)
    if not Path(logo_path).exists():
        return {}
    out = {}
    for name, size in SIZES.items():
        fmt = "JPEG" if name == "large" else "PNG"
        data = _square(logo_path, size, fmt)
        if data:
            mime = "image/jpeg" if fmt == "JPEG" else "image/png"
            out[name] = "data:%s;base64," % mime + base64.b64encode(
                data
            ).decode("ascii")
    return out


def page_icon(logo_path, fallback="🤖"):
    """أيقونة التاب (favicon) للـ set_page_config."""
    try:
        from PIL import Image
        if Path(logo_path).exists():
            im = Image.open(logo_path).convert("RGB")
            side = min(im.size)
            left = (im.width - side) // 2
            top = (im.height - side) // 2
            im = im.crop((left, top, left + side, top + side))
            return im.resize((64, 64))
    except Exception:
        pass
    return fallback


def inject_icons(st, logo_path, name="RUNE AI"):
    """بيحط روابط الأيقونة والـ manifest في <head> الصفحة (مرة واحدة للجلسة)."""
    if st.session_state.get("_pwa_done"):
        return
    uris = icon_uris(logo_path)
    if not uris:
        return
    st.session_state["_pwa_done"] = True
    import streamlit.components.v1 as components
    config = json.dumps(
        {"icons": uris, "name": name, "bg": BACKGROUND}
    )
    components.html(
        "<script>(function(){var C=%s;"
        "function put(doc){try{"
        "var head=doc.head;"
        "head.querySelectorAll(\"link[rel~='icon'],link[rel='apple-touch-icon'],"
        "link[rel='manifest']\").forEach(function(x){x.remove();});"
        "function add(rel,href,extra){var l=doc.createElement('link');"
        "l.rel=rel;l.href=href;for(var k in (extra||{})){l.setAttribute(k,extra[k]);}"
        "head.appendChild(l);}"
        "add('icon',C.icons.small,{type:'image/png'});"
        "add('apple-touch-icon',C.icons.apple);"
        "var origin=(doc.defaultView.location.origin)||'';"
        "var m={name:C.name,short_name:C.name,start_url:origin+'/',"
        "scope:origin+'/',display:'standalone',background_color:C.bg,"
        "theme_color:C.bg,icons:[{src:C.icons.small,sizes:'192x192',"
        "type:'image/png'},{src:C.icons.large,sizes:'512x512',"
        "type:'image/jpeg',purpose:'any'}]};"
        "add('manifest','data:application/manifest+json,'+"
        "encodeURIComponent(JSON.stringify(m)));"
        "var t=doc.querySelector('meta[name=\"apple-mobile-web-app-title\"]');"
        "if(!t){t=doc.createElement('meta');t.name='apple-mobile-web-app-title';"
        "head.appendChild(t);}t.content=C.name;"
        "}catch(e){}}"
        "try{put(window.parent.document);}catch(e){}"
        "try{if(window.top!==window.parent){put(window.top.document);}}"
        "catch(e){}"
        "})();</script>" % config,
        height=0,
    )
