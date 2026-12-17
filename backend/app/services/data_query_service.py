"""
Personal Data Query Service
Allows users to query their own personal data using natural language
Security: Only allows queries for the current user's data
"""

from app.extensions import db
from app.models.user import User, StudentProfile, WorkerProfile
from app.models.repair import RepairRequest, WorkOrder
from datetime import datetime

class DataQueryService:
    """Service for handling personal data queries"""
    
    def is_personal_data_query(self, message):
        """Check if the message is a personal data query or action request"""
        keywords = [
            # 查询类
            '我的', '我有多少', '我有几个', '查询我的', '查看我的',
            '我的工单', '我的报修', '我的申请', '我的信息',
            '帮我查', '查一下', '统计我的',
            # 操作类
            '提交', '创建', '新建', '报修', '申请',
            '取消', '删除', '评价', '评分',
            '修改', '更新', '更改'
        ]
        
        return any(keyword in message for keyword in keywords)
    
    def execute_personal_query(self, message, user_id, user_role):
        """
        Execute a personal data query safely
        
        Args:
            message: User's natural language query
            user_id: Current user's ID (for security)
            user_role: User's role
            
        Returns:
            str: Formatted response or None if not a valid query
        """
        
        # Parse the query intent
        if '工单' in message or '报修' in message or '申请' in message:
            return self._query_requests(message, user_id, user_role)
        elif '信息' in message or '资料' in message or '档案' in message:
            return self._query_profile(message, user_id, user_role)
        elif '通知' in message or '消息' in message:
            return self._query_notifications(message, user_id)
        else:
            return None
    
    def _query_requests(self, message, user_id, user_role):
        """Query repair requests for the current user"""
        
        # Base query - always filtered by current user for security
        if user_role == 'student':
            query = RepairRequest.query.filter_by(student_id=user_id)
        elif user_role == 'worker':
            query = RepairRequest.query.filter_by(assigned_worker_id=user_id)
        else:
            return "抱歉，我无法查询管理员的工单信息。"
        
        # Parse specific filters from natural language
        if '待处理' in message or 'pending' in message.lower():
            query = query.filter_by(status='pending')
            status_text = "待处理"
        elif '处理中' in message or 'in_progress' in message.lower():
            query = query.filter_by(status='in_progress')
            status_text = "处理中"
        elif '已完成' in message or 'completed' in message.lower():
            query = query.filter_by(status='completed')
            status_text = "已完成"
        elif '已取消' in message or 'cancelled' in message.lower():
            query = query.filter_by(status='cancelled')
            status_text = "已取消"
        else:
            status_text = "所有状态"
        
        # Get count
        total = query.count()
        
        # Get recent items (limit 5 for display)
        recent_requests = query.order_by(RepairRequest.created_at.desc()).limit(5).all()
        
        # Build response
        response = f" 您的工单统计（{status_text}）\n\n"
        response += f"总计：**{total}** 个工单\n\n"
        
        if recent_requests:
            response += "最近的工单：\n"
            for i, req in enumerate(recent_requests, 1):
                status_map = {
                    'pending': '待处理',
                    'assigned': '已分配',
                    'in_progress': '处理中',
                    'completed': '已完成',
                    'cancelled': '已取消'
                }
                urgency_map = {
                    'low': '一般',
                    'medium': '较急',
                    'high': '紧急'
                }
                
                response += f"{i}. **{req.title}**\n"
                response += f"   - 工单号：{req.request_number}\n"
                response += f"   - 状态：{status_map.get(req.status, req.status)}\n"
                response += f"   - 紧急程度：{urgency_map.get(req.urgency_level, req.urgency_level)}\n"
                response += f"   - 位置：{req.location}\n"
                response += f"   - 创建时间：{req.created_at.strftime('%Y-%m-%d %H:%M')}\n\n"
            
            if total > 5:
                response += f"...还有 {total - 5} 个工单，请在\"我的维修申请\"页面查看全部。\n"
        else:
            response += "您目前没有工单记录。"
        
        return response
    
    def _query_profile(self, message, user_id, user_role):
        """Query user profile information"""
        
        user = User.query.get(user_id)
        if not user:
            return "抱歉，无法找到您的用户信息。"
        
        response = f"👤 您的个人信息\n\n"
        response += f"**用户名**：{user.username}\n"
        response += f"**邮箱**：{user.email}\n"
        response += f"**手机号**：{user.phone}\n"
        response += f"**角色**：{self._get_role_text(user.role)}\n"
        response += f"**注册时间**：{user.created_at.strftime('%Y-%m-%d %H:%M')}\n\n"
        
        # Role-specific profile
        if user_role == 'student' and user.student_profile:
            profile = user.student_profile
            response += " 学生信息：\n"
            response += f"- 学号：{profile.student_number or '未填写'}\n"
            response += f"- 学院：{profile.college or '未填写'}\n"
            response += f"- 专业：{profile.major or '未填写'}\n"
            response += f"- 宿舍：{profile.dormitory_building or ''} {profile.dormitory_room or ''}\n"
        
        elif user_role == 'worker' and user.worker_profile:
            profile = user.worker_profile
            response += "🔧 工人信息：\n"
            response += f"- 工号：{profile.worker_number or '未填写'}\n"
            response += f"- 专业领域：{profile.specialty or '未填写'}\n"
            response += f"- 工作区域：{profile.work_area or '未填写'}\n"
            response += f"- 评分：{profile.rating or '暂无'}\n"
            response += f"- 完成工单数：{profile.total_completed or 0}\n"
        
        response += "\n如需修改信息，请前往\"个人中心\"页面。"
        
        return response
    
    def _query_notifications(self, message, user_id):
        """Query user notifications"""
        from app.models.support import Notification
        
        # Count unread
        unread_count = Notification.query.filter_by(
            user_id=user_id,
            is_read=False
        ).count()
        
        # Total count
        total_count = Notification.query.filter_by(user_id=user_id).count()
        
        # Recent notifications
        recent = Notification.query.filter_by(user_id=user_id)\
            .order_by(Notification.created_at.desc())\
            .limit(5)\
            .all()
        
        response = f" 您的通知中心\n\n"
        response += f"未读消息：**{unread_count}** 条\n"
        response += f"总消息数：**{total_count}** 条\n\n"
        
        if recent:
            response += "最近的通知：\n"
            for i, notif in enumerate(recent, 1):
                type_map = {
                    'system': '系统通知',
                    'work_order': '工单通知'
                }
                read_status = " 已读" if notif.is_read else "🔴 未读"
                response += f"{i}. [{type_map.get(notif.type, notif.type)}] {read_status}\n"
                response += f"   {notif.title}\n"
                response += f"   {notif.created_at.strftime('%Y-%m-%d %H:%M')}\n\n"
            
            if unread_count > 0:
                response += f"\n您有 {unread_count} 条未读消息，请前往\"通知中心\"查看。"
        else:
            response += "您目前没有通知。"
        
        return response
    
    def _get_role_text(self, role):
        """Convert role code to Chinese text"""
        role_map = {
            'student': '学生',
            'worker': '维修工人',
            'admin': '管理员'
        }
        return role_map.get(role, role)
