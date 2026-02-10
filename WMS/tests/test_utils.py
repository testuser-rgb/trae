"""
工具函数测试
"""
import pytest
from datetime import datetime
from app.utils.validators import (
    ValidationError,
    validate_quantity,
    validate_date,
    validate_required,
    validate_positive_number,
    validate_string_length
)


class TestValidators:
    """验证器测试"""
    
    def test_validate_quantity_valid(self):
        """测试有效数量验证"""
        assert validate_quantity(10) == 10
        assert validate_quantity("20") == 20
        assert validate_quantity(1) == 1
    
    def test_validate_quantity_invalid(self):
        """测试无效数量验证"""
        with pytest.raises(ValidationError) as exc_info:
            validate_quantity(0)
        assert "必须是正整数" in str(exc_info.value)
        
        with pytest.raises(ValidationError):
            validate_quantity(-5)
        
        with pytest.raises(ValidationError):
            validate_quantity("abc")
        
        with pytest.raises(ValidationError):
            validate_quantity(None)
    
    def test_validate_date_valid(self):
        """测试有效日期验证"""
        # datetime对象
        now = datetime.now()
        assert validate_date(now) == now
        
        # 字符串格式
        date_str = "2024-01-01"
        result = validate_date(date_str)
        assert isinstance(result, datetime)
        assert result.year == 2024
        assert result.month == 1
        assert result.day == 1
        
        # 带时间的格式
        datetime_str = "2024-01-01 12:30:45"
        result = validate_date(datetime_str)
        assert result.hour == 12
        assert result.minute == 30
    
    def test_validate_date_invalid(self):
        """测试无效日期验证"""
        with pytest.raises(ValidationError) as exc_info:
            validate_date("invalid-date")
        assert "格式不正确" in str(exc_info.value)
        
        with pytest.raises(ValidationError):
            validate_date(12345)
    
    def test_validate_required_valid(self):
        """测试必填字段验证 - 有效值"""
        assert validate_required("test", "字段") == "test"
        assert validate_required(123, "字段") == 123
        assert validate_required(0, "字段") == 0
        assert validate_required(False, "字段") == False
    
    def test_validate_required_invalid(self):
        """测试必填字段验证 - 无效值"""
        with pytest.raises(ValidationError) as exc_info:
            validate_required(None, "字段")
        assert "不能为空" in str(exc_info.value)
        
        with pytest.raises(ValidationError):
            validate_required("", "字段")
        
        with pytest.raises(ValidationError):
            validate_required("   ", "字段")
    
    def test_validate_positive_number_valid(self):
        """测试正数验证 - 有效值"""
        assert validate_positive_number(10.5) == 10.5
        assert validate_positive_number("20.3") == 20.3
        assert validate_positive_number(1) == 1.0
    
    def test_validate_positive_number_invalid(self):
        """测试正数验证 - 无效值"""
        with pytest.raises(ValidationError):
            validate_positive_number(0)
        
        with pytest.raises(ValidationError):
            validate_positive_number(-5.5)
        
        with pytest.raises(ValidationError):
            validate_positive_number("abc")
    
    def test_validate_string_length_valid(self):
        """测试字符串长度验证 - 有效值"""
        assert validate_string_length("test", "字段", min_length=2, max_length=10) == "test"
        assert validate_string_length("ab", "字段", min_length=2) == "ab"
        assert validate_string_length("test", "字段", max_length=10) == "test"
    
    def test_validate_string_length_invalid(self):
        """测试字符串长度验证 - 无效值"""
        with pytest.raises(ValidationError) as exc_info:
            validate_string_length("a", "字段", min_length=2)
        assert "不能少于" in str(exc_info.value)
        
        with pytest.raises(ValidationError) as exc_info:
            validate_string_length("toolongstring", "字段", max_length=5)
        assert "不能超过" in str(exc_info.value)
        
        with pytest.raises(ValidationError):
            validate_string_length(123, "字段")
