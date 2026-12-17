from pyspark.sql import SparkSession
from pyspark.sql.functions import (
    col, count, avg, sum as spark_sum, min as spark_min, 
    max as spark_max, to_date, date_format, when, lit, unix_timestamp
)
from pyspark.context import SparkContext
from datetime import datetime, timedelta, date
from app.extensions import db
from app.models.repair import RepairRequest, WorkOrder, RepairCategory
from app.models.equipment import EquipmentAsset, EquipmentRepairHistory, SparePartInventory, InventoryTransaction
from app.models.user import User
from app.models.spark_analysis import SparkAnalysisTask, SparkETLResult, SparkAnalysisReport
import json
import traceback


class SparkETLService:
    """Spark ETL和数据分析服务"""
    
    _spark_session = None
    
    @staticmethod
    def get_spark_session():
        """获取或创建Spark会话"""
        if SparkETLService._spark_session is None:
            import os
            import sys
            
            # Windows环境下必须设置的环境变量
            os.environ['PYSPARK_PYTHON'] = sys.executable
            os.environ['PYSPARK_DRIVER_PYTHON'] = sys.executable
            
            # 设置Java选项以避免Socket超时
            os.environ['_JAVA_OPTIONS'] = '-Xmx512m'
            
            SparkETLService._spark_session = SparkSession.builder \
                .appName("CampusRepairAnalytics") \
                .master("local[1]") \
                .config("spark.sql.shuffle.partitions", "2") \
                .config("spark.driver.memory", "1g") \
                .config("spark.executor.memory", "1g") \
                .config("spark.python.worker.memory", "512m") \
                .config("spark.executor.instances", "1") \
                .config("spark.default.parallelism", "2") \
                .config("spark.sql.adaptive.enabled", "false") \
                .config("spark.ui.enabled", "false") \
                .config("spark.driver.bindAddress", "127.0.0.1") \
                .config("spark.driver.host", "127.0.0.1") \
                .config("spark.network.timeout", "600s") \
                .config("spark.executor.heartbeatInterval", "60s") \
                .config("spark.rpc.askTimeout", "600s") \
                .config("spark.rpc.lookupTimeout", "600s") \
                .config("py4jjavaopts", "-Djava.net.preferIPv4Stack=true") \
                .getOrCreate()
            
            # 设置日志级别为ERROR以减少输出
            spark_context = SparkETLService._spark_session.sparkContext
            spark_context.setLogLevel("ERROR")
            
        return SparkETLService._spark_session
    
    @staticmethod
    def stop_spark_session():
        """停止Spark会话"""
        if SparkETLService._spark_session:
            SparkETLService._spark_session.stop()
            SparkETLService._spark_session = None
    
    @staticmethod
    def extract_repair_data(start_date=None, end_date=None):
        """
        从数据库提取维修工单数据
        
        Args:
            start_date: 提取开始日期
            end_date: 提取结束日期
            
        Returns:
            Spark DataFrame
        """
        spark = SparkETLService.get_spark_session()
        
        if start_date is None:
            start_date = (datetime.now() - timedelta(days=30)).date()
        if end_date is None:
            end_date = datetime.now().date()
        
        # 查询维修工单
        requests = RepairRequest.query.filter(
            RepairRequest.created_at >= datetime.combine(start_date, datetime.min.time()),
            RepairRequest.created_at <= datetime.combine(end_date, datetime.max.time())
        ).all()
        
        # 准备数据
        data = []
        for req in requests:
            data.append({
                'request_id': req.id,
                'request_number': req.request_number,
                'student_id': req.student_id,
                'category_id': req.category_id,
                'category_name': req.category.category_name if req.category else '未知',
                'title': req.title,
                'location': req.location,
                'urgency_level': req.urgency_level,
                'status': req.status,
                'created_at': req.created_at,
                'completed_at': req.completed_at,
                'assigned_worker_id': req.assigned_worker_id
            })
        
        if not data:
            return None
        
        df = spark.createDataFrame(data)
        return df
    
    @staticmethod
    def extract_equipment_data():
        """
        提取设备资产数据
        
        Returns:
            Spark DataFrame
        """
        spark = SparkETLService.get_spark_session()
        
        equipments = EquipmentAsset.query.all()
        
        data = []
        for eq in equipments:
            data.append({
                'equipment_id': eq.id,
                'asset_code': eq.asset_code,
                'equipment_name': eq.equipment_name,
                'model': eq.model,
                'manufacturer': eq.manufacturer,
                'category': eq.category,
                'location': eq.location,
                'purchase_date': eq.purchase_date,
                'warranty_expiry': eq.warranty_expiry,
                'status': eq.status,
                'total_repair_count': eq.total_repair_count,
                'last_repair_date': eq.last_repair_date
            })
        
        if not data:
            return None
        
        df = spark.createDataFrame(data)
        return df
    
    @staticmethod
    def extract_inventory_data():
        """
        提取库存交易数据
        
        Returns:
            Spark DataFrame
        """
        spark = SparkETLService.get_spark_session()
        
        transactions = InventoryTransaction.query.all()
        
        data = []
        for trans in transactions:
            data.append({
                'transaction_id': trans.id,
                'part_id': trans.part_id,
                'part_code': trans.part.part_code if trans.part else None,
                'part_name': trans.part.part_name if trans.part else None,
                'transaction_type': trans.transaction_type,
                'quantity': trans.quantity,
                'before_stock': trans.before_stock,
                'after_stock': trans.after_stock,
                'operator_id': trans.operator_id,
                'created_at': trans.created_at
            })
        
        if not data:
            return None
        
        df = spark.createDataFrame(data)
        return df
    
    @staticmethod
    def transform_repair_metrics(df):
        """
        转换维修数据计算指标
        
        Args:
            df: Spark DataFrame
            
        Returns:
            计算出的指标字典
        """
        if df is None:
            return {}
        
        metrics = {}
        
        # 按状态统计
        status_counts = df.groupBy('status').count().collect()
        metrics['requests_by_status'] = {row['status']: row['count'] for row in status_counts}
        
        # 按分类统计
        category_counts = df.groupBy('category_name').count().collect()
        metrics['requests_by_category'] = {row['category_name']: row['count'] for row in category_counts}
        
        # 按紧急程度统计
        urgency_counts = df.groupBy('urgency_level').count().collect()
        metrics['requests_by_urgency'] = {row['urgency_level']: row['count'] for row in urgency_counts}
        
        # 平均完成时间
        completed_df = df.filter(col('status') == 'completed').filter(col('completed_at').isNotNull())
        if completed_df.count() > 0:
            completion_time_df = completed_df.withColumn(
                'completion_hours',
                (unix_timestamp(col('completed_at')) - unix_timestamp(col('created_at'))) / 3600
            )
            avg_completion = completion_time_df.agg(avg('completion_hours')).collect()[0][0]
            metrics['avg_completion_hours'] = round(float(avg_completion), 2) if avg_completion else None
        else:
            metrics['avg_completion_hours'] = None
        
        # 按位置统计（前10）
        location_counts = df.groupBy('location').count().orderBy(col('count').desc()).limit(10).collect()
        metrics['top_locations'] = {row['location']: row['count'] for row in location_counts}
        
        return metrics
    
    @staticmethod
    def transform_equipment_metrics(equipment_df):
        """
        转换设备数据计算指标
        
        Args:
            equipment_df: Spark DataFrame
            
        Returns:
            计算出的指标字典
        """
        if equipment_df is None:
            return {}
        
        metrics = {}
        
        # 按状态统计
        status_counts = equipment_df.groupBy('status').count().collect()
        metrics['equipment_by_status'] = {row['status']: row['count'] for row in status_counts}
        
        # 按分类统计
        category_counts = equipment_df.groupBy('category').count().collect()
        metrics['equipment_by_category'] = {row['category']: row['count'] for row in category_counts}
        
        # 保修期分析
        today = date.today()
        warranty_expiring_soon = equipment_df.filter(
            col('warranty_expiry').isNotNull()
        ).filter(
            col('warranty_expiry') <= lit(today + timedelta(days=90))
        ).count()
        metrics['warranty_expiring_90_days'] = warranty_expiring_soon
        
        # 高故障率设备
        high_repair_equipment = equipment_df.filter(
            col('total_repair_count') >= 5
        ).orderBy(col('total_repair_count').desc()).limit(10).collect()
        metrics['high_repair_equipment'] = [
            {
                'asset_code': row['asset_code'],
                'equipment_name': row['equipment_name'],
                'repair_count': row['total_repair_count']
            }
            for row in high_repair_equipment
        ]
        
        return metrics
    
    @staticmethod
    def transform_inventory_metrics(inventory_df):
        """
        转换库存数据计算指标
        
        Args:
            inventory_df: Spark DataFrame
            
        Returns:
            计算出的指标字典
        """
        if inventory_df is None:
            return {}
        
        metrics = {}
        
        # 按交易类型统计
        type_counts = inventory_df.groupBy('transaction_type').count().collect()
        metrics['transactions_by_type'] = {row['transaction_type']: row['count'] for row in type_counts}
        
        # 总出入库数量
        total_in = inventory_df.filter(col('transaction_type') == 'in').agg(spark_sum('quantity')).collect()[0][0]
        total_out = inventory_df.filter(col('transaction_type') == 'out').agg(spark_sum('quantity')).collect()[0][0]
        metrics['total_stock_in'] = int(total_in) if total_in else 0
        metrics['total_stock_out'] = int(total_out) if total_out else 0
        
        # 按备件分类统计
        part_category_counts = inventory_df.groupBy('part_code', 'part_name').agg(
            spark_sum('quantity').alias('total_quantity')
        ).orderBy(col('total_quantity').desc()).limit(10).collect()
        metrics['top_parts'] = [
            {
                'part_code': row['part_code'],
                'part_name': row['part_name'],
                'total_quantity': int(row['total_quantity'])
            }
            for row in part_category_counts
        ]
        
        return metrics
    
    @staticmethod
    def load_etl_results(task_id, metrics, data_date):
        """
        将ETL结果加载到数据库
        
        Args:
            task_id: 任务ID
            metrics: 指标字典
            data_date: 数据日期
        """
        results = []
        
        # 保存维修指标
        if 'requests_by_status' in metrics:
            for status, count in metrics['requests_by_status'].items():
                results.append(SparkETLResult(
                    task_id=task_id,
                    data_date=data_date,
                    metric_name='requests_by_status',
                    metric_value=count,
                    metric_category='repair',
                    dimension=status
                ))
        
        if 'requests_by_category' in metrics:
            for category, count in metrics['requests_by_category'].items():
                results.append(SparkETLResult(
                    task_id=task_id,
                    data_date=data_date,
                    metric_name='requests_by_category',
                    metric_value=count,
                    metric_category='repair',
                    dimension=category
                ))
        
        if 'avg_completion_hours' in metrics and metrics['avg_completion_hours']:
            results.append(SparkETLResult(
                task_id=task_id,
                data_date=data_date,
                metric_name='avg_completion_hours',
                metric_value=metrics['avg_completion_hours'],
                metric_category='repair'
            ))
        
        # 保存设备指标
        if 'equipment_by_status' in metrics:
            for status, count in metrics['equipment_by_status'].items():
                results.append(SparkETLResult(
                    task_id=task_id,
                    data_date=data_date,
                    metric_name='equipment_by_status',
                    metric_value=count,
                    metric_category='equipment',
                    dimension=status
                ))
        
        if 'equipment_by_category' in metrics:
            for category, count in metrics['equipment_by_category'].items():
                results.append(SparkETLResult(
                    task_id=task_id,
                    data_date=data_date,
                    metric_name='equipment_by_category',
                    metric_value=count,
                    metric_category='equipment',
                    dimension=category
                ))
        
        # 保存库存指标
        if 'total_stock_in' in metrics:
            results.append(SparkETLResult(
                task_id=task_id,
                data_date=data_date,
                metric_name='total_stock_in',
                metric_value=metrics['total_stock_in'],
                metric_category='inventory'
            ))
        
        if 'total_stock_out' in metrics:
            results.append(SparkETLResult(
                task_id=task_id,
                data_date=data_date,
                metric_name='total_stock_out',
                metric_value=metrics['total_stock_out'],
                metric_category='inventory'
            ))
        
        if results:
            db.session.bulk_save_objects(results)
            db.session.commit()
    
    @staticmethod
    def run_full_etl(start_date=None, end_date=None, created_by=1):
        """
        执行完整的ETL流程
        
        Args:
            start_date: 开始日期
            end_date: 结束日期
            created_by: 创建者用户ID
            
        Returns:
            任务对象
        """
        task = None
        try:
            # 创建任务记录
            task = SparkAnalysisTask(
                task_name=f"完整ETL任务_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                task_type='etl',
                status='running',
                start_time=datetime.utcnow(),
                created_by=created_by
            )
            db.session.add(task)
            db.session.commit()
            
            # 设置默认日期范围
            if start_date is None:
                start_date = (datetime.now() - timedelta(days=30)).date()
            if end_date is None:
                end_date = datetime.now().date()
            
            print(f"[SPARK ETL] 开始ETL任务，日期范围: {start_date} 至 {end_date}")
            
            # Extract阶段
            print("[SPARK ETL] 提取维修数据...")
            repair_df = SparkETLService.extract_repair_data(start_date, end_date)
            repair_count = repair_df.count() if repair_df is not None else 0
            
            print("[SPARK ETL] 提取设备数据...")
            equipment_df = SparkETLService.extract_equipment_data()
            equipment_count = equipment_df.count() if equipment_df is not None else 0
            
            print("[SPARK ETL] 提取库存数据...")
            inventory_df = SparkETLService.extract_inventory_data()
            inventory_count = inventory_df.count() if inventory_df is not None else 0
            
            total_input = repair_count + equipment_count + inventory_count
            
            # Transform阶段
            print("[SPARK ETL] 转换维修指标...")
            repair_metrics = SparkETLService.transform_repair_metrics(repair_df)
            
            print("[SPARK ETL] 转换设备指标...")
            equipment_metrics = SparkETLService.transform_equipment_metrics(equipment_df)
            
            print("[SPARK ETL] 转换库存指标...")
            inventory_metrics = SparkETLService.transform_inventory_metrics(inventory_df)
            
            # Load阶段
            print("[SPARK ETL] 加载ETL结果到数据库...")
            SparkETLService.load_etl_results(task.id, repair_metrics, end_date)
            SparkETLService.load_etl_results(task.id, equipment_metrics, end_date)
            SparkETLService.load_etl_results(task.id, inventory_metrics, end_date)
            
            # 更新任务状态
            end_time = datetime.utcnow()
            duration = (end_time - task.start_time).total_seconds()
            
            task.status = 'completed'
            task.end_time = end_time
            task.duration_seconds = duration
            task.input_record_count = total_input
            task.output_record_count = len(repair_metrics) + len(equipment_metrics) + len(inventory_metrics)
            task.result_summary = json.dumps({
                'repair_metrics': repair_metrics,
                'equipment_metrics': equipment_metrics,
                'inventory_metrics': inventory_metrics
            }, ensure_ascii=False)
            
            db.session.commit()
            print(f"[SPARK ETL] ETL任务完成，耗时: {duration:.2f}秒")
            
        except Exception as e:
            print(f"[SPARK ETL ERROR] {str(e)}")
            traceback.print_exc()
            
            if task:
                task.status = 'failed'
                task.end_time = datetime.utcnow()
                task.error_message = str(e)
                db.session.commit()
        
        return task
    
    @staticmethod
    def generate_analysis_report(report_name, report_type, start_date, end_date, created_by=1):
        """
        生成分析报告
        
        Args:
            report_name: 报告名称
            report_type: 报告类型
            start_date: 开始日期
            end_date: 结束日期
            created_by: 创建者用户ID
            
        Returns:
            报告对象
        """
        try:
            # 先运行ETL
            etl_task = SparkETLService.run_full_etl(start_date, end_date, created_by)
            
            if etl_task.status != 'completed':
                raise Exception(f"ETL任务失败: {etl_task.error_message}")
            
            # 获取ETL结果
            etl_results = SparkETLResult.query.filter_by(task_id=etl_task.id).all()
            
            # 构建报告数据
            report_data = {
                'report_period': {
                    'start': start_date.strftime('%Y-%m-%d'),
                    'end': end_date.strftime('%Y-%m-%d')
                },
                'summary': {
                    'total_etl_records': len(etl_results),
                    'categories_analyzed': list(set(r.metric_category for r in etl_results))
                },
                'repair_analysis': {},
                'equipment_analysis': {},
                'inventory_analysis': {}
            }
            
            # 整理维修分析
            repair_results = [r for r in etl_results if r.metric_category == 'repair']
            for result in repair_results:
                if result.metric_name not in report_data['repair_analysis']:
                    report_data['repair_analysis'][result.metric_name] = {}
                if result.dimension:
                    report_data['repair_analysis'][result.metric_name][result.dimension] = result.metric_value
                else:
                    report_data['repair_analysis'][result.metric_name]['value'] = result.metric_value
            
            # 整理设备分析
            equipment_results = [r for r in etl_results if r.metric_category == 'equipment']
            for result in equipment_results:
                if result.metric_name not in report_data['equipment_analysis']:
                    report_data['equipment_analysis'][result.metric_name] = {}
                if result.dimension:
                    report_data['equipment_analysis'][result.metric_name][result.dimension] = result.metric_value
                else:
                    report_data['equipment_analysis'][result.metric_name]['value'] = result.metric_value
            
            # 整理库存分析
            inventory_results = [r for r in etl_results if r.metric_category == 'inventory']
            for result in inventory_results:
                if result.metric_name not in report_data['inventory_analysis']:
                    report_data['inventory_analysis'][result.metric_name] = {}
                if result.dimension:
                    report_data['inventory_analysis'][result.metric_name][result.dimension] = result.metric_value
                else:
                    report_data['inventory_analysis'][result.metric_name]['value'] = result.metric_value
            
            # 创建报告
            report = SparkAnalysisReport(
                report_name=report_name,
                report_type=report_type,
                task_id=etl_task.id,
                report_period_start=start_date,
                report_period_end=end_date,
                report_data=json.dumps(report_data, ensure_ascii=False),
                generated_by=created_by
            )
            
            db.session.add(report)
            db.session.commit()
            
            print(f"[SPARK REPORT] 报告生成成功: {report_name}")
            return report
            
        except Exception as e:
            print(f"[SPARK REPORT ERROR] {str(e)}")
            traceback.print_exc()
            db.session.rollback()
            raise
