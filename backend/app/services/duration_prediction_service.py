"""
维修时长预测服务
使用简单线性回归基于历史工单数据预测维修时长
"""
from app.models.repair import WorkOrder, RepairRequest
from app.extensions import db
from datetime import datetime
import math


class DurationPredictionService:
    """维修时长预测服务"""
    
    @staticmethod
    def calculate_duration_hours(work_order):
        """计算工单的实际维修时长（小时）"""
        if not work_order.start_time or not work_order.complete_time:
            return None
        
        duration = work_order.complete_time - work_order.start_time
        return duration.total_seconds() / 3600.0
    
    @staticmethod
    def get_historical_data(category_id=None, limit=100):
        """
        获取历史工单数据用于训练
        
        Args:
            category_id: 类别ID（可选）
            limit: 限制数据量
            
        Returns:
            list of dict: 包含特征和标签的数据
        """
        query = db.session.query(
            WorkOrder,
            RepairRequest.category_id
        ).join(
            RepairRequest,
            WorkOrder.request_id == RepairRequest.id
        ).filter(
            WorkOrder.start_time.isnot(None),
            WorkOrder.complete_time.isnot(None),
            WorkOrder.work_hours.isnot(None)
        )
        
        if category_id:
            query = query.filter(RepairRequest.category_id == category_id)
        
        query = query.order_by(WorkOrder.complete_time.desc()).limit(limit)
        
        results = query.all()
        
        data = []
        for work_order, category_id in results:
            duration = DurationPredictionService.calculate_duration_hours(work_order)
            if duration and duration > 0:
                data.append({
                    'category_id': category_id,
                    'work_hours': work_order.work_hours,
                    'duration_hours': duration,
                    'urgency_level': work_order.request.urgency_level if work_order.request else 'medium'
                })
        
        return data
    
    @staticmethod
    def simple_linear_regression(X, Y):
        """
        简单线性回归实现
        
        Args:
            X: 特征列表（work_hours）
            Y: 标签列表（duration_hours）
            
        Returns:
            tuple: (slope, intercept, r_squared)
        """
        n = len(X)
        if n < 2:
            return None, None, None
        
        # 计算均值
        mean_x = sum(X) / n
        mean_y = sum(Y) / n
        
        # 计算斜率和截距
        numerator = sum((X[i] - mean_x) * (Y[i] - mean_y) for i in range(n))
        denominator = sum((X[i] - mean_x) ** 2 for i in range(n))
        
        if denominator == 0:
            return None, None, None
        
        slope = numerator / denominator
        intercept = mean_y - slope * mean_x
        
        # 计算R²
        y_pred = [slope * X[i] + intercept for i in range(n)]
        ss_res = sum((Y[i] - y_pred[i]) ** 2 for i in range(n))
        ss_tot = sum((Y[i] - mean_y) ** 2 for i in range(n))
        
        r_squared = 1 - (ss_res / ss_tot) if ss_tot > 0 else 0
        
        return slope, intercept, r_squared
    
    @staticmethod
    def predict_duration(category_id=None, work_hours=None):
        """
        预测维修时长
        
        Args:
            category_id: 维修类别ID
            work_hours: 工人填报的工作时长（如果有）
            
        Returns:
            dict: 包含预测结果的信息
        """
        # 获取历史数据
        historical_data = DurationPredictionService.get_historical_data(category_id)
        
        if len(historical_data) < 2:
            return {
                'can_predict': False,
                'message': '历史数据不足，无法进行预测',
                'data_count': len(historical_data)
            }
        
        # 准备训练数据
        X = []  # 特征：工人填报的工作时长
        Y = []  # 标签：实际维修时长
        
        for data in historical_data:
            if data['work_hours'] and data['duration_hours']:
                X.append(data['work_hours'])
                Y.append(data['duration_hours'])
        
        if len(X) < 2:
            return {
                'can_predict': False,
                'message': '有效的历史数据不足',
                'data_count': len(X)
            }
        
        # 训练模型
        slope, intercept, r_squared = DurationPredictionService.simple_linear_regression(X, Y)
        
        if slope is None:
            return {
                'can_predict': False,
                'message': '模型训练失败',
                'data_count': len(X)
            }
        
        # 预测
        # 计算统计信息
        avg_duration = sum(Y) / len(Y)
        min_duration = min(Y)
        max_duration = max(Y)
        
        # 如果有 work_hours，使用线性回归预测；否则使用平均时长
        if work_hours:
            predicted_hours = slope * work_hours + intercept
            # 确保预测值为正
            predicted_hours = max(0.5, predicted_hours)  # 至少0.5小时
        else:
            # 没有 work_hours 时，使用历史平均时长作为预测
            predicted_hours = avg_duration
        
        return {
            'can_predict': True,
            'predicted_hours': round(predicted_hours, 2) if predicted_hours else None,
            'average_hours': round(avg_duration, 2),
            'min_hours': round(min_duration, 2),
            'max_hours': round(max_duration, 2),
            'r_squared': round(r_squared, 4),
            'data_count': len(X),
            'model': {
                'slope': round(slope, 4),
                'intercept': round(intercept, 4)
            },
            'message': '预测成功'
        }
    
    @staticmethod
    def predict_for_request(request_id, work_hours=None):
        """
        为特定工单预测维修时长
        
        Args:
            request_id: 工单ID
            work_hours: 工人填报的工作时长
            
        Returns:
            dict: 预测结果
        """
        request = RepairRequest.query.get(request_id)
        if not request:
            print(f"[PREDICTION] Request {request_id} not found")
            return {
                'can_predict': False,
                'message': '工单不存在'
            }
        
        # 只有分配到工人后才能预测
        if not request.assigned_worker_id:
            print(f"[PREDICTION] Request {request_id} not assigned to worker")
            return {
                'can_predict': False,
                'message': '工单尚未分配工人'
            }
        
        print(f"[PREDICTION] Predicting for request {request_id}, category_id={request.category_id}")
        
        # 使用工单的类别进行预测
        result = DurationPredictionService.predict_duration(
            category_id=request.category_id,
            work_hours=work_hours
        )
        
        print(f"[PREDICTION] Result: {result}")
        return result
