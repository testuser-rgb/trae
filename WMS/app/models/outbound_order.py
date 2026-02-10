"""
出库单模型
"""
from datetime import datetime
from app import db


class OutboundOrder(db.Model):
    """出库单表"""
    __tablename__ = 'outbound_orders'
    
    id = db.Column(db.Integer, primary_key=True)
    order_no = db.Column(db.String(50), unique=True, nullable=False, index=True, comment='出库单号')
    order_type = db.Column(db.String(20), nullable=False, comment='出库类型（SALES-订单出库, TRANSFER-调拨出库）')
    warehouse_id = db.Column(db.Integer, db.ForeignKey('warehouses.id'), nullable=False, comment='源仓库ID')
    customer_id = db.Column(db.Integer, db.ForeignKey('customers.id'), comment='客户ID（订单出库时使用）')
    target_warehouse_id = db.Column(db.Integer, db.ForeignKey('warehouses.id'), comment='目标仓库ID（调拨出库时使用）')
    status = db.Column(db.String(20), nullable=False, default='PENDING', comment='状态（PENDING-待审核, APPROVED-已审核, COMPLETED-已完成, WAITING_INBOUND-待入库）')
    total_quantity = db.Column(db.Integer, default=0, comment='总数量')
    remark = db.Column(db.Text, comment='备注')
    created_at = db.Column(db.DateTime, default=datetime.utcnow, comment='创建时间')
    created_by = db.Column(db.Integer, nullable=False, comment='创建人ID')
    approved_at = db.Column(db.DateTime, comment='审核时间')
    approved_by = db.Column(db.Integer, comment='审核人ID')
    
    # 关系
    warehouse = db.relationship('Warehouse', foreign_keys=[warehouse_id], backref='outbound_orders')
    customer = db.relationship('Customer', backref='outbound_orders')
    target_warehouse = db.relationship('Warehouse', foreign_keys=[target_warehouse_id])
    items = db.relationship('OutboundOrderItem', backref='outbound_order', lazy='dynamic', cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<OutboundOrder {self.order_no} type={self.order_type} status={self.status}>'
    
    def to_dict(self):
        """转换为字典"""
        return {
            'id': self.id,
            'order_no': self.order_no,
            'order_type': self.order_type,
            'warehouse_id': self.warehouse_id,
            'customer_id': self.customer_id,
            'target_warehouse_id': self.target_warehouse_id,
            'status': self.status,
            'total_quantity': self.total_quantity,
            'remark': self.remark,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'created_by': self.created_by,
            'approved_at': self.approved_at.isoformat() if self.approved_at else None,
            'approved_by': self.approved_by
        }


class OutboundOrderItem(db.Model):
    """出库单明细表"""
    __tablename__ = 'outbound_order_items'
    
    id = db.Column(db.Integer, primary_key=True)
    outbound_order_id = db.Column(db.Integer, db.ForeignKey('outbound_orders.id'), nullable=False, comment='出库单ID')
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False, comment='商品ID')
    location_id = db.Column(db.Integer, db.ForeignKey('locations.id'), nullable=False, comment='库位ID')
    quantity = db.Column(db.Integer, nullable=False, comment='数量')
    
    # 关系
    product = db.relationship('Product', backref='outbound_order_items')
    location = db.relationship('Location', backref='outbound_order_items')
    
    def __repr__(self):
        return f'<OutboundOrderItem order_id={self.outbound_order_id} product_id={self.product_id} quantity={self.quantity}>'
    
    def to_dict(self):
        """转换为字典"""
        return {
            'id': self.id,
            'outbound_order_id': self.outbound_order_id,
            'product_id': self.product_id,
            'location_id': self.location_id,
            'quantity': self.quantity
        }
