from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from datetime import datetime
from app.extensions import db
from app.models.user import User
from app.models.repair import RepairRequest, WorkOrder
from app.models.equipment import EquipmentAsset, EquipmentRepairHistory, SparePartInventory, InventoryTransaction
from app.models.support import Announcement
from app.services.notification_service import NotificationService
from app.utils.decorators import role_required
from app.utils.helpers import save_uploaded_file
import json

worker_bp = Blueprint('worker', __name__, url_prefix='/api/v1/worker')

@worker_bp.route('/available-orders', methods=['GET'])
@jwt_required()
def get_available_orders():
    """Get available orders for workers to accept with filtering"""
    current_user_id = int(get_jwt_identity())
    user = User.query.get(current_user_id)
    
    if not user or user.role != 'worker':
        return jsonify({'code': 403, 'message': 'Only workers can access this'}), 403
    
    page = request.args.get('page', 1, type=int)
    page_size = request.args.get('page_size', 10, type=int)
    
    # Get pending requests not assigned to anyone
    query = RepairRequest.query.filter_by(status='pending', assigned_worker_id=None)
    
    # Filter by keyword (title or description)
    keyword = request.args.get('keyword')
    if keyword:
        query = query.filter(
            db.or_(
                RepairRequest.title.like(f'%{keyword}%'),
                RepairRequest.description.like(f'%{keyword}%')
            )
        )
    
    # Filter by category
    category_id = request.args.get('category_id')
    if category_id:
        query = query.filter_by(category_id=category_id)
    
    # Filter by urgency level
    urgency_level = request.args.get('urgency_level')
    if urgency_level:
        query = query.filter_by(urgency_level=urgency_level)
    
    # Filter by date range
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    if start_date:
        from datetime import datetime as dt
        start_dt = dt.strptime(start_date, '%Y-%m-%d')
        query = query.filter(RepairRequest.created_at >= start_dt)
    if end_date:
        from datetime import datetime as dt
        end_dt = dt.strptime(end_date + ' 23:59:59', '%Y-%m-%d %H:%M:%S')
        query = query.filter(RepairRequest.created_at <= end_dt)
    
    # Filter by specialty if worker has one (only if no category filter is applied)
    if not category_id and user.worker_profile and user.worker_profile.specialty != 'general':
        specialty_categories = {
            'electric': ['水电', '电路'],
            'water': ['水电', '水管'],
            'network': ['网络'],
            'furniture': ['家具']
        }
        categories = specialty_categories.get(user.worker_profile.specialty, [])
        if categories:
            from app.models.repair import RepairCategory
            category_ids = [cat.id for cat in RepairCategory.query.filter(
                RepairCategory.category_name.in_(categories)
            ).all()]
            if category_ids:
                query = query.filter(RepairRequest.category_id.in_(category_ids))
    
    query = query.order_by(RepairRequest.created_at.desc())
    pagination = query.paginate(page=page, per_page=page_size, error_out=False)
    
    return jsonify({
        'code': 200,
        'data': [req.to_dict() for req in pagination.items],
        'total': pagination.total,
        'page': page,
        'page_size': page_size,
        'pages': pagination.pages
    })


@worker_bp.route('/my-orders', methods=['GET'])
@jwt_required()
def get_my_orders():
    """Get orders assigned to current worker"""
    current_user_id = int(get_jwt_identity())
    user = User.query.get(current_user_id)
    
    if not user or user.role != 'worker':
        return jsonify({'code': 403, 'message': 'Only workers can access this'}), 403
    
    page = request.args.get('page', 1, type=int)
    page_size = request.args.get('page_size', 10, type=int)
    
    query = RepairRequest.query.filter_by(assigned_worker_id=current_user_id)
    
    status = request.args.get('status')
    if status:
        query = query.filter_by(status=status)
    
    query = query.order_by(RepairRequest.updated_at.desc())
    pagination = query.paginate(page=page, per_page=page_size, error_out=False)
    
    return jsonify({
        'code': 200,
        'data': [req.to_dict(include_prediction=True) for req in pagination.items],
        'total': pagination.total,
        'page': page,
        'page_size': page_size,
        'pages': pagination.pages
    })


@worker_bp.route('/orders/<int:request_id>/accept', methods=['POST'])
@jwt_required()
def accept_order(request_id):
    """Accept a repair order"""
    current_user_id = int(get_jwt_identity())
    user = User.query.get(current_user_id)
    
    if not user or user.role != 'worker':
        return jsonify({'code': 403, 'message': 'Only workers can accept orders'}), 403
    
    repair_request = RepairRequest.query.get(request_id)
    
    if not repair_request:
        return jsonify({'code': 404, 'message': 'Request not found'}), 404
    
    if repair_request.status != 'pending':
        return jsonify({'code': 400, 'message': 'Order is not available'}), 400
    
    # Use transaction to prevent concurrent acceptance
    try:
        repair_request.assigned_worker_id = current_user_id
        repair_request.status = 'assigned'
        
        # Create work order record
        work_order = WorkOrder(
            request_id=request_id,
            worker_id=current_user_id,
            accept_time=datetime.utcnow()
        )
        db.session.add(work_order)
        
        # Update worker stats
        if user.worker_profile:
            user.worker_profile.status = 'busy'
        
        db.session.commit()
        
        # Notify student
        NotificationService.notify_work_order_status_change(
            repair_request.student_id,
            repair_request.request_number,
            'pending',
            'assigned'
        )
        
        return jsonify({
            'code': 200,
            'message': 'Order accepted successfully'
        })
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'code': 500, 'message': f'Failed to accept order: {str(e)}'}), 500


@worker_bp.route('/orders/<int:request_id>/start', methods=['PUT'])
@jwt_required()
def start_order(request_id):
    """Start working on an order"""
    current_user_id = int(get_jwt_identity())
    user = User.query.get(current_user_id)
    
    repair_request = RepairRequest.query.get(request_id)
    
    if not repair_request:
        return jsonify({'code': 404, 'message': 'Request not found'}), 404
    
    if repair_request.assigned_worker_id != current_user_id:
        return jsonify({'code': 403, 'message': 'Access denied'}), 403
    
    if repair_request.status != 'assigned':
        return jsonify({'code': 400, 'message': 'Order is not in assigned status'}), 400
    
    old_status = repair_request.status
    repair_request.status = 'in_progress'
    
    # Update work order
    work_order = WorkOrder.query.filter_by(request_id=request_id).first()
    if work_order:
        work_order.start_time = datetime.utcnow()
    
    db.session.commit()
    
    # Notify student
    NotificationService.notify_work_order_status_change(
        repair_request.student_id,
        repair_request.request_number,
        old_status,
        'in_progress'
    )
    
    return jsonify({
        'code': 200,
        'message': 'Order started successfully'
    })


@worker_bp.route('/orders/<int:request_id>/complete', methods=['PUT'])
@jwt_required()
def complete_order(request_id):
    """Complete a repair order with optional spare parts usage"""
    current_user_id = int(get_jwt_identity())
    user = User.query.get(current_user_id)
    
    data = request.form.to_dict()
    
    repair_request = RepairRequest.query.get(request_id)
    
    if not repair_request:
        return jsonify({'code': 404, 'message': 'Request not found'}), 404
    
    if repair_request.assigned_worker_id != current_user_id:
        return jsonify({'code': 403, 'message': 'Access denied'}), 403
    
    if repair_request.status != 'in_progress':
        return jsonify({'code': 400, 'message': 'Order is not in progress'}), 400
    
    # Handle result images
    result_images = []
    if 'result_images' in request.files:
        files = request.files.getlist('result_images')
        for file in files:
            if file and file.filename:
                filepath = save_uploaded_file(file, 'results')
                if filepath:
                    result_images.append(filepath)
    
    old_status = repair_request.status
    repair_request.status = 'completed'
    repair_request.completed_at = datetime.utcnow()
    
    # Update work order
    work_order = WorkOrder.query.filter_by(request_id=request_id).first()
    if work_order:
        work_order.complete_time = datetime.utcnow()
        work_order.solution_description = data.get('solution_description', '')
        work_order.result_images = json.dumps(result_images, ensure_ascii=False) if result_images else None
        work_order.work_hours = float(data.get('work_hours', 0))
    
    # Process spare parts usage (if provided)
    parts_used_data = data.get('parts_used', '')
    total_parts_cost = 0.0
    
    if parts_used_data:
        try:
            parts_list = json.loads(parts_used_data)
            if isinstance(parts_list, list):
                for part_item in parts_list:
                    part_id = part_item.get('part_id')
                    quantity = part_item.get('quantity', 0)
                    
                    if part_id and quantity > 0:
                        part = SparePartInventory.query.get(part_id)
                        if part:
                            # Check if enough stock
                            if part.current_stock < quantity:
                                return jsonify({
                                    'code': 400,
                                    'message': f'Insufficient stock for {part.part_name}'
                                }), 400
                            
                            # Deduct stock
                            before_stock = part.current_stock
                            part.current_stock -= quantity
                            after_stock = part.current_stock
                            
                            # Record transaction
                            transaction = InventoryTransaction(
                                part_id=part_id,
                                transaction_type='out',
                                quantity=-quantity,
                                before_stock=before_stock,
                                after_stock=after_stock,
                                related_work_order_id=work_order.id if work_order else None,
                                operator_id=current_user_id,
                                reason=f'工单使用: {repair_request.request_number}'
                            )
                            db.session.add(transaction)
                            
                            # Calculate cost
                            total_parts_cost += quantity * part.unit_price
                
                # Save parts used to work order
                if work_order:
                    work_order.parts_used = parts_used_data
                    work_order.parts_cost = total_parts_cost
                    
        except Exception as e:
            print(f"Error processing parts: {str(e)}")
            # Continue without parts if there's an error
    
    # Update worker stats
    if user.worker_profile:
        user.worker_profile.total_completed += 1
        user.worker_profile.status = 'active'
    
    # If this repair is linked to equipment, update equipment repair history
    equipment_id = data.get('equipment_id')
    if equipment_id and work_order:
        equipment = EquipmentAsset.query.get(equipment_id)
        if equipment:
            # Create equipment repair history record
            equip_repair = EquipmentRepairHistory(
                equipment_id=equipment_id,
                request_id=request_id,
                repair_date=datetime.utcnow(),
                worker_id=current_user_id,
                fault_description=data.get('solution_description', ''),
                repair_action=data.get('solution_description', ''),
                parts_used=parts_used_data if parts_used_data else None,
                cost=total_parts_cost,
                duration_hours=float(data.get('work_hours', 0)),
                result='completed',
                images=json.dumps(result_images, ensure_ascii=False) if result_images else None
            )
            db.session.add(equip_repair)
            
            # Update equipment stats
            equipment.total_repair_count += 1
            equipment.last_repair_date = datetime.utcnow()
    
    db.session.commit()
    
    # Notify student
    NotificationService.notify_work_order_status_change(
        repair_request.student_id,
        repair_request.request_number,
        old_status,
        'completed'
    )
    
    return jsonify({
        'code': 200,
        'message': 'Order completed successfully',
        'data': {
            'parts_cost': total_parts_cost,
            'parts_count': len(json.loads(parts_used_data)) if parts_used_data else 0
        }
    })


@worker_bp.route('/spare-parts', methods=['GET'])
@jwt_required()
def get_spare_parts():
    """Get available spare parts for workers to use in repairs"""
    current_user_id = int(get_jwt_identity())
    user = User.query.get(current_user_id)
    
    if not user or user.role != 'worker':
        return jsonify({'code': 403, 'message': 'Worker access required'}), 403
    
    page = request.args.get('page', 1, type=int)
    page_size = request.args.get('page_size', 50, type=int)
    category = request.args.get('category', None)
    search = request.args.get('search', None)
    in_stock_only = request.args.get('in_stock_only', False, type=lambda x: x.lower() == 'true')
    
    query = SparePartInventory.query.filter_by(status='active')
    
    if category:
        query = query.filter_by(category=category)
    if in_stock_only:
        query = query.filter(SparePartInventory.current_stock > 0)
    if search:
        query = query.filter(
            db.or_(
                SparePartInventory.part_code.like(f'%{search}%'),
                SparePartInventory.part_name.like(f'%{search}%')
            )
        )
    
    pagination = query.order_by(SparePartInventory.part_code).paginate(
        page=page, per_page=page_size, error_out=False
    )
    
    return jsonify({
        'code': 200,
        'data': {
            'parts': [part.to_dict() for part in pagination.items],
            'total': pagination.total,
            'page': page,
            'page_size': page_size,
            'pages': pagination.pages
        }
    })


@worker_bp.route('/statistics', methods=['GET'])
@jwt_required()
def get_worker_statistics():
    """Get worker's personal statistics"""
    current_user_id = int(get_jwt_identity())
    user = User.query.get(current_user_id)
    
    if not user or user.role != 'worker':
        return jsonify({'code': 403, 'message': 'Only workers can access this'}), 403
    
    from sqlalchemy import func
    from datetime import timedelta, datetime as dt
    
    # Get completed orders count
    completed_count = RepairRequest.query.filter_by(
        assigned_worker_id=current_user_id,
        status='completed'
    ).count()
    
    # Get in-progress orders count
    in_progress_count = RepairRequest.query.filter_by(
        assigned_worker_id=current_user_id,
        status='in_progress'
    ).count()
    
    # Get assigned orders count
    assigned_count = RepairRequest.query.filter_by(
        assigned_worker_id=current_user_id,
        status='assigned'
    ).count()
    
    # Calculate average rating
    avg_rating = db.session.query(func.avg(WorkOrder.rating)).filter(
        WorkOrder.worker_id == current_user_id,
        WorkOrder.rating.isnot(None)
    ).scalar()
    
    # Calculate average work hours
    avg_work_hours = db.session.query(func.avg(WorkOrder.work_hours)).filter(
        WorkOrder.worker_id == current_user_id,
        WorkOrder.work_hours.isnot(None)
    ).scalar()
    
    # Today's completed count
    today_start = dt.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    today_count = RepairRequest.query.filter_by(
        assigned_worker_id=current_user_id,
        status='completed'
    ).filter(RepairRequest.completed_at >= today_start).count()
    
    # This week's completed count
    week_start = today_start - timedelta(days=today_start.weekday())
    week_count = RepairRequest.query.filter_by(
        assigned_worker_id=current_user_id,
        status='completed'
    ).filter(RepairRequest.completed_at >= week_start).count()
    
    # This month's completed count
    month_start = today_start.replace(day=1)
    month_count = RepairRequest.query.filter_by(
        assigned_worker_id=current_user_id,
        status='completed'
    ).filter(RepairRequest.completed_at >= month_start).count()
    
    # Get monthly completion trend (last 6 months)
    six_months_ago = dt.utcnow() - timedelta(days=180)
    
    monthly_stats = db.session.query(
        db.func.date_format(RepairRequest.completed_at, '%Y-%m').label('month'),
        db.func.count(RepairRequest.id).label('count')
    ).filter(
        RepairRequest.assigned_worker_id == current_user_id,
        RepairRequest.status == 'completed',
        RepairRequest.completed_at >= six_months_ago
    ).group_by('month').all()
    
    # Get status distribution
    status_stats = db.session.query(
        RepairRequest.status,
        db.func.count(RepairRequest.id).label('count')
    ).filter(
        RepairRequest.assigned_worker_id == current_user_id
    ).group_by(RepairRequest.status).all()
    
    status_distribution = [{'status': stat.status, 'count': stat.count} for stat in status_stats]
    
    # Get rating distribution
    rating_stats = db.session.query(
        WorkOrder.rating,
        db.func.count(WorkOrder.id).label('count')
    ).filter(
        WorkOrder.worker_id == current_user_id,
        WorkOrder.rating.isnot(None)
    ).group_by(WorkOrder.rating).all()
    
    rating_distribution = [{'rating': int(stat.rating), 'count': stat.count} for stat in rating_stats]
    
    # Get category distribution
    from app.models.repair import RepairCategory
    category_stats = db.session.query(
        RepairCategory.category_name,
        db.func.count(RepairRequest.id).label('count')
    ).join(
        RepairRequest, RepairRequest.category_id == RepairCategory.id
    ).filter(
        RepairRequest.assigned_worker_id == current_user_id
    ).group_by(RepairCategory.category_name).all()
    
    category_distribution = [{'category': stat.category_name, 'count': stat.count} for stat in category_stats]
    
    return jsonify({
        'code': 200,
        'data': {
            'completed_count': completed_count,
            'in_progress_count': in_progress_count,
            'assigned_count': assigned_count,
            'avg_rating': round(avg_rating, 2) if avg_rating else 0,
            'avg_work_hours': round(avg_work_hours, 2) if avg_work_hours else 0,
            'today_count': today_count,
            'week_count': week_count,
            'month_count': month_count,
            'monthly_trend': [{'month': stat.month, 'count': stat.count} for stat in monthly_stats],
            'status_distribution': status_distribution,
            'rating_distribution': rating_distribution,
            'category_distribution': category_distribution
        }
    })


# ============================================
# Announcements
# ============================================

@worker_bp.route('/announcements', methods=['GET'])
@jwt_required()
def get_announcements():
    """Get active announcements for workers"""
    current_user_id = int(get_jwt_identity())
    user = User.query.get(current_user_id)
    
    if not user or user.role != 'worker':
        return jsonify({'code': 403, 'message': 'Worker access required'}), 403
    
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
