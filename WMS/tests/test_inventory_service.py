"""
库存服务单元测试
"""
import pytest
from app import create_app, db
from app.models.product import Product
from app.models.warehouse import Warehouse
from app.models.location import Location
from app.models.inventory import Inventory
from app.services.inventory_service import InventoryService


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
        location3 = Location(
            code='LOC003',
            warehouse_id=warehouse.id,
            name='A区03号',
            location_type='货架',
            capacity=1000,
            is_active=False,  # 禁用的库位
            created_by=1
        )
        db.session.add_all([location1, location2, location3])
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
        
        # 创建初始库存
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
        db.session.add_all([inventory1, inventory2])
        
        db.session.commit()
        
        # 返回ID而不是对象，避免detached instance错误
        return {
            'warehouse_id': warehouse.id,
            'location1_id': location1.id,
            'location2_id': location2.id,
            'location3_id': location3.id,
            'product1_id': product1.id,
            'product2_id': product2.id
        }


class TestInventoryService:
    """库存服务测试类"""
    
    def test_update_inventory_increase(self, app, setup_data):
        """测试增加库存"""
        with app.app_context():
            # 增加库存
            inventory = InventoryService.update_inventory(
                location_id=setup_data['location1_id'],
                product_id=setup_data['product1_id'],
                quantity_change=50,
                transaction_type='INBOUND'
            )
            
            assert inventory.quantity == 150  # 100 + 50
            
            # 验证数据库中的记录
            db_inventory = Inventory.query.filter_by(
                location_id=setup_data['location1_id'],
                product_id=setup_data['product1_id']
            ).first()
            assert db_inventory.quantity == 150
    
    def test_update_inventory_decrease(self, app, setup_data):
        """测试减少库存"""
        with app.app_context():
            # 减少库存
            inventory = InventoryService.update_inventory(
                location_id=setup_data['location1_id'],
                product_id=setup_data['product1_id'],
                quantity_change=-30,
                transaction_type='OUTBOUND'
            )
            
            assert inventory.quantity == 70  # 100 - 30
    
    def test_update_inventory_create_new(self, app, setup_data):
        """测试创建新库存记录"""
        with app.app_context():
            # 为新的库位-商品组合创建库存
            inventory = InventoryService.update_inventory(
                location_id=setup_data['location2_id'],
                product_id=setup_data['product2_id'],
                quantity_change=100,
                transaction_type='INBOUND'
            )
            
            assert inventory.quantity == 100
            assert inventory.location_id == setup_data['location2_id']
            assert inventory.product_id == setup_data['product2_id']
    
    def test_update_inventory_insufficient(self, app, setup_data):
        """测试库存不足时减少库存"""
        with app.app_context():
            # 尝试减少超过现有库存的数量
            with pytest.raises(ValueError, match="库存不足"):
                InventoryService.update_inventory(
                    location_id=setup_data['location1_id'],
                    product_id=setup_data['product1_id'],
                    quantity_change=-200,  # 当前库存只有100
                    transaction_type='OUTBOUND'
                )
    
    def test_update_inventory_disabled_location(self, app, setup_data):
        """测试禁用库位无法更新库存"""
        with app.app_context():
            # 尝试在禁用的库位上更新库存
            with pytest.raises(ValueError, match="已禁用"):
                InventoryService.update_inventory(
                    location_id=setup_data['location3_id'],
                    product_id=setup_data['product1_id'],
                    quantity_change=50,
                    transaction_type='INBOUND'
                )
    
    def test_update_inventory_invalid_location(self, app, setup_data):
        """测试无效库位ID"""
        with app.app_context():
            with pytest.raises(ValueError, match="库位ID .* 不存在"):
                InventoryService.update_inventory(
                    location_id=99999,
                    product_id=setup_data['product1_id'],
                    quantity_change=50,
                    transaction_type='INBOUND'
                )
    
    def test_update_inventory_invalid_product(self, app, setup_data):
        """测试无效商品ID"""
        with app.app_context():
            with pytest.raises(ValueError, match="商品ID .* 不存在"):
                InventoryService.update_inventory(
                    location_id=setup_data['location1_id'],
                    product_id=99999,
                    quantity_change=50,
                    transaction_type='INBOUND'
                )
    
    def test_check_inventory_sufficient_true(self, app, setup_data):
        """测试库存充足检查 - 充足"""
        with app.app_context():
            result = InventoryService.check_inventory_sufficient(
                location_id=setup_data['location1_id'],
                product_id=setup_data['product1_id'],
                required_quantity=50
            )
            
            assert result is True
    
    def test_check_inventory_sufficient_false(self, app, setup_data):
        """测试库存充足检查 - 不足"""
        with app.app_context():
            result = InventoryService.check_inventory_sufficient(
                location_id=setup_data['location1_id'],
                product_id=setup_data['product1_id'],
                required_quantity=200
            )
            
            assert result is False
    
    def test_check_inventory_sufficient_no_inventory(self, app, setup_data):
        """测试库存充足检查 - 无库存记录"""
        with app.app_context():
            result = InventoryService.check_inventory_sufficient(
                location_id=setup_data['location2_id'],
                product_id=setup_data['product2_id'],
                required_quantity=1
            )
            
            assert result is False
    
    def test_get_inventory_by_product(self, app, setup_data):
        """测试按商品查询库存"""
        with app.app_context():
            result = InventoryService.get_inventory_by_product(
                product_id=setup_data['product1_id']
            )
            
            assert len(result) == 2  # 商品A在两个库位有库存
            assert result[0]['product_code'] == 'P001'
            assert result[0]['product_name'] == '商品A'
            assert 'location_code' in result[0]
            assert 'warehouse_code' in result[0]
            assert 'quantity' in result[0]
            assert 'last_updated' in result[0]
    
    def test_get_inventory_by_product_invalid(self, app, setup_data):
        """测试按无效商品ID查询库存"""
        with app.app_context():
            with pytest.raises(ValueError, match="商品ID .* 不存在"):
                InventoryService.get_inventory_by_product(product_id=99999)
    
    def test_get_inventory_by_warehouse(self, app, setup_data):
        """测试按仓库查询库存"""
        with app.app_context():
            result = InventoryService.get_inventory_by_warehouse(
                warehouse_id=setup_data['warehouse_id']
            )
            
            assert len(result) == 2  # 仓库中有2条库存记录
            assert all('warehouse_code' in item for item in result)
            assert all('product_code' in item for item in result)
            assert all('location_code' in item for item in result)
    
    def test_get_inventory_by_warehouse_invalid(self, app, setup_data):
        """测试按无效仓库ID查询库存"""
        with app.app_context():
            with pytest.raises(ValueError, match="仓库ID .* 不存在"):
                InventoryService.get_inventory_by_warehouse(warehouse_id=99999)
    
    def test_get_inventory_by_location(self, app, setup_data):
        """测试按库位查询库存"""
        with app.app_context():
            result = InventoryService.get_inventory_by_location(
                location_id=setup_data['location1_id']
            )
            
            assert len(result) == 1  # 库位1只有1个商品
            assert result[0]['location_code'] == 'LOC001'
            assert result[0]['product_code'] == 'P001'
            assert result[0]['quantity'] == 100
    
    def test_get_inventory_by_location_invalid(self, app, setup_data):
        """测试按无效库位ID查询库存"""
        with app.app_context():
            with pytest.raises(ValueError, match="库位ID .* 不存在"):
                InventoryService.get_inventory_by_location(location_id=99999)
    
    def test_get_inventory_by_location_empty(self, app, setup_data):
        """测试查询空库位的库存"""
        with app.app_context():
            result = InventoryService.get_inventory_by_location(
                location_id=setup_data['location3_id']
            )
            
            assert len(result) == 0  # 库位3没有库存
