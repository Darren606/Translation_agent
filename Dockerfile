# 选择和本地一致的Python 3.13-slim
FROM python:3.13-slim

# 设置工作目录（容器内的项目根目录）
WORKDIR /app

# 安装系统依赖（解决MySQL客户端、编译等依赖问题）
# 清理apt缓存，减小镜像体积


RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    default-libmysqlclient-dev \
    pkg-config \
    netcat-openbsd \
    && rm -rf /var/lib/apt/lists/*

# 全局配置阿里云源，提升pip安装速度
RUN pip config set global.index-url https://mirrors.aliyun.com/pypi/simple/

# 安装Python依赖（添加mysql-connector-python==8.4.0，移除冗余的mysql_connector_repackaged）
RUN pip install --no-cache-dir \
    # ====================== FastAPI核心依赖 ======================
    fastapi==0.124.4 \
    uvicorn==0.38.0 \
    python-multipart==0.0.6 \
    # ====================== 网络请求依赖 ======================
    aiohttp==3.13.2 \
    aiohappyeyeballs==2.6.1 \
    aiosignal==1.4.0 \
    requests==2.32.5 \
    # ====================== 数据库相关依赖 ======================
    pymysql==1.1.0 \  
    mysql-connector-python==9.0.0 \
    python-dotenv==1.0.0 \
    # ====================== 文件处理依赖（文档/PDF/编码） ======================
    python-docx==1.2.0 \
    PyPDF2==3.0.1 \
    chardet==5.2.0 \
    charset-normalizer==3.4.4 \
    # ====================== 数据处理/分析依赖 ======================
    numpy==2.3.5 \
    pandas==2.3.3 \
    python-dateutil==2.9.0.post0 \
    pytz==2025.2 \
    tzdata==2025.3 \
    pyarrow==22.0.0 \
    # ====================== 工具/辅助库依赖 ======================
    cachetools==6.2.3 \
    tenacity==8.5.0 \
    langdetect==1.0.9 \
    reportlab==4.4.6 \
    annotated-types==0.7.0 \
    attrs==25.4.0 \
    certifi==2025.11.12 \
    click==8.3.1 \
    colorama==0.4.6 \
    distro==1.9.0 \
    frozenlist==1.8.0 \
    h11==0.16.0 \
    httpcore==1.0.9 \
    httpx==0.28.1 \
    idna==3.11 \
    multidict==6.7.0 \
    packaging==25.0 \
    pillow==12.0.0 \
    protobuf==6.33.2 \  
    pydantic==2.12.5 \
    pydantic_core==2.41.5 \
    six==1.17.0 \
    sniffio==1.3.1 \
    starlette==0.50.0 \
    typing_extensions==4.15.0 \
    urllib3==2.6.2 \
    yarl==1.22.0 \
    # ====================== AI/第三方服务依赖 ======================
    anthropic==0.75.0 \
    qianfan==0.4.12 \
    # ====================== 开发/可视化工具（生产环境可删除） ======================
    altair==6.0.0 \
    annotated-doc==0.0.4 \
    black==25.12.0 \
    blinker==1.9.0 \
    docstring_parser==0.17.0 \
    Flask==3.1.2 \
    gitdb==4.0.12 \
    GitPython==3.1.45 \
    itsdangerous==2.2.0 \
    Jinja2==3.1.6 \
    jiter==0.12.0 \
    jsonschema==4.25.1 \
    jsonschema-specifications==2025.9.1 \
    MarkupSafe==3.0.3 \
    mypy_extensions==1.1.0 \
    narwhals==2.13.0 \
    pathspec==0.12.1 \
    platformdirs==4.5.1 \
    propcache==0.4.1 \
    pydeck==0.9.1 \
    pytokens==0.3.0 \
    referencing==0.37.0 \
    rpds-py==0.30.0 \
    ruff==0.14.9 \
    smmap==5.0.2 \
    streamlit==1.52.1 \
    toml==0.10.2 \
    tornado==6.5.3 \
    typing-inspection==0.4.2 \
    watchdog==6.0.0 \
    Werkzeug==3.1.4

# 验证关键依赖是否安装成功（包括mysql-connector-python）
RUN pip show cachetools && pip show mysql-connector-python || (echo "依赖安装失败！" && exit 1)

# 复制项目所有代码到容器内的工作目录
COPY . .

# 初始化项目所需目录并赋予权限
RUN mkdir -p /app/input /app/output/translations /app/output/voices /app/logs /app/config \
    && chmod 777 /app/input /app/output /app/logs /app/config

# 暴露项目端口
EXPOSE 8000

# 容器启动命令
CMD ["python", "main.py", "api"]