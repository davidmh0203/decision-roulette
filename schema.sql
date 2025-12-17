-- 데이터베이스 생성
CREATE DATABASE IF NOT EXISTS decision_roulette 
CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

USE decision_roulette;

-- Users 테이블
CREATE TABLE users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    email VARCHAR(255) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role ENUM('user', 'admin') NOT NULL DEFAULT 'user',
    token_version INT DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_email (email)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Decisions 테이블
CREATE TABLE decisions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    title VARCHAR(255) NOT NULL,
    context TEXT,
    result ENUM('do', 'dont') NOT NULL,
    quote VARCHAR(255),
    regret_level TINYINT,
    mood_before TINYINT,
    mood_after TINYINT,
    spin_count INT DEFAULT 1,
    decided_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_user_id (user_id),
    INDEX idx_result (result),
    INDEX idx_decided_at (decided_at),
    INDEX idx_user_decided (user_id, decided_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;


