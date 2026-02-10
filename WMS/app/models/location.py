"""
库位模型
"""
from datetime import datetime
from app import db


class Location(db.Model):
    """库位表"""
    __tablename__ = 'locations'
    
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(50), unique=True, nullable=False, index=True, comment='库位编码')
    warehouse_id = db.Column(db.Integer, db.ForeignKey('warehouses.id'), nullable=False, comment='所属仓库ID')
    name = db.Column(db.String(200), nullable=False, comment='库位名称')
    location_type = db.Column(db.String(50), comment='库位类型（货架、地堆、冷库等）')
    capacity = db.Column(db.Integer, comment='容量')
    is_active = db.Column(db.Boolean, default=True, comment='是否启用')
    created_at = db.Column(db.DateTime, default=datetime.utcnow, comment='创建时间')
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, comment='更新时间')
    created_by = db.Column(db.Integer, comment='创建人ID')
    updated_by = db.Column(db.Integer, comment='更新人ID')
    
    # 关系
    inventories = db.relationship('Inventory', backref='location', lazy='dynamic')
    
    def __repr__(self):
        return f'<Location {self.code}: {self.name}>'
    
    def to_dict(self):
        """转换为字典"""
        return {
            'id': self.id,
            'code': self.code,
            'warehouse_id': self.warehouse_id,
            'name': self.name,
            'location_type': self.location_type,
            'capacity': self.capacity,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'created_by': self.created_by,
            'updated_by': self.updated_by
        }
