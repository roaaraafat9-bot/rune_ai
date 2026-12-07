"""
RUNE AI - الاتصال بنموذج الذكاء الاصطناعي (Mistral)

المفتاح بيتقرا من ملف اسمه .env في فولدر المشروع (F:\\RUNE).
⚠️ متكتبيش المفتاح في الكود، ومتبعتيش ملف .env لأي حد.
"""

import json
import os
import urllib.error
import urllib.request
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parents[2]
API_URL = "https://api.mistral.ai/v1/chat/completions"
DEFAULT_MODEL = "mistral-small-latest"


class AIError(Exception):
    """رسالة الغلط هنا بتظهر للمستخدم، فمفيهاش المفتاح أبدًا."""


def read_env_file(folder=PROJECT_DIR):
    """يقرا سطور NAME=value من ملف .env."""
    values = {}

    # أحيانًا Notepad بيحفظ الملف باسم .env.txt
    for name in (".env", ".env.txt"):
        path = Path(folder) / name

        if not path.is_file():
            continue

        data = path.read_bytes()
        encoding = "utf-16" if data[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig"

        for line in data.decode(encoding, errors="ignore").splitlines():
            line = line.strip()

            if "=" in line and not line.startswith("#"):
                key, value = line.split("=", 1)
                values[key.strip()] = value.strip().strip("\"'").strip()

        break

    return values


class MistralEngine:

    def __init__(self, folder=PROJECT_DIR):
        settings = read_env_file(folder)
        self.key = (
            settings.get("MISTRAL_API_KEY")
            or os.getenv("MISTRAL_API_KEY", "")
        ).strip()
        self.model = settings.get("MISTRAL_MODEL") or DEFAULT_MODEL

    def ready(self):
        return bool(self.key)

    def generate(self, messages, temperature=0.3, max_tokens=700):
        """يبعت المحادثة للنموذج ويرجع الرد."""
        body = json.dumps({
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "safe_prompt": True
        }).encode("utf-8")

        try:
            request = urllib.request.Request(
                API_URL,
                data=body,
                headers={
                    "Authorization": f"Bearer {self.key}",
                    "Content-Type": "application/json",
                    "Accept": "application/json"
                }
            )

            with urllib.request.urlopen(request, timeout=40) as response:
                result = json.loads(response.read().decode("utf-8"))

            answer = result["choices"][0]["message"]["content"]

        except urllib.error.HTTPError as error:
            reasons = {
                401: "المفتاح مش مقبول، راجعي ملف .env",
                403: "الحساب مش مسموحله يستخدم الخدمة دي",
                429: "وصلنا لحد الاستخدام المجاني، استني شوية"
            }
            reason = reasons.get(error.code, f"الخدمة رجعت خطأ {error.code}")
            raise AIError(reason) from None

        except (urllib.error.URLError, OSError):
            raise AIError("مفيش اتصال بالإنترنت أو الخدمة مش بترد") from None

        except (ValueError, KeyError, IndexError, TypeError):
            # ValueError كمان لو المفتاح فيه حروف غلط (زي حروف عربي)
            raise AIError("المفتاح أو رد الخدمة فيه حاجة غلط") from None

        if not isinstance(answer, str) or not answer.strip():
            raise AIError("الخدمة رجعت رد فاضي")

        return answer.strip()
