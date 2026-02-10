"""
测试数据验证模式
"""
import pytest
from marshmallow import ValidationError
from app.schemas import (
    ProductSchema,
    WarehouseSchema,
    LocationSchema,
    SupplierSchema,
    CustomerSchema,
    InboundOrderSchema,
    OutboundOrderSchema,
    PurchaseInboundOrderSchema,
    SalesOutboundOrderSchema
)


class TestProductSchema:
    """测试商品验证模式"""
    
    def test_valid_product(self):
        """测试有效的商品数据"""
        schema = ProductSchema()
        data = {
            'code': 'P001',
            'name': '测试商品',
            'unit': '个',
            'category': '测试分类'
        }
        result = schema.load(data)
        assert result['code'] == 'P001'
        assert result['name'] == '测试商品'
        assert result['is_active'] is True  # 默认值
    
    def test_missing_required_fields(self):
        """测试缺少必填字段"""
        schema = ProductSchema()
        data = {'name': '测试商品'}  # 缺少code和unit
        with pytest.raises(ValidationError) as exc_info:
            schema.load(data)
        errors = exc_info.value.messages
        assert 'code' in errors
        assert 'unit' in errors


class TestWarehouseSchema:
    """测试仓库验证模式"""
    
    def test_valid_warehouse(self):
        """测试有效的仓库数据"""
        schema = WarehouseSchema()
        data = {
            'code': 'WH001',
            'name': '测试仓库',
            'address': '测试地址'
        }
        result = schema.load(data)
        assert result['code'] == 'WH001'
        assert result['name'] == '测试仓库'


class TestLocationSchema:
    """测试库位验证模式"""
    
    def test_valid_location(self):
        """测试有效的库位数据"""
        schema = LocationSchema()
        data = {
            'code': 'LOC001',
            'warehouse_id': 1,
            'name': '测试库位',
            'capacity': 100
        }
        result = schema.load(data)
        assert result['code'] == 'LOC001'
        assert result['warehouse_id'] == 1
        assert result['capacity'] == 100
    
    def test_negative_capacity(self):
        """测试负数容量"""
        schema = LocationSchema()
        data = {
            'code': 'LOC001',
            'warehouse_id': 1,
            'name': '测试库位',
            'capacity': -10
        }
        with pytest.raises(ValidationError):
            schema.load(data)


class TestSupplierSchema:
    """测试供应商验证模式"""
    
    def test_valid_supplier(self):
        """测试有效的供应商数据"""
        schema = SupplierSchema()
        data = {
            'code': 'SUP001',
            'name': '测试供应商',
            'contact_email': 'test@example.com'
        }
        result = schema.load(data)
        assert result['code'] == 'SUP001'
        assert result['contact_email'] == 'test@example.com'
    
    def test_invalid_email(self):
        """测试无效的邮箱"""
        schema = SupplierSchema()
        data = {
            'code': 'SUP001',
            'name': '测试供应商',
            'contact_email': 'invalid-email'
        }
        with pytest.raises(ValidationError):
            schema.load(data)


class TestCustomerSchema:
    """测试客户验证模式"""
    
    def test_valid_customer(self):
        """测试有效的客户数据"""
        schema = CustomerSchema()
        data = {
            'code': 'CUS001',
            'name': '测试客户'
        }
        result = schema.load(data)
        assert result['code'] == 'CUS001'
        assert result['name'] == '测试客户'


class TestInboundOrderSchema:
    """测试入库单验证模式"""
    
    def test_valid_purchase_inbound(self):
        """测试有效的采购入库单"""
        schema = PurchaseInboundOrderSchema()
        data = {
            'warehouse_id': 1,
            'supplier_id': 1,
            'items': [
                {
                    'product_id': 1,
                    'location_id': 1,
                    'quantity': 10
                }
            ]
        }
        result = schema.load(data)
        assert result['warehouse_id'] == 1
        assert result['supplier_id'] == 1
        assert len(result['items']) == 1
    
    def test_invalid_quantity(self):
        """测试无效的数量"""
        schema = PurchaseInboundOrderSchema()
        data = {
            'warehouse_id': 1,
            'supplier_id': 1,
            'items': [
                {
                    'product_id': 1,
                    'location_id': 1,
                    'quantity': 0  # 数量必须为正整数
                }
            ]
        }
        with pytest.raises(ValidationError):
            schema.load(data)
    
    def test_empty_items(self):
        """测试空的明细列表"""
        schema = PurchaseInboundOrderSchema()
        data = {
            'warehouse_id': 1,
            'supplier_id': 1,
            'items': []  # 明细不能为空
        }
        with pytest.raises(ValidationError):
            schema.load(data)


class TestOutboundOrderSchema:
    """测试出库单验证模式"""
    
    def test_valid_sales_outbound(self):
        """测试有效的订单出库单"""
        schema = SalesOutboundOrderSchema()
        data = {
            'warehouse_id': 1,
            'customer_id': 1,
            'items': [
                {
                    'product_id': 1,
                    'location_id': 1,
                    'quantity': 5
                }
            ]
        }
        result = schema.load(data)
        assert result['warehouse_id'] == 1
        assert result['customer_id'] == 1
        assert len(result['items']) == 1
    
    def test_missing_customer_id(self):
        """测试缺少客户ID"""
        schema = SalesOutboundOrderSchema()
        data = {
            'warehouse_id': 1,
            'items': [
                {
                    'product_id': 1,
                    'location_id': 1,
                    'quantity': 5
                }
            ]
        }
        with pytest.raises(ValidationError) as exc_info:
            schema.load(data)
        assert 'customer_id' in exc_info.value.messages
