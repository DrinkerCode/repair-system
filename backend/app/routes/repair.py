from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from datetime import datetime
from app.extensions import db
from app.models.user import User
from app.models.repair import RepairRequest, RepairCategory, WorkOrder
from app.models.support import Announcement
from app.services.classification_service import ClassificationService
from app.services.notification_service import NotificationService
from app.services.duration_prediction_service import DurationPredictionService
from app.utils.decorators import role_required, worker_or_admin_required
from app.utils.helpers import save_uploaded_file
import json

repair_bp = Blueprint('repair', __name__, url_prefix='/api/v1')

@repair_bp.route('/requests', methods=['POST'])
@jwt_required()
def create_request():
    """Create a new repair request"""
    current_user_id = int(get_jwt_identity())
    user = User.query.get(current_user_id)
    
    if not user or user.role != 'student':
        return jsonify({'code': 403, 'message': 'Only students can create repair requests'}), 403
    
    data = request.form.to_dict()
    
    # Validate required fields
    required_fields = ['title', 'description', 'location']
    for field in required_fields:
        if field not in data:
            return jsonify({'code': 400, 'message': f'Missing field: {field}'}), 400
    
    # Auto-classify the request
    classifier = ClassificationService()
    category_id, category_name, confidence, matched_keywords = classifier.classify_request(
        data['title'], 
        data['description']
    )
    
    if not category_id:
        return jsonify({'code': 400, 'message': 'Unable to classify request'}), 400
    
    # Generate request number
    timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
    request_number = f"RP{timestamp}{current_user_id:04d}"
    
    # Handle image uploads
    images = []
    if 'images' in request.files:
        files = request.files.getlist('images')
        for file in files:
            if file and file.filename:
                filepath = save_uploaded_file(file, 'requests')
                if filepath:
                    images.append(filepath)
    
    # Create repair request
    repair_request = RepairRequest(
        request_number=request_number,
        student_id=current_user_id,
        category_id=category_id,
        title=data['title'],
        description=data['description'],
        location=data['location'],
        urgency_level=data.get('urgency_level', 'medium'),
        status='pending',
        images=json.dumps(images, ensure_ascii=False) if images else None
    )
    
    db.session.add(repair_request)
    db.session.flush()
    
    # Save classification log
    classifier.save_classification_log(
        repair_request.id,
        category_name,
        confidence,
        matched_keywords
    )
    
    db.session.commit()
    
    return jsonify({
        'code': 201,
        'message': 'Repair request created successfully',
        'data': repair_request.to_dict(),
        'classification': {
            'category': category_name,
            'confidence': confidence,
            'matched_keywords': matched_keywords
        }
    }), 201


@repair_bp.route('/requests/stats', methods=['GET'])
@jwt_required()
def get_requests_stats():
    """Get repair request statistics for dashboard"""
    try:
        current_user_id = int(get_jwt_identity())
        print(f"[STATS] User ID from JWT: {current_user_id}, type: {type(current_user_id)}")
        
        user = User.query.get(current_user_id)
        if not user:
            print(f"[STATS] User not found for ID: {current_user_id}")
            return jsonify({'code': 404, 'message': 'User not found'}), 404
        
        print(f"[STATS] User found: {user.username}, role: {user.role}")
        
        # Base query
        query = RepairRequest.query
        
        # Filter by user role
        if user.role == 'student':
            query = query.filter_by(student_id=current_user_id)
        elif user.role == 'worker':
            query = query.filter_by(assigned_worker_id=current_user_id)
        
        # Get stats
        total = query.count()
        pending = query.filter_by(status='pending').count()
        assigned = query.filter_by(status='assigned').count()
        in_progress = query.filter_by(status='in_progress').count()
        completed = query.filter_by(status='completed').count()
        cancelled = query.filter_by(status='cancelled').count()
        
        print(f"[STATS] Stats: total={total}, pending={pending}, completed={completed}")
        
        # Category distribution
        from sqlalchemy import func
        category_dist = db.session.query(
            RepairCategory.category_name,
            func.count(RepairRequest.id).label('count')
        ).join(
            RepairRequest, RepairCategory.id == RepairRequest.category_id
        ).filter(
            RepairRequest.student_id == current_user_id if user.role == 'student' else True
        ).group_by(RepairCategory.category_name).all()
        
        # Status distribution
        status_dist = {
            'pending': pending,
            'assigned': assigned,
            'in_progress': in_progress,
            'completed': completed,
            'cancelled': cancelled
        }
        
        return jsonify({
            'code': 200,
            'data': {
                'total': total,
                'pending': pending,
                'assigned': assigned,
                'in_progress': in_progress,
                'completed': completed,
                'cancelled': cancelled,
                'categories': [{'name': name, 'count': count} for name, count in category_dist],
                'status_dist': status_dist
            }
        })
    except Exception as e:
        print(f"ERROR in get_requests_stats: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({'code': 500, 'message': f'Error: {str(e)}'}), 500


@repair_bp.route('/requests', methods=['GET'])
@jwt_required()
def get_requests():
    """Get repair requests with pagination"""
    try:
        current_user_id = int(get_jwt_identity())
        
        # Get and validate pagination params
        try:
            page = int(request.args.get('page', 1))
            page_size = int(request.args.get('page_size', 10))
        except (ValueError, TypeError):
            return jsonify({'code': 400, 'message': 'Invalid pagination parameters'}), 400
        
        # Limit page_size
        page_size = min(max(page_size, 1), 100)
        page = max(page, 1)
        
        user = User.query.get(current_user_id)
        if not user:
            return jsonify({'code': 404, 'message': 'User not found'}), 404
        
        query = RepairRequest.query
        
        # Filter based on user role
        if user.role == 'student':
            query = query.filter_by(student_id=current_user_id)
        elif user.role == 'worker':
            query = query.filter_by(assigned_worker_id=current_user_id)
        
        # Apply additional filters
        status = request.args.get('status')
        if status:
            query = query.filter_by(status=status)
        
        category_id = request.args.get('category_id')
        if category_id:
            query = query.filter_by(category_id=int(category_id))
        
        query = query.order_by(RepairRequest.created_at.desc())
        
        # Use paginate with proper parameters
        pagination = query.paginate(page=page, per_page=page_size, error_out=False)
        
        return jsonify({
            'code': 200,
            'data': [req.to_dict(include_prediction=True) for req in pagination.items],
            'total': pagination.total,
            'page': page,
            'page_size': page_size,
            'pages': pagination.pages
        })
    except Exception as e:
        print(f"ERROR in get_requests: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({'code': 500, 'message': f'Error: {str(e)}'}), 500


@repair_bp.route('/requests/<int:request_id>', methods=['GET'])
@jwt_required()
def get_request_detail(request_id):
    """Get repair request detail"""
    current_user_id = int(get_jwt_identity())
    user = User.query.get(current_user_id)
    
    repair_request = RepairRequest.query.get(request_id)
    
    if not repair_request:
        return jsonify({'code': 404, 'message': 'Request not found'}), 404
    
    # Check permissions
    if user.role == 'student' and repair_request.student_id != current_user_id:
        return jsonify({'code': 403, 'message': 'Access denied'}), 403
    
    # Allow workers to view:
    # 1. Orders assigned to them
    # 2. Pending orders (available to accept)
    # 3. Admin workers can view all
    if user.role == 'worker':
        is_assigned = repair_request.assigned_worker_id == current_user_id
        is_pending = repair_request.status == 'pending' and repair_request.assigned_worker_id is None
        is_admin = user.role == 'admin'
        
        if not (is_assigned or is_pending or is_admin):
            return jsonify({'code': 403, 'message': 'Access denied'}), 403
    
    result = repair_request.to_dict()
    
    # Include work order if exists
    if repair_request.work_order:
        result['work_order'] = repair_request.work_order.to_dict()
    
    # 添加工时预测信息（仅当已分配工人时）
    if repair_request.assigned_worker_id:
        prediction = DurationPredictionService.predict_for_request(request_id)
        result['duration_prediction'] = prediction
    
    return jsonify({
        'code': 200,
        'data': result
    })


@repair_bp.route('/requests/<int:request_id>/cancel', methods=['PUT'])
@jwt_required()
def cancel_request(request_id):
    """Cancel a repair request (only if pending)"""
    current_user_id = int(get_jwt_identity())
    user = User.query.get(current_user_id)
    
    repair_request = RepairRequest.query.get(request_id)
    
    if not repair_request:
        return jsonify({'code': 404, 'message': 'Request not found'}), 404
    
    if repair_request.student_id != current_user_id:
        return jsonify({'code': 403, 'message': 'Access denied'}), 403
    
    if repair_request.status != 'pending':
        return jsonify({'code': 400, 'message': 'Can only cancel pending requests'}), 400
    
    old_status = repair_request.status
    repair_request.status = 'cancelled'
    db.session.commit()
    
    return jsonify({
        'code': 200,
        'message': 'Request cancelled successfully'
    })


@repair_bp.route('/categories', methods=['GET'])
def get_categories():
    """Get all active repair categories"""
    categories = RepairCategory.query.filter_by(is_active=True).all()
    
    return jsonify({
        'code': 200,
        'data': [cat.to_dict() for cat in categories]
    })


@repair_bp.route('/requests/<int:request_id>/rate', methods=['POST'])
@jwt_required()
def rate_request(request_id):
    """Rate a completed repair request"""
    current_user_id = int(get_jwt_identity())
    user = User.query.get(current_user_id)
    
    repair_request = RepairRequest.query.get(request_id)
    
    if not repair_request:
        return jsonify({'code': 404, 'message': 'Request not found'}), 404
    
    # Check if user owns this request
    if user.role == 'student' and repair_request.student_id != current_user_id:
        return jsonify({'code': 403, 'message': 'Access denied'}), 403
    
    # Check if request is completed
    if repair_request.status != 'completed':
        return jsonify({'code': 400, 'message': 'Can only rate completed requests'}), 400
    
    # Check if work order exists
    if not repair_request.work_order:
        return jsonify({'code': 400, 'message': 'No work order found'}), 400
    
    # Check if already rated
    if repair_request.work_order.evaluation:
        return jsonify({'code': 400, 'message': 'Already rated'}), 400
    
    data = request.get_json()
    
    # Validate rating
    rating = data.get('rating')
    if not rating or rating < 1 or rating > 5:
        return jsonify({'code': 400, 'message': 'Rating must be between 1 and 5'}), 400
    
    # Create evaluation record
    from app.models.support import EvaluationRecord
    evaluation = EvaluationRecord(
        work_order_id=repair_request.work_order.id,
        rating=rating,
        comment=data.get('comment', ''),
        tags=json.dumps(data.get('tags', []), ensure_ascii=False) if data.get('tags') else None
    )
    
    db.session.add(evaluation)
    
    # Update work order rating
    repair_request.work_order.rating = rating
    
    db.session.commit()
    
    return jsonify({
        'code': 201,
        'message': 'Rating submitted successfully',
        'data': evaluation.to_dict()
    }), 201


@repair_bp.route('/classify-preview', methods=['POST'])
@jwt_required()
def classify_preview():
    """Preview classification result before submitting"""
    data = request.get_json()
    
    if not data.get('title') or not data.get('description'):
        return jsonify({'code': 400, 'message': 'Title and description are required'}), 400
    
    classifier = ClassificationService()
    category_id, category_name, confidence, matched_keywords = classifier.classify_request(
        data['title'],
        data['description']
    )
    
    return jsonify({
        'code': 200,
        'data': {
            'category_id': category_id,
            'category_name': category_name,
            'confidence': confidence,
            'matched_keywords': matched_keywords
        }
    })


# ============================================
# Announcements
# ============================================

@repair_bp.route('/announcements', methods=['GET'])
@jwt_required()
def get_announcements():
    """Get active announcements for students"""
    current_user_id = int(get_jwt_identity())
    user = User.query.get(current_user_id)
    
    if not user or user.role != 'student':
        return jsonify({'code': 403, 'message': 'Student access required'}), 403
    
    page = request.args.get('page', 1, type=int)
    page_size = request.args.get('page_size', 20, type=int)
    
    # Get only active announcements that haven't expired
    query = Announcement.query.filter_by(is_active=True)
    
    # Filter out expired announcements
    now = datetime.utcnow()
    query = query.filter(
        db.or_(
            Announcement.expire_time.is_(None),
            Announcement.expire_time > now
        )
    )
    
    pagination = query.order_by(Announcement.publish_time.desc()).paginate(
        page=page, per_page=page_size, error_out=False
    )
    
    return jsonify({
        'code': 200,
        'data': {
            'announcements': [ann.to_dict() for ann in pagination.items],
            'total': pagination.total,
            'page': page,
            'page_size': page_size,
            'pages': pagination.pages
        }
    })


@repair_bp.route('/requests/<int:request_id>/predict-duration', methods=['GET'])
@jwt_required()
def predict_duration(request_id):
    """
    预测维修时长
    学生和管理员可以在工单分配给工人后查看预测
    """
    current_user_id = int(get_jwt_identity())
    user = User.query.get(current_user_id)
    
    if not user:
        return jsonify({'code': 404, 'message': 'User not found'}), 404
    
    # 获取工单
    repair_request = RepairRequest.query.get(request_id)
    if not repair_request:
        return jsonify({'code': 404, 'message': 'Repair request not found'}), 404
    
    # 权限检查：学生只能看自己的工单，工人只能看分配给自己的工单，管理员可以看所有
    if user.role == 'student' and repair_request.student_id != current_user_id:
        return jsonify({'code': 403, 'message': '无权查看该工单'}), 403
    elif user.role == 'worker' and repair_request.assigned_worker_id != current_user_id:
        return jsonify({'code': 403, 'message': '无权查看该工单'}), 403
    
    # 获取可选的work_hours参数
    work_hours = request.args.get('work_hours', type=float)
    
    # 调用预测服务
    prediction = DurationPredictionService.predict_for_request(request_id, work_hours)
    
    return jsonify({
        'code': 200,
        'data': prediction
    })
