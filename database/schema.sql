-- Smart City Traffic Monitoring System Database Schema

CREATE DATABASE IF NOT EXISTS smart_traffic_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE smart_traffic_db;

-- 1. Users Table
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(120) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role ENUM('ADMIN', 'OPERATOR', 'VIEWER') DEFAULT 'OPERATOR',
    status ENUM('ACTIVE', 'INACTIVE') DEFAULT 'ACTIVE',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 2. Cameras Table
CREATE TABLE IF NOT EXISTS cameras (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    location VARCHAR(200) NOT NULL,
    source_type ENUM('WEBCAM', 'VIDEO_FILE', 'RTSP', 'HTTP') DEFAULT 'WEBCAM',
    source_url VARCHAR(500) DEFAULT '0',
    latitude DECIMAL(10, 8) DEFAULT 40.71280000,
    longitude DECIMAL(11, 8) DEFAULT -74.00600000,
    capacity INT DEFAULT 35,
    status ENUM('ONLINE', 'OFFLINE', 'PROCESSING', 'ERROR') DEFAULT 'OFFLINE',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 3. Traffic Records Table
CREATE TABLE IF NOT EXISTS traffic_records (
    id INT AUTO_INCREMENT PRIMARY KEY,
    camera_id INT NOT NULL,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    total_vehicles INT NOT NULL DEFAULT 0,
    cars INT NOT NULL DEFAULT 0,
    motorcycles INT NOT NULL DEFAULT 0,
    buses INT NOT NULL DEFAULT 0,
    trucks INT NOT NULL DEFAULT 0,
    bicycles INT NOT NULL DEFAULT 0,
    density FLOAT NOT NULL DEFAULT 0.0,
    congestion_level ENUM('LOW', 'MODERATE', 'HIGH', 'CRITICAL') DEFAULT 'LOW',
    FOREIGN KEY (camera_id) REFERENCES cameras(id) ON DELETE CASCADE,
    INDEX idx_camera_timestamp (camera_id, timestamp)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 4. Alerts Table
CREATE TABLE IF NOT EXISTS alerts (
    id INT AUTO_INCREMENT PRIMARY KEY,
    camera_id INT NOT NULL,
    alert_type VARCHAR(50) NOT NULL,
    severity ENUM('LOW', 'MODERATE', 'HIGH', 'CRITICAL') NOT NULL DEFAULT 'HIGH',
    message TEXT NOT NULL,
    status ENUM('ACTIVE', 'RESOLVED') DEFAULT 'ACTIVE',
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    resolved_at DATETIME NULL,
    FOREIGN KEY (camera_id) REFERENCES cameras(id) ON DELETE CASCADE,
    INDEX idx_camera_status (camera_id, status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 5. Detection Sessions Table
CREATE TABLE IF NOT EXISTS detection_sessions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    camera_id INT NOT NULL,
    started_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    ended_at DATETIME NULL,
    total_vehicles_tracked INT DEFAULT 0,
    peak_density FLOAT DEFAULT 0.0,
    peak_congestion ENUM('LOW', 'MODERATE', 'HIGH', 'CRITICAL') DEFAULT 'LOW',
    FOREIGN KEY (camera_id) REFERENCES cameras(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 6. System Settings Table
CREATE TABLE IF NOT EXISTS system_settings (
    id INT PRIMARY KEY,
    confidence_threshold FLOAT NOT NULL DEFAULT 0.35,
    processing_fps INT NOT NULL DEFAULT 15,
    default_road_capacity INT NOT NULL DEFAULT 30,
    congestion_alert_hold_time INT NOT NULL DEFAULT 10,
    yolo_model_path VARCHAR(255) NOT NULL DEFAULT 'yolov8n.pt',
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
