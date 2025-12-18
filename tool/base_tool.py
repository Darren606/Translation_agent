
    # tool/base_tool.py
from abc import ABC, abstractmethod

class BaseTool(ABC):
    @abstractmethod
    async def call(self, source_lang: str, target_lang: str, content: str) -> str:
        """抽象方法：所有工具必须实现此方法"""
        pass