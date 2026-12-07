"""
RUNE AI - الاتصال بالذكاء الاصطناعي من Cloudflare Workers AI

بياخد سطرين من ملف .env اللي في فولدر المشروع:
    CLOUDFLARE_ACCOUNT_ID=...
    CLOUDFLARE_API_TOKEN=...
⚠️ متكتبيهمش في الكود، ومتبعتيش ملف .env لأي حد.
"""

import base64
import json
import os
import re
import uuid
import urllib.error
import urllib.request

from core.mistral_engine import AIError, PROJECT_DIR, read_env_file


API_URL = "https://api.cloudflare.com/client/v4/accounts/{}/ai/v1/chat/completions"
DEFAULT_MODEL = "@cf/openai/gpt-oss-120b"
RUN_URL = "https://api.cloudflare.com/client/v4/accounts/{}/ai/run/{}"

# نماذج الصور والصوت (ممكن تتغير من ملف .env)
VISION_MODEL = "@cf/meta/llama-4-scout-17b-16e-instruct"
SPEECH_MODEL = "@cf/openai/whisper-large-v3-turbo"
DRAW_MODEL = "@cf/black-forest-labs/flux-1-schnell"
EDIT_MODEL = "@cf/black-forest-labs/flux-2-klein-4b"

HTTP_REASONS = {
    401: "المفتاح (Token) مش مقبول، راجعي ملف .env",
    403: "المفتاح ملوش صلاحية Workers AI، أو رقم الحساب غلط",
    404: "رقم الحساب أو اسم النموذج غلط",
    429: "وصلنا لحد الاستخدام المجاني، جربي بعدين"
}


class CloudflareEngine:

    def __init__(self, folder=PROJECT_DIR):
        settings = read_env_file(folder)

        def setting(name):
            return (settings.get(name) or os.getenv(name, "")).strip()

        self.account = setting("CLOUDFLARE_ACCOUNT_ID")
        self.token = setting("CLOUDFLARE_API_TOKEN")
        self.model = setting("CLOUDFLARE_MODEL") or DEFAULT_MODEL
        self.vision_model = setting("CLOUDFLARE_VISION_MODEL") or VISION_MODEL
        self.speech_model = setting("CLOUDFLARE_SPEECH_MODEL") or SPEECH_MODEL
        self.draw_model = setting("CLOUDFLARE_DRAW_MODEL") or DRAW_MODEL
        self.edit_model = setting("CLOUDFLARE_EDIT_MODEL") or EDIT_MODEL

    def ready(self):
        return bool(self.account and self.token)

    def generate(self, messages, temperature=0.3, max_tokens=1200):
        """يبعت المحادثة للنموذج ويرجع الرد."""
        # رقم الحساب حروف إنجليزي وأرقام بس
        if not re.fullmatch(r"[0-9a-fA-F]{32}", self.account):
            raise AIError("رقم الحساب (Account ID) في ملف .env شكله غلط")

        def post(extra):
            data = {
                "model": self.model,
                "messages": messages,
                "temperature": temperature,
                "max_tokens": max_tokens
            }
            data.update(extra)
            request = urllib.request.Request(
                API_URL.format(self.account),
                data=json.dumps(data).encode("utf-8"),
                headers={
                    "Authorization": f"Bearer {self.token}",
                    "Content-Type": "application/json"
                }
            )
            with urllib.request.urlopen(request, timeout=60) as response:
                return json.loads(response.read().decode("utf-8"))

        try:
            # النماذج اللي بتفكر (زي gpt-oss) أسرع بكتير لو خلينا تفكيرها خفيف
            try:
                result = post({"reasoning_effort": "low"})
            except urllib.error.HTTPError as error:
                if error.code != 400:
                    raise
                result = post({})  # الخدمة مش بتقبل الإعداد ده، نبعت من غيره

            answer = result["choices"][0]["message"]["content"]

        except urllib.error.HTTPError as error:
            reasons = {
                401: "المفتاح (Token) مش مقبول، راجعي ملف .env",
                403: "المفتاح ملوش صلاحية Workers AI، أو رقم الحساب غلط",
                404: "رقم الحساب أو اسم النموذج غلط",
                429: "وصلنا لحد الاستخدام المجاني، جربي بعدين"
            }
            reason = reasons.get(error.code, f"الخدمة رجعت خطأ {error.code}")
            raise AIError(reason) from None

        except (urllib.error.URLError, OSError):
            raise AIError("مفيش اتصال بالإنترنت أو الخدمة مش بترد") from None

        except (ValueError, KeyError, IndexError, TypeError):
            raise AIError("المفتاح أو رد الخدمة فيه حاجة غلط") from None

        if not isinstance(answer, str) or not answer.strip():
            raise AIError("الخدمة رجعت رد فاضي، جربي تاني")

        return answer.strip()


    # ----------------------------------------------------------
    # الصور والصوت
    # ----------------------------------------------------------

    def _check_account(self):
        if not re.fullmatch(r"[0-9a-fA-F]{32}", self.account):
            raise AIError("رقم الحساب (Account ID) في ملف .env شكله غلط")

    def _call(self, request, timeout=120):
        """يبعت الطلب ويرجع JSON، ويحوّل الأخطاء لرسائل مفهومة."""
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                raw = response.read()
        except urllib.error.HTTPError as error:
            reason = HTTP_REASONS.get(error.code, f"الخدمة رجعت خطأ {error.code}")
            raise AIError(reason) from None
        except (urllib.error.URLError, OSError):
            raise AIError("مفيش اتصال بالإنترنت أو الخدمة مش بترد") from None
        try:
            return json.loads(raw.decode("utf-8"))
        except ValueError:
            raise AIError("رد الخدمة مش مفهوم") from None

    def _run_json(self, model, payload, timeout=120):
        self._check_account()
        request = urllib.request.Request(
            RUN_URL.format(self.account, model),
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {self.token}",
                "Content-Type": "application/json"
            }
        )
        return self._call(request, timeout)

    def _run_form(self, model, fields, files, timeout=180):
        """طلب multipart (بنستخدمه لتعديل الصور)."""
        self._check_account()
        boundary = uuid.uuid4().hex
        body = b""
        for name, value in fields.items():
            body += (
                f"--{boundary}\r\nContent-Disposition: form-data; "
                f'name="{name}"\r\n\r\n{value}\r\n'
            ).encode("utf-8")
        for name, (filename, data, mime) in files.items():
            body += (
                f"--{boundary}\r\nContent-Disposition: form-data; "
                f'name="{name}"; filename="{filename}"\r\n'
                f"Content-Type: {mime}\r\n\r\n"
            ).encode("utf-8") + data + b"\r\n"
        body += f"--{boundary}--\r\n".encode("utf-8")
        request = urllib.request.Request(
            RUN_URL.format(self.account, self.edit_model),
            data=body,
            headers={
                "Authorization": f"Bearer {self.token}",
                "Content-Type": f"multipart/form-data; boundary={boundary}"
            }
        )
        return self._call(request, timeout)

    @staticmethod
    def _image_from(result):
        """بيطلّع الصورة (bytes) من رد الخدمة."""
        try:
            data = result["result"]["image"]
            image = base64.b64decode(data)
        except (KeyError, TypeError, ValueError):
            raise AIError("الخدمة مرجعتش صورة، جربي تاني") from None
        if not image:
            raise AIError("الخدمة مرجعتش صورة، جربي تاني")
        return image

    def see(self, system, prompt, images, max_tokens=900):
        """يبعت صورة (أو أكتر) مع سؤال لنموذج الرؤية. images = [(bytes, mime)]"""
        content = [{"type": "text", "text": prompt}]
        for data, mime in images:
            encoded = base64.b64encode(data).decode("ascii")
            content.append({
                "type": "image_url",
                "image_url": {"url": f"data:{mime};base64,{encoded}"}
            })
        saved = self.model
        try:
            self.model = self.vision_model
            return self.generate(
                [{"role": "system", "content": system},
                 {"role": "user", "content": content}],
                temperature=0.3, max_tokens=max_tokens
            )
        finally:
            self.model = saved

    def transcribe(self, audio, language=None):
        """يحوّل الصوت لكلام مكتوب."""
        payload = {"audio": base64.b64encode(audio).decode("ascii")}
        if language:
            payload["language"] = language
        result = self._run_json(self.speech_model, payload, timeout=180)
        try:
            text = result["result"]["text"]
        except (KeyError, TypeError):
            raise AIError("مقدرتش أفهم الصوت") from None
        return (text or "").strip()

    def draw(self, prompt):
        """يرسم صورة من وصف (إنجليزي أفضل). يرجع bytes."""
        result = self._run_json(
            self.draw_model, {"prompt": prompt[:1500], "steps": 6}
        )
        return self._image_from(result)

    def edit(self, prompt, image, mime="image/jpeg"):
        """يعدّل صورة حسب الوصف. يرجع bytes."""
        result = self._run_form(
            self.edit_model,
            {"prompt": prompt[:1500]},
            {"input_image_0": ("image.jpg", image, mime)}
        )
        return self._image_from(result)
