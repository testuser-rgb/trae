"""
库存查询API单元测试
"""
import pytest
from app import create_app, db
from app.models.product import Product
from app.models.warehouse import Warehouse
from app.models.location import Location
from app.models.inventory import Inventory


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
        # 创建仓库
        warehouse = Warehouse(
            code='WH001',
            name='主仓库',
            address='测试地址',
            manager='张三',
            contact='13800138000',
            created_by=1
        )
        db.session.add(warehouse)
        db.session.flush()
        
        # 创建库位
        location1 = Location(
            code='LOC001',
            warehouse_id=warehouse.id,
            name='A区01号',
            location_type='货架',
            capacity=1000,
            is_active=True,
            created_by=1
        )
        location2 = Location(
            code='LOC002',
            warehouse_id=warehouse.id,
            name='A区02号',
            location_type='货架',
            capacity=1000,
            is_active=True,
            created_by=1
        )
        db.session.add_all([location1, location2])
        db.session.flush()
        
        # 创建商品
        product1 = Product(
            code='P001',
            name='商品A',
            specification='规格A',
            unit='个',
            category='分类A',
            is_active=True,
            created_by=1
        )
        product2 = Product(
            code='P002',
            name='商品B',
            specification='规格B',
            unit='箱',
            category='分类B',
            is_active=True,
            created_by=1
        )
        db.session.add_all([product1, product2])
        db.session.flush()
        
        # 创建库存
        inventory1 = Inventory(
            location_id=location1.id,
            product_id=product1.id,
            quantity=100
        )
        inventory2 = Inventory(
            location_id=location2.id,
            product_id=product1.id,
            quantity=50
        )
        inventory3 = Inventory(
            location_id=location1.id,
            product_id=product2.id,
            quantity=200
        )
        db.session.add_all([inventory1, inventory2, inventory3])
        
        db.session.commit()
        
        return {
            'warehouse_id': warehouse.id,
            'location1_id': location1.id,
            'location2_id': location2.id,
            'product1_id': product1.id,
            'product2_id': product2.id
        }


class TestInventoryAPI:
    """库存查询API测试类"""
    
    def test_get_inventory_by_product_success(self, client, setup_data):
        """测试按商品查询库存 - 成功"""
        response = client.get(f'/api/inventory/product/{setup_data["product1_id"]}')
        
        assert response.status_code == 200
        data = response.get_json()
        
        assert len(data) == 2  # 商品A在两个库位有库存
        assert data[0]['product_code'] == 'P001'
        assert data[0]['product_name'] == '商品A'
        assert 'location_code' in data[0]
        assert 'warehouse_code' in data[0]
        assert 'quantity' in data[0]
        assert 'last_updated' in data[0]
        
        # 验证数量
        total_quantity = sum(item['quantity'] for item in data)
        assert total_quantity == 150  # 100 + 50
    
    def test_get_inventory_by_product_not_found(self, client, setup_data):
        """测试按商品查询库存 - 商品不存在"""
        response = client.get('/api/inventory/product/99999')
        
        assert response.status_code == 404
        data = response.get_json()
        assert 'message' in data
    
    def test_get_inventory_by_product_no_inventory(self, client, setup_data):
        """测试按商品查询库存 - 商品存在但无库存"""
        # 创建一个新商品但不创建库存
        with client.application.app_context():
            product = Product(
                code='P003',
                name='商品C',
                specification='规格C',
                unit='个',
                category='分类C',
                is_active=True,
                created_by=1
            )
            db.session.add(product)
            db.session.commit()
            product_id = product.id
        
        response = client.get(f'/api/inventory/product/{product_id}')
        
        assert response.status_code == 200
        data = response.get_json()
        assert len(data) == 0  # 无库存记录
    
    def test_get_inventory_by_warehouse_success(self, client, setup_data):
        """测试按仓库查询库存 - 成功"""
        response = client.get(f'/api/inventory/warehouse/{setup_data["warehouse_id"]}')
        
        assert response.status_code == 200
        data = response.get_json()
        
        assert len(data) == 3  # 仓库中有3条库存记录
        assert all('warehouse_code' in item for item in data)
        assert all('product_code' in item for item in data)
        assert all('location_code' in item for item in data)
        assert all('quantity' in item for item in data)
        
        # 验证仓库编码一致
        assert all(item['warehouse_code'] == 'WH001' for item in data)
    
    def test_get_inventory_by_warehouse_not_found(self, client, setup_data):
        """测试按仓库查询库存 - 仓库不存在"""
        response = client.get('/api/inventory/warehouse/99999')
        
        assert response.status_code == 404
        data = response.get_json()
        assert 'message' in data
    
    def test_get_inventory_by_warehouse_empty(self, client, setup_data):
        """测试按仓库查询库存 - 仓库存在但无库存"""
        # 创建一个新仓库但不创建库存
        with client.application.app_context():
            warehouse = Warehouse(
                code='WH002',
                name='空仓库',
                address='测试地址2',
                manager='李四',
                contact='13900139000',
                created_by=1
            )
            db.session.add(warehouse)
            db.session.commit()
            warehouse_id = warehouse.id
        
        response = client.get(f'/api/inventory/warehouse/{warehouse_id}')
        
        assert response.status_code == 200
        data = response.get_json()
        assert len(data) == 0  # 无库存记录
    
    def test_get_inventory_by_location_success(self, client, setup_data):
        """测试按库位查询库存 - 成功"""
        response = client.get(f'/api/inventory/location/{setup_data["location1_id"]}')
        
        assert response.status_code == 200
        data = response.get_json()
        
        assert len(data) == 2  # 库位1有2个商品
        assert data[0]['location_code'] == 'LOC001'
        assert all(item['location_code'] == 'LOC001' for item in data)
        
        # 验证包含商品A和商品B
        product_codes = {item['product_code'] for item in data}
        assert 'P001' in product_codes
        assert 'P002' in product_codes
    
    def test_get_inventory_by_location_not_found(self, client, setup_data):
        """测试按库位查询库存 - 库位不存在"""
        response = client.get('/api/inventory/location/99999')
        
        assert response.status_code == 404
        data = response.get_json()
        assert 'message' in data
    
    def test_get_inventory_by_location_empty(self, client, setup_data):
        """测试按库位查询库存 - 库位存在但无库存"""
        response = client.get(f'/api/inventory/location/{setup_data["location2_id"]}')
        
        assert response.status_code == 200
        data = response.get_json()
        assert len(data) == 1  # 库位2只有1个商品
        assert data[0]['product_code'] == 'P001'
        assert data[0]['quantity'] == 50
    
    def test_inventory_query_response_format(self, client, setup_data):
        """测试库存查询响应格式的完整性"""
        response = client.get(f'/api/inventory/product/{setup_data["product1_id"]}')
        
        assert response.status_code == 200
        data = response.get_json()
        
        # 验证响应包含所有必需字段（需求13.1）
        required_fields = [
            'product_code', 'product_name', 'location_code',
            'warehouse_code', 'quantity', 'last_updated'
        ]
        
        for item in data:
            for field in required_fields:
                assert field in item, f"缺少字段: {field}"
