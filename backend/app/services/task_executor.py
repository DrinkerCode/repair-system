"""
Task Execution Service
Handles multi-turn conversations and executes system operations
"""

from app.extensions import db
from app.models.user import User
from app.models.repair import RepairRequest, RepairCategory
from app.services.conversation_state import state_manager
from app.services.classification_service import ClassificationService
from datetime import datetime
import json

class TaskExecutor:
    """Executes tasks through multi-turn conversations"""
    
    def handle_message(self, session_id, user_message, user_id, user_role):
        """
        Handle a message that might be part of a task
        
        Returns:
            tuple: (response_text, should_continue_with_ai)
            - response_text: The response to send back
            - should_continue_with_ai: If False, don't send to AI API
        """
        
        # Check if there's an active task
        if state_manager.is_task_active(session_id):
            return self._continue_task(session_id, user_message, user_id, user_role)
        
        # Check if user wants to start a new task
        task_intent = self._detect_task_intent(user_message)
        if task_intent:
            return self._start_task(session_id, task_intent, user_id, user_role)
        
        # No task, let AI handle it
        return None, True
    
    def _detect_task_intent(self, message):
        """Detect if user wants to perform a task"""
        
        if any(word in message for word in ['提交', '新建', '创建', '我要报修', '申请维修']):
            return 'create_request'
        elif any(word in message for word in ['取消', '撤销']):
            return 'cancel_request'
        elif any(word in message for word in ['评价', '评分']):
            return 'rate_service'
        
        return None
    
    def _start_task(self, session_id, task_type, user_id, user_role):
        """Start a new task"""
        state_manager.create_state(session_id, task_type, user_id)
        
        if task_type == 'create_request':
            return "好的，我来帮您提交维修申请。\n\n请问您要报修什么问题？请简要描述（例如：宿舍空调不制冷）", False
        
        elif task_type == 'cancel_request':
            # Show pending requests
            requests = RepairRequest.query.filter_by(
                student_id=user_id,
                status='pending'
            ).all()
            
            if not requests:
                state_manager.clear_state(session_id)
                return "您目前没有待处理的工单可以取消。", False
            
            msg = "您有以下待处理的工单可以取消：\n\n"
            for i, req in enumerate(requests, 1):
                msg += f"{i}. {req.title}\n   工单号：{req.request_number}\n   位置：{req.location}\n\n"
            
            msg += "请告诉我您要取消哪个工单（可以说工单号或标题）。"
            return msg, False
        
        elif task_type == 'rate_service':
            # Show completed requests without rating
            from app.models.repair import WorkOrder
            completed = db.session.query(RepairRequest).join(WorkOrder).filter(
                RepairRequest.student_id == user_id,
                RepairRequest.status == 'completed',
                WorkOrder.rating == None
            ).all()
            
            if not completed:
                state_manager.clear_state(session_id)
                return "您目前没有需要评价的已完成工单。", False
            
            msg = "您有以下已完成但未评价的工单：\n\n"
            for i, req in enumerate(completed, 1):
                msg += f"{i}. {req.title}\n   工单号：{req.request_number}\n\n"
            
            msg += "请告诉我您要评价哪个工单。"
            return msg, False
        
        return None, True
    
    def _continue_task(self, session_id, user_message, user_id, user_role):
        """Continue an existing task"""
        state = state_manager.get_state(session_id)
        
        if state.task_type == 'create_request':
            return self._handle_create_request_flow(session_id, user_message, user_id)
        elif state.task_type == 'cancel_request':
            return self._handle_cancel_request_flow(session_id, user_message, user_id)
        elif state.task_type == 'rate_service':
            return self._handle_rate_service_flow(session_id, user_message, user_id)
        
        return None, True
    
    def _handle_create_request_flow(self, session_id, user_message, user_id):
        """Handle the create request workflow"""
        state = state_manager.get_state(session_id)
        step = state.current_step
        
        # Step 0: Title (already collected when starting)
        if step == 0:
            state_manager.update_state(session_id, 'title', user_message)
            state_manager.next_step(session_id)
            return "明白了。请详细描述一下故障情况，包括发生时间、具体现象等。", False
        
        # Step 1: Description
        elif step == 1:
            state_manager.update_state(session_id, 'description', user_message)
            state_manager.next_step(session_id)
            return "好的。请问故障位置在哪里？（例如：东区宿舍3号楼502室）", False
        
        # Step 2: Location
        elif step == 2:
            state_manager.update_state(session_id, 'location', user_message)
            state_manager.next_step(session_id)
            return "请选择紧急程度：\n1. 一般\n2. 较急\n3. 紧急\n\n请回复数字或文字。", False
        
        # Step 3: Urgency
        elif step == 3:
            urgency_map = {
                '1': 'low', '一般': 'low',
                '2': 'medium', '较急': 'medium',
                '3': 'high', '紧急': 'high'
            }
            urgency = urgency_map.get(user_message.strip(), 'medium')
            state_manager.update_state(session_id, 'urgency_level', urgency)
            state_manager.next_step(session_id)
            return "最后，请选择报修类别：\n1. 水电\n2. 网络\n3. 家具\n4. 空调\n5. 其他\n\n请回复数字或类别名称。", False
        
        # Step 4: Category
        elif step == 4:
            category_map = {
                '1': '水电', '水电': '水电',
                '2': '网络', '网络': '网络',
                '3': '家具', '家具': '家具',
                '4': '空调', '空调': '空调',
                '5': '其他', '其他': '其他'
            }
            category_name = category_map.get(user_message.strip(), '其他')
            state_manager.update_state(session_id, 'category_name', category_name)
            state_manager.next_step(session_id)
            return ("最后，是否要上传现场照片？（可选，最多5张）\n\n"
                    "您可以：\n"
                    "1. 直接回复“跳过”或“不上传”\n"
                    "2. 提供图片URL（多个用逗号分隔）\n\n"
                    "例如：http://example.com/photo1.jpg, http://example.com/photo2.jpg"), False
        
        # Step 5: Images -> Submit
        elif step == 5:
            images = None
            
            # Check if user wants to skip
            if user_message.strip() in ['跳过', '不上传', '无', '没有']:
                images = None
            else:
                # Parse image URLs
                urls = [url.strip() for url in user_message.split(',') if url.strip()]
                if urls:
                    import json
                    images = json.dumps(urls[:5], ensure_ascii=False)  # Limit to 5
            
            # Get category info
            category_name = state.collected_data.get('category_name', '其他')
            
            # Auto-classify to get category_id
            classifier = ClassificationService()
            title = state.collected_data.get('title', '')
            description = state.collected_data.get('description', '')
            category_id, _, confidence, _ = classifier.classify_request(title, description)
            
            if not category_id:
                # Try to find by name
                cat = RepairCategory.query.filter_by(category_name=category_name).first()
                if cat:
                    category_id = cat.id
                else:
                    state_manager.clear_state(session_id)
                    return "抱歉，无法确定报修类别，请重新提交。", False
            
            # Create the repair request
            try:
                timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
                request_number = f"RP{timestamp}{user_id:04d}"
                
                repair_request = RepairRequest(
                    request_number=request_number,
                    student_id=user_id,
                    category_id=category_id,
                    title=state.collected_data['title'],
                    description=state.collected_data['description'],
                    location=state.collected_data['location'],
                    urgency_level=state.collected_data.get('urgency_level', 'medium'),
                    status='pending',
                    images=images
                )
                
                db.session.add(repair_request)
                db.session.flush()
                
                # Save classification log
                classifier.save_classification_log(
                    repair_request.id,
                    category_name,
                    confidence or 0.5,
                    []
                )
                
                db.session.commit()
                
                # Clear state
                state_manager.clear_state(session_id)
                
                response = f"✅ 工单提交成功！\n\n工单号：**{request_number}**\n标题：{repair_request.title}\n状态：待处理\n\n系统已自动分类为「{category_name}」，并将尽快分配维修工人。您可以在「我的维修申请」中查看进度。"
                
                if images:
                    import json
                    img_list = json.loads(images)
                    response += f"\n\n已上传 {len(img_list)} 张照片。"
                
                return response, False
            
            except Exception as e:
                db.session.rollback()
                state_manager.clear_state(session_id)
                return f"抱歉，提交失败：{str(e)}", False
        
        return None, True
    
    def _handle_cancel_request_flow(self, session_id, user_message, user_id):
        """Handle cancel request workflow"""
        # Try to find the request by number or title
        request = None
        
        # Search by request number
        if 'RP' in user_message:
            request = RepairRequest.query.filter_by(
                request_number=user_message.strip(),
                student_id=user_id,
                status='pending'
            ).first()
        
        # Search by title (partial match)
        if not request:
            request = RepairRequest.query.filter(
                RepairRequest.student_id == user_id,
                RepairRequest.status == 'pending',
                RepairRequest.title.like(f'%{user_message}%')
            ).first()
        
        if not request:
            return "抱歉，没有找到对应的工单。请检查工单号或标题是否正确。", False
        
        # Cancel the request
        request.status = 'cancelled'
        db.session.commit()
        
        state_manager.clear_state(session_id)
        
        return f"✅ 工单已取消\n\n工单号：{request.request_number}\n标题：{request.title}", False
    
    def _handle_rate_service_flow(self, session_id, user_message, user_id):
        """Handle rate service workflow"""
        # Similar to cancel, find the request
        from app.models.repair import WorkOrder
        
        request = None
        if 'RP' in user_message:
            request = db.session.query(RepairRequest).join(WorkOrder).filter(
                RepairRequest.request_number == user_message.strip(),
                RepairRequest.student_id == user_id,
                RepairRequest.status == 'completed',
                WorkOrder.rating == None
            ).first()
        
        if not request:
            return "抱歉，没有找到对应的工单。", False
        
        state_manager.update_state(session_id, 'request_id', request.id)
        state_manager.next_step(session_id)
        
        return f"好的，请为工单「{request.title}」评分（1-5星），并可以附上评价内容。\n\n例如：5星 服务态度很好，维修及时", False
