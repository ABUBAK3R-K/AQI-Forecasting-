from typing import Optional

from googletrans import Translator as GoogleTranslator

from .config import Config


_gt = None  # lazy singleton


def _get_google_translator():
    global _gt
    if _gt is None:
        _gt = GoogleTranslator()
    return _gt


def translate_text(text: str, target_lang: Optional[str] = None, config: Config = Config()) -> str:
    """Translate text to the user's preferred language using Google Translate.

    Falls back to original text on failure or when target is 'en'.
    """
    lang = (target_lang or config.DEFAULT_LANGUAGE or "en").lower()
    if lang in ("en", "auto", ""):  # no translation needed
        return text
    try:
        translator = _get_google_translator()
        result = translator.translate(text, dest=lang)
        return result.text
    except Exception:
        return text


