from flask_sqlalchemy import SQLAlchemy
from flask_jwt_extended import JWTManager
from flask_cors import CORS
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask import jsonify

# Initialize extensions
db = SQLAlchemy()
jwt = JWTManager()
cors = CORS()
limiter = Limiter(key_func=get_remote_address)

def init_extensions(app):
    """Initialize Flask extensions"""
    db.init_app(app)
    jwt.init_app(app)
    cors.init_app(app, resources={r"/api/*": {"origins": app.config['CORS_ORIGINS']}})
    limiter.init_app(app)
    
    # JWT error handlers with detailed logging
    @jwt.unauthorized_loader
    def custom_unauthorized_response(callback):
        print(f"[JWT ERROR] Unauthorized - callback: {callback}")
        return jsonify({
            'code': 401,
            'message': 'Missing authorization token'
        }), 401
    
    @jwt.invalid_token_loader
    def custom_invalid_token_response(callback):
        print(f"[JWT ERROR] Invalid token - callback: {callback}")
        return jsonify({
            'code': 422,
            'message': 'Invalid token',
            'detail': str(callback)
        }), 422
    
    @jwt.expired_token_loader
    def custom_expired_token_response(jwt_header, jwt_payload):
        print(f"[JWT ERROR] Token expired - header: {jwt_header}, payload: {jwt_payload}")
        return jsonify({
            'code': 401,
            'message': 'Token has expired'
        }), 401
    
    @jwt.revoked_token_loader
    def custom_revoked_token_response(jwt_header, jwt_payload):
        print(f"[JWT ERROR] Token revoked - header: {jwt_header}, payload: {jwt_payload}")
        return jsonify({
            'code': 401,
            'message': 'Token has been revoked'
        }), 401
    
    @jwt.needs_fresh_token_loader
    def custom_needs_fresh_token_response(jwt_header, jwt_payload):
        print(f"[JWT ERROR] Fresh token required - header: {jwt_header}, payload: {jwt_payload}")
        return jsonify({
            'code': 401,
            'message': 'Fresh token required'
        }), 401
    
    @jwt.token_in_blocklist_loader
    def check_if_token_in_blocklist(jwt_header, jwt_payload):
        # Placeholder for token blocklist check
        return False
