from datetime import datetime
import json
from app.extensions import db

class RepairCategory(db.Model):
    """Repair category table"""
    __tablename__ = 'repair_categories'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    category_name = db.Column(db.String(50), unique=True, nullable=False)
    description = db.Column(db.String(255), nullable=True)
    icon = db.Column(db.String(100), nullable=True)
    keywords = db.Column(db.Text, nullable=True)  # JSON array of keywords
    priority_weight = db.Column(db.Integer, default=1)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    repair_requests = db.relationship('RepairRequest', backref='category', lazy='dynamic')
    
    def get_keywords(self):
        """Parse keywords from JSON string"""
        if self.keywords:
            try:
                return json.loads(self.keywords)
            except:
                return []
        return []
    
    def to_dict(self):
        return {
            'id': self.id,
            'category_name': self.category_name,
            'description': self.description,
            'icon': self.icon,
            'keywords': self.get_keywords(),
            'priority_weight': self.priority_weight,
            'is_active': self.is_active
        }


class RepairRequest(db.Model):
    """Repair request table"""
    __tablename__ = 'repair_requests'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    request_number = db.Column(db.String(50), unique=True, nullable=False, index=True)
    student_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    category_id = db.Column(db.Integer, db.ForeignKey('repair_categories.id'), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=False)
    location = db.Column(db.String(200), nullable=False)
    urgency_level = db.Column(db.String(20), default='medium')  # low/medium/high
    status = db.Column(db.String(20), default='pending')  # pending/assigned/in_progress/completed/cancelled
    images = db.Column(db.Text, nullable=True)  # JSON array of image paths
    assigned_worker_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    completed_at = db.Column(db.DateTime, nullable=True)
    
    # Relationships
    student = db.relationship('User', foreign_keys=[student_id], backref='repair_requests')
    assigned_worker = db.relationship('User', foreign_keys=[assigned_worker_id], backref='assigned_requests')
    work_order = db.relationship('WorkOrder', backref='request', uselist=False, cascade='all, delete-orphan')
    classification_logs = db.relationship('ClassificationLog', backref='request', lazy='dynamic')
    
    def get_images(self):
        """Parse images from JSON string"""
        if self.images:
            try:
                return json.loads(self.images)
            except:
                return []
        return []
    
    def to_dict(self, include_prediction=False):
        data = {
            'id': self.id,
            'request_number': self.request_number,
            'student_id': self.student_id,
            'student_name': self.student.username if self.student else None,
            'category_id': self.category_id,
            'category_name': self.category.category_name if self.category else None,
            'title': self.title,
            'description': self.description,
            'location': self.location,
            'urgency_level': self.urgency_level,
            'status': self.status,
            'images': self.get_images(),
            'assigned_worker_id': self.assigned_worker_id,
            'assigned_worker_name': self.assigned_worker.username if self.assigned_worker else None,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None,
            'updated_at': self.updated_at.strftime('%Y-%m-%d %H:%M:%S') if self.updated_at else None,
            'completed_at': self.completed_at.strftime('%Y-%m-%d %H:%M:%S') if self.completed_at else None
        }
        
        # Include prediction if requested and worker is assigned
        if include_prediction and self.assigned_worker_id:
            from app.services.duration_prediction_service import DurationPredictionService
            prediction = DurationPredictionService.predict_for_request(self.id)
            data['duration_prediction'] = prediction
        
        return data


class WorkOrder(db.Model):
    """Work order processing record table"""
    __tablename__ = 'work_orders'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    request_id = db.Column(db.Integer, db.ForeignKey('repair_requests.id'), unique=True, nullable=False)
    worker_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    accept_time = db.Column(db.DateTime, nullable=True)
    start_time = db.Column(db.DateTime, nullable=True)
    complete_time = db.Column(db.DateTime, nullable=True)
    solution_description = db.Column(db.Text, nullable=True)
    result_images = db.Column(db.Text, nullable=True)  # JSON array
    parts_used = db.Column(db.Text, nullable=True)  # JSON array with part_id and quantity
    parts_cost = db.Column(db.Float, default=0.0)  # Total cost of parts used
    work_hours = db.Column(db.Float, nullable=True)
    rating = db.Column(db.Integer, nullable=True)  # 1-5
    feedback = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    worker = db.relationship('User', foreign_keys=[worker_id], backref='work_orders')
    evaluation = db.relationship('EvaluationRecord', backref='work_order', uselist=False, cascade='all, delete-orphan')
    
    def get_result_images(self):
        if self.result_images:
            try:
                return json.loads(self.result_images)
            except:
                return []
        return []
    
    def get_parts_used(self):
        if self.parts_used:
            try:
                return json.loads(self.parts_used)
            except:
                return []
        return []
    
    def to_dict(self):
        return {
            'id': self.id,
            'request_id': self.request_id,
            'worker_id': self.worker_id,
            'worker_name': self.worker.username if self.worker else None,
            'accept_time': self.accept_time.strftime('%Y-%m-%d %H:%M:%S') if self.accept_time else None,
            'start_time': self.start_time.strftime('%Y-%m-%d %H:%M:%S') if self.start_time else None,
            'complete_time': self.complete_time.strftime('%Y-%m-%d %H:%M:%S') if self.complete_time else None,
            'solution_description': self.solution_description,
            'result_images': self.get_result_images(),
            'parts_used': self.get_parts_used(),
            'parts_cost': self.parts_cost,
            'work_hours': self.work_hours,
            'rating': self.rating,
            'feedback': self.feedback
        }


class ClassificationLog(db.Model):
    """Automatic classification log table"""
    __tablename__ = 'classification_logs'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    request_id = db.Column(db.Integer, db.ForeignKey('repair_requests.id'), nullable=False)
    predicted_category = db.Column(db.String(50), nullable=False)
    confidence_score = db.Column(db.Integer, default=0)
    matched_keywords = db.Column(db.Text, nullable=True)  # JSON array
    classification_method = db.Column(db.String(20), default='rule')  # rule/ml
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def get_matched_keywords(self):
        if self.matched_keywords:
            try:
                return json.loads(self.matched_keywords)
            except:
                return []
        return []
    
    def to_dict(self):
        return {
            'id': self.id,
            'request_id': self.request_id,
            'predicted_category': self.predicted_category,
            'confidence_score': self.confidence_score,
            'matched_keywords': self.get_matched_keywords(),
            'classification_method': self.classification_method,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None
        }
