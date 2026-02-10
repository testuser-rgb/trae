"""
入库单数据验证模式
"""
from marshmallow import Schema, fields, validate, validates, validates_schema, ValidationError


class InboundOrderItemSchema(Schema):
    """入库单明细验证模式"""
    
    id = fields.Int(dump_only=True)
    inbound_order_id = fields.Int(dump_only=True)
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


class InboundOrderSchema(Schema):
    """入库单验证模式"""
    
    id = fields.Int(dump_only=True)
    order_no = fields.Str(dump_only=True)  # 单据号由系统生成
    order_type = fields.Str(
        required=True,
        validate=validate.OneOf(['PURCHASE', 'RETURN', 'TRANSFER']),
        error_messages={'required': '入库类型不能为空'}
    )
    warehouse_id = fields.Int(
        required=True,
        error_messages={'required': '目标仓库ID不能为空'}
    )
    supplier_id = fields.Int(allow_none=True)
    customer_id = fields.Int(allow_none=True)
    source_warehouse_id = fields.Int(allow_none=True)
    related_outbound_order_id = fields.Int(allow_none=True)
    status = fields.Str(dump_only=True)  # 状态由系统管理
    total_quantity = fields.Int(dump_only=True)  # 总数量由系统计算
    remark = fields.Str(allow_none=True)
    items = fields.List(
        fields.Nested(InboundOrderItemSchema),
        required=True,
        validate=validate.Length(min=1),
        error_messages={'required': '入库单明细不能为空'}
    )
    created_at = fields.DateTime(dump_only=True)
    created_by = fields.Int(dump_only=True)
    approved_at = fields.DateTime(dump_only=True)
    approved_by = fields.Int(dump_only=True)
    
    @validates_schema
    def validate_order_type_fields(self, data, **kwargs):
        """根据入库类型验证必填字段"""
        order_type = data.get('order_type')
        
        if order_type == 'PURCHASE':
            # 采购入库必须有供应商
            if not data.get('supplier_id'):
                raise ValidationError('采购入库必须指定供应商', 'supplier_id')
        
        elif order_type == 'RETURN':
            # 退货入库必须有客户和关联出库单
            if not data.get('customer_id'):
                raise ValidationError('退货入库必须指定客户', 'customer_id')
            if not data.get('related_outbound_order_id'):
                raise ValidationError('退货入库必须指定关联出库单', 'related_outbound_order_id')
        
        elif order_type == 'TRANSFER':
            # 调拨入库必须有源仓库和关联出库单
            if not data.get('source_warehouse_id'):
                raise ValidationError('调拨入库必须指定源仓库', 'source_warehouse_id')
            if not data.get('related_outbound_order_id'):
                raise ValidationError('调拨入库必须指定关联出库单', 'related_outbound_order_id')
    
    class Meta:
        ordered = True


class PurchaseInboundOrderSchema(Schema):
    """采购入库单验证模式（简化版）"""
    
    warehouse_id = fields.Int(
        required=True,
        error_messages={'required': '目标仓库ID不能为空'}
    )
    supplier_id = fields.Int(
        required=True,
        error_messages={'required': '供应商ID不能为空'}
    )
    remark = fields.Str(allow_none=True)
    items = fields.List(
        fields.Nested(InboundOrderItemSchema),
        required=True,
        validate=validate.Length(min=1),
        error_messages={'required': '入库单明细不能为空'}
    )
    
    class Meta:
        ordered = True


class ReturnInboundOrderSchema(Schema):
    """退货入库单验证模式（简化版）"""
    
    warehouse_id = fields.Int(
        required=True,
        error_messages={'required': '目标仓库ID不能为空'}
    )
    customer_id = fields.Int(
        required=True,
        error_messages={'required': '客户ID不能为空'}
    )
    related_outbound_order_id = fields.Int(
        required=True,
        error_messages={'required': '关联出库单ID不能为空'}
    )
    remark = fields.Str(allow_none=True)
    items = fields.List(
        fields.Nested(InboundOrderItemSchema),
        required=True,
        validate=validate.Length(min=1),
        error_messages={'required': '入库单明细不能为空'}
    )
    
    class Meta:
        ordered = True


class TransferInboundOrderSchema(Schema):
    """调拨入库单验证模式（简化版）"""
    
    warehouse_id = fields.Int(
        required=True,
        error_messages={'required': '目标仓库ID不能为空'}
    )
    source_warehouse_id = fields.Int(
        required=True,
        error_messages={'required': '源仓库ID不能为空'}
    )
    related_outbound_order_id = fields.Int(
        required=True,
        error_messages={'required': '关联出库单ID不能为空'}
    )
    remark = fields.Str(allow_none=True)
    items = fields.List(
        fields.Nested(InboundOrderItemSchema),
        required=True,
        validate=validate.Length(min=1),
        error_messages={'required': '入库单明细不能为空'}
    )
    
    class Meta:
        ordered = True
