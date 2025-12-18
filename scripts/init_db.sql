CREATE DATABASE IF NOT EXISTS translation_agent CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE translation_agent;

-- 创建翻译历史表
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

-- 创建翻译反馈表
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