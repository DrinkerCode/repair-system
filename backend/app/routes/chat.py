from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.models.user import User
from app.services.chat_service import ChatService

chat_bp = Blueprint('chat', __name__, url_prefix='/api/v1/chat')

@chat_bp.route('/sessions', methods=['POST'])
@jwt_required()
def create_session():
    """Create a new chat session"""
    current_user_id = int(get_jwt_identity())
    
    chat_service = ChatService()
    session = chat_service.create_session(current_user_id)
    
    return jsonify({
        'code': 201,
        'data': session.to_dict()
    }), 201


@chat_bp.route('/send', methods=['POST'])
@jwt_required()
def send_message():
    """Send message to chat assistant"""
    current_user_id = int(get_jwt_identity())
    user = User.query.get(current_user_id)
    
    data = request.get_json()
    
    session_id = data.get('session_id')
    message = data.get('message')
    
    print(f"[DEBUG] Received session_id: {session_id}, type: {type(session_id)}")
    print(f"[DEBUG] Received message: {message}")
    
    if not session_id or not message:
        return jsonify({'code': 400, 'message': 'Session ID and message are required'}), 400
    
    chat_service = ChatService()
    result = chat_service.send_message(session_id, message, user.role)
    
    if 'error' in result:
        print(f"[DEBUG] Error from chat service: {result['error']}")
        return jsonify({'code': 500, 'message': result['error']}), 500
    
    return jsonify({
        'code': 200,
        'data': result
    })


@chat_bp.route('/history', methods=['GET'])
@jwt_required()
def get_history():
    """Get chat history"""
    current_user_id = int(get_jwt_identity())
    
    session_token = request.args.get('session_id')  # Frontend sends session_token
    page = request.args.get('page', 1, type=int)
    page_size = request.args.get('page_size', 20, type=int)
    
    if not session_token:
        return jsonify({'code': 400, 'message': 'Session ID is required'}), 400
    
    # Verify session belongs to user
    from app.models.support import ChatSession
    session = ChatSession.query.filter_by(session_token=session_token, user_id=current_user_id).first()
    
    if not session:
        return jsonify({'code': 404, 'message': 'Session not found'}), 404
    
    chat_service = ChatService()
    history = chat_service.get_session_history(session.id, page, page_size)  # Pass integer session.id
    
    return jsonify({
        'code': 200,
        'data': history
    })


@chat_bp.route('/sessions', methods=['GET'])
@jwt_required()
def get_sessions():
    """Get user's chat sessions"""
    current_user_id = int(get_jwt_identity())
    
    from app.models.support import ChatSession
    sessions = ChatSession.query.filter_by(user_id=current_user_id)\
        .order_by(ChatSession.updated_at.desc())\
        .limit(20)\
        .all()
    
    return jsonify({
        'code': 200,
        'data': [session.to_dict() for session in sessions]
    })
