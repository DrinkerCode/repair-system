from functools import wraps
from flask import jsonify, request
from flask_jwt_extended import verify_jwt_in_request, get_jwt_identity
from app.models.user import User

def role_required(*roles):
    """
    Decorator to check if user has required role
    
    Usage:
        @role_required('admin')
        @role_required('admin', 'worker')
    """
    def wrapper(fn):
        @wraps(fn)
        def decorator(*args, **kwargs):
            verify_jwt_in_request()
            current_user_id = get_jwt_identity()
            user = User.query.get(current_user_id)
            
            if not user:
                return jsonify({'code': 401, 'message': 'User not found'}), 401
            
            if user.role not in roles:
                return jsonify({'code': 403, 'message': 'Insufficient permissions'}), 403
            
            return fn(*args, **kwargs)
        return decorator
    return wrapper

def admin_required(fn):
    """Decorator for admin-only routes"""
    return role_required('admin')(fn)

def worker_or_admin_required(fn):
    """Decorator for worker or admin routes"""
    return role_required('worker', 'admin')(fn)

def student_or_admin_required(fn):
    """Decorator for student or admin routes"""
    return role_required('student', 'admin')(fn)
