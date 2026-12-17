from app.extensions import db
from datetime import datetime
import json


class ForumPost(db.Model):
    """Technical forum post table"""
    __tablename__ = 'forum_posts'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    post_number = db.Column(db.String(50), unique=True, nullable=False, index=True)
    author_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text, nullable=False)
    post_type = db.Column(db.String(20), default='share', index=True)  # share/question/tutorial/experience
    images = db.Column(db.Text, nullable=True)  # JSON array
    tags = db.Column(db.Text, nullable=True)  # JSON array
    likes_count = db.Column(db.Integer, default=0)
    comments_count = db.Column(db.Integer, default=0)
    views_count = db.Column(db.Integer, default=0)
    is_pinned = db.Column(db.Boolean, default=False)
    is_essence = db.Column(db.Boolean, default=False)
    status = db.Column(db.String(20), default='published', index=True)  # published/hidden/deleted
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    author = db.relationship('User', foreign_keys=[author_id])
    comments = db.relationship('ForumComment', backref='post', lazy='dynamic')
    likes = db.relationship('ForumLike', backref='post', lazy='dynamic')
    categories = db.relationship('ForumCategory', secondary='forum_post_categories', backref='posts')
    
    def get_images(self):
        if self.images:
            try:
                return json.loads(self.images)
            except:
                return []
        return []
    
    def get_tags(self):
        if self.tags:
            try:
                return json.loads(self.tags)
            except:
                return []
        return []
    
    def to_dict(self, include_author=True):
        data = {
            'id': self.id,
            'post_number': self.post_number,
            'title': self.title,
            'content': self.content,
            'post_type': self.post_type,
            'images': self.get_images(),
            'tags': self.get_tags(),
            'likes_count': self.likes_count,
            'comments_count': self.comments_count,
            'views_count': self.views_count,
            'is_pinned': self.is_pinned,
            'is_essence': self.is_essence,
            'status': self.status,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None,
            'updated_at': self.updated_at.strftime('%Y-%m-%d %H:%M:%S') if self.updated_at else None
        }
        
        if include_author and self.author:
            data['author'] = {
                'id': self.author.id,
                'username': self.author.username,
                'avatar': self.author.avatar
            }
        
        return data


class ForumComment(db.Model):
    """Forum comment table"""
    __tablename__ = 'forum_comments'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    post_id = db.Column(db.Integer, db.ForeignKey('forum_posts.id'), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    parent_id = db.Column(db.Integer, db.ForeignKey('forum_comments.id'), nullable=True)
    content = db.Column(db.Text, nullable=False)
    images = db.Column(db.Text, nullable=True)  # JSON array
    likes_count = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    
    # Relationships
    user = db.relationship('User', foreign_keys=[user_id])
    parent = db.relationship('ForumComment', remote_side=[id], backref='replies')
    likes = db.relationship('ForumLike', backref='comment', lazy='dynamic')
    
    def get_images(self):
        if self.images:
            try:
                return json.loads(self.images)
            except:
                return []
        return []
    
    def to_dict(self, include_user=True):
        data = {
            'id': self.id,
            'post_id': self.post_id,
            'parent_id': self.parent_id,
            'content': self.content,
            'images': self.get_images(),
            'likes_count': self.likes_count,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None
        }
        
        if include_user and self.user:
            data['user'] = {
                'id': self.user.id,
                'username': self.user.username,
                'avatar': self.user.avatar
            }
        
        return data


class ForumLike(db.Model):
    """Forum likes table"""
    __tablename__ = 'forum_likes'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    post_id = db.Column(db.Integer, db.ForeignKey('forum_posts.id'), nullable=True)
    comment_id = db.Column(db.Integer, db.ForeignKey('forum_comments.id'), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    __table_args__ = (
        db.UniqueConstraint('user_id', 'post_id', name='user_post_unique'),
        db.UniqueConstraint('user_id', 'comment_id', name='user_comment_unique')
    )
    
    # Relationships
    user = db.relationship('User', foreign_keys=[user_id])
    
    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'post_id': self.post_id,
            'comment_id': self.comment_id,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None
        }


class ForumCategory(db.Model):
    """Forum category table"""
    __tablename__ = 'forum_categories'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(50), unique=True, nullable=False)
    description = db.Column(db.String(200), nullable=True)
    icon = db.Column(db.String(50), nullable=True)
    sort_order = db.Column(db.Integer, default=0)
    posts_count = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'icon': self.icon,
            'sort_order': self.sort_order,
            'posts_count': self.posts_count,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None
        }


class ForumPostCategory(db.Model):
    """Forum post-category relation table"""
    __tablename__ = 'forum_post_categories'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    post_id = db.Column(db.Integer, db.ForeignKey('forum_posts.id'), nullable=False)
    category_id = db.Column(db.Integer, db.ForeignKey('forum_categories.id'), nullable=False)
    
    __table_args__ = (
        db.UniqueConstraint('post_id', 'category_id', name='post_category_unique'),
    )


class ForumResource(db.Model):
    """Technical resource library table"""
    __tablename__ = 'forum_resources'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    file_name = db.Column(db.String(200), nullable=False)
    file_path = db.Column(db.String(255), nullable=False)
    file_type = db.Column(db.String(50), nullable=True, index=True)  # pdf/doc/image/video
    file_size = db.Column(db.Integer, default=0)
    uploader_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    download_count = db.Column(db.Integer, default=0)
    tags = db.Column(db.Text, nullable=True)  # JSON array
    status = db.Column(db.String(20), default='active', index=True)  # active/hidden
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    uploader = db.relationship('User', foreign_keys=[uploader_id])
    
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
            'title': self.title,
            'description': self.description,
            'file_name': self.file_name,
            'file_path': self.file_path,
            'file_type': self.file_type,
            'file_size': self.file_size,
            'uploader_id': self.uploader_id,
            'download_count': self.download_count,
            'tags': self.get_tags(),
            'status': self.status,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None
        }
