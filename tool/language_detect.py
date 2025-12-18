from langdetect import detect, LangDetectException
from translation.exceptions import TranslationAgentError

def detect_language(content: str) -> str:
    """识别文本语言（返回语言标识）"""
    try:
        lang = detect(content)
        # 映射langdetect结果到标准标识
        lang_map = {
            "zh-cn": "zh",
            "zh-tw": "zh",
            "en": "en",
            "ja": "ja",
            "ko": "ko",
            "fr": "fr",
            "de": "de",
            "es": "es"
        }
        return lang_map.get(lang, lang)
    except LangDetectException:
        raise TranslationAgentError(1028, "语言识别失败，请手动指定源语言")