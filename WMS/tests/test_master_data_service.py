"""
基础数据服务测试
"""
import sys
import os
import pytest
from datetime import datetime

# 添加项目根目录到路径
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app import create_app, db
from app.models.product import Product
from app.models.warehouse import Warehouse
from app.models.location import Location
from app.models.supplier import Supplier
from app.models.customer import Customer
from app.models.inventory import Inventory
from app.models.inbound_order import InboundOrder, InboundOrderItem
from app.models.outbound_order import OutboundOrder, OutboundOrderItem
from app.services.master_data_service import MasterDataService


@pytest.fixture(scope='function')
def app():
    """创建测试应用"""
    app = create_app('testing')
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


class TestProductManagement:
    """商品管理测试"""
    
    def test_create_product(self, app):
        """测试创建商品"""
        data = {
            'code': 'P001',
            'name': '测试商品',
            'unit': '个',
            'specification': '规格1',
            'category': '分类A'
        }
        
        product = MasterDataService.create_product(data, user_id=1)
        
        assert product.id is not None
        assert product.code == 'P001'
        assert product.name == '测试商品'
        assert product.unit == '个'
        assert product.created_by == 1
    
    def test_create_product_duplicate_code(self, app):
        """测试创建重复编码的商品"""
        data = {'code': 'P001', 'name': '商品1', 'unit': '个'}
        MasterDataService.create_product(data, user_id=1)
        
        # 尝试创建相同编码的商品
        with pytest.raises(ValueError, match="商品编码.*已存在"):
            MasterDataService.create_product(data, user_id=1)
    
    def test_create_product_missing_required_fields(self, app):
        """测试创建商品缺少必填字段"""
        data = {'code': 'P001'}  # 缺少name和unit
        
        with pytest.raises(ValueError):
            MasterDataService.create_product(data, user_id=1)
    
    def test_update_product(self, app):
        """测试更新商品"""
        # 创建商品
        data = {'code': 'P001', 'name': '原商品名', 'unit': '个'}
        product = MasterDataService.create_product(data, user_id=1)
        
        # 更新商品
        update_data = {'name': '新商品名', 'specification': '新规格'}
        updated = MasterDataService.update_product(product.id, update_data, user_id=2)
        
        assert updated.name == '新商品名'
        assert updated.specification == '新规格'
        assert updated.updated_by == 2
    
    def test_update_product_code(self, app):
        """测试更新商品编码"""
        # 创建商品
        data = {'code': 'P001', 'name': '商品1', 'unit': '个'}
        product = MasterDataService.create_product(data, user_id=1)
        
        # 更新编码
        update_data = {'code': 'P002'}
        updated = MasterDataService.update_product(product.id, update_data, user_id=1)
        
        assert updated.code == 'P002'
    
    def test_update_product_duplicate_code(self, app):
        """测试更新商品为重复编码"""
        # 创建两个商品
        MasterDataService.create_product({'code': 'P001', 'name': '商品1', 'unit': '个'}, user_id=1)
        product2 = MasterDataService.create_product({'code': 'P002', 'name': '商品2', 'unit': '个'}, user_id=1)
        
        # 尝试将P002更新为P001
        with pytest.raises(ValueError, match="商品编码.*已存在"):
            MasterDataService.update_product(product2.id, {'code': 'P001'}, user_id=1)
    
    def test_delete_product(self, app):
        """测试删除商品"""
        # 创建商品
        data = {'code': 'P001', 'name': '商品1', 'unit': '个'}
        product = MasterDataService.create_product(data, user_id=1)
        
        # 删除商品
        result = MasterDataService.delete_product(product.id, user_id=1)
        
        assert result is True
        assert Product.query.get(product.id) is None
    
    def test_delete_product_with_inventory(self, app):
        """测试删除有库存的商品"""
        # 创建商品、仓库、库位和库存
        product = MasterDataService.create_product({'code': 'P001', 'name': '商品1', 'unit': '个'}, user_id=1)
        warehouse = MasterDataService.create_warehouse({'code': 'WH001', 'name': '仓库1'}, user_id=1)
        location = MasterDataService.create_location({
            'code': 'LOC001',
            'warehouse_id': warehouse.id,
            'name': '库位1'
        }, user_id=1)
        
        # 创建库存
        inventory = Inventory(location_id=location.id, product_id=product.id, quantity=100)
        db.session.add(inventory)
        db.session.commit()
        
        # 尝试删除商品
        with pytest.raises(ValueError, match="存在库存"):
            MasterDataService.delete_product(product.id, user_id=1)
    
    def test_delete_product_with_pending_orders(self, app):
        """测试删除有未完成单据的商品"""
        # 创建商品、仓库、库位、供应商
        product = MasterDataService.create_product({'code': 'P001', 'name': '商品1', 'unit': '个'}, user_id=1)
        warehouse = MasterDataService.create_warehouse({'code': 'WH001', 'name': '仓库1'}, user_id=1)
        location = MasterDataService.create_location({
            'code': 'LOC001',
            'warehouse_id': warehouse.id,
            'name': '库位1'
        }, user_id=1)
        supplier = MasterDataService.create_supplier({'code': 'SUP001', 'name': '供应商1'}, user_id=1)
        
        # 创建未完成的入库单
        order = InboundOrder(
            order_no='IB001',
            order_type='PURCHASE',
            warehouse_id=warehouse.id,
            supplier_id=supplier.id,
            status='PENDING',
            created_by=1
        )
        db.session.add(order)
        db.session.commit()
        
        item = InboundOrderItem(
            inbound_order_id=order.id,
            product_id=product.id,
            location_id=location.id,
            quantity=100
        )
        db.session.add(item)
        db.session.commit()
        
        # 尝试删除商品
        with pytest.raises(ValueError, match="存在未完成的入库单"):
            MasterDataService.delete_product(product.id, user_id=1)
    
    def test_list_products(self, app):
        """测试查询商品列表"""
        # 创建多个商品
        MasterDataService.create_product({'code': 'P001', 'name': '商品1', 'unit': '个', 'category': 'A'}, user_id=1)
        MasterDataService.create_product({'code': 'P002', 'name': '商品2', 'unit': '箱', 'category': 'B'}, user_id=1)
        MasterDataService.create_product({'code': 'P003', 'name': '测试商品', 'unit': '个', 'category': 'A'}, user_id=1)
        
        # 查询所有商品
        products = MasterDataService.list_products()
        assert len(products) == 3
        
        # 按名称筛选
        products = MasterDataService.list_products({'name': '测试'})
        assert len(products) == 1
        assert products[0].code == 'P003'
        
        # 按分类筛选
        products = MasterDataService.list_products({'category': 'A'})
        assert len(products) == 2


class TestWarehouseManagement:
    """仓库管理测试"""
    
    def test_create_warehouse(self, app):
        """测试创建仓库"""
        data = {
            'code': 'WH001',
            'name': '测试仓库',
            'address': '测试地址',
            'manager': '张三'
        }
        
        warehouse = MasterDataService.create_warehouse(data, user_id=1)
        
        assert warehouse.id is not None
        assert warehouse.code == 'WH001'
        assert warehouse.name == '测试仓库'
    
    def test_update_warehouse(self, app):
        """测试更新仓库"""
        warehouse = MasterDataService.create_warehouse({'code': 'WH001', 'name': '仓库1'}, user_id=1)
        
        updated = MasterDataService.update_warehouse(warehouse.id, {'name': '新仓库名'}, user_id=1)
        
        assert updated.name == '新仓库名'
    
    def test_delete_warehouse_with_locations(self, app):
        """测试删除有库位的仓库"""
        warehouse = MasterDataService.create_warehouse({'code': 'WH001', 'name': '仓库1'}, user_id=1)
        MasterDataService.create_location({
            'code': 'LOC001',
            'warehouse_id': warehouse.id,
            'name': '库位1'
        }, user_id=1)
        
        with pytest.raises(ValueError, match="存在库位"):
            MasterDataService.delete_warehouse(warehouse.id, user_id=1)


class TestLocationManagement:
    """库位管理测试"""
    
    def test_create_location(self, app):
        """测试创建库位"""
        warehouse = MasterDataService.create_warehouse({'code': 'WH001', 'name': '仓库1'}, user_id=1)
        
        data = {
            'code': 'LOC001',
            'warehouse_id': warehouse.id,
            'name': '测试库位',
            'location_type': '货架',
            'capacity': 1000
        }
        
        location = MasterDataService.create_location(data, user_id=1)
        
        assert location.id is not None
        assert location.code == 'LOC001'
        assert location.warehouse_id == warehouse.id
    
    def test_create_location_invalid_warehouse(self, app):
        """测试创建库位时仓库不存在"""
        data = {
            'code': 'LOC001',
            'warehouse_id': 9999,  # 不存在的仓库ID
            'name': '测试库位'
        }
        
        with pytest.raises(ValueError, match="仓库ID.*不存在"):
            MasterDataService.create_location(data, user_id=1)
    
    def test_update_location(self, app):
        """测试更新库位"""
        warehouse = MasterDataService.create_warehouse({'code': 'WH001', 'name': '仓库1'}, user_id=1)
        location = MasterDataService.create_location({
            'code': 'LOC001',
            'warehouse_id': warehouse.id,
            'name': '库位1'
        }, user_id=1)
        
        updated = MasterDataService.update_location(location.id, {'name': '新库位名'}, user_id=1)
        
        assert updated.name == '新库位名'
    
    def test_disable_location(self, app):
        """测试禁用库位"""
        warehouse = MasterDataService.create_warehouse({'code': 'WH001', 'name': '仓库1'}, user_id=1)
        location = MasterDataService.create_location({
            'code': 'LOC001',
            'warehouse_id': warehouse.id,
            'name': '库位1'
        }, user_id=1)
        
        disabled = MasterDataService.disable_location(location.id, user_id=1)
        
        assert disabled.is_active is False
    
    def test_delete_location_with_inventory(self, app):
        """测试删除有库存的库位"""
        warehouse = MasterDataService.create_warehouse({'code': 'WH001', 'name': '仓库1'}, user_id=1)
        location = MasterDataService.create_location({
            'code': 'LOC001',
            'warehouse_id': warehouse.id,
            'name': '库位1'
        }, user_id=1)
        product = MasterDataService.create_product({'code': 'P001', 'name': '商品1', 'unit': '个'}, user_id=1)
        
        # 创建库存
        inventory = Inventory(location_id=location.id, product_id=product.id, quantity=100)
        db.session.add(inventory)
        db.session.commit()
        
        with pytest.raises(ValueError, match="存在库存"):
            MasterDataService.delete_location(location.id, user_id=1)


class TestSupplierManagement:
    """供应商管理测试"""
    
    def test_create_supplier(self, app):
        """测试创建供应商"""
        data = {
            'code': 'SUP001',
            'name': '测试供应商',
            'contact_person': '李四',
            'contact_phone': '13800138000'
        }
        
        supplier = MasterDataService.create_supplier(data, user_id=1)
        
        assert supplier.id is not None
        assert supplier.code == 'SUP001'
        assert supplier.name == '测试供应商'
    
    def test_update_supplier(self, app):
        """测试更新供应商"""
        supplier = MasterDataService.create_supplier({'code': 'SUP001', 'name': '供应商1'}, user_id=1)
        
        updated = MasterDataService.update_supplier(supplier.id, {'name': '新供应商名'}, user_id=1)
        
        assert updated.name == '新供应商名'
    
    def test_delete_supplier_with_pending_orders(self, app):
        """测试删除有未完成入库单的供应商"""
        warehouse = MasterDataService.create_warehouse({'code': 'WH001', 'name': '仓库1'}, user_id=1)
        supplier = MasterDataService.create_supplier({'code': 'SUP001', 'name': '供应商1'}, user_id=1)
        
        # 创建未完成的入库单
        order = InboundOrder(
            order_no='IB001',
            order_type='PURCHASE',
            warehouse_id=warehouse.id,
            supplier_id=supplier.id,
            status='PENDING',
            created_by=1
        )
        db.session.add(order)
        db.session.commit()
        
        with pytest.raises(ValueError, match="存在未完成的入库单"):
            MasterDataService.delete_supplier(supplier.id, user_id=1)


class TestCustomerManagement:
    """客户管理测试"""
    
    def test_create_customer(self, app):
        """测试创建客户"""
        data = {
            'code': 'CUS001',
            'name': '测试客户',
            'contact_person': '王五',
            'contact_phone': '13900139000'
        }
        
        customer = MasterDataService.create_customer(data, user_id=1)
        
        assert customer.id is not None
        assert customer.code == 'CUS001'
        assert customer.name == '测试客户'
    
    def test_update_customer(self, app):
        """测试更新客户"""
        customer = MasterDataService.create_customer({'code': 'CUS001', 'name': '客户1'}, user_id=1)
        
        updated = MasterDataService.update_customer(customer.id, {'name': '新客户名'}, user_id=1)
        
        assert updated.name == '新客户名'
    
    def test_delete_customer_with_pending_orders(self, app):
        """测试删除有未完成出库单的客户"""
        warehouse = MasterDataService.create_warehouse({'code': 'WH001', 'name': '仓库1'}, user_id=1)
        customer = MasterDataService.create_customer({'code': 'CUS001', 'name': '客户1'}, user_id=1)
        
        # 创建未完成的出库单
        order = OutboundOrder(
            order_no='OB001',
            order_type='SALES',
            warehouse_id=warehouse.id,
            customer_id=customer.id,
            status='PENDING',
            created_by=1
        )
        db.session.add(order)
        db.session.commit()
        
        with pytest.raises(ValueError, match="存在未完成的出库单"):
            MasterDataService.delete_customer(customer.id, user_id=1)


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
