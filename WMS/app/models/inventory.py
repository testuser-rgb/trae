"""
库存模型
"""
from datetime import datetime
from app import db


class Inventory(db.Model):
    """库存表"""
    __tablename__ = 'inventory'
    
    id = db.Column(db.Integer, primary_key=True)
    location_id = db.Column(db.Integer, db.ForeignKey('locations.id'), nullable=False, comment='库位ID')
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False, comment='商品ID')
    quantity = db.Column(db.Integer, nullable=False, default=0, comment='库存数量')
    last_updated = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, comment='最后更新时间')
    
    # 关系
    product = db.relationship('Product', backref='inventories')
    
    # 唯一约束和索引
    __table_args__ = (
        db.UniqueConstraint('location_id', 'product_id', name='uq_location_product'),
        db.Index('idx_product_location', 'product_id', 'location_id'),
    )
    
    def __repr__(self):
        return f'<Inventory location_id={self.location_id} product_id={self.product_id} quantity={self.quantity}>'
    
    def to_dict(self):
        """转换为字典"""
        return {
            'id': self.id,
            'location_id': self.location_id,
            'product_id': self.product_id,
            'quantity': self.quantity,
            'last_updated': self.last_updated.isoformat() if self.last_updated else None
        }
