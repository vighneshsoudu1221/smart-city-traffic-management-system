from app import create_app, socketio
from app.config import Config

app = create_app()

if __name__ == "__main__":
    print(f"Starting Smart City Traffic Monitoring Server on {Config.HOST}:{Config.PORT}...")
    socketio.run(app, host=Config.HOST, port=int(Config.PORT), debug=True, use_reloader=False, allow_unsafe_werkzeug=True)
