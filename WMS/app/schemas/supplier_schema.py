"""
供应商数据验证模式
"""
from marshmallow import Schema, fields, validate


class SupplierSchema(Schema):
    """供应商验证模式"""
    
    id = fields.Int(dump_only=True)
    code = fields.Str(
        required=True,
        validate=validate.Length(min=1, max=50),
        error_messages={'required': '供应商编码不能为空'}
    )
    name = fields.Str(
        required=True,
        validate=validate.Length(min=1, max=200),
        error_messages={'required': '供应商名称不能为空'}
    )
    contact_person = fields.Str(
        allow_none=True,
        validate=validate.Length(max=100)
    )
    contact_phone = fields.Str(
        allow_none=True,
        validate=validate.Length(max=50)
    )
    contact_email = fields.Email(
        allow_none=True,
        validate=validate.Length(max=100)
    )
    address = fields.Str(
        allow_none=True,
        validate=validate.Length(max=500)
    )
    is_active = fields.Bool(missing=True)
    created_at = fields.DateTime(dump_only=True)
    updated_at = fields.DateTime(dump_only=True)
    created_by = fields.Int(dump_only=True)
    updated_by = fields.Int(dump_only=True)
    
    class Meta:
        ordered = True


class SupplierUpdateSchema(Schema):
    """供应商更新验证模式（所有字段可选）"""
    
    code = fields.Str(validate=validate.Length(min=1, max=50))
    name = fields.Str(validate=validate.Length(min=1, max=200))
    contact_person = fields.Str(allow_none=True, validate=validate.Length(max=100))
    contact_phone = fields.Str(allow_none=True, validate=validate.Length(max=50))
    contact_email = fields.Email(allow_none=True, validate=validate.Length(max=100))
    address = fields.Str(allow_none=True, validate=validate.Length(max=500))
    is_active = fields.Bool()
    
    class Meta:
        ordered = True
