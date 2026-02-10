"""
数据模型测试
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
from app.models.inventory import Inventory
from app.models.supplier import Supplier
from app.models.customer import Customer
from app.models.inbound_order import InboundOrder, InboundOrderItem
from app.models.outbound_order import OutboundOrder, OutboundOrderItem
from app.models.operation_log import OperationLog


@pytest.fixture(scope='function')
def app():
    """创建测试应用"""
    app = create_app('testing')
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture(scope='function')
def client(app):
    """创建测试客户端"""
    return app.test_client()


class TestProductModel:
    """商品模型测试"""
    
    def test_create_product(self, app):
        """测试创建商品"""
        product = Product(
            code='P001',
            name='测试商品',
            unit='个',
            created_by=1
        )
        db.session.add(product)
        db.session.commit()
        
        assert product.id is not None
        assert product.code == 'P001'
        assert product.name == '测试商品'
        assert product.is_active is True
    
    def test_product_code_unique(self, app):
        """测试商品编码唯一性"""
        product1 = Product(code='P001', name='商品1', unit='个', created_by=1)
        db.session.add(product1)
        db.session.commit()
        
        product2 = Product(code='P001', name='商品2', unit='个', created_by=1)
        db.session.add(product2)
        
        with pytest.raises(Exception):
            db.session.commit()
    
    def test_product_to_dict(self, app):
        """测试商品转字典"""
        product = Product(
            code='P001',
            name='测试商品',
            unit='个',
            created_by=1
        )
        db.session.add(product)
        db.session.commit()
        
        data = product.to_dict()
        assert data['code'] == 'P001'
        assert data['name'] == '测试商品'
        assert 'id' in data


class TestWarehouseModel:
    """仓库模型测试"""
    
    def test_create_warehouse(self, app):
        """测试创建仓库"""
        warehouse = Warehouse(
            code='WH001',
            name='测试仓库',
            created_by=1
        )
        db.session.add(warehouse)
        db.session.commit()
        
        assert warehouse.id is not None
        assert warehouse.code == 'WH001'
        assert warehouse.name == '测试仓库'
    
    def test_warehouse_code_unique(self, app):
        """测试仓库编码唯一性"""
        wh1 = Warehouse(code='WH001', name='仓库1', created_by=1)
        db.session.add(wh1)
        db.session.commit()
        
        wh2 = Warehouse(code='WH001', name='仓库2', created_by=1)
        db.session.add(wh2)
        
        with pytest.raises(Exception):
            db.session.commit()


class TestLocationModel:
    """库位模型测试"""
    
    def test_create_location(self, app):
        """测试创建库位"""
        warehouse = Warehouse(code='WH001', name='测试仓库', created_by=1)
        db.session.add(warehouse)
        db.session.commit()
        
        location = Location(
            code='LOC001',
            warehouse_id=warehouse.id,
            name='测试库位',
            created_by=1
        )
        db.session.add(location)
        db.session.commit()
        
        assert location.id is not None
        assert location.code == 'LOC001'
        assert location.warehouse_id == warehouse.id
    
    def test_location_warehouse_relationship(self, app):
        """测试库位与仓库的关系"""
        warehouse = Warehouse(code='WH001', name='测试仓库', created_by=1)
        db.session.add(warehouse)
        db.session.commit()
        
        location = Location(
            code='LOC001',
            warehouse_id=warehouse.id,
            name='测试库位',
            created_by=1
        )
        db.session.add(location)
        db.session.commit()
        
        assert location.warehouse.code == 'WH001'
        assert warehouse.locations.count() == 1


class TestInventoryModel:
    """库存模型测试"""
    
    def test_create_inventory(self, app):
        """测试创建库存"""
        # 创建商品
        product = Product(code='P001', name='测试商品', unit='个', created_by=1)
        db.session.add(product)
        
        # 创建仓库和库位
        warehouse = Warehouse(code='WH001', name='测试仓库', created_by=1)
        db.session.add(warehouse)
        db.session.commit()
        
        location = Location(code='LOC001', warehouse_id=warehouse.id, name='测试库位', created_by=1)
        db.session.add(location)
        db.session.commit()
        
        # 创建库存
        inventory = Inventory(
            location_id=location.id,
            product_id=product.id,
            quantity=100
        )
        db.session.add(inventory)
        db.session.commit()
        
        assert inventory.id is not None
        assert inventory.quantity == 100
    
    def test_inventory_unique_constraint(self, app):
        """测试库存唯一约束（同一库位同一商品只能有一条记录）"""
        product = Product(code='P001', name='测试商品', unit='个', created_by=1)
        warehouse = Warehouse(code='WH001', name='测试仓库', created_by=1)
        db.session.add_all([product, warehouse])
        db.session.commit()
        
        location = Location(code='LOC001', warehouse_id=warehouse.id, name='测试库位', created_by=1)
        db.session.add(location)
        db.session.commit()
        
        inv1 = Inventory(location_id=location.id, product_id=product.id, quantity=100)
        db.session.add(inv1)
        db.session.commit()
        
        inv2 = Inventory(location_id=location.id, product_id=product.id, quantity=50)
        db.session.add(inv2)
        
        with pytest.raises(Exception):
            db.session.commit()


class TestSupplierModel:
    """供应商模型测试"""
    
    def test_create_supplier(self, app):
        """测试创建供应商"""
        supplier = Supplier(
            code='SUP001',
            name='测试供应商',
            created_by=1
        )
        db.session.add(supplier)
        db.session.commit()
        
        assert supplier.id is not None
        assert supplier.code == 'SUP001'


class TestCustomerModel:
    """客户模型测试"""
    
    def test_create_customer(self, app):
        """测试创建客户"""
        customer = Customer(
            code='CUS001',
            name='测试客户',
            created_by=1
        )
        db.session.add(customer)
        db.session.commit()
        
        assert customer.id is not None
        assert customer.code == 'CUS001'


class TestInboundOrderModel:
    """入库单模型测试"""
    
    def test_create_inbound_order(self, app):
        """测试创建入库单"""
        warehouse = Warehouse(code='WH001', name='测试仓库', created_by=1)
        supplier = Supplier(code='SUP001', name='测试供应商', created_by=1)
        db.session.add_all([warehouse, supplier])
        db.session.commit()
        
        order = InboundOrder(
            order_no='IB20240101001',
            order_type='PURCHASE',
            warehouse_id=warehouse.id,
            supplier_id=supplier.id,
            created_by=1
        )
        db.session.add(order)
        db.session.commit()
        
        assert order.id is not None
        assert order.order_no == 'IB20240101001'
        assert order.status == 'PENDING'
    
    def test_inbound_order_with_items(self, app):
        """测试入库单及明细"""
        # 创建基础数据
        warehouse = Warehouse(code='WH001', name='测试仓库', created_by=1)
        supplier = Supplier(code='SUP001', name='测试供应商', created_by=1)
        product = Product(code='P001', name='测试商品', unit='个', created_by=1)
        db.session.add_all([warehouse, supplier, product])
        db.session.commit()
        
        location = Location(code='LOC001', warehouse_id=warehouse.id, name='测试库位', created_by=1)
        db.session.add(location)
        db.session.commit()
        
        # 创建入库单
        order = InboundOrder(
            order_no='IB20240101001',
            order_type='PURCHASE',
            warehouse_id=warehouse.id,
            supplier_id=supplier.id,
            created_by=1
        )
        db.session.add(order)
        db.session.commit()
        
        # 创建入库单明细
        item = InboundOrderItem(
            inbound_order_id=order.id,
            product_id=product.id,
            location_id=location.id,
            quantity=100
        )
        db.session.add(item)
        db.session.commit()
        
        assert order.items.count() == 1
        assert order.items.first().quantity == 100


class TestOutboundOrderModel:
    """出库单模型测试"""
    
    def test_create_outbound_order(self, app):
        """测试创建出库单"""
        warehouse = Warehouse(code='WH001', name='测试仓库', created_by=1)
        customer = Customer(code='CUS001', name='测试客户', created_by=1)
        db.session.add_all([warehouse, customer])
        db.session.commit()
        
        order = OutboundOrder(
            order_no='OB20240101001',
            order_type='SALES',
            warehouse_id=warehouse.id,
            customer_id=customer.id,
            created_by=1
        )
        db.session.add(order)
        db.session.commit()
        
        assert order.id is not None
        assert order.order_no == 'OB20240101001'
        assert order.status == 'PENDING'


class TestOperationLogModel:
    """操作日志模型测试"""
    
    def test_create_operation_log(self, app):
        """测试创建操作日志"""
        log = OperationLog(
            user_id=1,
            operation_type='CREATE',
            target_type='PRODUCT',
            target_id=1,
            operation_content={'action': 'create', 'data': {'code': 'P001'}}
        )
        db.session.add(log)
        db.session.commit()
        
        assert log.id is not None
        assert log.user_id == 1
        assert log.operation_type == 'CREATE'


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
