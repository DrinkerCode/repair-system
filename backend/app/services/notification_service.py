from app.extensions import db
from app.models.support import Notification

class NotificationService:
    """Notification service for sending system notifications"""
    
    @staticmethod
    def send_notification(user_id, title, content, notification_type='system', related_id=None):
        """
        Send notification to user
        
        Args:
            user_id: Target user ID
            title: Notification title
            content: Notification content
            notification_type: Type (system/work_order)
            related_id: Related entity ID
            
        Returns:
            Notification object
        """
        notification = Notification(
            user_id=user_id,
            title=title,
            content=content,
            type=notification_type,
            related_id=related_id
        )
        db.session.add(notification)
        db.session.commit()
        return notification
    
    @staticmethod
    def notify_work_order_status_change(student_id, request_number, old_status, new_status):
        """Notify student about work order status change"""
        title = '工单状态更新'
        content = f'您的报修工单 {request_number} 状态已从 {old_status} 更新为 {new_status}'
        
        return NotificationService.send_notification(
            user_id=student_id,
            title=title,
            content=content,
            notification_type='work_order'
        )
    
    @staticmethod
    def notify_worker_new_assignment(worker_id, request_number):
        """Notify worker about new assignment"""
        title = '新工单分配'
        content = f'您被分配了新的维修工单 {request_number}，请及时处理'
        
        return NotificationService.send_notification(
            user_id=worker_id,
            title=title,
            content=content,
            notification_type='work_order'
        )
    
    @staticmethod
    def get_unread_count(user_id):
        """Get unread notification count for user"""
        return Notification.query.filter_by(user_id=user_id, is_read=False).count()
    
    @staticmethod
    def mark_as_read(notification_id, user_id):
        """Mark notification as read"""
        notification = Notification.query.filter_by(id=notification_id, user_id=user_id).first()
        if notification:
            notification.is_read = True
            db.session.commit()
            return True
        return False
    
    @staticmethod
    def mark_all_as_read(user_id):
        """Mark all notifications as read for user"""
        notifications = Notification.query.filter_by(user_id=user_id, is_read=False).all()
        for notification in notifications:
            notification.is_read = True
        db.session.commit()
        return len(notifications)
