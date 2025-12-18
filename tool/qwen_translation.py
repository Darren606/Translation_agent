import os
import configparser
# 替换同步的requests为异步的aiohttp（解决异步调用问题）
import aiohttp
from tool.base_tool import BaseTool
from translation.exceptions import TranslationAgentError

class QwenTranslationTool(BaseTool):
    def __init__(self):
        self.config = self._load_config()
        self.api_url = self.config.get("QwenAPI", "api_url")
        self.access_token = self.config.get("QwenAPI", "access_token")
        self.timeout = aiohttp.ClientTimeout(total=5)  # 异步超时配置
        # 语言映射：将通用语言码转为千问API要求的格式（根据实际API文档调整）
        self.lang_map = {
            "auto": "auto",
            "zh": "zh-CN",
            "en": "en",
            "ja": "ja",
            "ko": "ko",
            "fr": "fr",
            "de": "de",
            "es": "es"
        }

    def _load_config(self) -> configparser.ConfigParser:
        """加载配置文件（增加配置项检查）"""
        config = configparser.ConfigParser()
        config_path = "./config/config.ini"
        # 检查配置文件是否存在
        if not os.path.exists(config_path):
            raise TranslationAgentError(1021, f"配置文件不存在：{config_path}，请创建并配置千问API信息")
        config.read(config_path, encoding="utf-8")
        # 检查配置节和配置项是否存在
        if "QwenAPI" not in config.sections():
            raise TranslationAgentError(1021, "配置文件中缺少QwenAPI节，请添加")
        required_keys = ["api_url", "access_token"]
        for key in required_keys:
            if not config.get("QwenAPI", key, fallback=None):
                raise TranslationAgentError(1021, f"配置文件中缺少QwenAPI.{key}配置项")
        return config

    def _map_language(self, lang: str) -> str:
        """将通用语言码映射为千问API要求的格式"""
        mapped_lang = self.lang_map.get(lang.lower(), lang)
        # 如果映射后仍不存在，使用auto（或抛出异常，根据需求调整）
        if mapped_lang not in self.lang_map.values():
            raise TranslationAgentError(1016, f"不支持的语言：{lang}")
        return mapped_lang

    async def call(self, source_lang: str, target_lang: str, content: str) -> str:
        """调用千问翻译API（异步实现，修复核心问题）"""
        # 语言映射，避免参数错误
        src_lang = self._map_language(source_lang)
        tgt_lang = self._map_language(target_lang)

        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json"
        }
        # 千问API参数（根据实际API文档调整，此处为示例）
        params = {
            "q": content,
            "from": src_lang,
            "to": tgt_lang,
            "access_token": self.access_token
        }

        try:
            # 使用aiohttp进行异步POST请求（替换同步的requests）
            async with aiohttp.ClientSession(timeout=self.timeout) as session:
                async with session.post(
                    self.api_url,
                    headers=headers,
                    json=params
                ) as response:
                    # 检查HTTP状态码
                    response.raise_for_status()
                    result = await response.json()  # 异步解析JSON

                    # 处理API返回的错误
                    if "error_code" in result and result["error_code"] != 0:
                        raise TranslationAgentError(1022, f"千问API调用错误：{result.get('error_msg', '未知错误')}")
                    
                    # 检查翻译结果是否存在
                    if "result" not in result or not result["result"]:
                        raise TranslationAgentError(1017, "千问翻译结果为空")
                    
                    return result["result"]
        except aiohttp.ClientTimeout:
            raise TranslationAgentError(1004, "千问API调用超时")
        except aiohttp.ClientError as e:
            raise TranslationAgentError(1023, f"千问API请求失败：{str(e)}")
        except TranslationAgentError:
            # 重新抛出业务异常，不做额外处理
            raise
        except Exception as e:
            raise TranslationAgentError(1024, f"千问翻译工具异常：{str(e)}")