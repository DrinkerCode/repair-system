from app.extensions import db
from datetime import datetime
import json


class EquipmentAsset(db.Model):
    """Equipment asset table"""
    __tablename__ = 'equipment_assets'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    asset_code = db.Column(db.String(50), unique=True, nullable=False, index=True)
    qr_code = db.Column(db.Text, nullable=True)
    barcode = db.Column(db.String(100), nullable=True, index=True)
    equipment_name = db.Column(db.String(200), nullable=False)
    model = db.Column(db.String(100), nullable=True)
    manufacturer = db.Column(db.String(100), nullable=True)
    category = db.Column(db.String(50), nullable=True)  # 空调/电梯/水泵/发电机等
    location = db.Column(db.String(200), nullable=False, index=True)
    purchase_date = db.Column(db.Date, nullable=True)
    warranty_period = db.Column(db.Integer, nullable=True)  # months
    warranty_expiry = db.Column(db.Date, nullable=True)
    status = db.Column(db.String(20), default='normal', index=True)  # normal/maintenance/broken/retired
    specifications = db.Column(db.Text, nullable=True)  # JSON
    responsible_worker_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    total_repair_count = db.Column(db.Integer, default=0)
    last_repair_date = db.Column(db.DateTime, nullable=True)
    remarks = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    responsible_worker = db.relationship('User', foreign_keys=[responsible_worker_id])
    repair_history = db.relationship('EquipmentRepairHistory', backref='equipment', lazy='dynamic')
    maintenance_orders = db.relationship('EquipmentMaintenance', backref='equipment', lazy='dynamic')
    
    def get_specifications(self):
        if self.specifications:
            try:
                return json.loads(self.specifications)
            except:
                return {}
        return {}
    
    def to_dict(self):
        return {
            'id': self.id,
            'asset_code': self.asset_code,
            'qr_code': self.qr_code,
            'barcode': self.barcode,
            'equipment_name': self.equipment_name,
            'model': self.model,
            'manufacturer': self.manufacturer,
            'category': self.category,
            'location': self.location,
            'purchase_date': self.purchase_date.strftime('%Y-%m-%d') if self.purchase_date else None,
            'warranty_period': self.warranty_period,
            'warranty_expiry': self.warranty_expiry.strftime('%Y-%m-%d') if self.warranty_expiry else None,
            'status': self.status,
            'specifications': self.get_specifications(),
            'responsible_worker_id': self.responsible_worker_id,
            'responsible_worker_name': self.responsible_worker.username if self.responsible_worker else None,
            'total_repair_count': self.total_repair_count,
            'maintenance_order_count': self.maintenance_orders.count(),
            'last_repair_date': self.last_repair_date.strftime('%Y-%m-%d %H:%M:%S') if self.last_repair_date else None,
            'remarks': self.remarks,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None,
            'updated_at': self.updated_at.strftime('%Y-%m-%d %H:%M:%S') if self.updated_at else None
        }


class EquipmentRepairHistory(db.Model):
    """Equipment repair history table"""
    __tablename__ = 'equipment_repair_history'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    equipment_id = db.Column(db.Integer, db.ForeignKey('equipment_assets.id'), nullable=False, index=True)
    request_id = db.Column(db.Integer, db.ForeignKey('repair_requests.id'), nullable=True)
    repair_date = db.Column(db.DateTime, nullable=False, index=True)
    worker_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    fault_description = db.Column(db.Text, nullable=False)
    repair_action = db.Column(db.Text, nullable=False)
    parts_used = db.Column(db.Text, nullable=True)  # JSON array with part_id and quantity
    rating = db.Column(db.Integer, nullable=True)  # Rating: 1-5
    result = db.Column(db.String(20), default='completed')  # completed/pending_parts/cannot_fix
    images = db.Column(db.Text, nullable=True)  # JSON array
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    worker = db.relationship('User', foreign_keys=[worker_id])
    repair_request = db.relationship('RepairRequest', foreign_keys=[request_id])
    
    def get_parts_used(self):
        if self.parts_used:
            try:
                return json.loads(self.parts_used)
            except:
                return []
        return []
    
    def get_images(self):
        if self.images:
            try:
                return json.loads(self.images)
            except:
                return []
        return []
    
    def to_dict(self):
        return {
            'id': self.id,
            'equipment_id': self.equipment_id,
            'request_id': self.request_id,
            'repair_date': self.repair_date.strftime('%Y-%m-%d %H:%M:%S') if self.repair_date else None,
            'worker_id': self.worker_id,
            'worker_name': self.worker.username if self.worker else None,
            'fault_description': self.fault_description,
            'repair_action': self.repair_action,
            'parts_used': self.get_parts_used(),
            'rating': self.rating,
            'result': self.result,
            'images': self.get_images(),
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None
        }


class SparePartInventory(db.Model):
    """Spare parts inventory table"""
    __tablename__ = 'spare_parts_inventory'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    part_code = db.Column(db.String(50), unique=True, nullable=False, index=True)
    part_name = db.Column(db.String(200), nullable=False)
    category = db.Column(db.String(50), nullable=True, index=True)  # 电器/水管/五金/耗材等
    specification = db.Column(db.String(200), nullable=True)
    unit = db.Column(db.String(20), default='个')
    current_stock = db.Column(db.Integer, default=0, index=True)
    min_stock = db.Column(db.Integer, default=10)
    max_stock = db.Column(db.Integer, default=100)
    unit_price = db.Column(db.Float, default=0.0)
    supplier = db.Column(db.String(100), nullable=True)
    storage_location = db.Column(db.String(100), nullable=True)
    status = db.Column(db.String(20), default='active')  # active/discontinued
    remarks = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    transactions = db.relationship('InventoryTransaction', backref='part', lazy='dynamic')
    
    @property
    def is_low_stock(self):
        return self.current_stock <= self.min_stock
    
    @property
    def stock_value(self):
        return self.current_stock * self.unit_price
    
    def to_dict(self):
        return {
            'id': self.id,
            'part_code': self.part_code,
            'part_name': self.part_name,
            'category': self.category,
            'specification': self.specification,
            'unit': self.unit,
            'current_stock': self.current_stock,
            'min_stock': self.min_stock,
            'max_stock': self.max_stock,
            'unit_price': self.unit_price,
            'supplier': self.supplier,
            'storage_location': self.storage_location,
            'status': self.status,
            'is_low_stock': self.is_low_stock,
            'stock_value': self.stock_value,
            'remarks': self.remarks,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None,
            'updated_at': self.updated_at.strftime('%Y-%m-%d %H:%M:%S') if self.updated_at else None
        }


class InventoryTransaction(db.Model):
    """Inventory transaction table"""
    __tablename__ = 'inventory_transactions'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    part_id = db.Column(db.Integer, db.ForeignKey('spare_parts_inventory.id'), nullable=False, index=True)
    transaction_type = db.Column(db.String(20), nullable=False, index=True)  # in/out/adjust
    quantity = db.Column(db.Integer, nullable=False)
    before_stock = db.Column(db.Integer, nullable=False)
    after_stock = db.Column(db.Integer, nullable=False)
    related_work_order_id = db.Column(db.Integer, db.ForeignKey('work_orders.id'), nullable=True)
    operator_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    reason = db.Column(db.String(200), nullable=True)
    reference_number = db.Column(db.String(50), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    
    # Relationships
    operator = db.relationship('User', foreign_keys=[operator_id])
    work_order = db.relationship('WorkOrder', foreign_keys=[related_work_order_id])
    
    def to_dict(self):
        # Resolve work order number from different sources
        work_order_number = None
        # First try the direct work_order relationship
        if self.work_order:
            # work_order -> repair_request -> request_number
            if self.work_order.request:
                work_order_number = self.work_order.request.request_number
        # If no work_order relationship, use reference_number (for maintenance orders)
        elif self.reference_number:
            work_order_number = self.reference_number
        
        return {
            'id': self.id,
            'part_id': self.part_id,
            'part_code': self.part.part_code if self.part else None,
            'part_name': self.part.part_name if self.part else None,
            'transaction_type': self.transaction_type,
            'quantity': self.quantity,
            'stock_before': self.before_stock,
            'stock_after': self.after_stock,
            'related_work_order_id': self.related_work_order_id,
            'related_work_order_number': work_order_number,
            'operator_id': self.operator_id,
            'operator_name': self.operator.username if self.operator else None,
            'reason': self.reason,
            'reference_number': self.reference_number,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None
        }


class EquipmentMaintenance(db.Model):
    """Equipment maintenance work order table"""
    __tablename__ = 'equipment_maintenance'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    maintenance_number = db.Column(db.String(50), unique=True, nullable=False, index=True)
    equipment_id = db.Column(db.Integer, db.ForeignKey('equipment_assets.id'), nullable=False, index=True)
    title = db.Column(db.String(200), nullable=False)
    fault_description = db.Column(db.Text, nullable=False)
    urgency_level = db.Column(db.String(20), default='medium')  # low/medium/high
    expected_completion_time = db.Column(db.DateTime, nullable=True)
    status = db.Column(db.String(20), default='pending')  # pending/assigned/in_progress/completed/cancelled
    assigned_worker_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    repair_action = db.Column(db.Text, nullable=True)
    parts_used = db.Column(db.Text, nullable=True)  # JSON array
    rating = db.Column(db.Integer, nullable=True)  # Rating: 1-5
    images = db.Column(db.Text, nullable=True)  # JSON array
    completed_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    assigned_worker = db.relationship('User', foreign_keys=[assigned_worker_id])
    created_by_user = db.relationship('User', foreign_keys=[created_by])
    
    def get_parts_used(self):
        if self.parts_used:
            try:
                return json.loads(self.parts_used)
            except:
                return []
        return []
    
    def get_images(self):
        if self.images:
            try:
                return json.loads(self.images)
            except:
                return []
        return []
    
    def to_dict(self):
        return {
            'id': self.id,
            'maintenance_number': self.maintenance_number,
            'equipment_id': self.equipment_id,
            'equipment_name': self.equipment.equipment_name if self.equipment else None,
            'asset_code': self.equipment.asset_code if self.equipment else None,
            'title': self.title,
            'fault_description': self.fault_description,
            'urgency_level': self.urgency_level,
            'expected_completion_time': self.expected_completion_time.strftime('%Y-%m-%d %H:%M:%S') if self.expected_completion_time else None,
            'status': self.status,
            'assigned_worker_id': self.assigned_worker_id,
            'assigned_worker_name': self.assigned_worker.username if self.assigned_worker else None,
            'created_by': self.created_by,
            'created_by_name': self.created_by_user.username if self.created_by_user else None,
            'repair_action': self.repair_action,
            'parts_used': self.get_parts_used(),
            'rating': self.rating,
            'images': self.get_images(),
            'completed_at': self.completed_at.strftime('%Y-%m-%d %H:%M:%S') if self.completed_at else None,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None,
            'updated_at': self.updated_at.strftime('%Y-%m-%d %H:%M:%S') if self.updated_at else None
        }
