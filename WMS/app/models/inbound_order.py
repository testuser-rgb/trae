"""
入库单模型
"""
from datetime import datetime
from app import db


class InboundOrder(db.Model):
    """入库单表"""
    __tablename__ = 'inbound_orders'
    
    id = db.Column(db.Integer, primary_key=True)
    order_no = db.Column(db.String(50), unique=True, nullable=False, index=True, comment='入库单号')
    order_type = db.Column(db.String(20), nullable=False, comment='入库类型（PURCHASE-采购, RETURN-退货, TRANSFER-调拨）')
    warehouse_id = db.Column(db.Integer, db.ForeignKey('warehouses.id'), nullable=False, comment='目标仓库ID')
    supplier_id = db.Column(db.Integer, db.ForeignKey('suppliers.id'), comment='供应商ID（采购入库时使用）')
    customer_id = db.Column(db.Integer, db.ForeignKey('customers.id'), comment='客户ID（退货入库时使用）')
    source_warehouse_id = db.Column(db.Integer, db.ForeignKey('warehouses.id'), comment='源仓库ID（调拨入库时使用）')
    related_outbound_order_id = db.Column(db.Integer, db.ForeignKey('outbound_orders.id'), comment='关联出库单ID（退货或调拨时使用）')
    status = db.Column(db.String(20), nullable=False, default='PENDING', comment='状态（PENDING-待审核, APPROVED-已审核, COMPLETED-已完成）')
    total_quantity = db.Column(db.Integer, default=0, comment='总数量')
    remark = db.Column(db.Text, comment='备注')
    created_at = db.Column(db.DateTime, default=datetime.utcnow, comment='创建时间')
    created_by = db.Column(db.Integer, nullable=False, comment='创建人ID')
    approved_at = db.Column(db.DateTime, comment='审核时间')
    approved_by = db.Column(db.Integer, comment='审核人ID')
    
    # 关系
    warehouse = db.relationship('Warehouse', foreign_keys=[warehouse_id], backref='inbound_orders')
    supplier = db.relationship('Supplier', backref='inbound_orders')
    customer = db.relationship('Customer', backref='inbound_orders')
    source_warehouse = db.relationship('Warehouse', foreign_keys=[source_warehouse_id])
    related_outbound_order = db.relationship('OutboundOrder', foreign_keys=[related_outbound_order_id], backref='related_inbound_orders')
    items = db.relationship('InboundOrderItem', backref='inbound_order', lazy='dynamic', cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<InboundOrder {self.order_no} type={self.order_type} status={self.status}>'
    
    def to_dict(self):
        """转换为字典"""
        return {
            'id': self.id,
            'order_no': self.order_no,
            'order_type': self.order_type,
            'warehouse_id': self.warehouse_id,
            'supplier_id': self.supplier_id,
            'customer_id': self.customer_id,
            'source_warehouse_id': self.source_warehouse_id,
            'related_outbound_order_id': self.related_outbound_order_id,
            'status': self.status,
            'total_quantity': self.total_quantity,
            'remark': self.remark,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'created_by': self.created_by,
            'approved_at': self.approved_at.isoformat() if self.approved_at else None,
            'approved_by': self.approved_by
        }


class InboundOrderItem(db.Model):
    """入库单明细表"""
    __tablename__ = 'inbound_order_items'
    
    id = db.Column(db.Integer, primary_key=True)
    inbound_order_id = db.Column(db.Integer, db.ForeignKey('inbound_orders.id'), nullable=False, comment='入库单ID')
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False, comment='商品ID')
    location_id = db.Column(db.Integer, db.ForeignKey('locations.id'), nullable=False, comment='库位ID')
    quantity = db.Column(db.Integer, nullable=False, comment='数量')
    
    # 关系
    product = db.relationship('Product', backref='inbound_order_items')
    location = db.relationship('Location', backref='inbound_order_items')
    
    def __repr__(self):
        return f'<InboundOrderItem order_id={self.inbound_order_id} product_id={self.product_id} quantity={self.quantity}>'
    
    def to_dict(self):
        """转换为字典"""
        return {
            'id': self.id,
            'inbound_order_id': self.inbound_order_id,
            'product_id': self.product_id,
            'location_id': self.location_id,
            'quantity': self.quantity
        }
