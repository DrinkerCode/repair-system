from app.routes.auth import auth_bp
from app.routes.repair import repair_bp
from app.routes.worker import worker_bp
from app.routes.admin import admin_bp
from app.routes.chat import chat_bp
from app.routes.notification import notification_bp
from app.routes.forum import forum_bp
from app.routes.guestbook import guestbook_bp

def register_routes(app):
    """Register all blueprints"""
    app.register_blueprint(auth_bp)
    app.register_blueprint(repair_bp)
    app.register_blueprint(worker_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(chat_bp)
    app.register_blueprint(notification_bp)
    app.register_blueprint(forum_bp)
    app.register_blueprint(guestbook_bp)
