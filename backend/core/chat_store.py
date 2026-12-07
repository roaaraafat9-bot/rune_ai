"""حفظ تاريخ الشاتات في ملف على جهازك (chat_history/chats.json)."""

import json
import os
import re
import time
import uuid
from pathlib import Path

MAX_CHATS = 100


class ChatStore:

    def __init__(self, folder):
        self.folder = Path(folder)
        self.file = self.folder / "chats.json"
        self.media_dir = self.folder / "media"
        self.chats = self._load()

    def _load(self):
        try:
            data = json.loads(self.file.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return {
                    k: v for k, v in data.items()
                    if isinstance(v, dict) and isinstance(v.get("messages"), list)
                }
        except (OSError, ValueError):
            pass
        return {}

    def _save(self):
        try:
            self.folder.mkdir(parents=True, exist_ok=True)
            tmp = self.file.with_suffix(".tmp")
            tmp.write_text(
                json.dumps(self.chats, ensure_ascii=False),
                encoding="utf-8"
            )
            os.replace(tmp, self.file)
        except OSError:
            pass  # لو الحفظ فشل الشات يكمل عادي في الجلسة

    def create(self, subject):
        cid = uuid.uuid4().hex[:12]
        self.chats[cid] = {
            "subject": subject,
            "title": "",
            "updated": time.time(),
            "messages": []
        }
        return cid

    def save_media(self, name, data):
        """يحفظ مرفق على الجهاز ويرجع اسم الملف المحفوظ (أو None)."""
        suffix = Path(name or "").suffix.lower()
        if not re.fullmatch(r"\.[a-z0-9]{1,5}", suffix):
            suffix = ".bin"
        saved = uuid.uuid4().hex + suffix
        try:
            self.media_dir.mkdir(parents=True, exist_ok=True)
            (self.media_dir / saved).write_bytes(data)
        except OSError:
            return None
        return saved

    def media_path(self, saved):
        # اسم الملف بس (من غير مسارات) لأمان أكتر
        return self.media_dir / Path(str(saved)).name

    def add(self, cid, role, content, media=None):
        chat = self.chats[cid]
        message = {"role": role, "content": content}
        if media:
            message["media"] = media
        chat["messages"].append(message)
        if not chat["title"] and role == "user":
            text = " ".join(content.split())
            if not text and media:
                text = "📎 " + str(media[0].get("name", ""))
            chat["title"] = text[:40] + ("…" if len(text) > 40 else "")
        chat["updated"] = time.time()
        self._trim()
        self._save()

    def delete(self, cid):
        chat = self.chats.pop(cid, None)
        self._remove_media(chat)
        self._save()

    def _remove_media(self, chat):
        for message in (chat or {}).get("messages", []):
            for item in message.get("media", []):
                try:
                    self.media_path(item.get("file", "")).unlink()
                except OSError:
                    pass

    def messages(self, cid):
        return self.chats.get(cid, {}).get("messages", [])

    def subject(self, cid):
        return self.chats.get(cid, {}).get("subject", "general")

    def listing(self):
        """الشاتات الأحدث أولًا: [(id, title, subject)]"""
        items = sorted(
            (c for c in self.chats.items() if c[1]["messages"]),
            key=lambda c: c[1].get("updated", 0),
            reverse=True
        )
        return [(k, v["title"] or "…", v["subject"]) for k, v in items]

    def _trim(self):
        if len(self.chats) > MAX_CHATS:
            old = sorted(
                self.chats, key=lambda k: self.chats[k].get("updated", 0)
            )
            for k in old[:len(self.chats) - MAX_CHATS]:
                self._remove_media(self.chats.pop(k, None))
