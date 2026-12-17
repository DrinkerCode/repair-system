"""
留言板API路由
学生/工人向管理员留言的反馈系统
"""
from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity
from datetime import datetime
from app.extensions import db
from app.models.guestbook import GuestbookMessage
from app.models.user import User
from werkzeug.utils import secure_filename
import os
import time
import json

guestbook_bp = Blueprint('guestbook', __name__)


# ==================== 用户端API ====================

@guestbook_bp.route('/api/v1/guestbook', methods=['POST'])
@jwt_required()
def create_message():
    """学生/工人向管理员留言"""
    current_user_id = int(get_jwt_identity())
    current_user = User.query.get(current_user_id)
    
    if not current_user:
        return jsonify({'code': 401, 'message': '用户不存在'}), 401
    
    try:
        # 处理不同Content-Type的请求
        if request.content_type and 'multipart/form-data' in request.content_type:
            # 表单数据（带文件上传）
            content = request.form.get('content', '').strip()
        else:
            # JSON数据
            data = request.get_json()
            content = data.get('content', '').strip()
        
        if not content:
            return jsonify({'code': 400, 'message': '留言内容不能为空'}), 400
        
        # 处理图片上传
        images = []
        if 'images' in request.files:
            uploaded_files = request.files.getlist('images')
            upload_dir = os.path.join(current_app.config['UPLOAD_FOLDER'], 'guestbook_images')
            os.makedirs(upload_dir, exist_ok=True)
            
            for file in uploaded_files:
                if file and allowed_file(file.filename):
                    filename = secure_filename(file.filename)
                    timestamp = int(time.time() * 1000)
                    ext = os.path.splitext(filename)[1]
                    new_filename = f"{timestamp}_{filename}{ext}"
                    filepath = os.path.join(upload_dir, new_filename)
                    file.save(filepath)
                    images.append(new_filename)
                    
                    if len(images) >= 9:  # 最多9张图片
                        break
        
        # 创建留言（发送给管理员）
        message = GuestbookMessage(
            author_id=current_user_id,
            content=content,
            images=json.dumps(images) if images else None,
            is_read=False,
            is_hidden=False
        )
        
        db.session.add(message)
        db.session.commit()
        
        return jsonify({
            'code': 200,
            'message': '留言成功',
            'data': message.to_dict()
        }), 201
    
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f'创建留言失败: {str(e)}')
        return jsonify({'code': 500, 'message': '服务器错误'}), 500


@guestbook_bp.route('/api/v1/guestbook/my-messages', methods=['GET'])
@jwt_required()
def get_my_messages():
    """获取我的留言列表"""
    current_user_id = int(get_jwt_identity())
    current_user = User.query.get(current_user_id)
    
    if not current_user:
        return jsonify({'code': 401, 'message': '用户不存在'}), 401
    
    try:
        page = request.args.get('page', 1, type=int)
        page_size = request.args.get('page_size', 20, type=int)
        
        # 查询当前用户的留言（按时间倒序）
        query = GuestbookMessage.query.filter_by(author_id=current_user_id)
        
        pagination = query.order_by(GuestbookMessage.created_at.desc()).paginate(
            page=page, per_page=page_size, error_out=False
        )
        
        messages = []
        for msg in pagination.items:
            messages.append(msg.to_dict())
        
        return jsonify({
            'code': 200,
            'message': '获取成功',
            'data': {
                'messages': messages,
                'total': pagination.total,
                'page': page,
                'page_size': page_size,
                'pages': pagination.pages
            }
        }), 200
    
    except Exception as e:
        current_app.logger.error(f'获取留言列表失败: {str(e)}')
        return jsonify({'code': 500, 'message': '服务器错误'}), 500


@guestbook_bp.route('/api/v1/guestbook/<int:message_id>', methods=['DELETE'])
@jwt_required()
def delete_message(message_id):
    """删除自己的留言"""
    current_user_id = int(get_jwt_identity())
    current_user = User.query.get(current_user_id)
    
    if not current_user:
        return jsonify({'code': 401, 'message': '用户不存在'}), 401
    
    try:
        message = GuestbookMessage.query.get(message_id)
        if not message:
            return jsonify({'code': 404, 'message': '留言不存在'}), 404
        
        # 权限检查：仅留言作者可删除
        if current_user_id != message.author_id:
            return jsonify({'code': 403, 'message': '无权删除此留言'}), 403
        
        # 删除关联的图片文件
        images = message.get_images()
        if images:
            upload_dir = os.path.join(current_app.config['UPLOAD_FOLDER'], 'guestbook_images')
            for img in images:
                filepath = os.path.join(upload_dir, img)
                if os.path.exists(filepath):
                    os.remove(filepath)
        
        db.session.delete(message)
        db.session.commit()
        
        return jsonify({
            'code': 200,
            'message': '删除成功'
        }), 200
    
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f'删除留言失败: {str(e)}')
        return jsonify({'code': 500, 'message': '服务器错误'}), 500


# ==================== 管理端API ====================

@guestbook_bp.route('/api/v1/admin/guestbook', methods=['GET'])
@jwt_required()
def admin_get_messages():
    """管理员获取所有留言（分页和筛选）"""
    current_user_id = int(get_jwt_identity())
    current_user = User.query.get(current_user_id)
    
    if not current_user or current_user.role != 'admin':
        return jsonify({'code': 403, 'message': '需要管理员权限'}), 403
    
    try:
        page = request.args.get('page', 1, type=int)
        page_size = request.args.get('page_size', 20, type=int)
        user_id = request.args.get('user_id', type=int)
        keyword = request.args.get('keyword', '')
        is_read = request.args.get('is_read')
        
        query = GuestbookMessage.query
        
        # 按用户筛选
        if user_id:
            query = query.filter_by(author_id=user_id)
        
        # 按已读状态筛选
        if is_read is not None:
            query = query.filter_by(is_read=bool(int(is_read)))
        
        # 关键词搜索（搜索内容）
        if keyword:
            query = query.filter(GuestbookMessage.content.like(f'%{keyword}%'))
        
        pagination = query.order_by(GuestbookMessage.created_at.desc()).paginate(
            page=page, per_page=page_size, error_out=False
        )
        
        messages = []
        for msg in pagination.items:
            messages.append(msg.to_dict())
        
        return jsonify({
            'code': 200,
            'message': '获取成功',
            'data': {
                'messages': messages,
                'total': pagination.total,
                'page': page,
                'page_size': page_size,
                'pages': pagination.pages
            }
        }), 200
    
    except Exception as e:
        current_app.logger.error(f'获取留言列表失败: {str(e)}')
        return jsonify({'code': 500, 'message': '服务器错误'}), 500


@guestbook_bp.route('/api/v1/admin/guestbook/messages/<int:message_id>', methods=['PUT'])
@jwt_required()
def admin_update_message(message_id):
    """管理员回复或更新留言状态"""
    current_user_id = int(get_jwt_identity())
    current_user = User.query.get(current_user_id)
    
    if not current_user or current_user.role != 'admin':
        return jsonify({'code': 403, 'message': '需要管理员权限'}), 403
    
    try:
        message = GuestbookMessage.query.get(message_id)
        if not message:
            return jsonify({'code': 404, 'message': '留言不存在'}), 404
        
        data = request.get_json()
        
        # 更新回复内容
        if 'reply_content' in data:
            reply_content = data['reply_content'].strip()
            message.reply_content = reply_content if reply_content else None
            message.reply_at = datetime.utcnow() if reply_content else None
            # 标记为已读
            message.is_read = True
        
        # 更新已读状态
        if 'is_read' in data:
            message.is_read = bool(data['is_read'])
        
        # 更新隐藏状态
        if 'is_hidden' in data:
            message.is_hidden = bool(data['is_hidden'])
        
        db.session.commit()
        
        return jsonify({
            'code': 200,
            'message': '更新成功',
            'data': message.to_dict()
        }), 200
    
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f'更新留言失败: {str(e)}')
        return jsonify({'code': 500, 'message': '服务器错误'}), 500


@guestbook_bp.route('/api/v1/admin/guestbook/messages/<int:message_id>', methods=['DELETE'])
@jwt_required()
def admin_delete_message(message_id):
    """管理员删除留言"""
    current_user_id = int(get_jwt_identity())
    current_user = User.query.get(current_user_id)
    
    if not current_user or current_user.role != 'admin':
        return jsonify({'code': 403, 'message': '需要管理员权限'}), 403
    
    try:
        message = GuestbookMessage.query.get(message_id)
        if not message:
            return jsonify({'code': 404, 'message': '留言不存在'}), 404
        
        # 删除关联的图片文件
        images = message.get_images()
        if images:
            upload_dir = os.path.join(current_app.config['UPLOAD_FOLDER'], 'guestbook_images')
            for img in images:
                filepath = os.path.join(upload_dir, img)
                if os.path.exists(filepath):
                    os.remove(filepath)
        
        db.session.delete(message)
        db.session.commit()
        
        return jsonify({
            'code': 200,
            'message': '删除成功'
        }), 200
    
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f'删除留言失败: {str(e)}')
        return jsonify({'code': 500, 'message': '服务器错误'}), 500


# ==================== 辅助函数 ====================

def allowed_file(filename):
    """检查文件类型是否允许"""
    ALLOWED_EXTENSIONS = {'jpg', 'jpeg', 'png', 'gif', 'webp'}
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS
