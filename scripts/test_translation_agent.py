import json
import requests
import asyncio
import sys
sys.path.append(".")
from input.parser import InputParser
from translation.core import TranslationCore
from tool.qwen_translation import QwenTranslationTool
from tool.volcano_translation import VolcanoTranslationTool
from translation.exceptions import TranslationAgentError

class TranslationAgentTester:
    def __init__(self):
        self.parser = InputParser()
        self.qwen_tool = QwenTranslationTool()
        self.volcano_tool = VolcanoTranslationTool()
        self.translation_core = TranslationCore(self.qwen_tool, self.volcano_tool)
        self.api_base_url = "http://localhost:8000/api"

    # 功能测试：文本翻译
    async def test_text_translation(self):
        """测试中文→英语商务邮件翻译"""
        print("=== 测试文本翻译（中文→英语）===")
        content = """尊敬的张先生：

您好！关于贵公司提出的合作提案，我们已完成初步评估，现回复如下：

1. 我们认可提案中的EOI条款，同意按照SLA标准推进项目实施；
2. 关于预算部分，建议将KPI考核与ROI挂钩，确保项目价值最大化；
3. 请提供详细的项目里程碑计划，我们将安排专人对接后续谈判。

期待您的回复！

此致
敬礼
李华
市场部经理"""
        
        try:
            input_data = self.parser.parse_text_input(
                content=content,
                source_lang="zh",
                target_lang="en"
            )
            result = await self.translation_core.translate(**input_data)
            print("翻译成功！")
            print(f"译文：\n{result['translated_text']}")
            print("="*80)
            return True
        except TranslationAgentError as e:
            print(f"测试失败：{e.msg}（错误码：{e.code}）")
            print("="*80)
            return False

    # 功能测试：文件翻译
    async def test_file_translation(self):
        """测试日语PDF文档翻译"""
        print("=== 测试文件翻译（日语PDF→中文）===")
        file_path = "./test_files/test_ja.pdf"
        
        try:
            input_data = self.parser.parse_file_input(
                file_path=file_path,
                source_lang="ja",
                target_lang="zh"
            )
            result = await self.translation_core.translate(**input_data)
            print("翻译成功！")
            print(f"译文预览：\n{result['translated_text'][:500]}...")
            print("="*80)
            return True
        except TranslationAgentError as e:
            print(f"测试失败：{e.msg}（错误码：{e.code}）")
            print("="*80)
            return False

    # 功能测试：语音翻译
    async def test_audio_translation(self):
        """测试法语语音→中文翻译"""
        print("=== 测试语音翻译（法语→中文）===")
        audio_path = "./test_files/test_fr.mp3"
        
        try:
            input_data = self.parser.parse_audio_input(
                audio_path=audio_path,
                source_lang="fr",
                target_lang="zh"
            )
            result = await self.translation_core.translate(**input_data)
            print("语音识别+翻译成功！")
            print(f"识别文本：{input_data['content']}")
            print(f"译文：{result['translated_text']}")
            print("="*80)
            return True
        except TranslationAgentError as e:
            print(f"测试失败：{e.msg}（错误码：{e.code}）")
            print("="*80)
            return False

    # 异常测试：不支持语言
    async def test_unsupported_language(self):
        """测试不支持的语言翻译"""
        print("=== 测试不支持语言翻译===")
        try:
            input_data = self.parser.parse_text_input(
                content="Hello World",
                source_lang="en",
                target_lang="ru"  # 俄语不支持
            )
            await self.translation_core.translate(**input_data)
            print("测试失败：未抛出不支持语言异常")
            print("="*80)
            return False
        except TranslationAgentError as e:
            if e.code == 1001:
                print(f"测试成功：{e.msg}（错误码：{e.code}）")
                print("="*80)
                return True
            else:
                print(f"测试失败：错误码不匹配（实际：{e.code}）")
                print("="*80)
                return False

    # 性能测试：1000字文档翻译
    async def test_performance(self):
        """测试1000字文档翻译响应时间"""
        print("=== 测试1000字文档翻译性能===")
        import time
        # 生成1000字测试文本
        content = "这是测试文本，用于性能测试。" * 100
        assert len(content) >= 1000
        
        try:
            start_time = time.time()
            input_data = self.parser.parse_text_input(
                content=content,
                source_lang="zh",
                target_lang="en"
            )
            await self.translation_core.translate(**input_data)
            end_time = time.time()
            cost_time = end_time - start_time
            
            print(f"翻译完成！耗时：{cost_time:.2f}秒")
            if cost_time <= 10:
                print("性能达标（≤10秒）")
            else:
                print("性能不达标（>10秒）")
            print("="*80)
            return cost_time <= 10
        except TranslationAgentError as e:
            print(f"测试失败：{e.msg}（错误码：{e.code}）")
            print("="*80)
            return False

    # API测试：文件上传翻译
    def test_api_file_translation(self):
        """测试API文件上传翻译"""
        print("=== 测试API文件上传翻译===")
        url = f"{self.api_base_url}/translate/file"
        files = [
            ("files", ("test_zh.docx", open("./test_files/test_zh.docx", "rb"), "application/vnd.openxmlformats-officedocument.wordprocessingml.document"))
        ]
        data = {
            "source_lang": "zh",
            "target_lang": "en",
            "user_id": "test_user"
        }
        
        try:
            response = requests.post(url, data=data, files=files)
            result = response.json()
            if result["code"] == 200:
                print("API文件翻译成功！")
                print(f"结果：{json.dumps(result['data'], ensure_ascii=False, indent=2)}")
                print("="*80)
                return True
            else:
                print(f"API文件翻译失败：{result['message']}（错误码：{result['code']}）")
                print("="*80)
                return False
        except Exception as e:
            print(f"测试失败：{str(e)}")
            print("="*80)
            return False

    # 运行所有测试
    async def run_all_tests(self):
        print("开始执行翻译Agent测试用例...\n")
        tests = [
            ("文本翻译测试", self.test_text_translation),
            ("文件翻译测试", self.test_file_translation),
            ("语音翻译测试", self.test_audio_translation),
            ("不支持语言测试", self.test_unsupported_language),
            ("性能测试", self.test_performance)
        ]
        
        pass_count = 0
        fail_count = 0
        
        for test_name, test_func in tests:
            success = await test_func()
            if success:
                pass_count += 1
            else:
                fail_count += 1
        
        # API测试（同步）
        api_success = self.test_api_file_translation()
        if api_success:
            pass_count += 1
        else:
            fail_count += 1
        
        print(f"\n测试完成！共{len(tests)+1}个用例，通过{pass_count}个，失败{fail_count}个")
        if fail_count == 0:
            print("所有测试用例均通过！")
        else:
            print("部分测试用例失败，请检查代码或环境配置")

if __name__ == "__main__":
    tester = TranslationAgentTester()
    asyncio.run(tester.run_all_tests())