import logging
import functools
from tool.base_tool import BaseTool
from translation.exceptions import TranslationAgentError
import configparser
import os
import aiohttp

# 初始化日志
logger = logging.getLogger(__name__)

# 自定义装饰器：记录函数调用的日志
def log_translation(func):
    @functools.wraps(func)  # 保留原函数的元信息（如名称、文档字符串）
    async def wrapper(*args, **kwargs):
        # 提取参数
        source_lang = kwargs.get("source_lang")
        target_lang = kwargs.get("target_lang")
        content = kwargs.get("content")[:20] + "..." if len(kwargs.get("content", "")) > 20 else kwargs.get("content")
        logger.info(f"开始翻译：源语言={source_lang}，目标语言={target_lang}，内容={content}")
        try:
            result = await func(*args, **kwargs)
            logger.info(f"翻译成功：结果长度={len(result)}")
            return result
        except Exception as e:
            logger.error(f"翻译失败：{str(e)}")
            raise  # 重新抛出异常，不影响原有异常处理逻辑
    return wrapper

class OpenAITranslationTool(BaseTool):
    # 原有初始化逻辑不变
    def __init__(self):
        self.config = self._load_config()
        self.api_url = self.config.get("OpenAIAPI", "api_url")
        self.api_key = self.config.get("OpenAIAPI", "api_key")
        self.model = self.config.get("OpenAIAPI", "model", fallback="gpt-3.5-turbo")
        self.timeout = aiohttp.ClientTimeout(total=10)
        self.lang_map = {
            "auto": "auto",
            "zh": "Chinese",
            "en": "English",
            "ja": "Japanese",
            "ko": "Korean",
            "fr": "French",
            "de": "German",
            "es": "Spanish"
        }

    def _load_config(self) -> configparser.ConfigParser:
        config = configparser.ConfigParser()
        config_path = "./config/config.ini"
        if not os.path.exists(config_path):
            raise TranslationAgentError(1021, f"配置文件不存在：{config_path}")
        config.read(config_path, encoding="utf-8")
        return config

    def _map_language(self, lang: str) -> str:
        if lang == "auto":
            return "auto"
        mapped_lang = self.lang_map.get(lang.lower())
        if not mapped_lang:
            raise TranslationAgentError(1016, f"不支持的语言：{lang}")
        return mapped_lang

    # -------------------------- 必须实现的call方法（添加日志装饰器） --------------------------
    @log_translation  # 应用自定义的日志装饰器
    async def call(self, source_lang: str, target_lang: str, content: str) -> str:
        src_lang = self._map_language(source_lang)
        tgt_lang = self._map_language(target_lang)
        
        # 原有OpenAI API请求逻辑不变
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}"
        }
        messages = [
            {
                "role": "system",
                "content": f"Translate the text from {src_lang} to {tgt_lang}. Return only the translated text, no extra content."
            },
            {
                "role": "user",
                "content": content
            }
        ]
        request_body = {
            "model": self.model,
            "messages": messages,
            "temperature": 0.1
        }

        try:
            async with aiohttp.ClientSession(timeout=self.timeout) as session:
                async with session.post(
                    self.api_url,
                    headers=headers,
                    json=request_body
                ) as response:
                    response.raise_for_status()
                    result = await response.json()
                    
                    if "choices" in result and len(result["choices"]) > 0:
                        translated_text = result["choices"][0]["message"]["content"].strip()
                        if not translated_text:
                            raise TranslationAgentError(1017, "OpenAI翻译结果为空")
                        return translated_text
                    else:
                        raise TranslationAgentError(1022, f"OpenAI API返回异常：{result}")
        except aiohttp.ClientTimeout:
            raise TranslationAgentError(1004, "OpenAI API调用超时")
        except aiohttp.ClientError as e:
            raise TranslationAgentError(1023, f"OpenAI API请求失败：{str(e)}")
        except Exception as e:
            raise TranslationAgentError(1024, f"OpenAI翻译工具异常：{str(e)}")