import openai
from flask import current_app
from app.extensions import db
from app.models.support import ChatSession, ChatMessage

class ChatService:
    """Chat assistant service using Alibaba Cloud Qwen API"""
    
    def __init__(self):
        # Use Alibaba Cloud DashScope API
        self.client = openai.OpenAI(
            base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
            api_key=REDACTED
        )
        self.model = "qwen-plus"
    
    def get_system_prompt(self, user_role='student'):
        """Generate system prompt based on user role"""
        prompts = {
            'student': """你是校园维修系统的智能操作助手。你的职责是帮助用户通过对话完成系统操作。

【核心功能】
1. 查询个人数据（工单、个人信息、通知）
2. 提交维修申请
3. 取消工单
4. 评价服务
5. 修改个人信息

【回答规则】
- 只回答与校园维修系统相关的问题
- 如果用户问的是系统功能，直接帮助操作或查询
- 如果用户问的是其他问题，简短回答后引导回系统功能
- 不要提供无关的建议或提示
- 保持简洁、专业、直接

【提交工单流程】
当用户想要提交工单时，按顺序收集以下信息：
1. 报修标题（简要描述问题）
2. 详细描述（故障情况、发生时间等）
3. 报修位置（具体地点）
4. 紧急程度（一般/较急/紧急）
5. 报修类别（水电/网络/家具/空调/其他）
6. 现场照片（可选，最多5张，提供图片URL或路径）

每步只问一个问题，等待用户回答后再问下一个。
收集完所有信息后，调用系统接口提交工单。

请用中文回答。""",
            
            'worker': """你是校园维修系统的智能操作助手，专门协助维修工人。

【核心功能】
1. 查询个人工单和数据
2. 查看可接工单
3. 接单/处理工单
4. 更新工单状态
5. 修改个人信息

【回答规则】
- 只回答与维修工作相关的问题
- 直接帮助操作或查询
- 保持简洁、专业
- 不提供无关建议

请用中文回答。""",
            
            'admin': """你是校园维修系统的智能操作助手，专门协助管理员。

【核心功能】
1. 查询系统统计数据
2. 管理工单（派单、调整优先级）
3. 管理人员和分类
4. 查看操作日志

【回答规则】
- 只回答与系统管理相关的问题
- 直接帮助操作或查询
- 保持简洁、高效
- 不提供无关建议

请用中文回答。"""
        }
        
        return prompts.get(user_role, prompts['student'])
    
    def create_session(self, user_id):
        """Create a new chat session"""
        import uuid
        session_token = str(uuid.uuid4())
        
        session = ChatSession(
            user_id=user_id,
            session_token=session_token
        )
        db.session.add(session)
        db.session.commit()
        
        return session
    
    def send_message(self, session_id, user_message, user_role='student'):
        """
        Send message to chat assistant and get response
        
        Args:
            session_id: Chat session token (string)
            user_message: User's message
            user_role: User role (student/worker/admin)
            
        Returns:
            dict: Response with assistant reply and token usage
        """
        try:
            # Get session by session_token (not by id)
            print(f"[CHAT DEBUG] Looking up session with token: {session_id}")
            session = ChatSession.query.filter_by(session_token=session_id).first()
            
            if not session:
                print(f"[CHAT ERROR] Session not found for token: {session_id}")
                # List all sessions for this user to help debug
                all_sessions = ChatSession.query.all()
                print(f"[CHAT DEBUG] All sessions in DB: {[(s.id, s.session_token, s.user_id) for s in all_sessions]}")
                return {'error': 'Session not found'}
            
            # Check if this is a personal data query or task
            from app.services.data_query_service import DataQueryService
            from app.services.task_executor import TaskExecutor
            
            query_service = DataQueryService()
            task_executor = TaskExecutor()
            
            # First, check if it's a task (multi-turn conversation)
            task_response, should_use_ai = task_executor.handle_message(
                session_id, user_message, session.user_id, user_role
            )
            
            if task_response and not should_use_ai:
                # Task handler provided response, don't use AI
                print("[CHAT] Task executor handled the message")
                
                # Save messages
                user_msg = ChatMessage(
                    session_id=session.id,
                    role='user',
                    content=user_message
                )
                db.session.add(user_msg)
                
                assistant_msg = ChatMessage(
                    session_id=session.id,
                    role='assistant',
                    content=task_response,
                    tokens_used=0
                )
                db.session.add(assistant_msg)
                db.session.commit()
                
                return {
                    'reply': task_response,
                    'tokens_used': 0
                }
            
            # Check if it's a simple data query
            if query_service.is_personal_data_query(user_message):
                print("[CHAT] Detected personal data query")
                result = query_service.execute_personal_query(user_message, session.user_id, user_role)
                
                if result:
                    # Save user message
                    user_msg = ChatMessage(
                        session_id=session.id,
                        role='user',
                        content=user_message
                    )
                    db.session.add(user_msg)
                    
                    # Save assistant response
                    assistant_msg = ChatMessage(
                        session_id=session.id,
                        role='assistant',
                        content=result,
                        tokens_used=0
                    )
                    db.session.add(assistant_msg)
                    db.session.commit()
                    
                    return {
                        'reply': result,
                        'tokens_used': 0
                    }
            
            # Save user message
            user_msg = ChatMessage(
                session_id=session.id,
                role='user',
                content=user_message
            )
            db.session.add(user_msg)
            
            # Get conversation history (last 10 messages)
            messages = ChatMessage.query.filter_by(session_id=session.id)\
                .order_by(ChatMessage.created_at.desc())\
                .limit(10)\
                .all()
            
            # Build message list for API (reverse to chronological order)
            message_history = []
            for msg in reversed(messages):
                message_history.append({
                    'role': msg.role,
                    'content': msg.content
                })
            
            # Add system prompt
            system_prompt = self.get_system_prompt(user_role)
            full_messages = [{'role': 'system', 'content': system_prompt}] + message_history
            
            # Call DeepSeek API
            response = self.client.chat.completions.create(
                model=self.model,
                messages=full_messages,
                temperature=0.7,
                max_tokens=1000
            )
            
            assistant_reply = response.choices[0].message.content
            tokens_used = response.usage.total_tokens if response.usage else 0
            
            # Save assistant message
            assistant_msg = ChatMessage(
                session_id=session.id,
                role='assistant',
                content=assistant_reply,
                tokens_used=tokens_used
            )
            db.session.add(assistant_msg)
            db.session.commit()
            
            return {
                'reply': assistant_reply,
                'tokens_used': tokens_used
            }
            
        except Exception as e:
            db.session.rollback()
            import traceback
            print(f"[CHAT ERROR] {str(e)}")
            print(traceback.format_exc())
            
            # If API fails (e.g., insufficient balance), return a mock response for testing
            error_msg = str(e)
            if '402' in error_msg or 'Insufficient Balance' in error_msg:
                print("[CHAT] API balance insufficient, using mock response for testing")
                mock_reply = self._get_mock_response(user_message, user_role)
                
                # Save mock assistant message
                assistant_msg = ChatMessage(
                    session_id=session.id,
                    role='assistant',
                    content=mock_reply,
                    tokens_used=0
                )
                db.session.add(assistant_msg)
                db.session.commit()
                
                return {
                    'reply': mock_reply,
                    'tokens_used': 0
                }
            
            return {'error': f'API call failed: {str(e)}'}
    
    def _get_mock_response(self, user_message, user_role):
        """Generate mock response when API is unavailable"""
        message_lower = user_message.lower()
        
        # Common questions and responses
        if '报修' in user_message or '申请' in user_message:
            return """提交报修申请的步骤：

1. 点击左侧菜单的“提交维修申请”
2. 选择报修类别（如水电、网络、家具等）
3. 填写报修标题和详细描述
4. 选择紧急程度（一般/较急/紧急）
5. 填写具体位置（如：东区宿舍3号楼502室）
6. 上传现场照片（可选，最多5张）
7. 点击“提交报修”按钮

提交后，系统会自动分类并分配给相应的维修工人。您可以在“我的维修申请”中查看工单状态。"""
        
        elif '状态' in user_message or '查询' in user_message:
            return """查看工单状态的方法：

1. 点击左侧菜单的“我的维修申请”
2. 在列表中可以看到所有工单及其状态
3. 工单状态包括：
   - 待处理：已提交，等待分配
   - 已分配：已分配给维修工人
   - 处理中：工人正在处理
   - 已完成：维修完成
   - 已取消：您取消了工单

您也可以点击“查看详情”查看更详细的信息。"""
        
        elif '取消' in user_message:
            return """取消工单的方法：

只有在“待处理”状态的工单可以取消。

1. 进入“我的维修申请”页面
2. 找到要取消的工单
3. 点击“取消”按钮
4. 确认取消操作

注意：一旦工单被分配或开始处理，就无法取消。如有需要，请联系管理员。"""
        
        elif '评价' in user_message or '评分' in user_message:
            return """评价维修服务的方法：

当工单状态为“已完成”时，您可以对服务进行评价：

1. 进入“我的维修申请”页面
2. 找到已完成的工单
3. 点击“查看详情”
4. 点击“评价服务”按钮
5. 给出评分（1-5星）
6. 填写评价内容（可选）
7. 提交评价

您的评价将帮助改进服务质量。"""
        
        elif '多久' in user_message or '时间' in user_message:
            return """维修响应时间说明：

- 紧急工单：通常在2小时内响应
- 较急工单：通常在4小时内响应
- 一般工单：通常在24小时内响应

实际响应时间会根据工单数量、维修工人的工作负荷以及故障类型而有所不同。您可以在工单详情中查看具体的时间节点。"""
        
        else:
            return f"""您好！我是校园维修系统智能助手。

您问的问题是：“{user_message}”

目前AI API余额不足，我暂时无法提供详细的智能回答。但您可以尝试询问以下问题：

• 如何提交报修申请？
• 如何查看我的工单状态？
• 报修后多久会有人处理？
• 如何取消已提交的工单？
• 维修完成后如何评价？

如需更多帮助，请联系系统管理员。"""
    
    def get_session_history(self, session_id, page=1, page_size=20):
        """Get chat history with pagination - returns messages in reverse chronological order (newest first)"""
        # Query messages in DESC order (newest first)
        query = ChatMessage.query.filter_by(session_id=session_id)\
            .order_by(ChatMessage.created_at.desc())
        
        pagination = query.paginate(page=page, per_page=page_size, error_out=False)
        
        # Return as-is (newest to oldest)
        return {
            'data': [msg.to_dict() for msg in pagination.items],
            'total': pagination.total,
            'page': page,
            'page_size': page_size,
            'pages': pagination.pages
        }
