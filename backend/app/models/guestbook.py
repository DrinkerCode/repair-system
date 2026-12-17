"""
留言板模型
学生/工人向管理员留言的反馈系统
"""
from datetime import datetime
from app.extensions import db
import json


class GuestbookMessage(db.Model):
    """留言消息模型（发送给管理员）"""
    __tablename__ = 'guestbook_messages'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    author_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    content = db.Column(db.Text, nullable=False)
    images = db.Column(db.Text, nullable=True)  # JSON数组格式存储图片路径
    reply_content = db.Column(db.Text, nullable=True)  # 管理员回复
    reply_at = db.Column(db.DateTime, nullable=True)  # 管理员回复时间
    is_read = db.Column(db.Boolean, default=False, index=True)
    is_hidden = db.Column(db.Boolean, default=False, index=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # 关系
    author = db.relationship('User', foreign_keys=[author_id], backref='guestbook_messages')
    
    def get_images(self):
        """解析JSON图片数组"""
        if not self.images:
            return []
        try:
            return json.loads(self.images)
        except (json.JSONDecodeError, TypeError):
            return []
    
    def to_dict(self, include_author=True):
        """序列化留言数据"""
        data = {
            'id': self.id,
            'author_id': self.author_id,
            'content': self.content,
            'images': self.get_images(),
            'reply_content': self.reply_content,
            'reply_at': self.reply_at.isoformat() if self.reply_at else None,
            'is_read': self.is_read,
            'is_hidden': self.is_hidden,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
        
        if include_author and self.author:
            data['author'] = {
                'id': self.author.id,
                'username': self.author.username,
                'avatar': self.author.avatar,
                'role': self.author.role
            }
        
        return data
