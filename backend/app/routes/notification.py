from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.services.notification_service import NotificationService

notification_bp = Blueprint('notification', __name__, url_prefix='/api/v1/notifications')

@notification_bp.route('', methods=['GET'])
@jwt_required()
def get_notifications():
    """Get user notifications with pagination"""
    current_user_id = int(get_jwt_identity())  # Convert from string to int
    
    page = request.args.get('page', 1, type=int)
    page_size = request.args.get('page_size', 10, type=int)
    
    from app.models.support import Notification
    query = Notification.query.filter_by(user_id=current_user_id)\
        .order_by(Notification.created_at.desc())
    
    pagination = query.paginate(page=page, per_page=page_size, error_out=False)
    
    return jsonify({
        'code': 200,
        'data': [notif.to_dict() for notif in pagination.items],
        'total': pagination.total,
        'page': page,
        'page_size': page_size,
        'pages': pagination.pages
    })


@notification_bp.route('/unread-count', methods=['GET'])
@jwt_required()
def get_unread_count():
    """Get unread notification count"""
    current_user_id = int(get_jwt_identity())  # Convert from string to int
    
    count = NotificationService.get_unread_count(current_user_id)
    
    return jsonify({
        'code': 200,
        'data': {'count': count}
    })


@notification_bp.route('/<int:notification_id>/read', methods=['PUT'])
@jwt_required()
def mark_as_read(notification_id):
    """Mark notification as read"""
    current_user_id = int(get_jwt_identity())  # Convert from string to int
    
    success = NotificationService.mark_as_read(notification_id, current_user_id)
    
    if success:
        return jsonify({'code': 200, 'message': 'Notification marked as read'})
    else:
        return jsonify({'code': 404, 'message': 'Notification not found'}), 404


@notification_bp.route('/read-all', methods=['PUT'])
@jwt_required()
def mark_all_as_read():
    """Mark all notifications as read"""
    current_user_id = int(get_jwt_identity())  # Convert from string to int
    
    count = NotificationService.mark_all_as_read(current_user_id)
    
    return jsonify({
        'code': 200,
        'message': f'{count} notifications marked as read'
    })
