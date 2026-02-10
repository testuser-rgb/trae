"""
数据验证工具模块
提供数量验证、日期验证、必填字段验证、唯一性验证等功能
"""
from datetime import datetime
from typing import Any, Optional, Type
from sqlalchemy.orm import Session
from app import db


class ValidationError(Exception):
    """验证错误异常"""
    def __init__(self, message: str, field: Optional[str] = None):
        self.message = message
        self.field = field
        super().__init__(self.message)


def validate_quantity(quantity: Any, field_name: str = "数量") -> int:
    """
    验证数量是否为正整数
    
    Args:
        quantity: 待验证的数量值
        field_name: 字段名称，用于错误消息
        
    Returns:
        int: 验证通过的数量值
        
    Raises:
        ValidationError: 如果数量不是正整数
        
    需求：14.1
    """
    try:
        qty = int(quantity)
    except (TypeError, ValueError):
        raise ValidationError(
            f"{field_name}必须是整数",
            field=field_name
        )
    
    if qty <= 0:
        raise ValidationError(
            f"{field_name}必须是正整数",
            field=field_name
        )
    
    return qty


def validate_date(date_value: Any, field_name: str = "日期") -> datetime:
    """
    验证日期格式的正确性
    
    Args:
        date_value: 待验证的日期值（可以是字符串或datetime对象）
        field_name: 字段名称，用于错误消息
        
    Returns:
        datetime: 验证通过的日期对象
        
    Raises:
        ValidationError: 如果日期格式不正确
        
    需求：14.2
    """
    if isinstance(date_value, datetime):
        return date_value
    
    if not isinstance(date_value, str):
        raise ValidationError(
            f"{field_name}必须是字符串或datetime对象",
            field=field_name
        )
    
    # 支持多种日期格式
    date_formats = [
        '%Y-%m-%d',
        '%Y-%m-%d %H:%M:%S',
        '%Y/%m/%d',
        '%Y/%m/%d %H:%M:%S',
        '%Y-%m-%dT%H:%M:%S',
        '%Y-%m-%dT%H:%M:%S.%f',
    ]
    
    for fmt in date_formats:
        try:
            return datetime.strptime(date_value, fmt)
        except ValueError:
            continue
    
    raise ValidationError(
        f"{field_name}格式不正确，支持的格式：YYYY-MM-DD 或 YYYY-MM-DD HH:MM:SS",
        field=field_name
    )


def validate_required(value: Any, field_name: str) -> Any:
    """
    验证必填字段不为空
    
    Args:
        value: 待验证的值
        field_name: 字段名称，用于错误消息
        
    Returns:
        Any: 验证通过的值
        
    Raises:
        ValidationError: 如果字段为空
        
    需求：14.3
    """
    if value is None:
        raise ValidationError(
            f"{field_name}不能为空",
            field=field_name
        )
    
    if isinstance(value, str) and not value.strip():
        raise ValidationError(
            f"{field_name}不能为空",
            field=field_name
        )
    
    return value


def validate_unique(
    model: Type[db.Model],
    field_name: str,
    field_value: Any,
    exclude_id: Optional[int] = None,
    session: Optional[Session] = None
) -> None:
    """
    验证字段值在数据库中的唯一性
    
    Args:
        model: SQLAlchemy模型类
        field_name: 字段名称
        field_value: 字段值
        exclude_id: 排除的记录ID（用于更新操作）
        session: 数据库会话（可选，默认使用db.session）
        
    Raises:
        ValidationError: 如果字段值已存在
        
    需求：14.4
    """
    if session is None:
        session = db.session
    
    # 获取模型的字段
    if not hasattr(model, field_name):
        raise ValueError(f"模型 {model.__name__} 没有字段 {field_name}")
    
    field = getattr(model, field_name)
    
    # 构建查询
    query = session.query(model).filter(field == field_value)
    
    # 如果是更新操作，排除当前记录
    if exclude_id is not None:
        query = query.filter(model.id != exclude_id)
    
    # 检查是否存在
    existing = query.first()
    if existing:
        raise ValidationError(
            f"{field_name}'{field_value}'已存在",
            field=field_name
        )


def validate_data(data: dict, rules: dict) -> dict:
    """
    批量验证数据
    
    Args:
        data: 待验证的数据字典
        rules: 验证规则字典，格式：
            {
                'field_name': {
                    'required': bool,
                    'type': 'quantity' | 'date' | 'string',
                    'unique': (model, field_name, exclude_id) | None
                }
            }
            
    Returns:
        dict: 验证通过的数据
        
    Raises:
        ValidationError: 如果验证失败
        
    需求：14.5
    """
    validated_data = {}
    errors = []
    
    for field_name, rule in rules.items():
        value = data.get(field_name)
        
        try:
            # 必填验证
            if rule.get('required', False):
                value = validate_required(value, field_name)
            elif value is None:
                # 非必填且为空，跳过后续验证
                validated_data[field_name] = value
                continue
            
            # 类型验证
            field_type = rule.get('type')
            if field_type == 'quantity':
                value = validate_quantity(value, field_name)
            elif field_type == 'date':
                value = validate_date(value, field_name)
            
            # 唯一性验证
            unique_rule = rule.get('unique')
            if unique_rule and value is not None:
                model, unique_field, exclude_id = unique_rule
                validate_unique(model, unique_field, value, exclude_id)
            
            validated_data[field_name] = value
            
        except ValidationError as e:
            errors.append({
                'field': e.field or field_name,
                'message': e.message
            })
    
    if errors:
        error_messages = [f"{err['field']}: {err['message']}" for err in errors]
        raise ValidationError(
            "数据验证失败：" + "; ".join(error_messages)
        )
    
    return validated_data


def validate_positive_number(value: Any, field_name: str = "值") -> float:
    """
    验证正数（支持小数）
    
    Args:
        value: 待验证的值
        field_name: 字段名称，用于错误消息
        
    Returns:
        float: 验证通过的数值
        
    Raises:
        ValidationError: 如果不是正数
    """
    try:
        num = float(value)
    except (TypeError, ValueError):
        raise ValidationError(
            f"{field_name}必须是数字",
            field=field_name
        )
    
    if num <= 0:
        raise ValidationError(
            f"{field_name}必须是正数",
            field=field_name
        )
    
    return num


def validate_string_length(
    value: str,
    field_name: str,
    min_length: Optional[int] = None,
    max_length: Optional[int] = None
) -> str:
    """
    验证字符串长度
    
    Args:
        value: 待验证的字符串
        field_name: 字段名称
        min_length: 最小长度
        max_length: 最大长度
        
    Returns:
        str: 验证通过的字符串
        
    Raises:
        ValidationError: 如果长度不符合要求
    """
    if not isinstance(value, str):
        raise ValidationError(
            f"{field_name}必须是字符串",
            field=field_name
        )
    
    length = len(value)
    
    if min_length is not None and length < min_length:
        raise ValidationError(
            f"{field_name}长度不能少于{min_length}个字符",
            field=field_name
        )
    
    if max_length is not None and length > max_length:
        raise ValidationError(
            f"{field_name}长度不能超过{max_length}个字符",
            field=field_name
        )
    
    return value
