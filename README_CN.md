### 【中文版】职场多语言翻译Agent项目说明
#### 一、项目概述
项目名称：职场多语言翻译Agent
项目定位：基于Python 3.13+和OpenAI GPT-3.5的异步多语言翻译服务，通过FastAPI构建RESTful API，支持文本翻译、历史存储、用户反馈，适配职场跨语言沟通场景。
核心目标：提供稳定多语言互译能力、支持API调用与调试、持久化数据、兼容工具扩展。


#### 二、技术栈（Python 3.13+）
| 分类         | 技术/库                          | 作用                                                                 |
|--------------|----------------------------------|----------------------------------------------------------------------|
| 后端框架     | FastAPI                          | 构建高性能异步API，自动生成Swagger文档                                |
| AI接口       | OpenAI API（gpt-3.5-turbo）| 核心翻译能力，通过提示词实现多语言互译                              |
| 异步请求     | aiohttp                          | 异步调用OpenAI API，提升并发能力                                    |
| 数据库       | MySQL + mysql.connector          | 存储翻译历史、用户反馈                                              |
| 配置管理     | configparser + codecs            | 读取UTF-8配置文件，管理API密钥/数据库信息                            |
| 异常处理     | 自定义TranslationAgentError      | 统一处理业务异常（API失败、数据库错误等）|
| 开发工具     | Uvicorn                          | FastAPI的ASGI服务器，运行API服务                                    |


#### 三、核心功能
1. 文本翻译：支持中/英/日/韩/法/德/西等语言互译，自动识别源语言，异步高并发调用；
2. API接口：`/api/translate/text`（POST）实现文本翻译，`/docs`提供Swagger调试；
3. 数据持久化：保存翻译历史（用户ID/语言/原文/译文）、用户反馈（评分/内容）；
4. 配置管理：多路径读取UTF-8配置文件，校验必要配置项。


#### 四、架构与目录结构
- 架构分层：API层→核心业务层→工具层→数据层（含异常处理）
- 目录结构：
```
translation_agent/
├── config/         # 配置目录（config.ini）
├── db/             # 数据库层（connector.py）
├── tool/           # 工具层（base_tool.py/openai_translation.py）
├── translation/    # 核心业务层（core.py/exceptions.py）
├── main.py         # 项目入口（FastAPI启动/接口定义）
└── requirements.txt# 依赖列表
```


#### 五、部署步骤
1. 环境准备：安装Python 3.13+，执行`pip install fastapi uvicorn aiohttp mysql-connector-python`；
2. 配置修改：在`config/config.ini`填入OpenAI API密钥、MySQL配置；
3. 启动服务：`uvicorn main:app --reload --host 0.0.0.0 --port 8000`；
4. 接口调试：访问`http://localhost:8000/docs`使用Swagger UI测试。


