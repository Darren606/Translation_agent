import json
import os
from pathlib import Path
from pydantic import BaseModel, ValidationError
from tenacity import retry, stop_after_attempt, wait_fixed, retry_if_exception_type
from translation.exceptions import TranslationAgentError
from tool.base_tool import BaseTool

class TranslationParams(BaseModel):
    """翻译参数模型（校验用）"""
    content: str
    source_lang: str
    target_lang: str
    input_type: str = "text"
    file_path: str | None = None
    file_ext: str | None = None

class TranslationCore:
    def __init__(self, primary_tool: BaseTool, backup_tool: BaseTool):
        self.primary_tool = primary_tool
        self.backup_tool = backup_tool
        self.professional_terms = self._load_professional_terms()

    def _load_professional_terms(self) -> dict:
        """加载职场专业术语库"""
        terms_path = "./config/professional_terms.json"
        try:
            with open(terms_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except FileNotFoundError:
            raise TranslationAgentError(1015, "术语库文件不存在：professional_terms.json")
        except json.JSONDecodeError:
            raise TranslationAgentError(1016, "术语库文件格式错误")

    def _optimize_translation(self, text: str, source_lang: str, target_lang: str) -> str:
        """优化翻译结果（术语替换）"""
        if source_lang == "en" and target_lang == "zh":
            # 英语→中文：替换英文术语为中文
            all_terms = {}
            for scene_terms in self.professional_terms.values():
                all_terms.update(scene_terms)
            for term, translation in all_terms.items():
                if term in text:
                    text = text.replace(term, f"{translation}（术语：{term}）")
        return text

    @retry(
        stop=stop_after_attempt(int(os.getenv("RETRY_COUNT", 3))),
        wait=wait_fixed(int(os.getenv("RETRY_INTERVAL", 1))),
        retry=retry_if_exception_type((TranslationAgentError, ConnectionError, TimeoutError))
    )
    async def _call_translation_tool(self, tool: BaseTool, params: dict) -> str:
        """调用翻译工具（带重试机制）"""
        try:
            result = await tool.call(
                source_lang=params["source_lang"],
                target_lang=params["target_lang"],
                content=params["content"]
            )
            if not result:
                raise TranslationAgentError(1017, "翻译结果为空")
            return result
        except TranslationAgentError as e:
            if e.code == 1004:  # API调用超时
                raise
            else:
                # 非超时错误不重试
                raise StopIteration from e
        except Exception as e:
            raise TranslationAgentError(1018, f"翻译工具调用失败：{str(e)}")

    async def translate(self, **kwargs) -> dict:
        """核心翻译逻辑"""
        # 参数校验
        try:
            params = TranslationParams(**kwargs)
        except ValidationError as e:
            errors = [f"{err['loc'][0]}: {err['msg']}" for err in e.errors()]
            raise TranslationAgentError(1019, f"参数校验失败：{'; '.join(errors)}")

        # 调用主翻译工具
        try:
            translated_text = await self._call_translation_tool(self.primary_tool, params.dict())
        except StopIteration as e:
            # 主工具非超时错误，直接抛出
            raise e.__cause__
        except Exception:
            # 主工具失败，切换到备用工具
            try:
                translated_text = await self._call_translation_tool(self.backup_tool, params.dict())
            except Exception as e:
                raise TranslationAgentError(1020, "翻译服务暂时不可用，请稍后重试")

        # 优化翻译结果
        optimized_text = self._optimize_translation(translated_text, params.source_lang, params.target_lang)

        # 返回结果
        return {
            "original_content": params.content,
            "source_lang": params.source_lang,
            "target_lang": params.target_lang,
            "translated_text": optimized_text,
            "input_type": params.input_type
        }