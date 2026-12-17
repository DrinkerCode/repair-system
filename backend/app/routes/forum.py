from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from datetime import datetime
from app.extensions import db
from app.models.user import User
from app.models.forum import (
    ForumPost, ForumComment, ForumLike, ForumCategory,
    ForumPostCategory, ForumResource
)
from app.utils.helpers import save_uploaded_file
import json
import os
from flask import current_app

forum_bp = Blueprint('forum', __name__, url_prefix='/api/v1/forum')


# ============================================
# Forum Posts
# ============================================

@forum_bp.route('/posts', methods=['GET'])
@jwt_required()
def get_posts():
    """Get forum posts with filtering and pagination"""
    current_user_id = int(get_jwt_identity())
    user = User.query.get(current_user_id)
    
    if not user or user.role not in ['worker', 'admin']:
        return jsonify({'code': 403, 'message': 'Access denied'}), 403
    
    page = request.args.get('page', 1, type=int)
    page_size = request.args.get('page_size', 20, type=int)
    post_type = request.args.get('post_type')
    status = request.args.get('status')
    category_id = request.args.get('category_id')
    keyword = request.args.get('keyword')
    tag = request.args.get('tag')
    author_id = request.args.get('author_id')
    
    query = ForumPost.query
    
    # Filter by status - admins can filter, workers only see published
    if user.role == 'admin':
        if status:
            query = query.filter(ForumPost.status == status)
        else:
            query = query.filter(ForumPost.status != 'deleted')
    else:
        query = query.filter(ForumPost.status == 'published')
    
    # Filter by post type
    if post_type:
        query = query.filter_by(post_type=post_type)
    
    # Filter by keyword
    if keyword:
        query = query.filter(
            db.or_(
                ForumPost.title.like(f'%{keyword}%'),
                ForumPost.content.like(f'%{keyword}%')
            )
        )
    
    # Filter by tag
    if tag:
        query = query.filter(ForumPost.tags.like(f'%"{tag}"%'))
    
    # Filter by author
    if author_id:
        query = query.filter_by(author_id=int(author_id))
    
    # Order by pinned posts first, then creation time
    query = query.order_by(ForumPost.is_pinned.desc(), ForumPost.created_at.desc())
    
    pagination = query.paginate(page=page, per_page=page_size, error_out=False)
    
    posts = []
    for post in pagination.items:
        post_dict = post.to_dict()
        # Check if current user liked this post
        like = ForumLike.query.filter_by(user_id=current_user_id, post_id=post.id).first()
        post_dict['is_liked'] = like is not None
        posts.append(post_dict)
    
    return jsonify({
        'code': 200,
        'data': {
            'posts': posts,
            'total': pagination.total,
            'page': page,
            'page_size': page_size,
            'pages': pagination.pages
        }
    })


@forum_bp.route('/posts/<int:post_id>', methods=['GET'])
@jwt_required()
def get_post_detail(post_id):
    """Get post detail with comments"""
    current_user_id = int(get_jwt_identity())
    user = User.query.get(current_user_id)
    
    post = ForumPost.query.get(post_id)
    if not post:
        return jsonify({'code': 404, 'message': 'Post not found'}), 404
    
    # Increment view count
    post.views_count += 1
    db.session.commit()
    
    post_dict = post.to_dict()
    like = ForumLike.query.filter_by(user_id=current_user_id, post_id=post.id).first()
    post_dict['is_liked'] = like is not None
    
    # Get comments
    comments = ForumComment.query.filter_by(post_id=post_id, parent_id=None)\
        .order_by(ForumComment.created_at.desc()).all()
    
    comments_list = []
    for comment in comments:
        comment_dict = comment.to_dict()
        comment_like = ForumLike.query.filter_by(user_id=current_user_id, comment_id=comment.id).first()
        comment_dict['is_liked'] = comment_like is not None
        
        # Get replies
        replies = ForumComment.query.filter_by(post_id=post_id, parent_id=comment.id)\
            .order_by(ForumComment.created_at.asc()).all()
        comment_dict['replies'] = [r.to_dict() for r in replies]
        
        comments_list.append(comment_dict)
    
    post_dict['comments'] = comments_list
    
    return jsonify({
        'code': 200,
        'data': post_dict
    })


@forum_bp.route('/posts', methods=['POST'])
@jwt_required()
def create_post():
    """Create a new forum post"""
    current_user_id = int(get_jwt_identity())
    user = User.query.get(current_user_id)
    
    if not user or user.role != 'worker':
        return jsonify({'code': 403, 'message': 'Only workers can post'}), 403
    
    data = request.json
    
    # Generate post number
    post_number = f"FP{datetime.now().strftime('%Y%m%d%H%M%S')}{current_user_id:04d}"
    
    # Handle images
    images = data.get('images', [])
    images_json = json.dumps(images) if images else None
    
    # Handle tags
    tags = data.get('tags', [])
    tags_json = json.dumps(tags) if tags else None
    
    post = ForumPost(
        post_number=post_number,
        author_id=current_user_id,
        title=data['title'],
        content=data['content'],
        post_type=data.get('post_type', 'share'),
        images=images_json,
        tags=tags_json
    )
    
    db.session.add(post)
    db.session.flush()  # Get the post ID
    
    # Handle category associations
    category_ids = data.get('category_ids', [])
    for cat_id in category_ids:
        post_cat = ForumPostCategory(post_id=post.id, category_id=cat_id)
        db.session.add(post_cat)
        
        # Update category post count
        category = ForumCategory.query.get(cat_id)
        if category:
            category.posts_count += 1
    
    db.session.commit()
    
    return jsonify({
        'code': 200,
        'message': 'Post created successfully',
        'data': post.to_dict()
    }), 201


@forum_bp.route('/posts/<int:post_id>', methods=['PUT'])
@jwt_required()
def update_post(post_id):
    """Update a forum post"""
    current_user_id = int(get_jwt_identity())
    user = User.query.get(current_user_id)
    
    post = ForumPost.query.get(post_id)
    if not post:
        return jsonify({'code': 404, 'message': 'Post not found'}), 404
    
    if post.author_id != current_user_id and user.role != 'admin':
        return jsonify({'code': 403, 'message': 'Permission denied'}), 403
    
    data = request.json
    
    if 'title' in data:
        post.title = data['title']
    if 'content' in data:
        post.content = data['content']
    if 'post_type' in data:
        post.post_type = data['post_type']
    if 'images' in data:
        post.images = json.dumps(data['images']) if data['images'] else None
    if 'tags' in data:
        post.tags = json.dumps(data['tags']) if data['tags'] else None
    if user.role == 'admin':
        if 'is_pinned' in data:
            post.is_pinned = data['is_pinned']
        if 'is_essence' in data:
            post.is_essence = data['is_essence']
    
    post.updated_at = datetime.utcnow()
    db.session.commit()
    
    return jsonify({
        'code': 200,
        'message': 'Post updated successfully',
        'data': post.to_dict()
    })


@forum_bp.route('/posts/<int:post_id>', methods=['DELETE'])
@jwt_required()
def delete_post(post_id):
    """Delete a forum post (soft delete)"""
    current_user_id = int(get_jwt_identity())
    user = User.query.get(current_user_id)
    
    post = ForumPost.query.get(post_id)
    if not post:
        return jsonify({'code': 404, 'message': 'Post not found'}), 404
    
    if post.author_id != current_user_id and user.role != 'admin':
        return jsonify({'code': 403, 'message': 'Permission denied'}), 403
    
    # Soft delete
    post.status = 'deleted'
    db.session.commit()
    
    return jsonify({
        'code': 200,
        'message': 'Post deleted successfully'
    })


# ============================================
# Forum Comments
# ============================================

@forum_bp.route('/posts/<int:post_id>/comments', methods=['POST'])
@jwt_required()
def create_comment(post_id):
    """Create a comment on a post"""
    current_user_id = int(get_jwt_identity())
    user = User.query.get(current_user_id)
    
    post = ForumPost.query.get(post_id)
    if not post:
        return jsonify({'code': 404, 'message': 'Post not found'}), 404
    
    data = request.json
    
    comment = ForumComment(
        post_id=post_id,
        user_id=current_user_id,
        parent_id=data.get('parent_id'),
        content=data['content'],
        images=json.dumps(data['images']) if data.get('images') else None
    )
    
    db.session.add(comment)
    
    # Update post comment count
    post.comments_count += 1
    
    db.session.commit()
    
    return jsonify({
        'code': 200,
        'message': 'Comment created successfully',
        'data': comment.to_dict()
    }), 201


@forum_bp.route('/comments/<int:comment_id>', methods=['DELETE'])
@jwt_required()
def delete_comment(comment_id):
    """Delete a comment"""
    current_user_id = int(get_jwt_identity())
    user = User.query.get(current_user_id)
    
    comment = ForumComment.query.get(comment_id)
    if not comment:
        return jsonify({'code': 404, 'message': 'Comment not found'}), 404
    
    if comment.user_id != current_user_id and user.role != 'admin':
        return jsonify({'code': 403, 'message': 'Permission denied'}), 403
    
    # Update post comment count
    post = ForumPost.query.get(comment.post_id)
    if post:
        post.comments_count = max(0, post.comments_count - 1)
    
    db.session.delete(comment)
    db.session.commit()
    
    return jsonify({
        'code': 200,
        'message': 'Comment deleted successfully'
    })


# ============================================
# Forum Likes
# ============================================

@forum_bp.route('/likes', methods=['POST'])
@jwt_required()
def toggle_like():
    """Toggle like/unlike for post or comment"""
    current_user_id = int(get_jwt_identity())
    user = User.query.get(current_user_id)
    
    data = request.json
    post_id = data.get('post_id')
    comment_id = data.get('comment_id')
    
    # Check if already liked
    if post_id:
        existing_like = ForumLike.query.filter_by(user_id=current_user_id, post_id=post_id).first()
        if existing_like:
            # Unlike
            db.session.delete(existing_like)
            
            # Update post like count
            post = ForumPost.query.get(post_id)
            if post:
                post.likes_count = max(0, post.likes_count - 1)
            
            db.session.commit()
            
            return jsonify({
                'code': 200,
                'message': 'Unliked',
                'data': {'is_liked': False}
            })
        else:
            # Like
            like = ForumLike(user_id=current_user_id, post_id=post_id)
            db.session.add(like)
            
            # Update post like count
            post = ForumPost.query.get(post_id)
            if post:
                post.likes_count += 1
            
            db.session.commit()
            
            return jsonify({
                'code': 200,
                'message': 'Liked',
                'data': {'is_liked': True}
            })
    
    elif comment_id:
        existing_like = ForumLike.query.filter_by(user_id=current_user_id, comment_id=comment_id).first()
        if existing_like:
            # Unlike
            db.session.delete(existing_like)
            
            # Update comment like count
            comment = ForumComment.query.get(comment_id)
            if comment:
                comment.likes_count = max(0, comment.likes_count - 1)
            
            db.session.commit()
            
            return jsonify({
                'code': 200,
                'message': 'Unliked',
                'data': {'is_liked': False}
            })
        else:
            # Like
            like = ForumLike(user_id=current_user_id, comment_id=comment_id)
            db.session.add(like)
            
            # Update comment like count
            comment = ForumComment.query.get(comment_id)
            if comment:
                comment.likes_count += 1
            
            db.session.commit()
            
            return jsonify({
                'code': 200,
                'message': 'Liked',
                'data': {'is_liked': True}
            })
    
    return jsonify({'code': 400, 'message': 'Invalid request'}), 400


# ============================================
# Forum Categories
# ============================================

@forum_bp.route('/categories', methods=['GET'])
@jwt_required()
def get_categories():
    """Get all forum categories"""
    current_user_id = int(get_jwt_identity())
    user = User.query.get(current_user_id)
    
    if not user or user.role != 'worker':
        return jsonify({'code': 403, 'message': 'Only workers can access this'}), 403
    
    categories = ForumCategory.query.order_by(ForumCategory.sort_order.asc()).all()
    
    return jsonify({
        'code': 200,
        'data': [cat.to_dict() for cat in categories]
    })


@forum_bp.route('/categories', methods=['POST'])
@jwt_required()
def create_category():
    """Create a forum category (admin only)"""
    current_user_id = int(get_jwt_identity())
    user = User.query.get(current_user_id)
    
    if not user or user.role != 'admin':
        return jsonify({'code': 403, 'message': 'Admin access required'}), 403
    
    data = request.json
    
    if ForumCategory.query.filter_by(name=data['name']).first():
        return jsonify({'code': 400, 'message': 'Category already exists'}), 400
    
    category = ForumCategory(
        name=data['name'],
        description=data.get('description', ''),
        icon=data.get('icon', ''),
        sort_order=data.get('sort_order', 0)
    )
    
    db.session.add(category)
    db.session.commit()
    
    return jsonify({
        'code': 200,
        'message': 'Category created successfully',
        'data': category.to_dict()
    }), 201


# ============================================
# Forum Resources
# ============================================

@forum_bp.route('/resources', methods=['GET'])
@jwt_required()
def get_resources():
    """Get technical resources"""
    current_user_id = int(get_jwt_identity())
    user = User.query.get(current_user_id)
    
    if not user or user.role not in ['worker', 'admin']:
        return jsonify({'code': 403, 'message': 'Access denied'}), 403
    
    page = request.args.get('page', 1, type=int)
    page_size = request.args.get('page_size', 20, type=int)
    file_type = request.args.get('file_type')
    keyword = request.args.get('keyword')
    status = request.args.get('status')
    
    query = ForumResource.query
    
    # Filter by status - admins can filter, workers only see active
    if user.role == 'admin':
        if status:
            query = query.filter(ForumResource.status == status)
        else:
            query = query.filter(ForumResource.status != 'deleted')
    else:
        query = query.filter_by(status='active')
    
    if file_type:
        query = query.filter_by(file_type=file_type)
    
    if keyword:
        query = query.filter(ForumResource.title.like(f'%{keyword}%'))
    
    query = query.order_by(ForumResource.created_at.desc())
    
    pagination = query.paginate(page=page, per_page=page_size, error_out=False)
    
    return jsonify({
        'code': 200,
        'data': {
            'resources': [r.to_dict() for r in pagination.items],
            'total': pagination.total,
            'page': page,
            'page_size': page_size,
            'pages': pagination.pages
        }
    })


@forum_bp.route('/resources', methods=['POST'])
@jwt_required()
def upload_resource():
    """Upload a technical resource"""
    current_user_id = int(get_jwt_identity())
    user = User.query.get(current_user_id)
    
    if not user or user.role != 'worker':
        return jsonify({'code': 403, 'message': 'Only workers can upload'}), 403
    
    if 'file' not in request.files:
        return jsonify({'code': 400, 'message': 'No file uploaded'}), 400
    
    file = request.files['file']
    
    if not file or file.filename == '':
        return jsonify({'code': 400, 'message': 'No file selected'}), 400
    
    # Validate file extension for forum resources
    allowed_extensions = {'pdf', 'doc', 'docx', 'xls', 'xlsx', 'ppt', 'pptx', 
                         'jpg', 'jpeg', 'png', 'gif', 'bmp', 'webp',
                         'mp4', 'avi', 'mov', 'wmv', 'flv',
                         'zip', 'rar', '7z'}
    
    if '.' not in file.filename:
        return jsonify({'code': 400, 'message': 'Invalid file format'}), 400
    
    ext = file.filename.rsplit('.', 1)[1].lower()
    if ext not in allowed_extensions:
        return jsonify({'code': 400, 'message': f'File type .{ext} not allowed'}), 400
    
    title = request.form.get('title', file.filename)
    description = request.form.get('description', '')
    tags = request.form.get('tags', '')
    
    # Save file with custom logic to bypass default allowed_file check
    from werkzeug.utils import secure_filename
    import time
    
    filename = secure_filename(file.filename)
    timestamp = int(time.time())
    name, file_ext = os.path.splitext(filename)
    filename = f"{name}_{timestamp}{file_ext}"
    
    # Create directory if not exists
    upload_folder = os.path.join(current_app.config['UPLOAD_FOLDER'], 'forum_resources')
    try:
        os.makedirs(upload_folder, exist_ok=True)
        
        filepath = os.path.join(upload_folder, filename)
        file.save(filepath)
        
        # Return relative path
        file_path = os.path.join('forum_resources', filename)
    except Exception as e:
        print(f'File save error: {e}')
        return jsonify({'code': 500, 'message': f'Failed to save file: {str(e)}'}), 500
    
    if not file_path:
        return jsonify({'code': 500, 'message': 'Failed to save file'}), 500
    
    # Create resource record - use file extension instead of MIME type
    resource = ForumResource(
        title=title,
        description=description,
        file_name=file.filename,
        file_path=file_path,
        file_type=ext,  # Use extension instead of MIME type
        file_size=file.content_length or 0,
        uploader_id=current_user_id,
        tags=json.dumps([t.strip() for t in tags.split(',')]) if tags else None
    )
    
    db.session.add(resource)
    db.session.commit()
    
    return jsonify({
        'code': 200,
        'message': 'Resource uploaded successfully',
        'data': resource.to_dict()
    }), 201


@forum_bp.route('/resources/<int:resource_id>/download', methods=['POST'])
@jwt_required()
def download_resource(resource_id):
    """Download a resource (increment download count)"""
    current_user_id = int(get_jwt_identity())
    
    resource = ForumResource.query.get(resource_id)
    if not resource or resource.status != 'active':
        return jsonify({'code': 404, 'message': 'Resource not found'}), 404
    
    # Increment download count
    resource.download_count += 1
    db.session.commit()
    
    # Return full URL path with /uploads/ prefix
    download_url = f"/uploads/{resource.file_path}"
    
    return jsonify({
        'code': 200,
        'message': 'Download count updated',
        'data': {'download_url': download_url}
    })


@forum_bp.route('/resources/<int:resource_id>', methods=['PUT'])
@jwt_required()
def update_resource(resource_id):
    """Update a resource (admin only)"""
    current_user_id = int(get_jwt_identity())
    user = User.query.get(current_user_id)
    
    if not user or user.role != 'admin':
        return jsonify({'code': 403, 'message': 'Admin access required'}), 403
    
    resource = ForumResource.query.get(resource_id)
    if not resource:
        return jsonify({'code': 404, 'message': 'Resource not found'}), 404
    
    data = request.json
    
    if 'title' in data:
        resource.title = data['title']
    if 'description' in data:
        resource.description = data['description']
    if 'status' in data:
        resource.status = data['status']
    
    db.session.commit()
    
    return jsonify({
        'code': 200,
        'message': 'Resource updated successfully',
        'data': resource.to_dict()
    })


@forum_bp.route('/resources/<int:resource_id>', methods=['DELETE'])
@jwt_required()
def delete_resource(resource_id):
    """Delete a resource (admin only)"""
    current_user_id = int(get_jwt_identity())
    user = User.query.get(current_user_id)
    
    if not user or user.role != 'admin':
        return jsonify({'code': 403, 'message': 'Admin access required'}), 403
    
    resource = ForumResource.query.get(resource_id)
    if not resource:
        return jsonify({'code': 404, 'message': 'Resource not found'}), 404
    
    # Delete file from filesystem
    if resource.file_path:
        try:
            full_path = os.path.join(current_app.config['UPLOAD_FOLDER'], resource.file_path)
            if os.path.exists(full_path):
                os.remove(full_path)
        except Exception as e:
            print(f'Failed to delete file: {e}')
    
    db.session.delete(resource)
    db.session.commit()
    
    return jsonify({
        'code': 200,
        'message': 'Resource deleted successfully'
    })
