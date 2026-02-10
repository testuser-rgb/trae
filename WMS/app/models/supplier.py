"""
供应商模型
"""
from datetime import datetime
from app import db


class Supplier(db.Model):
    """供应商表"""
    __tablename__ = 'suppliers'
    
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(50), unique=True, nullable=False, index=True, comment='供应商编码')
    name = db.Column(db.String(200), nullable=False, comment='供应商名称')
    contact_person = db.Column(db.String(100), comment='联系人')
    contact_phone = db.Column(db.String(50), comment='联系电话')
    contact_email = db.Column(db.String(100), comment='联系邮箱')
    address = db.Column(db.String(500), comment='地址')
    is_active = db.Column(db.Boolean, default=True, comment='是否启用')
    created_at = db.Column(db.DateTime, default=datetime.utcnow, comment='创建时间')
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, comment='更新时间')
    created_by = db.Column(db.Integer, comment='创建人ID')
    updated_by = db.Column(db.Integer, comment='更新人ID')
    
    def __repr__(self):
        return f'<Supplier {self.code}: {self.name}>'
    
    def to_dict(self):
        """转换为字典"""
        return {
            'id': self.id,
            'code': self.code,
            'name': self.name,
            'contact_person': self.contact_person,
            'contact_phone': self.contact_phone,
            'contact_email': self.contact_email,
            'address': self.address,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'created_by': self.created_by,
            'updated_by': self.updated_by
        }
