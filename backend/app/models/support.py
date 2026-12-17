from datetime import datetime
import json
from app.extensions import db

def get_user_name(user_id):
    """Helper function to get user name, avoids circular import"""
    if not user_id:
        return None
    try:
        from app.models.user import User
        user = User.query.get(user_id)
        return user.name if user else None
    except:
        return None

class Notification(db.Model):
    """Notification table"""
    __tablename__ = 'notifications'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text, nullable=False)
    type = db.Column(db.String(20), default='system')  # system/work_order
    is_read = db.Column(db.Boolean, default=False)
    related_id = db.Column(db.Integer, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'content': self.content,
            'type': self.type,
            'is_read': self.is_read,
            'related_id': self.related_id,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None
        }


class ChatSession(db.Model):
    """Chat session table"""
    __tablename__ = 'chat_sessions'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    session_token = db.Column(db.String(100), unique=True, nullable=False, index=True)
    context_summary = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    messages = db.relationship('ChatMessage', backref='session', lazy='dynamic', cascade='all, delete-orphan')
    
    def to_dict(self):
        return {
            'id': self.id,
            'session_token': self.session_token,
            'context_summary': self.context_summary,
            'message_count': self.messages.count(),
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None,
            'updated_at': self.updated_at.strftime('%Y-%m-%d %H:%M:%S') if self.updated_at else None
        }


class ChatMessage(db.Model):
    """Chat message table"""
    __tablename__ = 'chat_messages'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    session_id = db.Column(db.Integer, db.ForeignKey('chat_sessions.id'), nullable=False)
    role = db.Column(db.String(20), nullable=False)  # user/assistant/system
    content = db.Column(db.Text, nullable=False)
    tokens_used = db.Column(db.Integer, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'role': self.role,
            'content': self.content,
            'tokens_used': self.tokens_used,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None
        }


class Announcement(db.Model):
    """Announcement table"""
    __tablename__ = 'announcements'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text, nullable=False)
    publisher_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    publish_time = db.Column(db.DateTime, default=datetime.utcnow)
    expire_time = db.Column(db.DateTime, nullable=True)
    is_active = db.Column(db.Boolean, default=True)
    
    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'content': self.content,
            'publisher_id': self.publisher_id,
            'publish_time': self.publish_time.strftime('%Y-%m-%d %H:%M:%S') if self.publish_time else None,
            'expire_time': self.expire_time.strftime('%Y-%m-%d %H:%M:%S') if self.expire_time else None,
            'is_active': self.is_active
        }


class OperationLog(db.Model):
    """Operation log table"""
    __tablename__ = 'operation_logs'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    action = db.Column(db.String(100), nullable=False)
    module = db.Column(db.String(50), nullable=False)
    ip_address = db.Column(db.String(50), nullable=True)
    details = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'operator_name': get_user_name(self.user_id),
            'action': self.action,
            'module': self.module,
            'resource_type': self.module,  # Alias for frontend compatibility
            'resource_id': None,  # Not stored, can be parsed from details if needed
            'ip_address': self.ip_address,
            'details': self.details,
            'description': self.details,  # Alias for frontend compatibility
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None
        }


class SystemConfig(db.Model):
    """System configuration table"""
    __tablename__ = 'system_configs'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    config_key = db.Column(db.String(100), unique=True, nullable=False)
    config_value = db.Column(db.Text, nullable=False)
    description = db.Column(db.String(255), nullable=True)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'config_key': self.config_key,
            'config_value': self.config_value,
            'description': self.description
        }


class AreaZone(db.Model):
    """Area zone table"""
    __tablename__ = 'area_zones'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    zone_name = db.Column(db.String(100), unique=True, nullable=False)
    buildings = db.Column(db.Text, nullable=True)  # JSON array
    responsible_worker_ids = db.Column(db.Text, nullable=True)  # JSON array
    
    def get_buildings(self):
        if self.buildings:
            try:
                return json.loads(self.buildings)
            except:
                return []
        return []
    
    def get_worker_ids(self):
        if self.responsible_worker_ids:
            try:
                return json.loads(self.responsible_worker_ids)
            except:
                return []
        return []
    
    def to_dict(self):
        return {
            'id': self.id,
            'zone_name': self.zone_name,
            'buildings': self.get_buildings(),
            'responsible_worker_ids': self.get_worker_ids()
        }


class EvaluationRecord(db.Model):
    """Evaluation record table"""
    __tablename__ = 'evaluation_records'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    work_order_id = db.Column(db.Integer, db.ForeignKey('work_orders.id'), unique=True, nullable=False)
    rating = db.Column(db.Integer, nullable=False)  # 1-5
    comment = db.Column(db.Text, nullable=True)
    tags = db.Column(db.Text, nullable=True)  # JSON array
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def get_tags(self):
        if self.tags:
            try:
                return json.loads(self.tags)
            except:
                return []
        return []
    
    def to_dict(self):
        return {
            'id': self.id,
            'work_order_id': self.work_order_id,
            'rating': self.rating,
            'comment': self.comment,
            'tags': self.get_tags(),
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None
        }


class StatisticsDaily(db.Model):
    """Daily statistics table"""
    __tablename__ = 'statistics_daily'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    stat_date = db.Column(db.Date, unique=True, nullable=False, index=True)
    total_requests = db.Column(db.Integer, default=0)
    completed_requests = db.Column(db.Integer, default=0)
    avg_response_hours = db.Column(db.Float, nullable=True)
    avg_completion_hours = db.Column(db.Float, nullable=True)
    category_distribution = db.Column(db.Text, nullable=True)  # JSON object
    
    def get_category_distribution(self):
        if self.category_distribution:
            try:
                return json.loads(self.category_distribution)
            except:
                return {}
        return {}
    
    def to_dict(self):
        return {
            'id': self.id,
            'stat_date': self.stat_date.strftime('%Y-%m-%d') if self.stat_date else None,
            'total_requests': self.total_requests,
            'completed_requests': self.completed_requests,
            'avg_response_hours': self.avg_response_hours,
            'avg_completion_hours': self.avg_completion_hours,
            'category_distribution': self.get_category_distribution()
        }


class FileUpload(db.Model):
    """File upload record table"""
    __tablename__ = 'file_uploads'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    file_path = db.Column(db.String(255), nullable=False)
    file_type = db.Column(db.String(50), nullable=False)
    file_size = db.Column(db.Integer, nullable=False)
    uploader_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    related_type = db.Column(db.String(50), nullable=True)  # request/work_order
    related_id = db.Column(db.Integer, nullable=True)
    uploaded_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'file_path': self.file_path,
            'file_type': self.file_type,
            'file_size': self.file_size,
            'uploader_id': self.uploader_id,
            'related_type': self.related_type,
            'related_id': self.related_id,
            'uploaded_at': self.uploaded_at.strftime('%Y-%m-%d %H:%M:%S') if self.uploaded_at else None
        }


class Blacklist(db.Model):
    """Blacklist table"""
    __tablename__ = 'blacklist'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    reason = db.Column(db.Text, nullable=False)
    blocked_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    expires_at = db.Column(db.DateTime, nullable=True)
    
    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'reason': self.reason,
            'blocked_by': self.blocked_by,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None,
            'expires_at': self.expires_at.strftime('%Y-%m-%d %H:%M:%S') if self.expires_at else None
        }
