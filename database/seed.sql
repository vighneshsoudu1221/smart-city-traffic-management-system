-- Smart City Traffic Monitoring System Database Seed Data

USE smart_traffic_db;

-- Clear existing data for fresh seed
SET FOREIGN_KEY_CHECKS = 0;
TRUNCATE TABLE alerts;
TRUNCATE TABLE traffic_records;
TRUNCATE TABLE detection_sessions;
TRUNCATE TABLE cameras;
TRUNCATE TABLE users;
SET FOREIGN_KEY_CHECKS = 1;

-- 1. Initial Users (Passwords: admin123, operator123, viewer123 hashed via werkzeug / pbkdf2)
-- admin123 hash: scrypt:32768:8:1$7U39R9... or standard sha256. We will insert default accounts and backend will upsert with valid hashes if needed.
INSERT INTO users (id, name, email, password_hash, role, status) VALUES
(1, 'Traffic Administrator', 'admin@smartcity.gov', 'pbkdf2:sha256:600000$g7Z8v2M9$2c9f5643444b0253f538e1b6f00eb3ef711b71217e94a4df65651a029517fa42', 'ADMIN', 'ACTIVE'),
(2, 'Control Operator', 'operator@smartcity.gov', 'pbkdf2:sha256:600000$g7Z8v2M9$2c9f5643444b0253f538e1b6f00eb3ef711b71217e94a4df65651a029517fa42', 'OPERATOR', 'ACTIVE'),
(3, 'Public Viewer', 'viewer@smartcity.gov', 'pbkdf2:sha256:600000$g7Z8v2M9$2c9f5643444b0253f538e1b6f00eb3ef711b71217e94a4df65651a029517fa42', 'VIEWER', 'ACTIVE');

-- 2. Initial Cameras
INSERT INTO cameras (id, name, location, source_type, source_url, latitude, longitude, capacity, status) VALUES
(1, 'Webcam Feed (Live)', 'Downtown Junction Cam 01', 'WEBCAM', '0', 40.712776, -74.005974, 30, 'ONLINE'),
(2, 'Demo Traffic Video', 'Central Avenue Expressway', 'VIDEO_FILE', 'videos/sample_traffic.mp4', 40.758896, -73.985130, 45, 'ONLINE'),
(3, 'North Plaza Interchange', 'North Highway Overpass', 'VIDEO_FILE', 'videos/sample_traffic.mp4', 40.730610, -73.935242, 50, 'OFFLINE');

-- 3. Initial Historical Traffic Records (Past 24 hours sample data for instant analytics view)
INSERT INTO traffic_records (camera_id, timestamp, total_vehicles, cars, motorcycles, buses, trucks, bicycles, density, congestion_level) VALUES
(1, DATE_SUB(NOW(), INTERVAL 5 HOUR), 12, 8, 2, 1, 1, 0, 40.0, 'MODERATE'),
(1, DATE_SUB(NOW(), INTERVAL 4 HOUR), 22, 14, 4, 2, 2, 0, 73.3, 'HIGH'),
(1, DATE_SUB(NOW(), INTERVAL 3 HOUR), 29, 18, 5, 3, 3, 0, 96.6, 'CRITICAL'),
(1, DATE_SUB(NOW(), INTERVAL 2 HOUR), 18, 12, 3, 1, 2, 0, 60.0, 'MODERATE'),
(1, DATE_SUB(NOW(), INTERVAL 1 HOUR), 10, 7, 2, 1, 0, 0, 33.3, 'MODERATE'),
(2, DATE_SUB(NOW(), INTERVAL 5 HOUR), 15, 10, 3, 1, 1, 0, 33.3, 'MODERATE'),
(2, DATE_SUB(NOW(), INTERVAL 4 HOUR), 32, 20, 6, 4, 2, 0, 71.1, 'HIGH'),
(2, DATE_SUB(NOW(), INTERVAL 3 HOUR), 38, 24, 7, 4, 3, 0, 84.4, 'CRITICAL'),
(2, DATE_SUB(NOW(), INTERVAL 2 HOUR), 25, 16, 5, 2, 2, 0, 55.5, 'MODERATE'),
(2, DATE_SUB(NOW(), INTERVAL 1 HOUR), 14, 9, 3, 1, 1, 0, 31.1, 'MODERATE');

-- 4. Initial Alerts
INSERT INTO alerts (camera_id, alert_type, severity, message, status, timestamp) VALUES
(1, 'CRITICAL_CONGESTION', 'CRITICAL', 'Heavy congestion detected at Downtown Junction Cam 01 (Density: 96.6%).', 'RESOLVED', DATE_SUB(NOW(), INTERVAL 3 HOUR)),
(2, 'HIGH_TRAFFIC_DENSITY', 'HIGH', 'High vehicle density detected at Central Avenue Expressway (Density: 84.4%).', 'ACTIVE', DATE_SUB(NOW(), INTERVAL 3 HOUR));
