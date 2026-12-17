# Import all models to ensure they are registered with SQLAlchemy
from app.models.user import User, StudentProfile, WorkerProfile
from app.models.repair import RepairCategory, RepairRequest, WorkOrder, ClassificationLog
from app.models.support import (
    Notification, ChatSession, ChatMessage, Announcement,
    OperationLog, SystemConfig, AreaZone, EvaluationRecord,
    StatisticsDaily, FileUpload, Blacklist
)
from app.models.equipment import EquipmentAsset, EquipmentRepairHistory, SparePartInventory, InventoryTransaction, EquipmentMaintenance
from app.models.forum import (
    ForumPost, ForumComment, ForumLike, ForumCategory, 
    ForumPostCategory, ForumResource
)
from app.models.guestbook import GuestbookMessage
from app.models.spark_analysis import SparkAnalysisTask, SparkETLResult, SparkAnalysisReport

__all__ = [
    'User', 'StudentProfile', 'WorkerProfile',
    'RepairCategory', 'RepairRequest', 'WorkOrder', 'ClassificationLog',
    'Notification', 'ChatSession', 'ChatMessage', 'Announcement',
    'OperationLog', 'SystemConfig', 'AreaZone', 'EvaluationRecord',
    'StatisticsDaily', 'FileUpload', 'Blacklist',
    'EquipmentAsset', 'EquipmentRepairHistory', 'SparePartInventory', 'InventoryTransaction', 'EquipmentMaintenance',
    'ForumPost', 'ForumComment', 'ForumLike', 'ForumCategory', 
    'ForumPostCategory', 'ForumResource',
    'GuestbookMessage',
    'SparkAnalysisTask', 'SparkETLResult', 'SparkAnalysisReport'
]
