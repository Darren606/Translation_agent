import os
import configparser
import requests
from tool.base_tool import BaseTool
from translation.exceptions import TranslationAgentError

class VolcanoTranslationTool(BaseTool):
    def __init__(self):
        self.config = self._load_config()
        self.api_url = self.config.get("BackupTranslation", "volcano_api_url")
        self.access_key = self.config.get("BackupTranslation", "volcano_access_key")
        self.timeout = 5

    def _load_config(self) -> configparser.ConfigParser:
        """加载配置文件"""
        config = configparser.ConfigParser()
        config_path = "./config/config.ini"
        if not os.path.exists(config_path):
            raise TranslationAgentError(1021, "配置文件不存在：config.ini")
        config.read(config_path, encoding="utf-8")
        return config

    async def call(self, source_lang: str, target_lang: str, content: str) -> str:
        """调用火山翻译API（备用）"""
        headers = {
            "Content-Type": "application/json",
            "X-Access-Key": self.access_key
        }
        params = {
            "text": content,
            "source_language": source_lang,
            "target_language": target_lang
        }

        try:
            response = requests.post(
                self.api_url,
                headers=headers,
                json=params,
                timeout=self.timeout
            )
            response.raise_for_status()
            result = response.json()

            if "code" in result and result["code"] != 200:
                raise TranslationAgentError(1025, f"火山API调用错误：{result.get('message', '未知错误')}")
            
            translated_text = result.get("data", {}).get("translated_text")
            if not translated_text:
                raise TranslationAgentError(1017, "火山翻译结果为空")
            
            return translated_text
        except requests.exceptions.Timeout:
            raise TranslationAgentError(1004, "火山API调用超时")
        except requests.exceptions.RequestException as e:
            raise TranslationAgentError(1026, f"火山API请求失败：{str(e)}")
        except Exception as e:
            raise TranslationAgentError(1027, f"火山翻译工具异常：{str(e)}")