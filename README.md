# Smart City Traffic Monitoring System Using Deep Learning

A production-quality real-time traffic monitoring system utilizing Deep Learning (YOLOv8), Flask, WebSockets, MySQL, and a React + Vite dashboard.

## 🌟 Features

- **Real-Time Object Detection**: Uses YOLOv8 to detect vehicles (Cars, Motorcycles, Buses, Trucks, Bicycles).
- **Vehicle Tracking**: Unique object tracker prevents double-counting vehicles across frames.
- **Traffic Density & Congestion**: Dynamic calculation of traffic density (%) against road capacity, classifying congestion (LOW, MODERATE, HIGH, CRITICAL).
- **Live Video Streaming**: Real-time MJPEG live stream broadcast to the dashboard with annotated bounding boxes and telemetry.
- **Live Dashboard**: React dashboard connected via Socket.IO, updating KPI cards, charts, and alerts without page reloads.
- **Alert Engine**: Generates and stores alerts when high congestion persists for a configurable time limit.
- **Multi-Camera Management**: Support for webcams and traffic video files. Add/edit/delete/toggle cameras from the Admin dashboard.
- **Historical Analytics**: View comprehensive historical data filtering by today, yesterday, 7 days, 30 days, or custom ranges.
- **Authentication**: JWT-based Role-Based Access Control (Admin, Operator, Viewer).
- **Fallback Mode**: Includes "Demo Video Mode" enabling full evaluation without a physical webcam.
- **Interactive Camera Network Map**: Live Leaflet map displaying camera coordinates and online/offline status.
- **Runtime Settings & CSV Export**: Persist YOLO confidence threshold, FPS limit, capacity, and alert hold time from the UI, and export traffic history to CSV.

## 🏛 Architecture

- **Frontend**: React 19, Vite, Tailwind CSS v4, Recharts, Leaflet, Lucide Icons (served via Nginx in Docker).
- **Backend**: Python 3.11, Flask, Flask-SocketIO, Gunicorn + Gevent, OpenCV, Ultralytics (YOLOv8), PyTorch.
- **Database**: MySQL 8.0 (using PyMySQL & SQLAlchemy) with automatic schema initialization and seeding (plus SQLite fallback for local dev).

## 🐳 Docker Compose Deployment (Recommended)

1. Copy `.env.example` to `.env` if you want to customize ports or secrets:
   ```bash
   cp .env.example .env
   ```
2. Build and start the full stack (MySQL + Flask/YOLOv8 + React/Nginx):
   ```bash
   docker compose up --build -d
   ```
3. Access the application:
   - **Frontend Dashboard**: `http://localhost:3000`
   - **Backend Health Check**: `http://localhost:5000/api/health`

## 🚀 Local Development Setup

### 1. Database (MySQL)
Ensure MySQL Server 8.0 is installed and running.
The application connects via `root`:`root` by default (configurable in `backend/.env`).
The backend will automatically create the database `smart_traffic_db` and seed it on startup.

### 2. Backend Setup
```bash
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python run.py
```
> The backend runs on `http://localhost:5000`

### 3. Frontend Setup
```bash
cd frontend
npm install
npm run dev
```
> The frontend runs on `http://localhost:5173`

### 4. Default Login Credentials
- **Admin**: `admin@smartcity.gov` / `admin123`
- **Operator**: `operator@smartcity.gov` / `operator123`
- **Viewer**: `viewer@smartcity.gov` / `viewer123`

## 🎛 Configuration
Edit `backend/.env` to configure:
- MySQL Credentials
- YOLO Confidence Threshold (`CONFIDENCE_THRESHOLD`)
- Processing FPS (`PROCESSING_FPS`)
- Congestion Trigger Time (`CONGESTION_ALERT_HOLD_TIME`)
