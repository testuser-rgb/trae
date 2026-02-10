"""
库位数据验证模式
"""
from marshmallow import Schema, fields, validate, validates, ValidationError


class LocationSchema(Schema):
    """库位验证模式"""
    
    id = fields.Int(dump_only=True)
    code = fields.Str(
        required=True,
        validate=validate.Length(min=1, max=50),
        error_messages={'required': '库位编码不能为空'}
    )
    warehouse_id = fields.Int(
        required=True,
        error_messages={'required': '仓库ID不能为空'}
    )
    name = fields.Str(
        required=True,
        validate=validate.Length(min=1, max=200),
        error_messages={'required': '库位名称不能为空'}
    )
    location_type = fields.Str(
        allow_none=True,
        validate=validate.Length(max=50)
    )
    capacity = fields.Int(
        allow_none=True,
        validate=validate.Range(min=0)
    )
    is_active = fields.Bool(missing=True)
    created_at = fields.DateTime(dump_only=True)
    updated_at = fields.DateTime(dump_only=True)
    created_by = fields.Int(dump_only=True)
    updated_by = fields.Int(dump_only=True)
    
    @validates('capacity')
    def validate_capacity(self, value):
        """验证容量为非负整数"""
        if value is not None and value < 0:
            raise ValidationError('容量必须为非负整数')
    
    class Meta:
        ordered = True


class LocationUpdateSchema(Schema):
    """库位更新验证模式（所有字段可选）"""
    
    code = fields.Str(validate=validate.Length(min=1, max=50))
    warehouse_id = fields.Int()
    name = fields.Str(validate=validate.Length(min=1, max=200))
    location_type = fields.Str(allow_none=True, validate=validate.Length(max=50))
    capacity = fields.Int(allow_none=True, validate=validate.Range(min=0))
    is_active = fields.Bool()
    
    @validates('capacity')
    def validate_capacity(self, value):
        """验证容量为非负整数"""
        if value is not None and value < 0:
            raise ValidationError('容量必须为非负整数')
    
    class Meta:
        ordered = True
