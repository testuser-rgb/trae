"""
仓库数据验证模式
"""
from marshmallow import Schema, fields, validate


class WarehouseSchema(Schema):
    """仓库验证模式"""
    
    id = fields.Int(dump_only=True)
    code = fields.Str(
        required=True,
        validate=validate.Length(min=1, max=50),
        error_messages={'required': '仓库编码不能为空'}
    )
    name = fields.Str(
        required=True,
        validate=validate.Length(min=1, max=200),
        error_messages={'required': '仓库名称不能为空'}
    )
    address = fields.Str(
        allow_none=True,
        validate=validate.Length(max=500)
    )
    manager = fields.Str(
        allow_none=True,
        validate=validate.Length(max=100)
    )
    contact = fields.Str(
        allow_none=True,
        validate=validate.Length(max=50)
    )
    is_active = fields.Bool(missing=True)
    created_at = fields.DateTime(dump_only=True)
    updated_at = fields.DateTime(dump_only=True)
    created_by = fields.Int(dump_only=True)
    updated_by = fields.Int(dump_only=True)
    
    class Meta:
        ordered = True


class WarehouseUpdateSchema(Schema):
    """仓库更新验证模式（所有字段可选）"""
    
    code = fields.Str(validate=validate.Length(min=1, max=50))
    name = fields.Str(validate=validate.Length(min=1, max=200))
    address = fields.Str(allow_none=True, validate=validate.Length(max=500))
    manager = fields.Str(allow_none=True, validate=validate.Length(max=100))
    contact = fields.Str(allow_none=True, validate=validate.Length(max=50))
    is_active = fields.Bool()
    
    class Meta:
        ordered = True
