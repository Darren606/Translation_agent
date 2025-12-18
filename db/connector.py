import os
import mysql.connector
from mysql.connector import Error
from datetime import datetime
from translation.exceptions import TranslationAgentError
import configparser  # 导入配置解析模块
import codecs  # 用于指定编码读取文件

class DatabaseConnector:  
    def __init__(self):
        # 初始化配置解析器
        self.config_parser = configparser.ConfigParser()
        # 读取配置文件（优先读取项目根目录的config.ini，若不存在则读config子目录）
        config_paths = ["./config.ini", "./config/config.ini"]
        config_loaded = False
        
        # 循环路径，指定UTF-8编码读取
        for path in config_paths:
            if os.path.exists(path):
                # 用utf-8编码打开文件，避免解码错误
                with codecs.open(path, 'r', encoding='utf-8') as f:
                    self.config_parser.read_file(f)
                    config_loaded = True
                    break  # 找到配置文件后退出循环
        
        if not config_loaded:
            raise TranslationAgentError(1030, "未找到数据库配置文件（config.ini）")

        # 读取[database]节的配置，并处理类型转换
        self.config = {
            "host": self.config_parser["database"].get("host", "localhost"),
            "port": self.config_parser["database"].getint("port", 3306),  # 转换为整数
            "user": self.config_parser["database"].get("user", "root"),
            "password": self.config_parser["database"].get("password", ""),  # 匹配配置文件的password键
            "database": self.config_parser["database"].get("database", "translation_agent")
        }

        # 优先读取环境变量覆盖host（适配Docker环境）
        if os.getenv("DB_HOST"):  # 如果有环境变量DB_HOST
            self.config["host"] = os.getenv("DB_HOST")  # 覆盖host配置
        
        self.connection = None  # 数据库连接对象

    def _get_connection(self):
        """获取数据库连接（复用连接）"""
        if not self.connection or not self.connection.is_connected():
            try:
                self.connection = mysql.connector.connect(**self.config)
            except Error as e:
                raise TranslationAgentError(1031, f"数据库连接失败：{str(e)}")
        return self.connection

    def init_database(self):
        """初始化数据库（创建数据库和表，若不存在）—— 解决AttributeError的核心方法"""
        connection = None
        try:
            # 先连接MySQL服务器（不指定数据库，用于创建数据库）
            connection = mysql.connector.connect(
                host=self.config["host"],
                port=self.config["port"],
                user=self.config["user"],
                password=self.config["password"]
            )
            cursor = connection.cursor()

            # 1. 创建数据库（如果不存在）
            cursor.execute(
                f"CREATE DATABASE IF NOT EXISTS {self.config['database']} "
                "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
            )
            cursor.execute(f"USE {self.config['database']}")

            # 2. 创建翻译历史表（核心业务表）
            create_history_table = """
            CREATE TABLE IF NOT EXISTS translation_history (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id VARCHAR(50) NOT NULL,
                source_lang VARCHAR(10) NOT NULL,
                target_lang VARCHAR(10) NOT NULL,
                original_content TEXT NOT NULL,
                translated_content TEXT NOT NULL,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                INDEX idx_user_id (user_id)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
            """
            cursor.execute(create_history_table)

            # 3. 创建翻译反馈表（可选，根据业务需求保留）
            create_feedback_table = """
            CREATE TABLE IF NOT EXISTS translation_feedback (
                id INT AUTO_INCREMENT PRIMARY KEY,
                translation_id INT NOT NULL,
                user_id VARCHAR(50) NOT NULL,
                score INT NOT NULL CHECK (score BETWEEN 1 AND 5),
                feedback TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (translation_id) REFERENCES translation_history(id) ON DELETE CASCADE,
                INDEX idx_translation_id (translation_id)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
            """
            cursor.execute(create_feedback_table)

            connection.commit()
            print(f"✅ 数据库 {self.config['database']} 初始化成功（表已创建/存在）")
        except Error as e:
            if connection:
                connection.rollback()
            raise TranslationAgentError(1032, f"数据库初始化失败：{str(e)}")
        finally:
            if connection and connection.is_connected():
                connection.close()

    def save_translation_history(self, user_id: str, source_lang: str, target_lang: str, original_content: str, translated_content: str) -> int:
        """保存翻译历史记录，返回记录ID"""
        connection = self._get_connection()
        try:
            cursor = connection.cursor()
            sql = """
            INSERT INTO translation_history (user_id, source_lang, target_lang, original_content, translated_content, created_at)
            VALUES (%s, %s, %s, %s, %s, %s)
            """
            created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            values = (user_id, source_lang, target_lang, original_content, translated_content, created_at)
            cursor.execute(sql, values)
            connection.commit()
            return cursor.lastrowid  # 返回新增记录的ID
        except Error as e:
            connection.rollback()
            raise TranslationAgentError(1033, f"保存翻译历史失败：{str(e)}")

    def save_translation_feedback(self, translation_id: int, user_id: str, score: int, feedback: str):
        """保存翻译反馈信息"""
        connection = self._get_connection()
        try:
            cursor = connection.cursor()
            sql = """
            INSERT INTO translation_feedback (translation_id, user_id, score, feedback, created_at)
            VALUES (%s, %s, %s, %s, %s)
            """
            created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            values = (translation_id, user_id, score, feedback, created_at)
            cursor.execute(sql, values)
            connection.commit()
        except Error as e:
            connection.rollback()
            raise TranslationAgentError(1034, f"保存翻译反馈失败：{str(e)}")

    def __del__(self):
        """销毁对象时关闭数据库连接"""
        if hasattr(self, 'connection') and self.connection and self.connection.is_connected():
            self.connection.close()
            # print("🔌 数据库连接已关闭")