import os
from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
from app.config import Config
from app.extensions import init_extensions, db
from app.routes import register_routes
from flask_jwt_extended import JWTManager

def create_app(config_class=Config):
    """Application factory pattern"""
    app = Flask(__name__)
    app.config.from_object(config_class)
    
    # Enable CORS for frontend
    CORS(app, resources={
        r"/api/*": {
            "origins": ["http://localhost:3002", "http://localhost:3000", "http://localhost:3001"],
            "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
            "allow_headers": ["Content-Type", "Authorization"],
            "supports_credentials": True
        }
    })
    
    # Create upload folder if not exists
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    
    # Serve uploaded files
    @app.route('/uploads/<path:filename>')
    def serve_upload(filename):
        return send_from_directory(app.config['UPLOAD_FOLDER'], filename)
    
    # Initialize extensions
    init_extensions(app)
    
    # Register routes
    register_routes(app)
    
    # Create database tables
    with app.app_context():
        db.create_all()
    
    # Start scheduled task service (runs in background thread)
    with app.app_context():
        from app.services.scheduled_task_service import ScheduledTaskService
        ScheduledTaskService.start_scheduler()
    
    # Add error handlers
    @app.errorhandler(422)
    def handle_422(error):
        print(f"[422 ERROR] URL: {request.url}, Method: {request.method}")
        print(f"[422 ERROR] Headers: {dict(request.headers)}")
        print(f"[422 ERROR] Error: {error}")
        print(f"[422 ERROR] Description: {error.description if hasattr(error, 'description') else 'N/A'}")
        return jsonify({
            'code': 422,
            'message': 'Unprocessable Entity',
            'error': str(error.description) if hasattr(error, 'description') else 'Invalid request',
            'debug_url': request.url
        }), 422
    
    return app
