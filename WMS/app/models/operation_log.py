"""
操作日志模型
"""
from datetime import datetime
from app import db


class OperationLog(db.Model):
    """操作日志表"""
    __tablename__ = 'operation_logs'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, nullable=False, comment='操作用户ID')
    operation_time = db.Column(db.DateTime, default=datetime.utcnow, index=True, comment='操作时间')
    operation_type = db.Column(db.String(50), nullable=False, comment='操作类型（CREATE-创建, UPDATE-更新, DELETE-删除, APPROVE-审核）')
    target_type = db.Column(db.String(50), nullable=False, comment='操作对象类型（PRODUCT-商品, INBOUND_ORDER-入库单等）')
    target_id = db.Column(db.Integer, nullable=False, comment='操作对象ID')
    operation_content = db.Column(db.JSON, comment='操作内容详情')
    ip_address = db.Column(db.String(50), comment='IP地址')
    
    # 索引
    __table_args__ = (
        db.Index('idx_user_time', 'user_id', 'operation_time'),
        db.Index('idx_target', 'target_type', 'target_id'),
    )
    
    def __repr__(self):
        return f'<OperationLog user_id={self.user_id} type={self.operation_type} target={self.target_type}:{self.target_id}>'
    
    def to_dict(self):
        """转换为字典"""
        return {
            'id': self.id,
            'user_id': self.user_id,
            'operation_time': self.operation_time.isoformat() if self.operation_time else None,
            'operation_type': self.operation_type,
            'target_type': self.target_type,
            'target_id': self.target_id,
            'operation_content': self.operation_content,
            'ip_address': self.ip_address
        }
