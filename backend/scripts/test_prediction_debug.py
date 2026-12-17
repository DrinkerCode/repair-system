"""测试预测服务"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

os.environ['FLASK_APP'] = 'run.py'

from app import create_app
from app.services.duration_prediction_service import DurationPredictionService
import json

app = create_app()

with app.app_context():
    print("测试预测服务")
    print("=" * 60)
    
    # 测试1: 获取历史数据
    print("\n1. 获取历史数据...")
    historical_data = DurationPredictionService.get_historical_data(category_id=1, limit=10)
    print(f"   找到 {len(historical_data)} 条历史数据")
    if historical_data:
        print(f"   样例数据: {json.dumps(historical_data[0], ensure_ascii=False, indent=2)}")
    
    # 测试2: 预测特定工单
    print("\n2. 测试工单 ID=71 的预测...")
    prediction = DurationPredictionService.predict_for_request(71)
    print(f"   预测结果: {json.dumps(prediction, ensure_ascii=False, indent=2)}")
    
    # 测试3: 检查工单详情
    from app.models.repair import RepairRequest
    request = RepairRequest.query.get(71)
    print(f"\n3. 工单71详情:")
    print(f"   - assigned_worker_id: {request.assigned_worker_id}")
    print(f"   - category_id: {request.category_id}")
    print(f"   - status: {request.status}")
