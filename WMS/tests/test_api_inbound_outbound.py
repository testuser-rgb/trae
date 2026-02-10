"""
入库和出库API测试
"""
import pytest
from app import create_app, db
from app.models.product import Product
from app.models.warehouse import Warehouse
from app.models.location import Location
from app.models.supplier import Supplier
from app.models.customer import Customer
from app.models.outbound_order import OutboundOrder, OutboundOrderItem
import json


@pytest.fixture
def app():
    """创建测试应用"""
    app = create_app('testing')
    
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    """创建测试客户端"""
    return app.test_client()


@pytest.fixture
def setup_data(app):
    """设置测试数据"""
    with app.app_context():
        # 创建商品
        product = Product(
            code='P001',
            name='测试商品',
            unit='个',
            created_by=1
        )
        db.session.add(product)
        
        # 创建仓库
        warehouse = Warehouse(
            code='WH001',
            name='测试仓库',
            created_by=1
        )
        db.session.add(warehouse)
        
        # 创建库位
        location = Location(
            code='LOC001',
            warehouse_id=1,
            name='测试库位',
            is_active=True,
            created_by=1
        )
        db.session.add(location)
        
        # 创建供应商
        supplier = Supplier(
            code='SUP001',
            name='测试供应商',
            created_by=1
        )
        db.session.add(supplier)
        
        # 创建客户
        customer = Customer(
            code='CUS001',
            name='测试客户',
            created_by=1
        )
        db.session.add(customer)
        
        db.session.commit()
        
        return {
            'product_id': product.id,
            'warehouse_id': warehouse.id,
            'location_id': location.id,
            'supplier_id': supplier.id,
            'customer_id': customer.id
        }


class TestInboundAPI:
    """入库API测试"""
    
    def test_create_purchase_inbound(self, client, setup_data):
        """测试创建采购入库单"""
        data = {
            'warehouse_id': setup_data['warehouse_id'],
            'supplier_id': setup_data['supplier_id'],
            'remark': '测试采购入库',
            'items': [
                {
                    'product_id': setup_data['product_id'],
                    'location_id': setup_data['location_id'],
                    'quantity': 100
                }
            ]
        }
        
        response = client.post(
            '/api/inbound/purchase',
            data=json.dumps(data),
            content_type='application/json',
            headers={'X-User-ID': '1'}
        )
        
        assert response.status_code == 201
        result = json.loads(response.data)
        assert result['order_type'] == 'PURCHASE'
        assert result['status'] == 'PENDING'
        assert result['total_quantity'] == 100
        assert len(result['items']) == 1
    
    def test_create_purchase_inbound_missing_supplier(self, client, setup_data):
        """测试创建采购入库单缺少供应商"""
        data = {
            'warehouse_id': setup_data['warehouse_id'],
            'remark': '测试采购入库',
            'items': [
                {
                    'product_id': setup_data['product_id'],
                    'location_id': setup_data['location_id'],
                    'quantity': 100
                }
            ]
        }
        
        response = client.post(
            '/api/inbound/purchase',
            data=json.dumps(data),
            content_type='application/json',
            headers={'X-User-ID': '1'}
        )
        
        assert response.status_code == 400
    
    def test_get_inbound_order(self, client, setup_data):
        """测试查询入库单"""
        # 先创建一个入库单
        data = {
            'warehouse_id': setup_data['warehouse_id'],
            'supplier_id': setup_data['supplier_id'],
            'items': [
                {
                    'product_id': setup_data['product_id'],
                    'location_id': setup_data['location_id'],
                    'quantity': 100
                }
            ]
        }
        
        create_response = client.post(
            '/api/inbound/purchase',
            data=json.dumps(data),
            content_type='application/json',
            headers={'X-User-ID': '1'}
        )
        
        order_id = json.loads(create_response.data)['id']
        
        # 查询入库单
        response = client.get(f'/api/inbound/{order_id}')
        
        assert response.status_code == 200
        result = json.loads(response.data)
        assert result['id'] == order_id
    
    def test_get_nonexistent_inbound_order(self, client):
        """测试查询不存在的入库单"""
        response = client.get('/api/inbound/9999')
        assert response.status_code == 404
    
    def test_approve_inbound_order(self, client, setup_data):
        """测试审核入库单"""
        # 先创建一个入库单
        data = {
            'warehouse_id': setup_data['warehouse_id'],
            'supplier_id': setup_data['supplier_id'],
            'items': [
                {
                    'product_id': setup_data['product_id'],
                    'location_id': setup_data['location_id'],
                    'quantity': 100
                }
            ]
        }
        
        create_response = client.post(
            '/api/inbound/purchase',
            data=json.dumps(data),
            content_type='application/json',
            headers={'X-User-ID': '1'}
        )
        
        order_id = json.loads(create_response.data)['id']
        
        # 审核入库单
        response = client.put(
            f'/api/inbound/{order_id}/approve',
            headers={'X-User-ID': '1'}
        )
        
        assert response.status_code == 200
        result = json.loads(response.data)
        assert result['status'] == 'COMPLETED'
        assert result['approved_by'] == 1
    
    def test_get_inbound_trace(self, client, setup_data):
        """测试查询入库单追溯信息"""
        # 先创建一个入库单
        data = {
            'warehouse_id': setup_data['warehouse_id'],
            'supplier_id': setup_data['supplier_id'],
            'items': [
                {
                    'product_id': setup_data['product_id'],
                    'location_id': setup_data['location_id'],
                    'quantity': 100
                }
            ]
        }
        
        create_response = client.post(
            '/api/inbound/purchase',
            data=json.dumps(data),
            content_type='application/json',
            headers={'X-User-ID': '1'}
        )
        
        order_id = json.loads(create_response.data)['id']
        
        # 查询追溯信息
        response = client.get(f'/api/inbound/{order_id}/trace')
        
        assert response.status_code == 200
        result = json.loads(response.data)
        assert 'order' in result
        assert 'items' in result
        assert 'lifecycle' in result
        assert result['order']['order_type'] == 'PURCHASE'
        assert result['lifecycle']['current_status'] == 'PENDING'


class TestOutboundAPI:
    """出库API测试"""
    
    def test_create_sales_outbound(self, client, setup_data, app):
        """测试创建订单出库单"""
        # 先创建库存
        with app.app_context():
            from app.models.inventory import Inventory
            inventory = Inventory(
                location_id=setup_data['location_id'],
                product_id=setup_data['product_id'],
                quantity=200
            )
            db.session.add(inventory)
            db.session.commit()
        
        data = {
            'warehouse_id': setup_data['warehouse_id'],
            'customer_id': setup_data['customer_id'],
            'remark': '测试订单出库',
            'items': [
                {
                    'product_id': setup_data['product_id'],
                    'location_id': setup_data['location_id'],
                    'quantity': 50
                }
            ]
        }
        
        response = client.post(
            '/api/outbound/sales',
            data=json.dumps(data),
            content_type='application/json',
            headers={'X-User-ID': '1'}
        )
        
        assert response.status_code == 201
        result = json.loads(response.data)
        assert result['order_type'] == 'SALES'
        assert result['status'] == 'PENDING'
        assert result['total_quantity'] == 50
    
    def test_create_sales_outbound_missing_customer(self, client, setup_data):
        """测试创建订单出库单缺少客户"""
        data = {
            'warehouse_id': setup_data['warehouse_id'],
            'items': [
                {
                    'product_id': setup_data['product_id'],
                    'location_id': setup_data['location_id'],
                    'quantity': 50
                }
            ]
        }
        
        response = client.post(
            '/api/outbound/sales',
            data=json.dumps(data),
            content_type='application/json',
            headers={'X-User-ID': '1'}
        )
        
        assert response.status_code == 400
    
    def test_get_outbound_order(self, client, setup_data, app):
        """测试查询出库单"""
        # 先创建库存
        with app.app_context():
            from app.models.inventory import Inventory
            inventory = Inventory(
                location_id=setup_data['location_id'],
                product_id=setup_data['product_id'],
                quantity=200
            )
            db.session.add(inventory)
            db.session.commit()
        
        # 创建出库单
        data = {
            'warehouse_id': setup_data['warehouse_id'],
            'customer_id': setup_data['customer_id'],
            'items': [
                {
                    'product_id': setup_data['product_id'],
                    'location_id': setup_data['location_id'],
                    'quantity': 50
                }
            ]
        }
        
        create_response = client.post(
            '/api/outbound/sales',
            data=json.dumps(data),
            content_type='application/json',
            headers={'X-User-ID': '1'}
        )
        
        order_id = json.loads(create_response.data)['id']
        
        # 查询出库单
        response = client.get(f'/api/outbound/{order_id}')
        
        assert response.status_code == 200
        result = json.loads(response.data)
        assert result['id'] == order_id
    
    def test_approve_outbound_order(self, client, setup_data, app):
        """测试审核出库单"""
        # 先创建库存
        with app.app_context():
            from app.models.inventory import Inventory
            inventory = Inventory(
                location_id=setup_data['location_id'],
                product_id=setup_data['product_id'],
                quantity=200
            )
            db.session.add(inventory)
            db.session.commit()
        
        # 创建出库单
        data = {
            'warehouse_id': setup_data['warehouse_id'],
            'customer_id': setup_data['customer_id'],
            'items': [
                {
                    'product_id': setup_data['product_id'],
                    'location_id': setup_data['location_id'],
                    'quantity': 50
                }
            ]
        }
        
        create_response = client.post(
            '/api/outbound/sales',
            data=json.dumps(data),
            content_type='application/json',
            headers={'X-User-ID': '1'}
        )
        
        order_id = json.loads(create_response.data)['id']
        
        # 审核出库单
        response = client.put(
            f'/api/outbound/{order_id}/approve',
            headers={'X-User-ID': '1'}
        )
        
        assert response.status_code == 200
        result = json.loads(response.data)
        assert result['status'] == 'COMPLETED'
    
    def test_get_outbound_trace(self, client, setup_data, app):
        """测试查询出库单追溯信息"""
        # 先创建库存
        with app.app_context():
            from app.models.inventory import Inventory
            inventory = Inventory(
                location_id=setup_data['location_id'],
                product_id=setup_data['product_id'],
                quantity=200
            )
            db.session.add(inventory)
            db.session.commit()
        
        # 创建出库单
        data = {
            'warehouse_id': setup_data['warehouse_id'],
            'customer_id': setup_data['customer_id'],
            'items': [
                {
                    'product_id': setup_data['product_id'],
                    'location_id': setup_data['location_id'],
                    'quantity': 50
                }
            ]
        }
        
        create_response = client.post(
            '/api/outbound/sales',
            data=json.dumps(data),
            content_type='application/json',
            headers={'X-User-ID': '1'}
        )
        
        order_id = json.loads(create_response.data)['id']
        
        # 查询追溯信息
        response = client.get(f'/api/outbound/{order_id}/trace')
        
        assert response.status_code == 200
        result = json.loads(response.data)
        assert 'order' in result
        assert 'items' in result
        assert 'lifecycle' in result
        assert result['order']['order_type'] == 'SALES'
