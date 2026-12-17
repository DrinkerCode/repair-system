from flask import Blueprint, request, jsonify, current_app, send_file
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.extensions import db
from app.models.user import User, StudentProfile, WorkerProfile
from app.models.repair import RepairCategory, RepairRequest, WorkOrder
from app.models.support import Announcement, OperationLog, SystemConfig, AreaZone, StatisticsDaily
from app.models.equipment import EquipmentAsset, EquipmentRepairHistory, SparePartInventory, InventoryTransaction, EquipmentMaintenance
from app.models.spark_analysis import SparkAnalysisTask, SparkETLResult, SparkAnalysisReport
from app.services.statistics_service import StatisticsService
from app.services.spark_etl_service import SparkETLService
from datetime import datetime, date, timedelta
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from io import BytesIO
import qrcode
import base64
from io import BytesIO
import json

admin_bp = Blueprint('admin', __name__, url_prefix='/api/v1/admin')


# ============================================
# Helper Functions
# ============================================

def log_operation(user_id, action, module, details=None):
    """Log admin operation"""
    log = OperationLog(
        user_id=user_id,
        action=action,
        module=module,
        ip_address=request.remote_addr,
        details=details
    )
    db.session.add(log)
    db.session.commit()


def generate_qr_code(equipment):
    """Generate QR code with full equipment details and save as image file, return file path"""
    import os
    import json
    from datetime import datetime
    
    # Create detailed text with all equipment parameters
    qr_data = f"设备名称: {equipment.equipment_name}\n"
    qr_data += f"设备编号: {equipment.asset_code}\n"
    if equipment.model:
        qr_data += f"型号: {equipment.model}\n"
    if equipment.manufacturer:
        qr_data += f"制造商: {equipment.manufacturer}\n"
    if equipment.category:
        qr_data += f"分类: {equipment.category}\n"
    qr_data += f"安装位置: {equipment.location}\n"
    if equipment.purchase_date:
        qr_data += f"购买日期: {equipment.purchase_date.strftime('%Y-%m-%d')}\n"
    if equipment.warranty_period:
        qr_data += f"保修期: {equipment.warranty_period}个月\n"
    if equipment.warranty_expiry:
        qr_data += f"保修到期: {equipment.warranty_expiry.strftime('%Y-%m-%d')}\n"
    if equipment.specifications:
        try:
            specs = json.loads(equipment.specifications) if isinstance(equipment.specifications, str) else equipment.specifications
            for key, value in specs.items():
                qr_data += f"{key}: {value}\n"
        except:
            qr_data += f"技术参数: {equipment.specifications}\n"
    if equipment.remarks:
        qr_data += f"备注: {equipment.remarks}\n"
    
    qr = qrcode.QRCode(
        version=None,  # Auto-detect version based on data size
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=10,
        border=5
    )
    qr.add_data(qr_data)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    
    # Save to uploads/qr_codes folder
    qr_folder = os.path.join(current_app.config['UPLOAD_FOLDER'], 'qr_codes')
    os.makedirs(qr_folder, exist_ok=True)
    
    # Generate filename based on equipment code (sanitize it)
    sanitized_code = equipment.asset_code.replace(':', '_').replace('/', '_').replace('\\', '_')
    timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
    filename = f"qr_{sanitized_code}_{timestamp}.png"
    filepath = os.path.join(qr_folder, filename)
    
    img.save(filepath)
    
    # Return relative path for storage in database
    return f"/uploads/qr_codes/{filename}"


# ============================================
# Area Zone Management
# ============================================

@admin_bp.route('/area-zones', methods=['GET'])
@jwt_required()
def get_area_zones():
    """Get all area zones with pagination"""
    current_user_id = int(get_jwt_identity())
    user = User.query.get(current_user_id)
    
    if not user or user.role != 'admin':
        return jsonify({'code': 403, 'message': 'Admin access required'}), 403
    
    try:
        page = request.args.get('page', 1, type=int)
        page_size = request.args.get('page_size', 20, type=int)
        
        # Get query parameters
        keyword = request.args.get('keyword', '')
        
        # Build query
        query = AreaZone.query
        
        if keyword:
            query = query.filter(AreaZone.zone_name.like(f'%{keyword}%'))
        
        pagination = query.order_by(AreaZone.id.asc()).paginate(
            page=page, per_page=page_size, error_out=False
        )
        
        # Enrich with worker information
        zones = []
        for zone in pagination.items:
            zone_data = zone.to_dict()
            worker_ids = zone.get_worker_ids()
            workers = User.query.filter(User.id.in_(worker_ids)).all() if worker_ids else []
            zone_data['responsible_workers'] = [
                {
                    'id': w.id,
                    'name': w.username,
                    'phone': w.phone,
                    'worker_number': w.worker_profile.worker_number if w.worker_profile else None,
                    'specialty': w.worker_profile.specialty if w.worker_profile else None
                }
                for w in workers
            ]
            zones.append(zone_data)
        
        return jsonify({
            'code': 200,
            'data': {
                'zones': zones,
                'total': pagination.total,
                'page': page,
                'page_size': page_size,
                'pages': pagination.pages
            }
        })
    except Exception as e:
        print(f'[ERROR] Get area zones failed: {str(e)}')
        import traceback
        traceback.print_exc()
        return jsonify({'code': 500, 'message': f'Failed to get area zones: {str(e)}'}), 500


@admin_bp.route('/area-zones', methods=['POST'])
@jwt_required()
def create_area_zone():
    """Create a new area zone"""
    current_user_id = int(get_jwt_identity())
    user = User.query.get(current_user_id)
    
    if not user or user.role != 'admin':
        return jsonify({'code': 403, 'message': 'Admin access required'}), 403
    
    try:
        data = request.get_json()
        
        # Validate required fields
        if not data.get('zone_name'):
            return jsonify({'code': 400, 'message': 'Zone name is required'}), 400
        
        # Check if zone name already exists
        existing = AreaZone.query.filter_by(zone_name=data['zone_name']).first()
        if existing:
            return jsonify({'code': 400, 'message': 'Zone name already exists'}), 400
        
        # Create area zone
        zone = AreaZone(
            zone_name=data['zone_name'],
            buildings=json.dumps(data.get('buildings', [])),
            responsible_worker_ids=json.dumps(data.get('worker_ids', []))
        )
        
        db.session.add(zone)
        db.session.commit()
        
        log_operation(current_user_id, 'create', 'area_zone', f'Created zone: {zone.zone_name}')
        
        return jsonify({
            'code': 200,
            'message': 'Area zone created successfully',
            'data': zone.to_dict()
        })
    except Exception as e:
        db.session.rollback()
        print(f'[ERROR] Create area zone failed: {str(e)}')
        import traceback
        traceback.print_exc()
        return jsonify({'code': 500, 'message': f'Failed to create area zone: {str(e)}'}), 500


@admin_bp.route('/area-zones/<int:zone_id>', methods=['GET'])
@jwt_required()
def get_area_zone_detail(zone_id):
    """Get area zone detail"""
    current_user_id = int(get_jwt_identity())
    user = User.query.get(current_user_id)
    
    if not user or user.role != 'admin':
        return jsonify({'code': 403, 'message': 'Admin access required'}), 403
    
    try:
        zone = AreaZone.query.get(zone_id)
        if not zone:
            return jsonify({'code': 404, 'message': 'Area zone not found'}), 404
        
        zone_data = zone.to_dict()
        
        # Enrich with worker information
        worker_ids = zone.get_worker_ids()
        workers = User.query.filter(User.id.in_(worker_ids)).all() if worker_ids else []
        zone_data['responsible_workers'] = [
            {
                'id': w.id,
                'name': w.username,
                'phone': w.phone,
                'worker_number': w.worker_profile.worker_number if w.worker_profile else None,
                'specialty': w.worker_profile.specialty if w.worker_profile else None
            }
            for w in workers
        ]
        
        return jsonify({
            'code': 200,
            'data': zone_data
        })
    except Exception as e:
        print(f'[ERROR] Get area zone detail failed: {str(e)}')
        import traceback
        traceback.print_exc()
        return jsonify({'code': 500, 'message': f'Failed to get area zone detail: {str(e)}'}), 500


@admin_bp.route('/area-zones/<int:zone_id>', methods=['PUT'])
@jwt_required()
def update_area_zone(zone_id):
    """Update area zone"""
    current_user_id = int(get_jwt_identity())
    user = User.query.get(current_user_id)
    
    if not user or user.role != 'admin':
        return jsonify({'code': 403, 'message': 'Admin access required'}), 403
    
    try:
        zone = AreaZone.query.get(zone_id)
        if not zone:
            return jsonify({'code': 404, 'message': 'Area zone not found'}), 404
        
        data = request.get_json()
        
        # Update zone name if provided
        if 'zone_name' in data:
            # Check if new name already exists (exclude current zone)
            existing = AreaZone.query.filter(
                AreaZone.zone_name == data['zone_name'],
                AreaZone.id != zone_id
            ).first()
            if existing:
                return jsonify({'code': 400, 'message': 'Zone name already exists'}), 400
            zone.zone_name = data['zone_name']
        
        # Update buildings if provided
        if 'buildings' in data:
            zone.buildings = json.dumps(data['buildings'])
        
        # Update worker IDs if provided
        if 'worker_ids' in data:
            zone.responsible_worker_ids = json.dumps(data['worker_ids'])
        
        db.session.commit()
        
        log_operation(current_user_id, 'update', 'area_zone', f'Updated zone: {zone.zone_name}')
        
        return jsonify({
            'code': 200,
            'message': 'Area zone updated successfully',
            'data': zone.to_dict()
        })
    except Exception as e:
        db.session.rollback()
        print(f'[ERROR] Update area zone failed: {str(e)}')
        import traceback
        traceback.print_exc()
        return jsonify({'code': 500, 'message': f'Failed to update area zone: {str(e)}'}), 500


@admin_bp.route('/area-zones/<int:zone_id>', methods=['DELETE'])
@jwt_required()
def delete_area_zone(zone_id):
    """Delete area zone"""
    current_user_id = int(get_jwt_identity())
    user = User.query.get(current_user_id)
    
    if not user or user.role != 'admin':
        return jsonify({'code': 403, 'message': 'Admin access required'}), 403
    
    try:
        zone = AreaZone.query.get(zone_id)
        if not zone:
            return jsonify({'code': 404, 'message': 'Area zone not found'}), 404
        
        zone_name = zone.zone_name
        db.session.delete(zone)
        db.session.commit()
        
        log_operation(current_user_id, 'delete', 'area_zone', f'Deleted zone: {zone_name}')
        
        return jsonify({
            'code': 200,
            'message': 'Area zone deleted successfully'
        })
    except Exception as e:
        db.session.rollback()
        print(f'[ERROR] Delete area zone failed: {str(e)}')
        import traceback
        traceback.print_exc()
        return jsonify({'code': 500, 'message': f'Failed to delete area zone: {str(e)}'}), 500


@admin_bp.route('/area-zones/match-location', methods=['POST'])
@jwt_required()
def match_location_to_zone():
    """Match a location to the best area zone and return responsible workers"""
    current_user_id = int(get_jwt_identity())
    
    try:
        data = request.get_json()
        location = data.get('location', '')
        
        if not location:
            return jsonify({'code': 400, 'message': 'Location is required'}), 400
        
        # Get all zones
        zones = AreaZone.query.all()
        
        best_match = None
        best_score = 0
        
        # Find best matching zone based on location keywords
        for zone in zones:
            buildings = zone.get_buildings()
            score = 0
            
            # Check if location contains any building name
            for building in buildings:
                if building.lower() in location.lower():
                    score += 10
                # Check partial matches
                elif any(word.lower() in location.lower() for word in building.split()):
                    score += 5
            
            # Check zone name match
            if zone.zone_name.lower() in location.lower():
                score += 3
            
            if score > best_score:
                best_score = score
                best_match = zone
        
        if not best_match:
            return jsonify({
                'code': 200,
                'data': {
                    'matched': False,
                    'message': 'No matching zone found',
                    'worker_ids': []
                }
            })
        
        worker_ids = best_match.get_worker_ids()
        
        return jsonify({
            'code': 200,
            'data': {
                'matched': True,
                'zone_id': best_match.id,
                'zone_name': best_match.zone_name,
                'worker_ids': worker_ids,
                'score': best_score
            }
        })
    except Exception as e:
        print(f'[ERROR] Match location failed: {str(e)}')
        import traceback
        traceback.print_exc()
        return jsonify({'code': 500, 'message': f'Failed to match location: {str(e)}'}), 500


# ============================================
# Statistics Management
# ============================================

@admin_bp.route('/statistics', methods=['GET'])
@jwt_required()
def get_statistics():
    """Get summary statistics for the last N days"""
    current_user_id = int(get_jwt_identity())
    user = User.query.get(current_user_id)
    
    if not user or user.role != 'admin':
        return jsonify({'code': 403, 'message': 'Admin access required'}), 403
    
    try:
        days = request.args.get('days', 7, type=int)
        
        # Ensure days is within reasonable range
        days = max(1, min(days, 365))
        
        summary = StatisticsService.get_summary_stats(days)
        
        return jsonify({
            'code': 200,
            'data': summary
        })
    except Exception as e:
        print(f'[ERROR] Get statistics failed: {str(e)}')
        import traceback
        traceback.print_exc()
        return jsonify({'code': 500, 'message': f'Failed to get statistics: {str(e)}'}), 500


@admin_bp.route('/statistics/daily', methods=['GET'])
@jwt_required()
def get_daily_statistics():
    """Get daily statistics with date range"""
    current_user_id = int(get_jwt_identity())
    user = User.query.get(current_user_id)
    
    if not user or user.role != 'admin':
        return jsonify({'code': 403, 'message': 'Admin access required'}), 403
    
    try:
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')
        
        query = StatisticsDaily.query
        
        if start_date:
            start_dt = datetime.strptime(start_date, '%Y-%m-%d').date()
            query = query.filter(StatisticsDaily.stat_date >= start_dt)
        
        if end_date:
            end_dt = datetime.strptime(end_date, '%Y-%m-%d').date()
            query = query.filter(StatisticsDaily.stat_date <= end_dt)
        
        stats = query.order_by(StatisticsDaily.stat_date.desc()).all()
        
        return jsonify({
            'code': 200,
            'data': [s.to_dict() for s in stats]
        })
    except Exception as e:
        print(f'[ERROR] Get daily statistics failed: {str(e)}')
        import traceback
        traceback.print_exc()
        return jsonify({'code': 500, 'message': f'Failed to get daily statistics: {str(e)}'}), 500


@admin_bp.route('/statistics/calculate', methods=['POST'])
@jwt_required()
def calculate_statistics():
    """Manually trigger statistics calculation"""
    current_user_id = int(get_jwt_identity())
    user = User.query.get(current_user_id)
    
    if not user or user.role != 'admin':
        return jsonify({'code': 403, 'message': 'Admin access required'}), 403
    
    try:
        data = request.get_json() or {}
        
        if 'date' in data:
            # Calculate for specific date
            stat_date = datetime.strptime(data['date'], '%Y-%m-%d').date()
            stats = StatisticsService.calculate_daily_stats(stat_date)
        elif 'start_date' in data and 'end_date' in data:
            # Calculate for date range
            start_date = datetime.strptime(data['start_date'], '%Y-%m-%d').date()
            end_date = datetime.strptime(data['end_date'], '%Y-%m-%d').date()
            
            # Track which dates already had statistics before calculation
            existing_dates_before = set(
                row[0] for row in db.session.query(StatisticsDaily.stat_date).filter(
                    StatisticsDaily.stat_date >= start_date,
                    StatisticsDaily.stat_date <= end_date
                ).all()
            )
            
            stats_list = StatisticsService.calculate_range_stats(start_date, end_date)
            
            # Count new vs existing
            new_count = sum(1 for s in stats_list if s.stat_date not in existing_dates_before)
            existing_count = len(stats_list) - new_count
            
            message = f'Statistics calculated for {len(stats_list)} days'
            if new_count == 0:
                message = f'All {len(stats_list)} days already have statistics (no recalculation)'
            elif new_count < len(stats_list):
                message = f'Calculated {new_count} new days, {existing_count} days already existed'
            
            return jsonify({
                'code': 200,
                'message': message,
                'data': {'count': len(stats_list), 'new': new_count, 'existing': existing_count}
            })
        else:
            # Calculate for yesterday (default)
            stats = StatisticsService.calculate_daily_stats()
        
        if stats:
            log_operation(current_user_id, 'calculate', 'statistics', f'Calculated statistics')
            return jsonify({
                'code': 200,
                'message': 'Statistics calculated successfully',
                'data': stats.to_dict() if hasattr(stats, 'to_dict') else {'count': len(stats)}
            })
        else:
            return jsonify({'code': 500, 'message': 'Failed to calculate statistics'}), 500
            
    except Exception as e:
        print(f'[ERROR] Calculate statistics failed: {str(e)}')
        import traceback
        traceback.print_exc()
        return jsonify({'code': 500, 'message': f'Failed to calculate statistics: {str(e)}'}), 500


@admin_bp.route('/statistics/export', methods=['GET'])
@jwt_required()
def export_statistics_excel():
    """Export statistics data to Excel file"""
    current_user_id = int(get_jwt_identity())
    user = User.query.get(current_user_id)
    
    if not user or user.role != 'admin':
        return jsonify({'code': 403, 'message': 'Admin access required'}), 403
    
    try:
        # Get date range from query parameters
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')
        
        # Build query
        query = StatisticsDaily.query
        
        if start_date:
            start_dt = datetime.strptime(start_date, '%Y-%m-%d').date()
            query = query.filter(StatisticsDaily.stat_date >= start_dt)
        
        if end_date:
            end_dt = datetime.strptime(end_date, '%Y-%m-%d').date()
            query = query.filter(StatisticsDaily.stat_date <= end_dt)
        
        stats = query.order_by(StatisticsDaily.stat_date.desc()).all()
        
        if not stats:
            return jsonify({'code': 404, 'message': 'No statistics data to export'}), 404
        
        # Create Excel workbook
        wb = Workbook()
        ws = wb.active
        ws.title = "Daily Statistics"
        
        # Define styles
        header_font = Font(name='Arial', size=12, bold=True, color='FFFFFF')
        header_fill = PatternFill(start_color='4472C4', end_color='4472C4', fill_type='solid')
        header_alignment = Alignment(horizontal='center', vertical='center')
        cell_alignment = Alignment(horizontal='center', vertical='center')
        thin_border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )
        
        # Set column widths
        ws.column_dimensions['A'].width = 15
        ws.column_dimensions['B'].width = 15
        ws.column_dimensions['C'].width = 15
        ws.column_dimensions['D'].width = 15
        ws.column_dimensions['E'].width = 18
        ws.column_dimensions['F'].width = 18
        ws.column_dimensions['G'].width = 20
        
        # Headers
        headers = ['日期', '总报修数', '已完成', '完成率', '平均响应时间(小时)', '平均完成时间(小时)', '分类分布']
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col, value=header)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = header_alignment
            cell.border = thin_border
        
        # Data rows
        for row_num, stat in enumerate(stats, 2):
            # Calculate completion rate
            completion_rate = (stat.completed_requests / stat.total_requests * 100) if stat.total_requests > 0 else 0
            
            # Format category distribution
            category_dist = stat.get_category_distribution()
            category_text = ', '.join([f'{k}: {v}' for k, v in category_dist.items()]) if category_dist else '-'
            
            data = [
                stat.stat_date.strftime('%Y-%m-%d'),
                stat.total_requests,
                stat.completed_requests,
                f'{completion_rate:.1f}%',
                round(stat.avg_response_hours, 2) if stat.avg_response_hours else '-',
                round(stat.avg_completion_hours, 2) if stat.avg_completion_hours else '-',
                category_text
            ]
            
            for col, value in enumerate(data, 1):
                cell = ws.cell(row=row_num, column=col, value=value)
                cell.alignment = cell_alignment
                cell.border = thin_border
        
        # Create summary sheet
        ws2 = wb.create_sheet(title="Summary")
        
        # Summary headers
        summary_headers = ['统计指标', '数值']
        for col, header in enumerate(summary_headers, 1):
            cell = ws2.cell(row=1, column=col, value=header)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = header_alignment
            cell.border = thin_border
        
        # Calculate summary
        total_requests = sum(s.total_requests for s in stats)
        completed_requests = sum(s.completed_requests for s in stats)
        completion_rate = (completed_requests / total_requests * 100) if total_requests > 0 else 0
        
        response_hours = [s.avg_response_hours for s in stats if s.avg_response_hours is not None]
        completion_hours = [s.avg_completion_hours for s in stats if s.avg_completion_hours is not None]
        
        avg_response = round(sum(response_hours) / len(response_hours), 2) if response_hours else '-'
        avg_completion = round(sum(completion_hours) / len(completion_hours), 2) if completion_hours else '-'
        
        summary_data = [
            ['统计天数', len(stats)],
            ['总报修数', total_requests],
            ['已完成报修', completed_requests],
            ['总体完工率', f'{completion_rate:.2f}%'],
            ['平均响应时间', f'{avg_response}小时' if avg_response != '-' else '-'],
            ['平均完成时间', f'{avg_completion}小时' if avg_completion != '-' else '-']
        ]
        
        for row_num, data_row in enumerate(summary_data, 2):
            for col, value in enumerate(data_row, 1):
                cell = ws2.cell(row=row_num, column=col, value=value)
                cell.alignment = cell_alignment
                cell.border = thin_border
        
        # Set summary column widths
        ws2.column_dimensions['A'].width = 20
        ws2.column_dimensions['B'].width = 20
        
        # Save to BytesIO
        output = BytesIO()
        wb.save(output)
        output.seek(0)
        
        # Generate filename
        filename = f'statistics_{start_date or "all"}_to_{end_date or "now"}.xlsx'
        
        return output.getvalue(), 200, {
            'Content-Type': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            'Content-Disposition': f'attachment; filename="{filename}"'
        }
        
    except Exception as e:
        print(f'[ERROR] Export statistics failed: {str(e)}')
        import traceback
        traceback.print_exc()
        return jsonify({'code': 500, 'message': f'Failed to export statistics: {str(e)}'}), 500


@admin_bp.route('/statistics/summary', methods=['GET'])
@jwt_required()
def get_dashboard_summary():
    """Get quick summary for dashboard (last 7 days)"""
    current_user_id = int(get_jwt_identity())
    user = User.query.get(current_user_id)
    
    if not user or user.role != 'admin':
        return jsonify({'code': 403, 'message': 'Admin access required'}), 403
    
    try:
        summary = StatisticsService.get_summary_stats(days=7)
        
        return jsonify({
            'code': 200,
            'data': summary
        })
    except Exception as e:
        print(f'[ERROR] Get dashboard summary failed: {str(e)}')
        import traceback
        traceback.print_exc()
        return jsonify({'code': 500, 'message': f'Failed to get dashboard summary: {str(e)}'}), 500


# ============================================
# User Management
# ============================================

@admin_bp.route('/users', methods=['GET'])
@jwt_required()
def get_users():
    """Get all users with pagination"""
    current_user_id = int(get_jwt_identity())
    user = User.query.get(current_user_id)
    
    if not user or user.role != 'admin':
        return jsonify({'code': 403, 'message': 'Admin access required'}), 403
    
    page = request.args.get('page', 1, type=int)
    page_size = request.args.get('page_size', 20, type=int)
    role = request.args.get('role', None)
    status = request.args.get('status', None)
    search = request.args.get('search', None)
    
    query = User.query
    
    if role:
        query = query.filter_by(role=role)
    if status:
        query = query.filter_by(status=status)
    if search:
        query = query.filter(
            db.or_(
                User.username.like(f'%{search}%'),
                User.email.like(f'%{search}%'),
                User.phone.like(f'%{search}%')
            )
        )
    
    pagination = query.order_by(User.created_at.desc()).paginate(
        page=page, per_page=page_size, error_out=False
    )
    
    users = []
    for u in pagination.items:
        user_dict = u.to_dict()
        
        # Add profile info based on role
        if u.role == 'student' and u.student_profile:
            user_dict['profile'] = u.student_profile.to_dict()
        elif u.role == 'worker' and u.worker_profile:
            user_dict['profile'] = u.worker_profile.to_dict()
        
        users.append(user_dict)
    
    return jsonify({
        'code': 200,
        'data': {
            'users': users,
            'total': pagination.total,
            'page': page,
            'page_size': page_size,
            'pages': pagination.pages
        }
    })


@admin_bp.route('/users/<int:user_id>', methods=['GET'])
@jwt_required()
def get_user(user_id):
    """Get user by ID"""
    current_user_id = int(get_jwt_identity())
    user = User.query.get(current_user_id)
    
    if not user or user.role != 'admin':
        return jsonify({'code': 403, 'message': 'Admin access required'}), 403
    
    target_user = User.query.get(user_id)
    if not target_user:
        return jsonify({'code': 404, 'message': 'User not found'}), 404
    
    user_dict = target_user.to_dict()
    
    if target_user.role == 'student' and target_user.student_profile:
        user_dict['profile'] = target_user.student_profile.to_dict()
    elif target_user.role == 'worker' and target_user.worker_profile:
        user_dict['profile'] = target_user.worker_profile.to_dict()
    
    return jsonify({'code': 200, 'data': user_dict})


@admin_bp.route('/users', methods=['POST'])
@jwt_required()
def create_user():
    """Create new user"""
    current_user_id = int(get_jwt_identity())
    admin = User.query.get(current_user_id)
    
    if not admin or admin.role != 'admin':
        return jsonify({'code': 403, 'message': 'Admin access required'}), 403
    
    data = request.json
    username = data.get('username')
    email = data.get('email')
    phone = data.get('phone')
    password = REDACTED
    role = data.get('role', 'student')
    
    # Check if username/email/phone exists
    if User.query.filter_by(username=username).first():
        return jsonify({'code': 400, 'message': 'Username already exists'}), 400
    if User.query.filter_by(email=email).first():
        return jsonify({'code': 400, 'message': 'Email already exists'}), 400
    if User.query.filter_by(phone=phone).first():
        return jsonify({'code': 400, 'message': 'Phone already exists'}), 400
    
    # Create user
    new_user = User(
        username=username,
        email=email,
        phone=phone,
        role=role
    )
    new_user.set_password(password)
    
    db.session.add(new_user)
    db.session.flush()
    
    # Create profile based on role
    if role == 'student':
        profile = StudentProfile(
            user_id=new_user.id,
            student_number=data.get('student_number', ''),
            college=data.get('college', ''),
            major=data.get('major', ''),
            dormitory_building=data.get('dormitory_building', ''),
            dormitory_room=data.get('dormitory_room', '')
        )
        db.session.add(profile)
    elif role == 'worker':
        profile = WorkerProfile(
            user_id=new_user.id,
            worker_number=data.get('worker_number', ''),
            specialty=data.get('specialty', 'general'),
            work_area=data.get('work_area', ''),
            rating=5.0,
            total_completed=0,
            status='active'
        )
        db.session.add(profile)
    
    db.session.commit()
    
    log_operation(current_user_id, 'create_user', 'user_management', f'Created user: {username}')
    
    return jsonify({
        'code': 200,
        'message': 'User created successfully',
        'data': new_user.to_dict()
    }), 201


@admin_bp.route('/users/<int:user_id>', methods=['PUT'])
@jwt_required()
def update_user(user_id):
    """Update user"""
    current_user_id = int(get_jwt_identity())
    admin = User.query.get(current_user_id)
    
    if not admin or admin.role != 'admin':
        return jsonify({'code': 403, 'message': 'Admin access required'}), 403
    
    target_user = User.query.get(user_id)
    if not target_user:
        return jsonify({'code': 404, 'message': 'User not found'}), 404
    
    # Prevent modification of other admin users
    if target_user.role == 'admin' and target_user.id != current_user_id:
        return jsonify({'code': 403, 'message': 'Cannot modify other admin users'}), 403
    
    data = request.json
    
    # Update basic info
    if 'email' in data:
        target_user.email = data['email']
    if 'phone' in data:
        target_user.phone = data['phone']
    if 'status' in data:
        target_user.status = data['status']
    if 'password' in data and data['password']:
        target_user.set_password(data['password'])
    
    # Update profile
    if target_user.role == 'student' and target_user.student_profile:
        profile_data = data.get('profile', {})
        if 'student_number' in profile_data:
            target_user.student_profile.student_number = profile_data['student_number']
        if 'college' in profile_data:
            target_user.student_profile.college = profile_data['college']
        if 'major' in profile_data:
            target_user.student_profile.major = profile_data['major']
        if 'dormitory_building' in profile_data:
            target_user.student_profile.dormitory_building = profile_data['dormitory_building']
        if 'dormitory_room' in profile_data:
            target_user.student_profile.dormitory_room = profile_data['dormitory_room']
    
    elif target_user.role == 'worker' and target_user.worker_profile:
        profile_data = data.get('profile', {})
        if 'worker_number' in profile_data:
            target_user.worker_profile.worker_number = profile_data['worker_number']
        if 'specialty' in profile_data:
            target_user.worker_profile.specialty = profile_data['specialty']
        if 'work_area' in profile_data:
            target_user.worker_profile.work_area = profile_data['work_area']
        if 'status' in profile_data:
            target_user.worker_profile.status = profile_data['status']
    
    db.session.commit()
    
    log_operation(current_user_id, 'update_user', 'user_management', f'Updated user: {target_user.username}')
    
    return jsonify({
        'code': 200,
        'message': 'User updated successfully',
        'data': target_user.to_dict()
    })


@admin_bp.route('/users/<int:user_id>', methods=['DELETE'])
@jwt_required()
def delete_user(user_id):
    """Delete user"""
    current_user_id = int(get_jwt_identity())
    admin = User.query.get(current_user_id)
    
    if not admin or admin.role != 'admin':
        return jsonify({'code': 403, 'message': 'Admin access required'}), 403
    
    target_user = User.query.get(user_id)
    if not target_user:
        return jsonify({'code': 404, 'message': 'User not found'}), 404
    
    # Prevent deleting self or other admin users
    if target_user.id == current_user_id:
        return jsonify({'code': 400, 'message': 'Cannot delete yourself'}), 400
    
    if target_user.role == 'admin':
        return jsonify({'code': 403, 'message': 'Cannot delete other admin users'}), 403
    
    username = target_user.username
    db.session.delete(target_user)
    db.session.commit()
    
    log_operation(current_user_id, 'delete_user', 'user_management', f'Deleted user: {username}')
    
    return jsonify({
        'code': 200,
        'message': 'User deleted successfully'
    })


# ============================================
# Repair Category Management
# ============================================

@admin_bp.route('/categories', methods=['GET'])
@jwt_required()
def get_categories():
    """Get all repair categories"""
    current_user_id = int(get_jwt_identity())
    user = User.query.get(current_user_id)
    
    if not user or user.role != 'admin':
        return jsonify({'code': 403, 'message': 'Admin access required'}), 403
    
    categories = RepairCategory.query.all()
    
    return jsonify({
        'code': 200,
        'data': [cat.to_dict() for cat in categories]
    })


@admin_bp.route('/categories', methods=['POST'])
@jwt_required()
def create_category():
    """Create repair category"""
    current_user_id = int(get_jwt_identity())
    admin = User.query.get(current_user_id)
    
    if not admin or admin.role != 'admin':
        return jsonify({'code': 403, 'message': 'Admin access required'}), 403
    
    data = request.json
    
    # Check if category name exists
    if RepairCategory.query.filter_by(category_name=data['category_name']).first():
        return jsonify({'code': 400, 'message': 'Category already exists'}), 400
    
    category = RepairCategory(
        category_name=data['category_name'],
        description=data.get('description', ''),
        icon=data.get('icon', ''),
        keywords=data.get('keywords', []),
        priority_weight=data.get('priority_weight', 1),
        is_active=data.get('is_active', True)
    )
    
    db.session.add(category)
    db.session.commit()
    
    log_operation(current_user_id, 'create_category', 'category_management', f'Created category: {category.category_name}')
    
    return jsonify({
        'code': 200,
        'message': 'Category created successfully',
        'data': category.to_dict()
    }), 201


@admin_bp.route('/categories/<int:category_id>', methods=['PUT'])
@jwt_required()
def update_category(category_id):
    """Update repair category"""
    current_user_id = int(get_jwt_identity())
    admin = User.query.get(current_user_id)
    
    if not admin or admin.role != 'admin':
        return jsonify({'code': 403, 'message': 'Admin access required'}), 403
    
    category = RepairCategory.query.get(category_id)
    if not category:
        return jsonify({'code': 404, 'message': 'Category not found'}), 404
    
    data = request.json
    
    category.category_name = data.get('category_name', category.category_name)
    category.description = data.get('description', category.description)
    category.icon = data.get('icon', category.icon)
    category.keywords = data.get('keywords', category.keywords)
    category.priority_weight = data.get('priority_weight', category.priority_weight)
    category.is_active = data.get('is_active', category.is_active)
    
    db.session.commit()
    
    log_operation(current_user_id, 'update_category', 'category_management', f'Updated category: {category.category_name}')
    
    return jsonify({
        'code': 200,
        'message': 'Category updated successfully',
        'data': category.to_dict()
    })


@admin_bp.route('/categories/<int:category_id>', methods=['DELETE'])
@jwt_required()
def delete_category(category_id):
    """Delete repair category"""
    current_user_id = int(get_jwt_identity())
    admin = User.query.get(current_user_id)
    
    if not admin or admin.role != 'admin':
        return jsonify({'code': 403, 'message': 'Admin access required'}), 403
    
    category = RepairCategory.query.get(category_id)
    if not category:
        return jsonify({'code': 404, 'message': 'Category not found'}), 404
    
    # Check if category is in use
    if RepairRequest.query.filter_by(category_id=category_id).first():
        return jsonify({'code': 400, 'message': 'Cannot delete category in use'}), 400
    
    category_name = category.category_name
    db.session.delete(category)
    db.session.commit()
    
    log_operation(current_user_id, 'delete_category', 'category_management', f'Deleted category: {category_name}')
    
    return jsonify({
        'code': 200,
        'message': 'Category deleted successfully'
    })


# ============================================
# Student Profile Management
# ============================================

@admin_bp.route('/students', methods=['GET'])
@jwt_required()
def get_students():
    """Get all student profiles with pagination"""
    current_user_id = int(get_jwt_identity())
    user = User.query.get(current_user_id)
    
    if not user or user.role != 'admin':
        return jsonify({'code': 403, 'message': 'Admin access required'}), 403
    
    page = request.args.get('page', 1, type=int)
    page_size = request.args.get('page_size', 20, type=int)
    search = request.args.get('search', None)
    college = request.args.get('college', None)
    
    # Join with User table to get created_at
    query = db.session.query(StudentProfile, User).join(User, StudentProfile.user_id == User.id)
    
    if search:
        query = query.filter(
            db.or_(
                StudentProfile.student_number.like(f'%{search}%'),
                User.username.like(f'%{search}%')
            )
        )
    if college:
        query = query.filter(StudentProfile.college == college)
    
    pagination = query.order_by(User.created_at.desc()).paginate(
        page=page, per_page=page_size, error_out=False
    )
    
    # Extract student profiles from joined result
    students = []
    for student_profile, user in pagination.items:
        student_dict = student_profile.to_dict()
        student_dict['username'] = user.username
        student_dict['email'] = user.email
        student_dict['phone'] = user.phone
        student_dict['created_at'] = user.created_at
        students.append(student_dict)
    
    return jsonify({
        'code': 200,
        'data': {
            'students': students,
            'total': pagination.total,
            'page': page,
            'page_size': page_size,
            'pages': pagination.pages
        }
    })


@admin_bp.route('/students', methods=['POST'])
@jwt_required()
def create_student():
    """Create student profile"""
    current_user_id = int(get_jwt_identity())
    admin = User.query.get(current_user_id)
    
    if not admin or admin.role != 'admin':
        return jsonify({'code': 403, 'message': 'Admin access required'}), 403
    
    data = request.json
    
    # Check if student_id exists
    if StudentProfile.query.filter_by(student_id=data['student_id']).first():
        return jsonify({'code': 400, 'message': 'Student ID already exists'}), 400
    
    student = StudentProfile(**data)
    db.session.add(student)
    db.session.commit()
    
    log_operation(current_user_id, 'create_student', 'student_management', f'Created student: {student.name}')
    
    return jsonify({
        'code': 200,
        'message': 'Student created successfully',
        'data': student.to_dict()
    }), 201


@admin_bp.route('/students/<int:student_id>', methods=['PUT'])
@jwt_required()
def update_student(student_id):
    """Update student profile"""
    current_user_id = int(get_jwt_identity())
    admin = User.query.get(current_user_id)
    
    if not admin or admin.role != 'admin':
        return jsonify({'code': 403, 'message': 'Admin access required'}), 403
    
    student = StudentProfile.query.get(student_id)
    if not student:
        return jsonify({'code': 404, 'message': 'Student not found'}), 404
    
    data = request.json
    
    for key, value in data.items():
        if hasattr(student, key):
            setattr(student, key, value)
    
    db.session.commit()
    
    log_operation(current_user_id, 'update_student', 'student_management', f'Updated student: {student.name}')
    
    return jsonify({
        'code': 200,
        'message': 'Student updated successfully',
        'data': student.to_dict()
    })


@admin_bp.route('/students/<int:student_id>', methods=['DELETE'])
@jwt_required()
def delete_student(student_id):
    """Delete student profile"""
    current_user_id = int(get_jwt_identity())
    admin = User.query.get(current_user_id)
    
    if not admin or admin.role != 'admin':
        return jsonify({'code': 403, 'message': 'Admin access required'}), 403
    
    student = StudentProfile.query.get(student_id)
    if not student:
        return jsonify({'code': 404, 'message': 'Student not found'}), 404
    
    student_name = student.name
    db.session.delete(student)
    db.session.commit()
    
    log_operation(current_user_id, 'delete_student', 'student_management', f'Deleted student: {student_name}')
    
    return jsonify({
        'code': 200,
        'message': 'Student deleted successfully'
    })


# ============================================
# Worker Profile Management
# ============================================

@admin_bp.route('/workers', methods=['GET'])
@jwt_required()
def get_workers():
    """Get all worker profiles with pagination"""
    current_user_id = int(get_jwt_identity())
    user = User.query.get(current_user_id)
    
    if not user or user.role != 'admin':
        return jsonify({'code': 403, 'message': 'Admin access required'}), 403
    
    page = request.args.get('page', 1, type=int)
    page_size = request.args.get('page_size', 20, type=int)
    search = request.args.get('search', None)
    status = request.args.get('status', None)
    
    # Join with User table to get created_at
    query = db.session.query(WorkerProfile, User).join(User, WorkerProfile.user_id == User.id)
    
    if search:
        query = query.filter(
            db.or_(
                WorkerProfile.worker_number.like(f'%{search}%'),
                User.username.like(f'%{search}%')
            )
        )
    if status:
        query = query.filter(WorkerProfile.status == status)
    
    pagination = query.order_by(User.created_at.desc()).paginate(
        page=page, per_page=page_size, error_out=False
    )
    
    # Extract worker profiles from joined result
    workers = []
    for worker_profile, user in pagination.items:
        worker_dict = worker_profile.to_dict()
        worker_dict['username'] = user.username
        worker_dict['email'] = user.email
        worker_dict['phone'] = user.phone
        worker_dict['created_at'] = user.created_at
        workers.append(worker_dict)
    
    return jsonify({
        'code': 200,
        'data': {
            'workers': workers,
            'total': pagination.total,
            'page': page,
            'page_size': page_size,
            'pages': pagination.pages
        }
    })


@admin_bp.route('/workers', methods=['POST'])
@jwt_required()
def create_worker():
    """Create worker profile"""
    current_user_id = int(get_jwt_identity())
    admin = User.query.get(current_user_id)
    
    if not admin or admin.role != 'admin':
        return jsonify({'code': 403, 'message': 'Admin access required'}), 403
    
    data = request.json
    
    # Check if worker_id exists
    if WorkerProfile.query.filter_by(worker_id=data['worker_id']).first():
        return jsonify({'code': 400, 'message': 'Worker ID already exists'}), 400
    
    worker = WorkerProfile(**data)
    db.session.add(worker)
    db.session.commit()
    
    log_operation(current_user_id, 'create_worker', 'worker_management', f'Created worker: {worker.name}')
    
    return jsonify({
        'code': 200,
        'message': 'Worker created successfully',
        'data': worker.to_dict()
    }), 201


@admin_bp.route('/workers/<int:worker_id>', methods=['PUT'])
@jwt_required()
def update_worker(worker_id):
    """Update worker profile"""
    current_user_id = int(get_jwt_identity())
    admin = User.query.get(current_user_id)
    
    if not admin or admin.role != 'admin':
        return jsonify({'code': 403, 'message': 'Admin access required'}), 403
    
    worker = WorkerProfile.query.get(worker_id)
    if not worker:
        return jsonify({'code': 404, 'message': 'Worker not found'}), 404
    
    data = request.json
    
    for key, value in data.items():
        if hasattr(worker, key):
            setattr(worker, key, value)
    
    db.session.commit()
    
    log_operation(current_user_id, 'update_worker', 'worker_management', f'Updated worker: {worker.name}')
    
    return jsonify({
        'code': 200,
        'message': 'Worker updated successfully',
        'data': worker.to_dict()
    })


@admin_bp.route('/workers/<int:worker_id>', methods=['DELETE'])
@jwt_required()
def delete_worker(worker_id):
    """Delete worker profile"""
    current_user_id = int(get_jwt_identity())
    admin = User.query.get(current_user_id)
    
    if not admin or admin.role != 'admin':
        return jsonify({'code': 403, 'message': 'Admin access required'}), 403
    
    worker = WorkerProfile.query.get(worker_id)
    if not worker:
        return jsonify({'code': 404, 'message': 'Worker not found'}), 404
    
    worker_name = worker.name
    db.session.delete(worker)
    db.session.commit()
    
    log_operation(current_user_id, 'delete_worker', 'worker_management', f'Deleted worker: {worker_name}')
    
    return jsonify({
        'code': 200,
        'message': 'Worker deleted successfully'
    })


# ============================================
# Repair Request Management
# ============================================

@admin_bp.route('/requests', methods=['GET'])
@jwt_required()
def get_requests():
    """Get all repair requests with filters"""
    current_user_id = int(get_jwt_identity())
    user = User.query.get(current_user_id)
    
    if not user or user.role != 'admin':
        return jsonify({'code': 403, 'message': 'Admin access required'}), 403
    
    page = request.args.get('page', 1, type=int)
    page_size = request.args.get('page_size', 20, type=int)
    status = request.args.get('status', None)
    category_id = request.args.get('category_id', None, type=int)
    urgency_level = request.args.get('urgency_level', None)
    search = request.args.get('search', None)
    
    query = RepairRequest.query
    
    if status:
        query = query.filter_by(status=status)
    if category_id:
        query = query.filter_by(category_id=category_id)
    if urgency_level:
        query = query.filter_by(urgency_level=urgency_level)
    if search:
        query = query.filter(
            db.or_(
                RepairRequest.request_number.like(f'%{search}%'),
                RepairRequest.title.like(f'%{search}%'),
                RepairRequest.location.like(f'%{search}%')
            )
        )
    
    pagination = query.order_by(RepairRequest.created_at.desc()).paginate(
        page=page, per_page=page_size, error_out=False
    )
    
    return jsonify({
        'code': 200,
        'data': {
            'requests': [req.to_dict(include_prediction=True) for req in pagination.items],
            'total': pagination.total,
            'page': page,
            'page_size': page_size,
            'pages': pagination.pages
        }
    })


@admin_bp.route('/requests/<int:request_id>', methods=['GET'])
@jwt_required()
def get_request_detail(request_id):
    """Get repair request detail by ID"""
    current_user_id = int(get_jwt_identity())
    user = User.query.get(current_user_id)
    
    if not user or user.role != 'admin':
        return jsonify({'code': 403, 'message': 'Admin access required'}), 403
    
    request_obj = RepairRequest.query.get(request_id)
    if not request_obj:
        return jsonify({'code': 404, 'message': 'Request not found'}), 404
    
    request_dict = request_obj.to_dict()
    
    # Add worker info if assigned
    if request_obj.assigned_worker_id:
        worker = User.query.get(request_obj.assigned_worker_id)
        if worker:
            request_dict['worker_name'] = worker.username
    
    # Add student info
    student_user = User.query.get(request_obj.student_id)
    if student_user:
        request_dict['student_name'] = student_user.username
        request_dict['student_phone'] = student_user.phone
    
    return jsonify({
        'code': 200,
        'data': request_dict
    })


@admin_bp.route('/requests/<int:request_id>/assign', methods=['POST'])
@jwt_required()
def assign_request(request_id):
    """Assign repair request to worker"""
    current_user_id = int(get_jwt_identity())
    admin = User.query.get(current_user_id)
    
    if not admin or admin.role != 'admin':
        return jsonify({'code': 403, 'message': 'Admin access required'}), 403
    
    data = request.json
    worker_id = data.get('worker_id')
    
    request_obj = RepairRequest.query.get(request_id)
    if not request_obj:
        return jsonify({'code': 404, 'message': 'Request not found'}), 404
    
    if request_obj.status != 'pending':
        return jsonify({'code': 400, 'message': f'Only pending requests can be assigned (current status: {request_obj.status})'}), 400
    
    # worker_id could be WorkerProfile.id or User.id, handle both
    worker_profile = WorkerProfile.query.get(worker_id)
    if worker_profile:
        worker = User.query.get(worker_profile.user_id)
    else:
        worker = User.query.get(worker_id)
    
    if not worker or worker.role != 'worker':
        return jsonify({'code': 400, 'message': f'Invalid worker (worker_id: {worker_id})'}), 400
    
    # Assign request
    request_obj.assigned_worker_id = worker_id
    request_obj.status = 'assigned'
    
    # Create work order
    work_order = WorkOrder(
        request_id=request_id,
        worker_id=worker_id,
        accept_time=datetime.utcnow()
    )
    db.session.add(work_order)
    
    db.session.commit()
    
    log_operation(current_user_id, 'assign_request', 'request_management', 
                 f'Assigned request {request_obj.request_number} to worker {worker.username}')
    
    return jsonify({
        'code': 200,
        'message': 'Request assigned successfully'
    })


@admin_bp.route('/requests/<int:request_id>', methods=['DELETE'])
@jwt_required()
def delete_request(request_id):
    """Delete repair request"""
    current_user_id = int(get_jwt_identity())
    admin = User.query.get(current_user_id)
    
    if not admin or admin.role != 'admin':
        return jsonify({'code': 403, 'message': 'Admin access required'}), 403
    
    request_obj = RepairRequest.query.get(request_id)
    if not request_obj:
        return jsonify({'code': 404, 'message': 'Request not found'}), 404
    
    # Only allow deleting pending requests
    if request_obj.status != 'pending':
        return jsonify({'code': 400, 'message': 'Only pending requests can be deleted'}), 400
    
    request_number = request_obj.request_number
    db.session.delete(request_obj)
    db.session.commit()
    
    log_operation(current_user_id, 'delete_request', 'request_management', f'Deleted request: {request_number}')
    
    return jsonify({
        'code': 200,
        'message': 'Request deleted successfully'
    })


# ============================================
# Equipment Asset Management
# ============================================

@admin_bp.route('/equipment', methods=['GET'])
@jwt_required()
def get_equipment():
    """Get all equipment assets"""
    current_user_id = int(get_jwt_identity())
    user = User.query.get(current_user_id)
    
    if not user or user.role != 'admin':
        return jsonify({'code': 403, 'message': 'Admin access required'}), 403
    
    page = request.args.get('page', 1, type=int)
    page_size = request.args.get('page_size', 20, type=int)
    status = request.args.get('status', None)
    category = request.args.get('category', None)
    search = request.args.get('search', None)
    
    query = EquipmentAsset.query
    
    if status:
        query = query.filter_by(status=status)
    if category:
        query = query.filter_by(category=category)
    if search:
        query = query.filter(
            db.or_(
                EquipmentAsset.asset_code.like(f'%{search}%'),
                EquipmentAsset.equipment_name.like(f'%{search}%'),
                EquipmentAsset.location.like(f'%{search}%')
            )
        )
    
    pagination = query.order_by(EquipmentAsset.created_at.desc()).paginate(
        page=page, per_page=page_size, error_out=False
    )
    
    return jsonify({
        'code': 200,
        'data': {
            'equipment': [eq.to_dict() for eq in pagination.items],
            'total': pagination.total,
            'page': page,
            'page_size': page_size,
            'pages': pagination.pages
        }
    })


@admin_bp.route('/equipment', methods=['POST'])
@jwt_required()
def create_equipment():
    """Create equipment asset"""
    current_user_id = int(get_jwt_identity())
    admin = User.query.get(current_user_id)
    
    if not admin or admin.role != 'admin':
        return jsonify({'code': 403, 'message': 'Admin access required'}), 403
    
    data = request.json
    
    # Check if asset code exists
    if EquipmentAsset.query.filter_by(asset_code=data['asset_code']).first():
        return jsonify({'code': 400, 'message': 'Asset code already exists'}), 400
    
    equipment = EquipmentAsset(
        asset_code=data['asset_code'],
        qr_code='',  # Will be updated after object creation
        barcode=data.get('barcode', ''),
        equipment_name=data['equipment_name'],
        model=data.get('model', ''),
        manufacturer=data.get('manufacturer', ''),
        category=data.get('category', ''),
        location=data['location'],
        purchase_date=datetime.strptime(data['purchase_date'], '%Y-%m-%d').date() if data.get('purchase_date') else None,
        warranty_period=data.get('warranty_period'),
        warranty_expiry=datetime.strptime(data['warranty_expiry'], '%Y-%m-%d').date() if data.get('warranty_expiry') else None,
        status=data.get('status', 'normal'),
        specifications=data.get('specifications', {}),
        responsible_worker_id=data.get('responsible_worker_id'),
        remarks=data.get('remarks', '')
    )
    
    db.session.add(equipment)
    db.session.commit()
    
    # Generate QR code with all equipment details
    qr_code_path = generate_qr_code(equipment)
    equipment.qr_code = qr_code_path
    db.session.commit()
    
    log_operation(current_user_id, 'create_equipment', 'equipment_management', 
                 f'Created equipment: {equipment.asset_code}')
    
    return jsonify({
        'code': 200,
        'message': 'Equipment created successfully',
        'data': equipment.to_dict()
    }), 201


@admin_bp.route('/equipment/<int:equipment_id>', methods=['GET'])
@jwt_required()
def get_equipment_detail(equipment_id):
    """Get equipment detail with repair history"""
    current_user_id = int(get_jwt_identity())
    user = User.query.get(current_user_id)
    
    if not user or user.role != 'admin':
        return jsonify({'code': 403, 'message': 'Admin access required'}), 403
    
    equipment = EquipmentAsset.query.get(equipment_id)
    if not equipment:
        return jsonify({'code': 404, 'message': 'Equipment not found'}), 404
    
    # Get repair history
    history = EquipmentRepairHistory.query.filter_by(equipment_id=equipment_id)\
        .order_by(EquipmentRepairHistory.repair_date.desc()).all()
    
    # Enrich repair history with part names and request number
    enriched_history = []
    for h in history:
        history_dict = h.to_dict()
        
        # Add request number if request_id exists
        if history_dict['request_id']:
            repair_request = RepairRequest.query.get(history_dict['request_id'])
            if repair_request:
                history_dict['request_number'] = repair_request.request_number
        
        # Enrich parts_used with part names
        if history_dict['parts_used'] and len(history_dict['parts_used']) > 0:
            enriched_parts = []
            for part_info in history_dict['parts_used']:
                part = SparePartInventory.query.get(part_info['part_id'])
                if part:
                    enriched_parts.append({
                        'part_id': part_info['part_id'],
                        'part_name': part.part_name,
                        'part_code': part.part_code,
                        'quantity': part_info['quantity']
                    })
                else:
                    enriched_parts.append(part_info)
            history_dict['parts_used'] = enriched_parts
        
        enriched_history.append(history_dict)
    
    result = equipment.to_dict()
    result['repair_history'] = enriched_history
    
    return jsonify({
        'code': 200,
        'data': result
    })


@admin_bp.route('/equipment/<int:equipment_id>', methods=['PUT'])
@jwt_required()
def update_equipment(equipment_id):
    """Update equipment asset"""
    current_user_id = int(get_jwt_identity())
    admin = User.query.get(current_user_id)
    
    if not admin or admin.role != 'admin':
        return jsonify({'code': 403, 'message': 'Admin access required'}), 403
    
    equipment = EquipmentAsset.query.get(equipment_id)
    if not equipment:
        return jsonify({'code': 404, 'message': 'Equipment not found'}), 404
    
    data = request.json
    
    # Serialize specifications to JSON if it's a dict
    specs = data.get('specifications')
    if specs is not None and isinstance(specs, dict):
        import json
        specs = json.dumps(specs)
    
    equipment.equipment_name = data.get('equipment_name', equipment.equipment_name)
    equipment.model = data.get('model', equipment.model)
    equipment.manufacturer = data.get('manufacturer', equipment.manufacturer)
    equipment.category = data.get('category', equipment.category)
    equipment.location = data.get('location', equipment.location)
    equipment.purchase_date = datetime.strptime(data['purchase_date'], '%Y-%m-%d').date() if data.get('purchase_date') else equipment.purchase_date
    equipment.warranty_period = data.get('warranty_period', equipment.warranty_period)
    equipment.warranty_expiry = datetime.strptime(data['warranty_expiry'], '%Y-%m-%d').date() if data.get('warranty_expiry') else equipment.warranty_expiry
    equipment.status = data.get('status', equipment.status)
    equipment.specifications = specs if specs is not None else equipment.specifications
    equipment.responsible_worker_id = data.get('responsible_worker_id', equipment.responsible_worker_id)
    equipment.remarks = data.get('remarks', equipment.remarks)
    
    db.session.commit()
    
    log_operation(current_user_id, 'update_equipment', 'equipment_management', 
                 f'Updated equipment: {equipment.asset_code}')
    
    return jsonify({
        'code': 200,
        'message': 'Equipment updated successfully',
        'data': equipment.to_dict()
    })


@admin_bp.route('/equipment/<int:equipment_id>', methods=['DELETE'])
@jwt_required()
def delete_equipment(equipment_id):
    """Delete equipment asset"""
    current_user_id = int(get_jwt_identity())
    admin = User.query.get(current_user_id)
    
    if not admin or admin.role != 'admin':
        return jsonify({'code': 403, 'message': 'Admin access required'}), 403
    
    equipment = EquipmentAsset.query.get(equipment_id)
    if not equipment:
        return jsonify({'code': 404, 'message': 'Equipment not found'}), 404
    
    asset_code = equipment.asset_code
    db.session.delete(equipment)
    db.session.commit()
    
    log_operation(current_user_id, 'delete_equipment', 'equipment_management', 
                 f'Deleted equipment: {asset_code}')
    
    return jsonify({
        'code': 200,
        'message': 'Equipment deleted successfully'
    })


@admin_bp.route('/equipment/generate-qr-codes', methods=['POST'])
@jwt_required()
def generate_qr_codes_for_existing_equipment():
    """Generate QR codes for existing equipment that don't have them"""
    current_user_id = int(get_jwt_identity())
    user = User.query.get(current_user_id)
    
    if not user or user.role != 'admin':
        return jsonify({'code': 403, 'message': 'Admin access required'}), 403
    
    equipment_list = EquipmentAsset.query.all()
    generated_count = 0
    
    for equipment in equipment_list:
        if not equipment.qr_code:
            qr_code_path = generate_qr_code(equipment)
            equipment.qr_code = qr_code_path
            generated_count += 1
    
    db.session.commit()
    
    return jsonify({
        'code': 200,
        'message': f'Generated {generated_count} QR codes',
        'data': {'generated_count': generated_count}
    })


@admin_bp.route('/equipment/<int:equipment_id>/repair-history', methods=['GET'])
@jwt_required()
def get_equipment_repair_history(equipment_id):
    """Get repair history for a specific equipment"""
    current_user_id = int(get_jwt_identity())
    user = User.query.get(current_user_id)
    
    if not user or user.role != 'admin':
        return jsonify({'code': 403, 'message': 'Admin access required'}), 403
    
    equipment = EquipmentAsset.query.get(equipment_id)
    if not equipment:
        return jsonify({'code': 404, 'message': 'Equipment not found'}), 404
    
    page = request.args.get('page', 1, type=int)
    page_size = request.args.get('page_size', 20, type=int)
    
    query = EquipmentRepairHistory.query.filter_by(equipment_id=equipment_id)
    
    pagination = query.order_by(EquipmentRepairHistory.repair_date.desc()).paginate(
        page=page, per_page=page_size, error_out=False
    )
    
    # Enrich repair history with part names and request number
    enriched_history = []
    for record in pagination.items:
        history_dict = record.to_dict()
        
        # Add request number if request_id exists
        if history_dict['request_id']:
            repair_request = RepairRequest.query.get(history_dict['request_id'])
            if repair_request:
                history_dict['request_number'] = repair_request.request_number
        
        # Enrich parts_used with part names
        if history_dict['parts_used'] and len(history_dict['parts_used']) > 0:
            enriched_parts = []
            for part_info in history_dict['parts_used']:
                part = SparePartInventory.query.get(part_info['part_id'])
                if part:
                    enriched_parts.append({
                        'part_id': part_info['part_id'],
                        'part_name': part.part_name,
                        'part_code': part.part_code,
                        'quantity': part_info['quantity']
                    })
                else:
                    enriched_parts.append(part_info)
            history_dict['parts_used'] = enriched_parts
        
        enriched_history.append(history_dict)
    
    return jsonify({
        'code': 200,
        'data': {
            'history': enriched_history,
            'total': pagination.total,
            'page': page,
            'page_size': page_size,
            'pages': pagination.pages
        }
    })


# ============================================
# Spare Parts Inventory Management
# ============================================

@admin_bp.route('/inventory/parts', methods=['GET'])
@jwt_required()
def get_inventory_parts():
    """Get all spare parts inventory"""
    current_user_id = int(get_jwt_identity())
    user = User.query.get(current_user_id)
    
    if not user or user.role != 'admin':
        return jsonify({'code': 403, 'message': 'Admin access required'}), 403
    
    page = request.args.get('page', 1, type=int)
    page_size = request.args.get('page_size', 20, type=int)
    category = request.args.get('category', None)
    low_stock_only = request.args.get('low_stock_only', False, type=lambda x: x.lower() == 'true')
    search = request.args.get('search', None)
    
    query = SparePartInventory.query
    
    if category:
        query = query.filter_by(category=category)
    if low_stock_only:
        query = query.filter(SparePartInventory.current_stock <= SparePartInventory.min_stock)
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


@admin_bp.route('/inventory/parts', methods=['POST'])
@jwt_required()
def create_part():
    """Create spare part"""
    current_user_id = int(get_jwt_identity())
    admin = User.query.get(current_user_id)
    
    if not admin or admin.role != 'admin':
        return jsonify({'code': 403, 'message': 'Admin access required'}), 403
    
    data = request.json
    
    # Check if part code exists
    if SparePartInventory.query.filter_by(part_code=data['part_code']).first():
        return jsonify({'code': 400, 'message': 'Part code already exists'}), 400
    
    part = SparePartInventory(
        part_code=data['part_code'],
        part_name=data['part_name'],
        category=data.get('category', ''),
        specification=data.get('specification', ''),
        unit=data.get('unit', '个'),
        current_stock=data.get('current_stock', 0),
        min_stock=data.get('min_stock', 10),
        max_stock=data.get('max_stock', 100),
        unit_price=data.get('unit_price', 0.0),
        supplier=data.get('supplier', ''),
        storage_location=data.get('storage_location', ''),
        status=data.get('status', 'active'),
        remarks=data.get('remarks', '')
    )
    
    db.session.add(part)
    
    # Record initial stock transaction
    if part.current_stock > 0:
        transaction = InventoryTransaction(
            part_id=part.id,
            transaction_type='in',
            quantity=part.current_stock,
            before_stock=0,
            after_stock=part.current_stock,
            operator_id=current_user_id,
            reason='初始库存'
        )
        db.session.add(transaction)
    
    db.session.commit()
    
    log_operation(current_user_id, 'create_part', 'inventory_management', 
                 f'Created part: {part.part_code}')
    
    return jsonify({
        'code': 200,
        'message': 'Part created successfully',
        'data': part.to_dict()
    }), 201


@admin_bp.route('/inventory/parts/<int:part_id>', methods=['PUT'])
@jwt_required()
def update_part(part_id):
    """Update spare part"""
    current_user_id = int(get_jwt_identity())
    admin = User.query.get(current_user_id)
    
    if not admin or admin.role != 'admin':
        return jsonify({'code': 403, 'message': 'Admin access required'}), 403
    
    part = SparePartInventory.query.get(part_id)
    if not part:
        return jsonify({'code': 404, 'message': 'Part not found'}), 404
    
    data = request.json
    
    part.part_name = data.get('part_name', part.part_name)
    part.category = data.get('category', part.category)
    part.specification = data.get('specification', part.specification)
    part.unit = data.get('unit', part.unit)
    part.min_stock = data.get('min_stock', part.min_stock)
    part.max_stock = data.get('max_stock', part.max_stock)
    part.unit_price = data.get('unit_price', part.unit_price)
    part.supplier = data.get('supplier', part.supplier)
    part.storage_location = data.get('storage_location', part.storage_location)
    part.status = data.get('status', part.status)
    part.remarks = data.get('remarks', part.remarks)
    
    db.session.commit()
    
    log_operation(current_user_id, 'update_part', 'inventory_management', 
                 f'Updated part: {part.part_code}')
    
    return jsonify({
        'code': 200,
        'message': 'Part updated successfully',
        'data': part.to_dict()
    })


@admin_bp.route('/inventory/parts/<int:part_id>/stock', methods=['POST'])
@jwt_required()
def adjust_stock(part_id):
    """Adjust stock level (in/out)"""
    current_user_id = int(get_jwt_identity())
    admin = User.query.get(current_user_id)
    
    if not admin or admin.role != 'admin':
        return jsonify({'code': 403, 'message': 'Admin access required'}), 403
    
    part = SparePartInventory.query.get(part_id)
    if not part:
        return jsonify({'code': 404, 'message': 'Part not found'}), 404
    
    data = request.json
    quantity = data.get('quantity', 0)
    transaction_type = data.get('transaction_type', data.get('type', 'adjust'))  # in/out/adjust
    reason = data.get('reason', '库存调整')
    reference_number = data.get('reference_number', '')
    
    if quantity == 0:
        return jsonify({'code': 400, 'message': 'Quantity cannot be zero'}), 400
    
    # Convert type to signed quantity: 'in' = positive, 'out' = negative
    if transaction_type == 'in':
        quantity = abs(quantity)
    elif transaction_type == 'out':
        quantity = -abs(quantity)
    # 'adjust' keeps the original signed value
    
    # For outgoing stock, check if enough inventory
    if quantity < 0 and part.current_stock + quantity < 0:
        return jsonify({'code': 400, 'message': 'Insufficient stock'}), 400
    
    before_stock = part.current_stock
    part.current_stock += quantity
    after_stock = part.current_stock
    
    # Record transaction
    transaction = InventoryTransaction(
        part_id=part_id,
        transaction_type=transaction_type,
        quantity=quantity,
        before_stock=before_stock,
        after_stock=after_stock,
        operator_id=current_user_id,
        reason=reason,
        reference_number=reference_number
    )
    
    db.session.add(transaction)
    db.session.commit()
    
    log_operation(current_user_id, 'adjust_stock', 'inventory_management', 
                 f'Adjusted stock for {part.part_code}: {quantity:+d}')
    
    return jsonify({
        'code': 200,
        'message': 'Stock adjusted successfully',
        'data': {
            'part': part.to_dict(),
            'transaction': transaction.to_dict()
        }
    })


@admin_bp.route('/inventory/transactions', methods=['GET'])
@jwt_required()
def get_inventory_transactions():
    """Get inventory transaction history"""
    current_user_id = int(get_jwt_identity())
    user = User.query.get(current_user_id)
    
    if not user or user.role != 'admin':
        return jsonify({'code': 403, 'message': 'Admin access required'}), 403
    
    page = request.args.get('page', 1, type=int)
    page_size = request.args.get('page_size', 50, type=int)
    part_id = request.args.get('part_id', None, type=int)
    part_name = request.args.get('part_name', None)
    transaction_type = request.args.get('transaction_type', None)
    start_date = request.args.get('start_date', None)
    end_date = request.args.get('end_date', None)
    
    query = InventoryTransaction.query
    
    if part_id:
        query = query.filter_by(part_id=part_id)
    
    # Filter by part_name via join with SparePartInventory
    if part_name:
        query = query.join(SparePartInventory, InventoryTransaction.part_id == SparePartInventory.id) \
                       .filter(SparePartInventory.part_name.like(f'%{part_name}%'))
    
    if transaction_type:
        query = query.filter(InventoryTransaction.transaction_type == transaction_type)
    
    # Date range filter
    if start_date:
        start_dt = datetime.strptime(start_date, '%Y-%m-%d').replace(hour=0, minute=0, second=0)
        query = query.filter(InventoryTransaction.created_at >= start_dt)
    if end_date:
        end_dt = datetime.strptime(end_date, '%Y-%m-%d').replace(hour=23, minute=59, second=59)
        query = query.filter(InventoryTransaction.created_at <= end_dt)
    
    pagination = query.order_by(InventoryTransaction.created_at.desc()).paginate(
        page=page, per_page=page_size, error_out=False
    )
    
    return jsonify({
        'code': 200,
        'data': {
            'transactions': [t.to_dict() for t in pagination.items],
            'total': pagination.total,
            'page': page,
            'page_size': page_size,
            'pages': pagination.pages
        }
    })


# ============================================
# Announcement Management
# ============================================

@admin_bp.route('/announcements', methods=['GET'])
@jwt_required()
def get_announcements():
    """Get all announcements"""
    current_user_id = int(get_jwt_identity())
    user = User.query.get(current_user_id)
    
    if not user or user.role != 'admin':
        return jsonify({'code': 403, 'message': 'Admin access required'}), 403
    
    page = request.args.get('page', 1, type=int)
    page_size = request.args.get('page_size', 20, type=int)
    is_active = request.args.get('is_active', None, type=lambda x: x.lower() == 'true')
    
    query = Announcement.query
    
    if is_active is not None:
        query = query.filter_by(is_active=is_active)
    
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


@admin_bp.route('/announcements', methods=['POST'])
@jwt_required()
def create_announcement():
    """Create announcement"""
    current_user_id = int(get_jwt_identity())
    admin = User.query.get(current_user_id)
    
    if not admin or admin.role != 'admin':
        return jsonify({'code': 403, 'message': 'Admin access required'}), 403
    
    data = request.json
    
    announcement = Announcement(
        title=data['title'],
        content=data['content'],
        publisher_id=current_user_id,
        publish_time=datetime.utcnow(),
        expire_time=datetime.strptime(data['expire_time'], '%Y-%m-%d %H:%M:%S') if data.get('expire_time') else None,
        is_active=data.get('is_active', True)
    )
    
    db.session.add(announcement)
    db.session.commit()
    
    log_operation(current_user_id, 'create_announcement', 'announcement_management', 
                 f'Created announcement: {announcement.title}')
    
    return jsonify({
        'code': 200,
        'message': 'Announcement created successfully',
        'data': announcement.to_dict()
    }), 201


@admin_bp.route('/announcements/<int:announcement_id>', methods=['PUT'])
@jwt_required()
def update_announcement(announcement_id):
    """Update announcement"""
    current_user_id = int(get_jwt_identity())
    admin = User.query.get(current_user_id)
    
    if not admin or admin.role != 'admin':
        return jsonify({'code': 403, 'message': 'Admin access required'}), 403
    
    announcement = Announcement.query.get(announcement_id)
    if not announcement:
        return jsonify({'code': 404, 'message': 'Announcement not found'}), 404
    
    data = request.json
    
    announcement.title = data.get('title', announcement.title)
    announcement.content = data.get('content', announcement.content)
    announcement.expire_time = datetime.strptime(data['expire_time'], '%Y-%m-%d %H:%M:%S') if data.get('expire_time') else announcement.expire_time
    announcement.is_active = data.get('is_active', announcement.is_active)
    
    db.session.commit()
    
    log_operation(current_user_id, 'update_announcement', 'announcement_management', 
                 f'Updated announcement: {announcement.title}')
    
    return jsonify({
        'code': 200,
        'message': 'Announcement updated successfully',
        'data': announcement.to_dict()
    })


@admin_bp.route('/announcements/<int:announcement_id>', methods=['DELETE'])
@jwt_required()
def delete_announcement(announcement_id):
    """Delete announcement"""
    current_user_id = int(get_jwt_identity())
    admin = User.query.get(current_user_id)
    
    if not admin or admin.role != 'admin':
        return jsonify({'code': 403, 'message': 'Admin access required'}), 403
    
    announcement = Announcement.query.get(announcement_id)
    if not announcement:
        return jsonify({'code': 404, 'message': 'Announcement not found'}), 404
    
    title = announcement.title
    db.session.delete(announcement)
    db.session.commit()
    
    log_operation(current_user_id, 'delete_announcement', 'announcement_management', 
                 f'Deleted announcement: {title}')
    
    return jsonify({
        'code': 200,
        'message': 'Announcement deleted successfully'
    })


# ============================================
# System Configuration
# ============================================

@admin_bp.route('/configs', methods=['GET'])
@jwt_required()
def get_configs():
    """Get all system configurations"""
    current_user_id = int(get_jwt_identity())
    user = User.query.get(current_user_id)
    
    if not user or user.role != 'admin':
        return jsonify({'code': 403, 'message': 'Admin access required'}), 403
    
    configs = SystemConfig.query.all()
    
    return jsonify({
        'code': 200,
        'data': [config.to_dict() for config in configs]
    })


@admin_bp.route('/configs', methods=['POST'])
@jwt_required()
def create_config():
    """Create system configuration"""
    current_user_id = int(get_jwt_identity())
    admin = User.query.get(current_user_id)
    
    if not admin or admin.role != 'admin':
        return jsonify({'code': 403, 'message': 'Admin access required'}), 403
    
    data = request.json
    
    # Check if config key exists
    if SystemConfig.query.filter_by(config_key=data['config_key']).first():
        return jsonify({'code': 400, 'message': 'Config key already exists'}), 400
    
    config = SystemConfig(
        config_key=data['config_key'],
        config_value=data['config_value'],
        description=data.get('description', '')
    )
    
    db.session.add(config)
    db.session.commit()
    
    log_operation(current_user_id, 'create_config', 'system_config', 
                 f'Created config: {config.config_key}')
    
    return jsonify({
        'code': 200,
        'message': 'Config created successfully',
        'data': config.to_dict()
    }), 201


@admin_bp.route('/configs/<int:config_id>', methods=['PUT'])
@jwt_required()
def update_config(config_id):
    """Update system configuration"""
    current_user_id = int(get_jwt_identity())
    admin = User.query.get(current_user_id)
    
    if not admin or admin.role != 'admin':
        return jsonify({'code': 403, 'message': 'Admin access required'}), 403
    
    config = SystemConfig.query.get(config_id)
    if not config:
        return jsonify({'code': 404, 'message': 'Config not found'}), 404
    
    data = request.json
    
    config.config_value = data.get('config_value', config.config_value)
    config.description = data.get('description', config.description)
    
    db.session.commit()
    
    log_operation(current_user_id, 'update_config', 'system_config', 
                 f'Updated config: {config.config_key}')
    
    return jsonify({
        'code': 200,
        'message': 'Config updated successfully',
        'data': config.to_dict()
    })


@admin_bp.route('/configs/<int:config_id>', methods=['DELETE'])
@jwt_required()
def delete_config(config_id):
    """Delete system configuration"""
    current_user_id = int(get_jwt_identity())
    admin = User.query.get(current_user_id)
    
    if not admin or admin.role != 'admin':
        return jsonify({'code': 403, 'message': 'Admin access required'}), 403
    
    config = SystemConfig.query.get(config_id)
    if not config:
        return jsonify({'code': 404, 'message': 'Config not found'}), 404
    
    config_key = config.config_key
    db.session.delete(config)
    db.session.commit()
    
    log_operation(current_user_id, 'delete_config', 'system_config', 
                 f'Deleted config: {config_key}')
    
    return jsonify({
        'code': 200,
        'message': 'Config deleted successfully'
    })


# ============================================
# Operation Logs
# ============================================

@admin_bp.route('/logs', methods=['GET'])
@jwt_required()
def get_operation_logs():
    """Get operation logs"""
    current_user_id = int(get_jwt_identity())
    user = User.query.get(current_user_id)
    
    if not user or user.role != 'admin':
        return jsonify({'code': 403, 'message': 'Admin access required'}), 403
    
    page = request.args.get('page', 1, type=int)
    page_size = request.args.get('page_size', 50, type=int)
    module = request.args.get('module', None)
    user_id = request.args.get('user_id', None, type=int)
    
    # Join with User table to get operator name in a single query
    query = db.session.query(OperationLog, User).outerjoin(User, OperationLog.user_id == User.id)
    
    if module:
        query = query.filter(OperationLog.module == module)
    if user_id:
        query = query.filter(OperationLog.user_id == user_id)
    
    pagination = query.order_by(OperationLog.created_at.desc()).paginate(
        page=page, per_page=page_size, error_out=False
    )
    
    # Build log list with operator name from joined query
    logs = []
    for log, operator in pagination.items:
        log_dict = log.to_dict()
        # Use operator name from JOIN instead of calling get_user_name()
        if operator:
            log_dict['operator_name'] = operator.username
        logs.append(log_dict)
    
    return jsonify({
        'code': 200,
        'data': {
            'logs': logs,
            'total': pagination.total,
            'page': page,
            'page_size': page_size,
            'pages': pagination.pages
        }
    })


# ============================================
# Equipment Maintenance Management
# ============================================

def generate_maintenance_number():
    """Generate maintenance work order number"""
    today = datetime.utcnow().strftime('%Y%m%d')
    last_order = EquipmentMaintenance.query.filter(
        EquipmentMaintenance.maintenance_number.like(f'MT{today}%')
    ).order_by(EquipmentMaintenance.maintenance_number.desc()).first()
    
    if last_order:
        seq = int(last_order.maintenance_number[-5:]) + 1
    else:
        seq = 1
    
    return f'MT{today}{seq:05d}'


@admin_bp.route('/equipment-maintenance', methods=['GET'])
@jwt_required()
def get_maintenance_orders():
    """Get all equipment maintenance orders with filters"""
    current_user_id = int(get_jwt_identity())
    user = User.query.get(current_user_id)
    
    if not user or user.role != 'admin':
        return jsonify({'code': 403, 'message': 'Admin access required'}), 403
    
    page = request.args.get('page', 1, type=int)
    page_size = request.args.get('page_size', 20, type=int)
    status = request.args.get('status', None)
    equipment_id = request.args.get('equipment_id', None, type=int)
    worker_id = request.args.get('worker_id', None, type=int)
    search = request.args.get('search', None)
    
    query = EquipmentMaintenance.query
    
    if status:
        query = query.filter_by(status=status)
    if equipment_id:
        query = query.filter_by(equipment_id=equipment_id)
    if worker_id:
        query = query.filter_by(assigned_worker_id=worker_id)
    if search:
        query = query.filter(
            db.or_(
                EquipmentMaintenance.maintenance_number.like(f'%{search}%'),
                EquipmentMaintenance.title.like(f'%{search}%')
            )
        )
    
    pagination = query.order_by(EquipmentMaintenance.created_at.desc()).paginate(
        page=page, per_page=page_size, error_out=False
    )
    
    return jsonify({
        'code': 200,
        'data': {
            'maintenance_orders': [order.to_dict() for order in pagination.items],
            'total': pagination.total,
            'page': page,
            'page_size': page_size,
            'pages': pagination.pages
        }
    })


@admin_bp.route('/equipment-maintenance/<int:order_id>', methods=['GET'])
@jwt_required()
def get_maintenance_detail(order_id):
    """Get maintenance order detail by ID"""
    current_user_id = int(get_jwt_identity())
    user = User.query.get(current_user_id)
    
    if not user or user.role != 'admin':
        return jsonify({'code': 403, 'message': 'Admin access required'}), 403
    
    order = EquipmentMaintenance.query.get(order_id)
    if not order:
        return jsonify({'code': 404, 'message': 'Maintenance order not found'}), 404
    
    return jsonify({
        'code': 200,
        'data': order.to_dict()
    })


@admin_bp.route('/equipment-maintenance', methods=['POST'])
@jwt_required()
def create_maintenance_order():
    """Create equipment maintenance order"""
    current_user_id = int(get_jwt_identity())
    admin = User.query.get(current_user_id)
    
    if not admin or admin.role != 'admin':
        return jsonify({'code': 403, 'message': 'Admin access required'}), 403
    
    data = request.json
    
    equipment = EquipmentAsset.query.get(data['equipment_id'])
    if not equipment:
        return jsonify({'code': 404, 'message': 'Equipment not found'}), 404
    
    # Generate maintenance number
    maintenance_number = generate_maintenance_number()
    
    # Create maintenance order
    order = EquipmentMaintenance(
        maintenance_number=maintenance_number,
        equipment_id=data['equipment_id'],
        title=data['title'],
        fault_description=data['fault_description'],
        urgency_level=data.get('urgency_level', 'medium'),
        expected_completion_time=datetime.strptime(data['expected_completion_time'], '%Y-%m-%d %H:%M:%S') if data.get('expected_completion_time') else None,
        status='pending',
        assigned_worker_id=data.get('assigned_worker_id'),
        created_by=current_user_id
    )
    
    db.session.add(order)
    
    # Update equipment status to maintenance
    equipment.status = 'maintenance'
    
    db.session.commit()
    
    # If assigned to worker, update status
    if data.get('assigned_worker_id'):
        order.status = 'assigned'
        db.session.commit()
    
    log_operation(current_user_id, 'create_maintenance', 'equipment_maintenance', 
                 f'Created maintenance order {maintenance_number} for {equipment.asset_code}')
    
    return jsonify({
        'code': 200,
        'message': 'Maintenance order created successfully',
        'data': order.to_dict()
    }), 201


@admin_bp.route('/equipment-maintenance/<int:order_id>', methods=['PUT'])
@jwt_required()
def update_maintenance_order(order_id):
    """Update maintenance order"""
    current_user_id = int(get_jwt_identity())
    admin = User.query.get(current_user_id)
    
    if not admin or admin.role != 'admin':
        return jsonify({'code': 403, 'message': 'Admin access required'}), 403
    
    order = EquipmentMaintenance.query.get(order_id)
    if not order:
        return jsonify({'code': 404, 'message': 'Maintenance order not found'}), 404
    
    # Cannot update completed or cancelled orders
    if order.status in ['completed', 'cancelled']:
        return jsonify({'code': 400, 'message': 'Cannot update completed or cancelled orders'}), 400
    
    data = request.json
    
    order.title = data.get('title', order.title)
    order.fault_description = data.get('fault_description', order.fault_description)
    order.urgency_level = data.get('urgency_level', order.urgency_level)
    order.expected_completion_time = datetime.strptime(data['expected_completion_time'], '%Y-%m-%d %H:%M:%S') if data.get('expected_completion_time') else order.expected_completion_time
    order.assigned_worker_id = data.get('assigned_worker_id', order.assigned_worker_id)
    
    # Update status and equipment status accordingly
    if 'status' in data and data['status'] != order.status:
        equipment = EquipmentAsset.query.get(order.equipment_id)
        if data['status'] == 'in_progress' and order.status == 'assigned':
            if equipment:
                equipment.status = 'maintenance'
        elif data['status'] == 'completed' or data['status'] == 'cancelled':
            if equipment and equipment.status == 'maintenance':
                equipment.status = 'normal'
        order.status = data['status']
    
    db.session.commit()
    
    log_operation(current_user_id, 'update_maintenance', 'equipment_maintenance', 
                 f'Updated maintenance order {order.maintenance_number}')
    
    return jsonify({
        'code': 200,
        'message': 'Maintenance order updated successfully',
        'data': order.to_dict()
    })


@admin_bp.route('/equipment-maintenance/<int:order_id>/complete', methods=['POST'])
@jwt_required()
def complete_maintenance_order(order_id):
    """Worker completes maintenance order"""
    current_user_id = int(get_jwt_identity())
    user = User.query.get(current_user_id)
    
    if not user:
        return jsonify({'code': 401, 'message': 'User not found'}), 401
    
    order = EquipmentMaintenance.query.get(order_id)
    if not order:
        return jsonify({'code': 404, 'message': 'Maintenance order not found'}), 404
    
    # Only assigned worker can complete
    if order.assigned_worker_id != current_user_id and user.role != 'admin':
        return jsonify({'code': 403, 'message': 'Only assigned worker can complete this order'}), 403
    
    if order.status not in ['assigned', 'in_progress']:
        return jsonify({'code': 400, 'message': 'Order cannot be completed in current status'}), 400
    
    data = request.json
    
    order.repair_action = data.get('repair_action', '')
    # Convert parts_used list to JSON string
    parts_used = data.get('parts_used', [])
    order.parts_used = json.dumps(parts_used) if parts_used else None
    order.rating = data.get('rating')  # Rating: 1-5
    # Convert images list to JSON string
    images = data.get('images', [])
    order.images = json.dumps(images) if images else None
    order.status = 'completed'
    order.completed_at = datetime.utcnow()
    
    # Update equipment status and repair count
    equipment = EquipmentAsset.query.get(order.equipment_id)
    if equipment:
        equipment.status = 'normal'
        equipment.total_repair_count += 1
        equipment.last_repair_date = datetime.utcnow()
    
    # Deduct stock for parts used - each part entry deducts 1 unit
    for part_info in parts_used:
        part = SparePartInventory.query.get(part_info['part_id'])
        if part:
            before_stock = part.current_stock
            part.current_stock -= 1  # Always deduct 1 unit per part entry
            
            # Create inventory transaction record
            transaction = InventoryTransaction(
                part_id=part.id,
                transaction_type='deduction',
                quantity=-1,
                before_stock=before_stock,
                after_stock=part.current_stock,
                related_work_order_id=order.id,
                operator_id=current_user_id,
                reason=f'Maintenance order {order.maintenance_number}',
                reference_number=order.maintenance_number
            )
            db.session.add(transaction)
    
    # Create equipment repair history record
    repair_history = EquipmentRepairHistory(
        equipment_id=order.equipment_id,
        repair_date=datetime.utcnow(),
        worker_id=order.assigned_worker_id,
        fault_description=order.fault_description,
        repair_action=order.repair_action,
        parts_used=order.parts_used,
        rating=order.rating,
        result='completed',
        images=json.dumps(order.images) if order.images else None
    )
    
    db.session.add(repair_history)
    db.session.commit()
    
    log_operation(current_user_id, 'complete_maintenance', 'equipment_maintenance', 
                 f'Completed maintenance order {order.maintenance_number}')
    
    return jsonify({
        'code': 200,
        'message': 'Maintenance order completed successfully',
        'data': order.to_dict()
    })


@admin_bp.route('/equipment-maintenance/<int:order_id>', methods=['DELETE'])
@jwt_required()
def delete_maintenance_order(order_id):
    """Cancel/delete maintenance order"""
    current_user_id = int(get_jwt_identity())
    admin = User.query.get(current_user_id)
    
    if not admin or admin.role != 'admin':
        return jsonify({'code': 403, 'message': 'Admin access required'}), 403
    
    order = EquipmentMaintenance.query.get(order_id)
    if not order:
        return jsonify({'code': 404, 'message': 'Maintenance order not found'}), 404
    
    # Cannot delete completed orders
    if order.status == 'completed':
        return jsonify({'code': 400, 'message': 'Cannot delete completed orders'}), 400
    
    # Restore equipment status
    equipment = EquipmentAsset.query.get(order.equipment_id)
    if equipment and equipment.status == 'maintenance':
        equipment.status = 'normal'
    
    order.status = 'cancelled'
    db.session.commit()
    
    log_operation(current_user_id, 'delete_maintenance', 'equipment_maintenance', 
                 f'Cancelled maintenance order {order.maintenance_number}')
    
    return jsonify({
        'code': 200,
        'message': 'Maintenance order cancelled successfully'
    })


# ============================================
# Spark Analysis Management
# ============================================

@admin_bp.route('/spark/tasks', methods=['GET'])
@jwt_required()
def get_spark_tasks():
    """获取Spark分析任务列表"""
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 20, type=int)
        task_type = request.args.get('task_type', None)
        status = request.args.get('status', None)
        
        query = SparkAnalysisTask.query
        
        if task_type:
            query = query.filter_by(task_type=task_type)
        if status:
            query = query.filter_by(status=status)
        
        query = query.order_by(SparkAnalysisTask.created_at.desc())
        pagination = query.paginate(page=page, per_page=per_page, error_out=False)
        
        tasks = [task.to_dict() for task in pagination.items]
        
        return jsonify({
            'code': 200,
            'data': {
                'tasks': tasks,
                'total': pagination.total,
                'page': page,
                'per_page': per_page,
                'pages': pagination.pages
            }
        })
    except Exception as e:
        return jsonify({'code': 500, 'message': f'Failed to get tasks: {str(e)}'}), 500


@admin_bp.route('/spark/etl/run', methods=['POST'])
@jwt_required()
def run_spark_etl():
    """执行Spark ETL任务"""
    try:
        current_user_id = get_jwt_identity()
        data = request.get_json() or {}
        
        start_date_str = data.get('start_date', None)
        end_date_str = data.get('end_date', None)
        
        start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date() if start_date_str else None
        end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date() if end_date_str else None
        
        # 异步执行ETL（在实际生产中应该使用Celery等任务队列）
        task = SparkETLService.run_full_etl(start_date, end_date, int(current_user_id))
        
        log_operation(int(current_user_id), 'run_spark_etl', 'spark_analysis',
                     f'Executed ETL task: {task.task_name}')
        
        return jsonify({
            'code': 200,
            'message': 'ETL task completed',
            'data': task.to_dict()
        })
    except Exception as e:
        return jsonify({'code': 500, 'message': f'Failed to run ETL: {str(e)}'}), 500


@admin_bp.route('/spark/report/generate', methods=['POST'])
@jwt_required()
def generate_spark_report():
    """生成Spark分析报告"""
    try:
        current_user_id = get_jwt_identity()
        data = request.get_json()
        
        report_name = data.get('report_name', f'分析报告_{datetime.now().strftime("%Y%m%d")}')
        report_type = data.get('report_type', 'custom')
        start_date_str = data.get('start_date')
        end_date_str = data.get('end_date')
        
        if not start_date_str or not end_date_str:
            return jsonify({'code': 400, 'message': 'Start date and end date are required'}), 400
        
        start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
        end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()
        
        report = SparkETLService.generate_analysis_report(
            report_name, report_type, start_date, end_date, int(current_user_id)
        )
        
        log_operation(int(current_user_id), 'generate_spark_report', 'spark_analysis',
                     f'Generated report: {report_name}')
        
        return jsonify({
            'code': 200,
            'message': 'Report generated successfully',
            'data': report.to_dict()
        })
    except Exception as e:
        return jsonify({'code': 500, 'message': f'Failed to generate report: {str(e)}'}), 500


@admin_bp.route('/spark/reports', methods=['GET'])
@jwt_required()
def get_spark_reports():
    """获取Spark分析报告列表"""
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 20, type=int)
        report_type = request.args.get('report_type', None)
        
        query = SparkAnalysisReport.query
        
        if report_type:
            query = query.filter_by(report_type=report_type)
        
        query = query.order_by(SparkAnalysisReport.created_at.desc())
        pagination = query.paginate(page=page, per_page=per_page, error_out=False)
        
        reports = [report.to_dict() for report in pagination.items]
        
        return jsonify({
            'code': 200,
            'data': {
                'reports': reports,
                'total': pagination.total,
                'page': page,
                'per_page': per_page,
                'pages': pagination.pages
            }
        })
    except Exception as e:
        return jsonify({'code': 500, 'message': f'Failed to get reports: {str(e)}'}), 500


@admin_bp.route('/spark/reports/<int:report_id>', methods=['GET'])
@jwt_required()
def get_spark_report_detail(report_id):
    """获职Spark分析报告详情"""
    try:
        report = SparkAnalysisReport.query.get(report_id)
        
        if not report:
            return jsonify({'code': 404, 'message': 'Report not found'}), 404
        
        return jsonify({
            'code': 200,
            'data': report.to_dict()
        })
    except Exception as e:
        return jsonify({'code': 500, 'message': f'Failed to get report: {str(e)}'}), 500


@admin_bp.route('/spark/reports/<int:report_id>/export', methods=['GET'])
@jwt_required()
def export_spark_report(report_id):
    """导出Spark分析报告为Excel"""
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
        from io import BytesIO
        import json
        
        report = SparkAnalysisReport.query.get(report_id)
        
        if not report:
            return jsonify({'code': 404, 'message': 'Report not found'}), 404
        
        # 解析report_data（可能是JSON字符串）
        report_data = report.get_report_data()
        
        print(f"DEBUG: report_data keys = {list(report_data.keys())}")
        print(f"DEBUG: repair_analysis = {report_data.get('repair_analysis')}")
        print(f"DEBUG: equipment_analysis = {report_data.get('equipment_analysis')}")
        print(f"DEBUG: inventory_analysis = {report_data.get('inventory_analysis')}")
        
        # 创建工作簿
        wb = Workbook()
        
        # 样式定义
        header_font = Font(bold=True, size=12, color='FFFFFF')
        header_fill = PatternFill(start_color='4472C4', end_color='4472C4', fill_type='solid')
        header_alignment = Alignment(horizontal='center', vertical='center')
        thin_border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )
        
        # 1. 基本信息表
        ws_info = wb.active
        ws_info.title = '报告信息'
        
        info_data = [
            ['报告名称', report.report_name],
            ['报告类型', report.report_type],
            ['分析周期', f"{report.report_period_start} 至 {report.report_period_end}"],
            ['生成者', report.generator.username if report.generator else 'Unknown'],
            ['生成时间', report.created_at.strftime('%Y-%m-%d %H:%M:%S') if report.created_at else '']
        ]
        
        for row_idx, (label, value) in enumerate(info_data, 1):
            ws_info[f'A{row_idx}'] = label
            ws_info[f'B{row_idx}'] = value
            ws_info[f'A{row_idx}'].font = Font(bold=True)
            ws_info[f'A{row_idx}'].border = thin_border
            ws_info[f'B{row_idx}'].border = thin_border
        
        ws_info.column_dimensions['A'].width = 20
        ws_info.column_dimensions['B'].width = 40
        
        # 2. 维修分析表
        if 'repair_analysis' in report_data:
            ws_repair = wb.create_sheet('维修分析')
            repair_data = report_data['repair_analysis']
            
            # 标题行
            headers = ['指标名称', '指标值', '详细说明']
            for col_idx, header in enumerate(headers, 1):
                cell = ws_repair.cell(row=1, column=col_idx, value=header)
                cell.font = header_font
                cell.fill = header_fill
                cell.alignment = header_alignment
                cell.border = thin_border
            
            # 数据行
            row_idx = 2
            for metric_name, metric_value in repair_data.items():
                if isinstance(metric_value, dict):
                    # 如果是字典，展开显示
                    for sub_key, sub_value in metric_value.items():
                        ws_repair.cell(row=row_idx, column=1, value=str(metric_name)).border = thin_border
                        ws_repair.cell(row=row_idx, column=2, value=f'{sub_key}: {sub_value}').border = thin_border
                        ws_repair.cell(row=row_idx, column=3, value='').border = thin_border
                        row_idx += 1
                else:
                    ws_repair.cell(row=row_idx, column=1, value=str(metric_name)).border = thin_border
                    ws_repair.cell(row=row_idx, column=2, value=str(metric_value)).border = thin_border
                    ws_repair.cell(row=row_idx, column=3, value='').border = thin_border
                    row_idx += 1
            
            ws_repair.column_dimensions['A'].width = 30
            ws_repair.column_dimensions['B'].width = 20
            ws_repair.column_dimensions['C'].width = 40
        
        # 3. 设备分析表
        if 'equipment_analysis' in report_data:
            ws_equipment = wb.create_sheet('设备分析')
            equipment_data = report_data['equipment_analysis']
            
            # 标题行
            headers = ['指标名称', '指标值', '详细说明']
            for col_idx, header in enumerate(headers, 1):
                cell = ws_equipment.cell(row=1, column=col_idx, value=header)
                cell.font = header_font
                cell.fill = header_fill
                cell.alignment = header_alignment
                cell.border = thin_border
            
            # 数据行
            row_idx = 2
            for metric_name, metric_value in equipment_data.items():
                if isinstance(metric_value, dict):
                    for sub_key, sub_value in metric_value.items():
                        ws_equipment.cell(row=row_idx, column=1, value=str(metric_name)).border = thin_border
                        ws_equipment.cell(row=row_idx, column=2, value=f'{sub_key}: {sub_value}').border = thin_border
                        ws_equipment.cell(row=row_idx, column=3, value='').border = thin_border
                        row_idx += 1
                else:
                    ws_equipment.cell(row=row_idx, column=1, value=str(metric_name)).border = thin_border
                    ws_equipment.cell(row=row_idx, column=2, value=str(metric_value)).border = thin_border
                    ws_equipment.cell(row=row_idx, column=3, value='').border = thin_border
                    row_idx += 1
            
            ws_equipment.column_dimensions['A'].width = 30
            ws_equipment.column_dimensions['B'].width = 20
            ws_equipment.column_dimensions['C'].width = 40
        
        # 4. 库存分析表
        if 'inventory_analysis' in report_data:
            ws_inventory = wb.create_sheet('库存分析')
            inventory_data = report_data['inventory_analysis']
            
            # 标题行
            headers = ['指标名称', '指标值', '详细说明']
            for col_idx, header in enumerate(headers, 1):
                cell = ws_inventory.cell(row=1, column=col_idx, value=header)
                cell.font = header_font
                cell.fill = header_fill
                cell.alignment = header_alignment
                cell.border = thin_border
            
            # 数据行
            row_idx = 2
            for metric_name, metric_value in inventory_data.items():
                if isinstance(metric_value, dict):
                    for sub_key, sub_value in metric_value.items():
                        ws_inventory.cell(row=row_idx, column=1, value=str(metric_name)).border = thin_border
                        ws_inventory.cell(row=row_idx, column=2, value=f'{sub_key}: {sub_value}').border = thin_border
                        ws_inventory.cell(row=row_idx, column=3, value='').border = thin_border
                        row_idx += 1
                else:
                    ws_inventory.cell(row=row_idx, column=1, value=str(metric_name)).border = thin_border
                    ws_inventory.cell(row=row_idx, column=2, value=str(metric_value)).border = thin_border
                    ws_inventory.cell(row=row_idx, column=3, value='').border = thin_border
                    row_idx += 1
            
            ws_inventory.column_dimensions['A'].width = 30
            ws_inventory.column_dimensions['B'].width = 20
            ws_inventory.column_dimensions['C'].width = 40
        
        # 保存到内存
        output = BytesIO()
        wb.save(output)
        output.seek(0)
        
        # 返回Excel文件
        filename = f"spark_report_{report.id}_{report.report_period_start}.xlsx"
        
        response = send_file(
            output,
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            as_attachment=True,
            download_name=filename
        )
        
        return response
        
    except Exception as e:
        import traceback
        error_detail = traceback.format_exc()
        print(f"Export error: {error_detail}")
        return jsonify({'code': 500, 'message': f'Failed to export report: {str(e)}', 'detail': error_detail}), 500


@admin_bp.route('/spark/etl-results', methods=['GET'])
@jwt_required()
def get_etl_results():
    """获取ETL结果数据"""
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 50, type=int)
        task_id = request.args.get('task_id', None, type=int)
        metric_category = request.args.get('metric_category', None)
        data_date = request.args.get('data_date', None)
        
        query = SparkETLResult.query
        
        if task_id:
            query = query.filter_by(task_id=task_id)
        if metric_category:
            query = query.filter_by(metric_category=metric_category)
        if data_date:
            query = query.filter_by(data_date=datetime.strptime(data_date, '%Y-%m-%d').date())
        
        query = query.order_by(SparkETLResult.created_at.desc())
        pagination = query.paginate(page=page, per_page=per_page, error_out=False)
        
        results = [result.to_dict() for result in pagination.items]
        
        return jsonify({
            'code': 200,
            'data': {
                'results': results,
                'total': pagination.total,
                'page': page,
                'per_page': per_page,
                'pages': pagination.pages
            }
        })
    except Exception as e:
        return jsonify({'code': 500, 'message': f'Failed to get ETL results: {str(e)}'}), 500
