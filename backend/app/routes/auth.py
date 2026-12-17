from flask import Blueprint, request, jsonify
from flask_jwt_extended import create_access_token, jwt_required, get_jwt_identity
from app.extensions import db
from app.models.user import User, StudentProfile, WorkerProfile
from app.utils.decorators import role_required

auth_bp = Blueprint('auth', __name__, url_prefix='/api/v1/auth')

@auth_bp.route('/register', methods=['POST'])
def register():
    """User registration endpoint"""
    data = request.get_json()
    
    # Validate required fields
    required_fields = ['username', 'password', 'email', 'phone', 'role']
    for field in required_fields:
        if field not in data:
            return jsonify({'code': 400, 'message': f'Missing field: {field}'}), 400
    
    # Check if username/email/phone already exists
    if User.query.filter_by(username=data['username']).first():
        return jsonify({'code': 400, 'message': 'Username already exists'}), 400
    
    if User.query.filter_by(email=data['email']).first():
        return jsonify({'code': 400, 'message': 'Email already exists'}), 400
    
    if User.query.filter_by(phone=data['phone']).first():
        return jsonify({'code': 400, 'message': 'Phone number already exists'}), 400
    
    # Create user
    user = User(
        username=data['username'],
        email=data['email'],
        phone=data['phone'],
        role=data['role']
    )
    user.set_password(data['password'])
    
    db.session.add(user)
    db.session.flush()  # Get user ID
    
    # Create profile based on role
    if data['role'] == 'student':
        profile = StudentProfile(
            user_id=user.id,
            student_number=data.get('student_number', ''),
            college=data.get('college', ''),
            major=data.get('major', ''),
            dormitory_building=data.get('dormitory_building', ''),
            dormitory_room=data.get('dormitory_room', '')
        )
        db.session.add(profile)
    
    elif data['role'] == 'worker':
        profile = WorkerProfile(
            user_id=user.id,
            worker_number=data.get('worker_number', ''),
            specialty=data.get('specialty', 'general'),
            work_area=data.get('work_area', '')
        )
        db.session.add(profile)
    
    db.session.commit()
    
    return jsonify({
        'code': 200,
        'message': 'Registration successful',
        'data': user.to_dict()
    }), 201


@auth_bp.route('/login', methods=['POST'])
def login():
    """User login endpoint"""
    data = request.get_json()
    
    if not data.get('username') or not data.get('password'):
        return jsonify({'code': 400, 'message': 'Username and password are required'}), 400
    
    user = User.query.filter_by(username=data['username']).first()
    
    if not user or not user.check_password(data['password']):
        return jsonify({'code': 401, 'message': 'Invalid username or password'}), 401
    
    if user.status != 'active':
        return jsonify({'code': 403, 'message': 'Account is not active'}), 403
    
    # Create access token - JWT identity MUST be a string
    access_token = create_access_token(identity=str(user.id))
    
    print(f"DEBUG: Login successful for user {user.username}, ID: {user.id}")
    print(f"DEBUG: Token created with identity: '{str(user.id)}' (type: {type(str(user.id))})")
    
    return jsonify({
        'code': 200,
        'message': 'Login successful',
        'data': {
            'token': access_token,
            'user': user.to_dict()
        }
    })


@auth_bp.route('/logout', methods=['POST'])
@jwt_required()
def logout():
    """User logout endpoint"""
    # In a production system, you might want to blacklist the token
    return jsonify({'code': 200, 'message': 'Logout successful'})


@auth_bp.route('/profile', methods=['GET'])
@jwt_required()
def get_profile():
    """Get current user profile"""
    current_user_id = int(get_jwt_identity())  # Convert from string to int
    user = User.query.get(current_user_id)
    
    if not user:
        return jsonify({'code': 404, 'message': 'User not found'}), 404
    
    profile_data = user.to_dict()
    
    # Add role-specific profile
    if user.role == 'student' and user.student_profile:
        profile_data['profile'] = user.student_profile.to_dict()
    elif user.role == 'worker' and user.worker_profile:
        profile_data['profile'] = user.worker_profile.to_dict()
    
    return jsonify({
        'code': 200,
        'data': profile_data
    })


@auth_bp.route('/profile', methods=['PUT'])
@jwt_required()
def update_profile():
    """Update user profile"""
    current_user_id = int(get_jwt_identity())  # Convert from string to int
    user = User.query.get(current_user_id)
    
    if not user:
        return jsonify({'code': 404, 'message': 'User not found'}), 404
    
    data = request.get_json()
    
    # Update basic info
    if 'email' in data:
        user.email = data['email']
    if 'phone' in data:
        user.phone = data['phone']
    if 'avatar' in data:
        user.avatar = data['avatar']
    
    # Update role-specific profile
    if user.role == 'student' and user.student_profile:
        profile_data = data.get('profile', {})
        if 'college' in profile_data:
            user.student_profile.college = profile_data['college']
        if 'major' in profile_data:
            user.student_profile.major = profile_data['major']
        if 'dormitory_building' in profile_data:
            user.student_profile.dormitory_building = profile_data['dormitory_building']
        if 'dormitory_room' in profile_data:
            user.student_profile.dormitory_room = profile_data['dormitory_room']
    
    elif user.role == 'worker' and user.worker_profile:
        profile_data = data.get('profile', {})
        if 'specialty' in profile_data:
            user.worker_profile.specialty = profile_data['specialty']
        if 'work_area' in profile_data:
            user.worker_profile.work_area = profile_data['work_area']
    
    db.session.commit()
    
    return jsonify({
        'code': 200,
        'message': 'Profile updated successfully',
        'data': user.to_dict()
    })


@auth_bp.route('/change-password', methods=['POST'])
@jwt_required()
def change_password():
    """Change user password"""
    current_user_id = int(get_jwt_identity())  # Convert from string to int
    user = User.query.get(current_user_id)
    
    if not user:
        return jsonify({'code': 404, 'message': 'User not found'}), 404
    
    data = request.get_json()
    
    if not user.check_password(data.get('old_password', '')):
        return jsonify({'code': 400, 'message': 'Current password is incorrect'}), 400
    
    new_password = data.get('new_password', '')
    if len(new_password) < 6:
        return jsonify({'code': 400, 'message': 'Password must be at least 6 characters'}), 400
    
    user.set_password(new_password)
    db.session.commit()
    
    return jsonify({'code': 200, 'message': 'Password changed successfully'})


@auth_bp.route('/test', methods=['GET'])
def test_endpoint():
    """Test endpoint for debugging - no auth required"""
    return jsonify({
        'code': 200,
        'message': 'Backend is running!',
        'data': {
            'timestamp': 'test'
        }
    })
