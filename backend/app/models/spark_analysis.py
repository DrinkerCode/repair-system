from app.extensions import db
from datetime import datetime
import json


class SparkAnalysisTask(db.Model):
    """Spark分析任务表"""
    __tablename__ = 'spark_analysis_tasks'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    task_name = db.Column(db.String(100), nullable=False)
    task_type = db.Column(db.String(50), nullable=False)  # etl/analysis/report
    status = db.Column(db.String(20), default='pending')  # pending/running/completed/failed
    start_time = db.Column(db.DateTime, nullable=True)
    end_time = db.Column(db.DateTime, nullable=True)
    duration_seconds = db.Column(db.Float, nullable=True)
    input_record_count = db.Column(db.Integer, default=0)
    output_record_count = db.Column(db.Integer, default=0)
    error_message = db.Column(db.Text, nullable=True)
    result_summary = db.Column(db.Text, nullable=True)  # JSON
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    creator = db.relationship('User', foreign_keys=[created_by])
    
    def get_result_summary(self):
        if self.result_summary:
            try:
                return json.loads(self.result_summary)
            except:
                return {}
        return {}
    
    def to_dict(self):
        return {
            'id': self.id,
            'task_name': self.task_name,
            'task_type': self.task_type,
            'status': self.status,
            'start_time': self.start_time.strftime('%Y-%m-%d %H:%M:%S') if self.start_time else None,
            'end_time': self.end_time.strftime('%Y-%m-%d %H:%M:%S') if self.end_time else None,
            'duration_seconds': self.duration_seconds,
            'input_record_count': self.input_record_count,
            'output_record_count': self.output_record_count,
            'error_message': self.error_message,
            'result_summary': self.get_result_summary(),
            'created_by': self.created_by,
            'creator_name': self.creator.username if self.creator else None,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None,
            'updated_at': self.updated_at.strftime('%Y-%m-%d %H:%M:%S') if self.updated_at else None
        }


class SparkETLResult(db.Model):
    """Spark ETL结果表"""
    __tablename__ = 'spark_etl_results'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    task_id = db.Column(db.Integer, db.ForeignKey('spark_analysis_tasks.id'), nullable=False, index=True)
    data_date = db.Column(db.Date, nullable=False, index=True)
    metric_name = db.Column(db.String(100), nullable=False, index=True)
    metric_value = db.Column(db.Float, nullable=True)
    metric_category = db.Column(db.String(50), nullable=True, index=True)  # repair/equipment/inventory/user
    dimension = db.Column(db.String(200), nullable=True)  # Additional dimension info
    extra_data = db.Column(db.Text, nullable=True)  # JSON for additional metrics
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    task = db.relationship('SparkAnalysisTask', backref='etl_results')
    
    def get_extra_data(self):
        if self.extra_data:
            try:
                return json.loads(self.extra_data)
            except:
                return {}
        return {}
    
    def to_dict(self):
        return {
            'id': self.id,
            'task_id': self.task_id,
            'data_date': self.data_date.strftime('%Y-%m-%d') if self.data_date else None,
            'metric_name': self.metric_name,
            'metric_value': self.metric_value,
            'metric_category': self.metric_category,
            'dimension': self.dimension,
            'extra_data': self.get_extra_data(),
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None
        }


class SparkAnalysisReport(db.Model):
    """Spark分析报告表"""
    __tablename__ = 'spark_analysis_reports'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    report_name = db.Column(db.String(200), nullable=False)
    report_type = db.Column(db.String(50), nullable=False)  # daily/weekly/monthly/custom
    task_id = db.Column(db.Integer, db.ForeignKey('spark_analysis_tasks.id'), nullable=True)
    report_period_start = db.Column(db.Date, nullable=False)
    report_period_end = db.Column(db.Date, nullable=False)
    report_data = db.Column(db.Text, nullable=False)  # JSON
    generated_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    task = db.relationship('SparkAnalysisTask', foreign_keys=[task_id])
    generator = db.relationship('User', foreign_keys=[generated_by])
    
    def get_report_data(self):
        if self.report_data:
            try:
                return json.loads(self.report_data)
            except:
                return {}
        return {}
    
    def to_dict(self):
        return {
            'id': self.id,
            'report_name': self.report_name,
            'report_type': self.report_type,
            'task_id': self.task_id,
            'report_period_start': self.report_period_start.strftime('%Y-%m-%d'),
            'report_period_end': self.report_period_end.strftime('%Y-%m-%d'),
            'report_data': self.get_report_data(),
            'generated_by': self.generated_by,
            'generator_name': self.generator.username if self.generator else None,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None
        }
