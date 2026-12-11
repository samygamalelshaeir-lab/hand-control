"""Console messages in Arabic and English.

The on-screen HUD uses English only, because OpenCV's text renderer cannot draw
Arabic letters (they come out as boxes). Every message that matters, especially
errors, is printed to the console and written to hand_control.log in both
languages.
"""

from __future__ import annotations

MESSAGES: dict[str, dict[str, str]] = {
    "camera_error": {
        "ar": "مش لاقي الكاميرا (رقم {index}). اتأكد إنها موصولة ومش مستخدمة في برنامج تاني.",
        "en": "No camera found at index {index}. Check that it is plugged in and not in use by another app.",
    },
    "camera_busy": {
        "ar": "الكاميرا مفتوحة بس مش بترسل صورة. اقفل زوم أو أي تاب بيستخدم الكاميرا وجرب تاني.",
        "en": "The camera opened but is not sending frames. Close Zoom or any browser tab using the camera and try again.",
    },
    "camera_error_short": {
        "ar": "مفيش كاميرا",
        "en": "No camera found - check the camera and try again (details in the console).",
    },
    "missing_dependency": {
        "ar": "ناقص مكتبة: {module}. شغّل: pip install -r requirements.txt",
        "en": "Missing package: {module}. Run: pip install -r requirements.txt",
    },
    "config_created": {
        "ar": "عملت ملف إعدادات جديد: {path}",
        "en": "Created a new settings file: {path}",
    },
    "config_reloaded": {
        "ar": "تم تحميل الإعدادات من جديد: {path}",
        "en": "Settings reloaded from: {path}",
    },
    "config_bad": {
        "ar": "ملف الإعدادات فيه مشكلة، شغال بالإعدادات الافتراضية.",
        "en": "There is a problem with the settings file, running with defaults.",
    },
    "paused": {
        "ar": "التحكم متوقف. دوس مسافة تاني عشان يرجع.",
        "en": "Control paused. Press space to resume.",
    },
    "resumed": {
        "ar": "التحكم شغال.",
        "en": "Control resumed.",
    },
    "quit": {
        "ar": "سلام.",
        "en": "Bye.",
    },
    "help_footer": {
        "ar": "مسافة: إيقاف/تشغيل التحكم | h: إخفاء الشاشة | r: تحميل الإعدادات | q: خروج",
        "en": "space: pause/resume control | h: toggle HUD | r: reload settings | q: quit",
    },
}


def msg(lang: str, key: str, **kwargs) -> str:
    """One language. Falls back to English for an unknown language."""
    table = MESSAGES.get(key, {})
    text = table.get(lang) or table.get("en") or key
    try:
        return text.format(**kwargs)
    except (KeyError, IndexError):
        return text


def bilingual(key: str, **kwargs) -> str:
    """Both languages, Arabic first, for the console."""
    ar = msg("ar", key, **kwargs)
    en = msg("en", key, **kwargs)
    if ar == en:
        return en
    return f"{ar}\n{en}"


def for_language(lang: str, key: str, **kwargs) -> str:
    if lang == "both":
        return bilingual(key, **kwargs)
    return msg(lang, key, **kwargs)
