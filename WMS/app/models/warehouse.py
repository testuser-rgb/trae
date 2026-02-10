"""
仓库模型
"""
from datetime import datetime
from app import db


class Warehouse(db.Model):
    """仓库表"""
    __tablename__ = 'warehouses'
    
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(50), unique=True, nullable=False, index=True, comment='仓库编码')
    name = db.Column(db.String(200), nullable=False, comment='仓库名称')
    address = db.Column(db.String(500), comment='地址')
    manager = db.Column(db.String(100), comment='负责人')
    contact = db.Column(db.String(50), comment='联系方式')
    is_active = db.Column(db.Boolean, default=True, comment='是否启用')
    created_at = db.Column(db.DateTime, default=datetime.utcnow, comment='创建时间')
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, comment='更新时间')
    created_by = db.Column(db.Integer, comment='创建人ID')
    updated_by = db.Column(db.Integer, comment='更新人ID')
    
    # 关系
    locations = db.relationship('Location', backref='warehouse', lazy='dynamic')
    
    def __repr__(self):
        return f'<Warehouse {self.code}: {self.name}>'
    
    def to_dict(self):
        """转换为字典"""
        return {
            'id': self.id,
            'code': self.code,
            'name': self.name,
            'address': self.address,
            'manager': self.manager,
            'contact': self.contact,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'created_by': self.created_by,
            'updated_by': self.updated_by
        }
