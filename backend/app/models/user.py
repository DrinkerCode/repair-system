from datetime import datetime
from app.extensions import db
from werkzeug.security import generate_password_hash, check_password_hash

class User(db.Model):
    """User table - stores all user accounts"""
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    phone = db.Column(db.String(20), unique=True, nullable=False, index=True)
    role = db.Column(db.String(20), nullable=False, default='student')  # student/worker/admin
    avatar = db.Column(db.String(255), nullable=True)
    status = db.Column(db.String(20), default='active')  # active/inactive/banned
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    student_profile = db.relationship('StudentProfile', backref='user', uselist=False, cascade='all, delete-orphan')
    worker_profile = db.relationship('WorkerProfile', backref='user', uselist=False, cascade='all, delete-orphan')
    notifications = db.relationship('Notification', backref='user', lazy='dynamic')
    chat_sessions = db.relationship('ChatSession', backref='user', lazy='dynamic')
    
    def set_password(self, password):
        """Hash and set password"""
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        """Verify password"""
        return check_password_hash(self.password_hash, password)
    
    def to_dict(self):
        """Convert to dictionary"""
        return {
            'id': self.id,
            'username': self.username,
            'email': self.email,
            'phone': self.phone,
            'role': self.role,
            'avatar': self.avatar,
            'status': self.status,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None
        }


class StudentProfile(db.Model):
    """Student profile table"""
    __tablename__ = 'student_profiles'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), unique=True, nullable=False)
    student_number = db.Column(db.String(20), unique=True, nullable=False, index=True)
    college = db.Column(db.String(100), nullable=False)
    major = db.Column(db.String(100), nullable=False)
    dormitory_building = db.Column(db.String(50), nullable=True)
    dormitory_room = db.Column(db.String(20), nullable=True)
    
    def to_dict(self):
        return {
            'id': self.id,
            'student_number': self.student_number,
            'college': self.college,
            'major': self.major,
            'dormitory_building': self.dormitory_building,
            'dormitory_room': self.dormitory_room
        }


class WorkerProfile(db.Model):
    """Worker profile table"""
    __tablename__ = 'worker_profiles'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), unique=True, nullable=False)
    worker_number = db.Column(db.String(20), unique=True, nullable=False, index=True)
    specialty = db.Column(db.String(50), nullable=False)  # electric/water/network/furniture/general
    work_area = db.Column(db.String(100), nullable=True)
    rating = db.Column(db.Float, default=5.0)
    total_completed = db.Column(db.Integer, default=0)
    status = db.Column(db.String(20), default='active')  # active/inactive/busy
    
    def to_dict(self):
        return {
            'id': self.id,
            'worker_number': self.worker_number,
            'specialty': self.specialty,
            'work_area': self.work_area,
            'rating': self.rating,
            'total_completed': self.total_completed,
            'status': self.status
        }
