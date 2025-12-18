import json
import os
import chardet
from pathlib import Path
from docx import Document

from PyPDF2 import PdfReader

from cachetools import TTLCache

from translation.exceptions import TranslationAgentError
from tool.language_detect import detect_language

class InputParser:
    def __init__(self):
        # 加载语言映射配置
        self.language_map = self._load_language_map()
        # 初始化缓存（用户历史翻译记录）
        self.user_cache = TTLCache(maxsize=1000, ttl=int(os.getenv("CACHE_EXPIRE", 3600)))
        # 初始化语音识别客户端
        #self.asr_client = ASR()

    def _load_language_map(self) -> dict:
        """加载语言映射配置文件"""
        config_path = "./config/language_map.json"
        try:
            with open(config_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except FileNotFoundError:
            raise TranslationAgentError(1009, "语言配置文件不存在：language_map.json")
        except json.JSONDecodeError:
            raise TranslationAgentError(1010, "语言配置文件格式错误")

    def _validate_language(self, lang: str, is_source: bool = True) -> str:
        """验证语言是否支持"""
        supported_langs = self.language_map["支持语言"]
        if is_source and lang == "auto":
            return lang
        if lang not in supported_langs:
            raise TranslationAgentError(1001, f"不支持的语言：{lang}，支持语言：{','.join(supported_langs)}")
        return lang

    def parse_text_input(self, content: str, source_lang: str = "auto", target_lang: str = "zh", **kwargs) -> dict:
        """解析文本输入（纯文本/JSON/HTTP请求体）"""
        # 验证内容非空
        if not content or str(content).strip() == "":
            raise TranslationAgentError(1002, "翻译内容不能为空")
        
        # 验证语言
        source_lang = self._validate_language(source_lang, is_source=True)
        target_lang = self._validate_language(target_lang, is_source=False)
        
        # 自动识别源语言（如果需要）
        if source_lang == "auto":
            source_lang = detect_language(content)
            if source_lang not in self.language_map["支持语言"]:
                raise TranslationAgentError(1001, f"自动识别的语言不支持：{source_lang}")
        
        # 缓存用户输入
        user_id = kwargs.get("user_id", "anonymous")
        cache_key = f"user:{user_id}:translation_history"
        if cache_key not in self.user_cache:
            self.user_cache[cache_key] = []
        self.user_cache[cache_key].append({
            "source_lang": source_lang,
            "target_lang": target_lang,
            "content": content,
            "timestamp": os.path.getmtime(__file__)
        })
        # 保持缓存最多5条记录
        if len(self.user_cache[cache_key]) > 5:
            self.user_cache[cache_key].pop(0)
        
        return {
            "content": content,
            "source_lang": source_lang,
            "target_lang": target_lang,
            "input_type": "text"
        }

    def parse_file_input(self, file_path: str, source_lang: str = "auto", target_lang: str = "zh") -> dict:
        """解析文件输入（PDF/Word/TXT）"""
        # 验证文件存在
        if not Path(file_path).exists():
            raise TranslationAgentError(1003, f"文件不存在：{file_path}")
        
        # 验证语言
        source_lang = self._validate_language(source_lang, is_source=True)
        target_lang = self._validate_language(target_lang, is_source=False)
        
        # 提取文件内容
        file_ext = Path(file_path).suffix.lower()
        try:
            if file_ext == ".docx":
                content = self._extract_docx_content(file_path)
            elif file_ext == ".pdf":
                content = self._extract_pdf_content(file_path)
            elif file_ext == ".txt":
                content = self._extract_txt_content(file_path)
            else:
                raise TranslationAgentError(1011, f"不支持的文件格式：{file_ext}，支持格式：.docx/.pdf/.txt")
            
            # 自动识别源语言（如果需要）
            if source_lang == "auto":
                source_lang = detect_language(content[:1000])  # 取前1000字识别
                if source_lang not in self.language_map["支持语言"]:
                    raise TranslationAgentError(1001, f"自动识别的语言不支持：{source_lang}")
            
            return {
                "content": content,
                "source_lang": source_lang,
                "target_lang": target_lang,
                "input_type": "file",
                "file_path": file_path,
                "file_ext": file_ext
            }
        except TranslationAgentError:
            raise
        except Exception as e:
            raise TranslationAgentError(1003, f"文件解析失败：{str(e)}")

    def parse_audio_input(self, audio_path: str, source_lang: str = "auto", target_lang: str = "zh") -> dict:
        """解析语音输入（转文字后翻译）"""
        # 验证文件存在
        if not Path(audio_path).exists():
            raise TranslationAgentError(1012, f"语音文件不存在：{audio_path}")
        
        # 语音转文字
        try:
            resp = self.asr_client.transcribe(audio_path)
            if not resp or "result" not in resp:
                raise TranslationAgentError(1013, "语音识别失败，请重新录制")
            content = resp["result"][0] if isinstance(resp["result"], list) else resp["result"]
            
            # 验证内容非空
            if not content:
                raise TranslationAgentError(1014, "语音识别结果为空，请重新录制")
            
            # 解析文本输入
            return self.parse_text_input(
                content=content,
                source_lang=source_lang,
                target_lang=target_lang,
                input_type="audio"
            )
        except TranslationAgentError:
            raise
        except Exception as e:
            raise TranslationAgentError(1013, f"语音转文字失败：{str(e)}")

    def get_user_history(self, user_id: str) -> list:
        """获取用户最近5次翻译记录"""
        cache_key = f"user:{user_id}:translation_history"
        return self.user_cache.get(cache_key, [])

    @staticmethod
    def _extract_docx_content(file_path: str) -> str:
        """提取Word文档内容（保留段落结构）"""
        doc = Document(file_path)
        content = []
        for paragraph in doc.paragraphs:
            if paragraph.text.strip():
                content.append(paragraph.text)
        # 处理表格
        for table in doc.tables:
            table_content = []
            for row in table.rows:
                row_content = []
                for cell in row.cells:
                    row_content.append(cell.text.strip())
                table_content.append("\t".join(row_content))
            content.append("\n".join(table_content))
        return "\n\n".join(content)

    @staticmethod
    def _extract_pdf_content(file_path: str) -> str:
        """提取PDF文档内容"""
        reader = PdfReader(file_path)
        content = []
        for page in reader.pages:
            text = page.extract_text()
            if text:
                content.append(text.strip())
        return "\n\n".join(content)

    @staticmethod
    def _extract_txt_content(file_path: str) -> str:
        """提取TXT文档内容（自动识别编码）"""
        with open(file_path, "rb") as f:
            raw_data = f.read()
            encoding = chardet.detect(raw_data)["encoding"] or "utf-8"
        with open(file_path, "r", encoding=encoding, errors="ignore") as f:
            return f.read()