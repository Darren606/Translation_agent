import os
import sys
import logging
import asyncio
from pathlib import Path
from typing import Optional, List

# FastAPI相关导入（只导入一次，避免冗余）
from fastapi import FastAPI, Request, UploadFile, File, Form, Body
from fastapi.responses import JSONResponse, FileResponse
import uvicorn
from pydantic import BaseModel

# 项目模块导入（根据实际路径调整，确保能正确导入）
from parser import InputParser
from translation.core import TranslationCore
from output.renderer import OutputRenderer
from db.connector import DatabaseConnector
from translation.exceptions import TranslationAgentError
from tool.qwen_translation import QwenTranslationTool
from tool.volcano_translation import VolcanoTranslationTool
from tool.openai_translation import OpenAITranslationTool  # 若重命名了文件，对应修改

# 这些导入在你原有代码中已经有了，确认存在即可
from fastapi import File, UploadFile, Form
from fastapi.responses import FileResponse, JSONResponse
from pathlib import Path
openai_tool = OpenAITranslationTool()
# 备用工具（volcano_tool）可保留，也可注释（若不需要）
translation_core = TranslationCore(primary_tool=openai_tool, backup_tool=None)  # 或保留volcano_tool

# 将项目根目录加入模块搜索路径（解决导入问题）
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# -------------------------- 初始化配置 --------------------------
# 初始化目录
def init_directories():
    dirs = ["./input", "./output/translations", "./output/voices", "./logs", "./config"]
    for dir_path in dirs:
        Path(dir_path).mkdir(parents=True, exist_ok=True)

# 初始化日志
def init_logging():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        handlers=[
            logging.FileHandler("./logs/translation_agent.log"),
            logging.StreamHandler(sys.stdout)
        ]
    )
    return logging.getLogger(__name__)

# 执行初始化
init_directories()
logger = init_logging()

# -------------------------- 组件实例化（只实例化一次） --------------------------
# FastAPI应用实例（只创建一次，保留标题和版本）
app = FastAPI(title="职场多语言翻译Agent", version="1.0.0")

# 翻译工具实例
#qwen_tool = QwenTranslationTool()

# -------------------------- 组件实例化（只实例化一次） --------------------------
# FastAPI应用实例（只创建一次，保留标题和版本）


# 【原有代码：千问/火山工具实例化】
# 翻译工具实例
#qwen_tool = QwenTranslationTool()  # 这行要删除/注释
volcano_tool = VolcanoTranslationTool()  # 可选：保留或注释

# 核心组件实例
input_parser = InputParser()
translation_core = TranslationCore(primary_tool=openai_tool, backup_tool=None)
output_renderer = OutputRenderer()
db_connector = DatabaseConnector()  # 正确的类名，无重复实例化
volcano_tool = VolcanoTranslationTool()

# 核心组件实例
input_parser = InputParser()
#translation_core = TranslationCore(primary_tool=qwen_tool, backup_tool=volcano_tool)  # 传入工具参数
translation_core = TranslationCore(primary_tool=openai_tool, backup_tool=None)
output_renderer = OutputRenderer()
db_connector = DatabaseConnector()  # 正确的类名，无重复实例化

# -------------------------- 命令行交互模式 --------------------------
async def cli_mode():
    logger.info("启动命令行交互模式，输入 'exit' 退出")
    while True:
        try:
            source_lang = input("请输入源语言（支持：zh/en/ja/ko/fr/de/es，输入 'auto' 自动识别）：") or "auto"
            if source_lang == "exit":
                break
            target_lang = input("请输入目标语言（支持：zh/en/ja/ko/fr/de/es）：") or "zh"
            if target_lang == "exit":
                break
            content = input("请输入待翻译内容：")
            if content == "exit":
                break
            
            # 解析输入
            input_data = input_parser.parse_text_input(
                content=content,
                source_lang=source_lang,
                target_lang=target_lang
            )
            logger.info(f"解析输入完成：源语言={input_data['source_lang']}, 目标语言={input_data['target_lang']}")
            
            # 执行翻译
            translation_result = await translation_core.translate(**input_data)
            logger.info("翻译完成")
            
            # 渲染输出
            output_renderer.render_text_output(translation_result)
            
            # 保存历史记录
            db_connector.save_translation_history(
                user_id="cli_user",
                source_lang=input_data["source_lang"],
                target_lang=input_data["target_lang"],
                original_content=content,
                translated_content=translation_result["translated_text"]
            )
        except TranslationAgentError as e:
            logger.error(f"翻译错误：{e.msg}（错误码：{e.code}）")
            print(f"错误：{e.msg}（错误码：{e.code}）")
        except Exception as e:
            logger.error(f"系统错误：{str(e)}")
            print(f"系统错误：{str(e)}")

# -------------------------- API接口 - 文本翻译（修正参数定义） --------------------------
# 定义Pydantic模型：显式声明输入参数（Swagger UI会生成输入框）
class TextTranslateRequest(BaseModel):
    content: str  # 必传：客户要翻译的文字
    source_lang: Optional[str] = "auto"  # 可选：源语言，默认自动识别
    target_lang: Optional[str] = "zh"  # 可选：目标语言，默认中文

@app.post("/api/translate/text")
async def translate_text(
    request: Request,
    req_data: TextTranslateRequest = Body(
        ...,
        example={
            "content": "Hello World",  # 示例文字
            "source_lang": "auto",
            "target_lang": "zh"
        }
    )
):
    try:
        # 将Pydantic模型转为字典，传给解析器
        data = req_data.model_dump()
        input_data = input_parser.parse_text_input(**data)
        
        # 日志记录
        user_id = request.headers.get('X-User-ID', 'anonymous')
        logger.info(f"API文本翻译请求：用户ID={user_id}, 源语言={input_data['source_lang']}")
        
        # 执行翻译
        translation_result = await translation_core.translate(**input_data)
        
        # 保存历史记录
        db_connector.save_translation_history(
            user_id=user_id,
            source_lang=input_data["source_lang"],
            target_lang=input_data["target_lang"],
            original_content=input_data["content"],
            translated_content=translation_result["translated_text"]
        )
        
        # 返回结果
        return JSONResponse({
            "code": 200,
            "message": "翻译成功",
            "data": translation_result
        })
    except TranslationAgentError as e:
        logger.error(f"API翻译错误：{e.msg}（错误码：{e.code}）")
        return JSONResponse(
            status_code=400,
            content={"code": e.code, "message": e.msg}
        )
    except Exception as e:
        logger.error(f"API系统错误：{str(e)}")
        return JSONResponse(
            status_code=500,
            content={"code": 9999, "message": "系统异常，请稍后重试"}
        )

# -------------------------- API接口 - 文件翻译 --------------------------
# （前面的导入、初始化代码不变）

# -------------------------- API接口 - 文件翻译 --------------------------
@app.post("/api/translate/file")
async def translate_file(
    source_lang: str = Form("auto"),
    target_lang: str = Form("zh"),
    files: List[UploadFile] = File(...),
    user_id: str = Form("anonymous")
):
    # 原有文件翻译的逻辑代码（保持不变）
    pass

# -------------------------- 新增：上传+翻译+直接下载接口 --------------------------
# 这里就是添加新接口的位置
@app.post("/api/upload-and-download")
async def upload_and_download(
    source_lang: str = Form("auto"),
    target_lang: str = Form("zh"),
    file: UploadFile = File(...)
):
    try:
        # 1. 保存上传的文件到input目录
        input_file_path = Path(f"./input/{file.filename}")
        with open(input_file_path, "wb") as f:
            f.write(await file.read())

        # 2. 解析文件+执行翻译
        input_data = input_parser.parse_file_input(
            file_path=str(input_file_path),
            source_lang=source_lang,
            target_lang=target_lang
        )
        translation_result = await translation_core.translate(** input_data)

        # 3. 生成翻译后的文件到output目录
        output_file_path = output_renderer.render_file_output(
            input_file_path=str(input_file_path),
            translated_content=translation_result["translated_text"],
            source_lang=source_lang,
            target_lang=target_lang
        )

        # 4. 直接返回翻译后的文件（Swagger会自动弹出下载按钮）
        return FileResponse(
            path=output_file_path,
            filename=Path(output_file_path).name,
            media_type="application/octet-stream"
        )

    except Exception as e:
        return JSONResponse(
            status_code=500,
            content={"code": 9999, "message": f"处理失败：{str(e)}"}
        )

# -------------------------- API接口 - 下载译文文件 --------------------------
# 原有的GET下载接口（可选：保留则支持通过URL下载，删除则只保留新接口的自动下载）
@app.get("/api/download/{filename}")
async def download_file(filename: str):
    file_path = Path(f"./output/translations/{filename}")
    if not file_path.exists():
        return JSONResponse(
            status_code=404,
            content={"code": 1006, "message": "文件不存在"}
        )
    return FileResponse(
        path=file_path,
        filename=filename,
        media_type="application/octet-stream"
    )

# （后面的反馈接口、自动翻译、主函数代码不变）

# -------------------------- API接口 - 下载译文文件 --------------------------
@app.get("/api/download/{filename}")
async def download_file(filename: str):
    file_path = Path(f"./output/translations/{filename}")
    if not file_path.exists():
        return JSONResponse(
            status_code=404,
            content={"code": 1006, "message": "文件不存在"}
        )
    return FileResponse(
        path=file_path,
        filename=filename,
        media_type="application/octet-stream"
    )

# -------------------------- API接口 - 反馈评分 --------------------------
@app.post("/api/translation/feedback")
async def translation_feedback(request: Request):
    try:
        data = await request.json()
        required_fields = ["translation_id", "score", "feedback"]
        for field in required_fields:
            if field not in data:
                raise TranslationAgentError(1007, f"缺少必填字段：{field}")
        
        if not (1 <= int(data["score"]) <= 5):
            raise TranslationAgentError(1008, "评分必须在1-5星之间")
        
        db_connector.save_translation_feedback(
            translation_id=data["translation_id"],
            score=int(data["score"]),
            feedback=data["feedback"],
            user_id=request.headers.get("X-User-ID", "anonymous")
        )
        
        return JSONResponse({
            "code": 200,
            "message": "反馈提交成功"
        })
    except TranslationAgentError as e:
        return JSONResponse(
            status_code=400,
            content={"code": e.code, "message": e.msg}
        )
    except Exception as e:
        logger.error(f"反馈提交错误：{str(e)}")
        return JSONResponse(
            status_code=500,
            content={"code": 9999, "message": "系统异常，请稍后重试"}
        )

# -------------------------- 自动文件翻译（监控input目录） --------------------------
async def auto_file_translation():
    logger.info("启动自动文件翻译监控服务")
    # 定义支持的文件格式
    SUPPORTED_EXTENSIONS = {".txt", ".docx", ".pdf", ".doc", ".md"}
    # 定义需要忽略的文件格式
    IGNORED_EXTENSIONS = {".py", ".pyc", ".ini", ".json", ".xml", ".log"}

    while True:
        input_dir = Path("./input")
        for file_path in input_dir.glob("*"):
            if file_path.is_file() and not file_path.name.startswith("."):
                # 过滤忽略的文件格式
                if file_path.suffix.lower() in IGNORED_EXTENSIONS:
                    logger.debug(f"忽略不处理的文件：{file_path.name}")
                    continue
                # 过滤仅支持的文件格式
                if file_path.suffix.lower() not in SUPPORTED_EXTENSIONS:
                    logger.warning(f"不支持的文件格式：{file_path.name}，跳过处理")
                    continue

                try:
                    logger.info(f"发现待翻译文件：{file_path.name}")
                    input_data = input_parser.parse_file_input(
                        file_path=str(file_path),
                        source_lang="auto",
                        target_lang="zh"
                    )
                    
                    translation_result = await translation_core.translate(**input_data)
                    
                    output_file_path = output_renderer.render_file_output(
                        input_file_path=str(file_path),
                        translated_content=translation_result["translated_text"],
                        source_lang=input_data["source_lang"],
                        target_lang=input_data["target_lang"]
                    )
                    
                    db_connector.save_translation_history(
                        user_id="auto_translate",
                        source_lang=input_data["source_lang"],
                        target_lang=input_data["target_lang"],
                        original_content=f"文件：{file_path.name}",
                        translated_content=f"译文文件：{os.path.basename(output_file_path)}"
                    )
                    
                    # 移动原始文件到已处理目录
                    processed_dir = Path("./input/processed")
                    processed_dir.mkdir(exist_ok=True)
                    file_path.rename(processed_dir / file_path.name)
                    logger.info(f"文件翻译完成：{file_path.name} → {os.path.basename(output_file_path)}")
                except Exception as e:
                    logger.error(f"自动文件翻译失败：{file_path.name}，错误：{str(e)}")
                    # 移动失败文件到错误目录
                    error_dir = Path("./input/error")
                    error_dir.mkdir(exist_ok=True)
                    file_path.rename(error_dir / file_path.name)
        await asyncio.sleep(10)

# -------------------------- 主函数（启动入口） --------------------------
if __name__ == "__main__":
    # 初始化数据库
    db_connector.init_database()
    
    # 根据启动参数选择运行模式
    if len(sys.argv) > 1 and sys.argv[1] == "cli":
        asyncio.run(cli_mode())
    elif len(sys.argv) > 1 and sys.argv[1] == "api":
        # 异步启动API服务和自动文件翻译任务
        async def main_api():
            asyncio.create_task(auto_file_translation())
            config = uvicorn.Config(app, host="0.0.0.0", port=8000)
            server = uvicorn.Server(config)
            await server.serve()
        
        asyncio.run(main_api())
    else:
        print("请指定运行模式：")
        print("  命令行模式：python main.py cli")
        print("  API服务模式：python main.py api")