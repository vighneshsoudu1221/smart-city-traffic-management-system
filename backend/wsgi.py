from gevent import monkey

monkey.patch_all()

from app import create_app, socketio  # noqa: E402

app = create_app()

if __name__ == "__main__":
    from app.config import Config

    socketio.run(app, host=Config.HOST, port=int(Config.PORT))
