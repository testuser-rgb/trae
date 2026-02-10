"""
出库单数据验证模式
"""
from marshmallow import Schema, fields, validate, validates, validates_schema, ValidationError


class OutboundOrderItemSchema(Schema):
    """出库单明细验证模式"""
    
    id = fields.Int(dump_only=True)
    outbound_order_id = fields.Int(dump_only=True)
    product_id = fields.Int(
        required=True,
        error_messages={'required': '商品ID不能为空'}
    )
    location_id = fields.Int(
        required=True,
        error_messages={'required': '库位ID不能为空'}
    )
    quantity = fields.Int(
        required=True,
        validate=validate.Range(min=1),
        error_messages={'required': '数量不能为空'}
    )
    
    @validates('quantity')
    def validate_quantity(self, value):
        """验证数量为正整数"""
        if value <= 0:
            raise ValidationError('数量必须为正整数')
    
    class Meta:
        ordered = True


class OutboundOrderSchema(Schema):
    """出库单验证模式"""
    
    id = fields.Int(dump_only=True)
    order_no = fields.Str(dump_only=True)  # 单据号由系统生成
    order_type = fields.Str(
        required=True,
        validate=validate.OneOf(['SALES', 'TRANSFER']),
        error_messages={'required': '出库类型不能为空'}
    )
    warehouse_id = fields.Int(
        required=True,
        error_messages={'required': '源仓库ID不能为空'}
    )
    customer_id = fields.Int(allow_none=True)
    target_warehouse_id = fields.Int(allow_none=True)
    status = fields.Str(dump_only=True)  # 状态由系统管理
    total_quantity = fields.Int(dump_only=True)  # 总数量由系统计算
    remark = fields.Str(allow_none=True)
    items = fields.List(
        fields.Nested(OutboundOrderItemSchema),
        required=True,
        validate=validate.Length(min=1),
        error_messages={'required': '出库单明细不能为空'}
    )
    created_at = fields.DateTime(dump_only=True)
    created_by = fields.Int(dump_only=True)
    approved_at = fields.DateTime(dump_only=True)
    approved_by = fields.Int(dump_only=True)
    
    @validates_schema
    def validate_order_type_fields(self, data, **kwargs):
        """根据出库类型验证必填字段"""
        order_type = data.get('order_type')
        
        if order_type == 'SALES':
            # 订单出库必须有客户
            if not data.get('customer_id'):
                raise ValidationError('订单出库必须指定客户', 'customer_id')
        
        elif order_type == 'TRANSFER':
            # 调拨出库必须有目标仓库
            if not data.get('target_warehouse_id'):
                raise ValidationError('调拨出库必须指定目标仓库', 'target_warehouse_id')
    
    class Meta:
        ordered = True


class SalesOutboundOrderSchema(Schema):
    """订单出库单验证模式（简化版）"""
    
    warehouse_id = fields.Int(
        required=True,
        error_messages={'required': '源仓库ID不能为空'}
    )
    customer_id = fields.Int(
        required=True,
        error_messages={'required': '客户ID不能为空'}
    )
    remark = fields.Str(allow_none=True)
    items = fields.List(
        fields.Nested(OutboundOrderItemSchema),
        required=True,
        validate=validate.Length(min=1),
        error_messages={'required': '出库单明细不能为空'}
    )
    
    class Meta:
        ordered = True


class TransferOutboundOrderSchema(Schema):
    """调拨出库单验证模式（简化版）"""
    
    warehouse_id = fields.Int(
        required=True,
        error_messages={'required': '源仓库ID不能为空'}
    )
    target_warehouse_id = fields.Int(
        required=True,
        error_messages={'required': '目标仓库ID不能为空'}
    )
    remark = fields.Str(allow_none=True)
    items = fields.List(
        fields.Nested(OutboundOrderItemSchema),
        required=True,
        validate=validate.Length(min=1),
        error_messages={'required': '出库单明细不能为空'}
    )
    
    class Meta:
        ordered = True
