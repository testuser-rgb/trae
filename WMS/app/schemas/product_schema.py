"""
商品数据验证模式
"""
from marshmallow import Schema, fields, validate, validates, ValidationError


class ProductSchema(Schema):
    """商品验证模式"""
    
    id = fields.Int(dump_only=True)
    code = fields.Str(
        required=True,
        validate=validate.Length(min=1, max=50),
        error_messages={'required': '商品编码不能为空'}
    )
    name = fields.Str(
        required=True,
        validate=validate.Length(min=1, max=200),
        error_messages={'required': '商品名称不能为空'}
    )
    specification = fields.Str(
        allow_none=True,
        validate=validate.Length(max=200)
    )
    unit = fields.Str(
        required=True,
        validate=validate.Length(min=1, max=20),
        error_messages={'required': '单位不能为空'}
    )
    category = fields.Str(
        allow_none=True,
        validate=validate.Length(max=100)
    )
    description = fields.Str(allow_none=True)
    is_active = fields.Bool(missing=True)
    created_at = fields.DateTime(dump_only=True)
    updated_at = fields.DateTime(dump_only=True)
    created_by = fields.Int(dump_only=True)
    updated_by = fields.Int(dump_only=True)
    
    class Meta:
        ordered = True


class ProductUpdateSchema(Schema):
    """商品更新验证模式（所有字段可选）"""
    
    code = fields.Str(validate=validate.Length(min=1, max=50))
    name = fields.Str(validate=validate.Length(min=1, max=200))
    specification = fields.Str(allow_none=True, validate=validate.Length(max=200))
    unit = fields.Str(validate=validate.Length(min=1, max=20))
    category = fields.Str(allow_none=True, validate=validate.Length(max=100))
    description = fields.Str(allow_none=True)
    is_active = fields.Bool()
    
    class Meta:
        ordered = True
