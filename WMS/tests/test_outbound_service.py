"""
出库服务单元测试
"""
import pytest
from datetime import datetime
from app import create_app, db
from app.models.product import Product
from app.models.warehouse import Warehouse
from app.models.location import Location
from app.models.inventory import Inventory
from app.models.customer import Customer
from app.models.outbound_order import OutboundOrder, OutboundOrderItem
from app.services.outbound_service import OutboundService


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
        warehouse1 = Warehouse(
            code='WH001',
            name='主仓库',
            address='测试地址1',
            manager='张三',
            contact='13800138000',
            created_by=1
        )
        warehouse2 = Warehouse(
            code='WH002',
            name='分仓库',
            address='测试地址2',
            manager='李四',
            contact='13800138001',
            created_by=1
        )
        db.session.add_all([warehouse1, warehouse2])
        db.session.flush()
        
        # 创建库位
        location1 = Location(
            code='LOC001',
            warehouse_id=warehouse1.id,
            name='A区01号',
            location_type='货架',
            capacity=1000,
            is_active=True,
            created_by=1
        )
        location2 = Location(
            code='LOC002',
            warehouse_id=warehouse1.id,
            name='A区02号',
            location_type='货架',
            capacity=1000,
            is_active=True,
            created_by=1
        )
        location3 = Location(
            code='LOC003',
            warehouse_id=warehouse2.id,
            name='B区01号',
            location_type='货架',
            capacity=1000,
            is_active=True,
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
        
        # 创建客户
        customer = Customer(
            code='CUS001',
            name='客户A',
            contact_person='赵六',
            contact_phone='13800138003',
            is_active=True,
            created_by=1
        )
        db.session.add(customer)
        db.session.flush()
        
        # 创建库存
        inventory1 = Inventory(
            location_id=location1.id,
            product_id=product1.id,
            quantity=200
        )
        inventory2 = Inventory(
            location_id=location2.id,
            product_id=product2.id,
            quantity=150
        )
        db.session.add_all([inventory1, inventory2])
        
        db.session.commit()
        
        return {
            'warehouse1_id': warehouse1.id,
            'warehouse2_id': warehouse2.id,
            'location1_id': location1.id,
            'location2_id': location2.id,
            'location3_id': location3.id,
            'product1_id': product1.id,
            'product2_id': product2.id,
            'customer_id': customer.id
        }


class TestOutboundService:
    """出库服务测试类"""
    
    def test_create_sales_outbound_success(self, app, setup_data):
        """测试创建订单出库单 - 成功"""
        with app.app_context():
            data = {
                'warehouse_id': setup_data['warehouse1_id'],
                'customer_id': setup_data['customer_id'],
                'items': [
                    {
                        'product_id': setup_data['product1_id'],
                        'location_id': setup_data['location1_id'],
                        'quantity': 50
                    },
                    {
                        'product_id': setup_data['product2_id'],
                        'location_id': setup_data['location2_id'],
                        'quantity': 30
                    }
                ],
                'remark': '测试订单出库'
            }
            
            order = OutboundService.create_sales_outbound(data, user_id=1)
            
            assert order is not None
            assert order.order_type == 'SALES'
            assert order.status == 'PENDING'
            assert order.total_quantity == 80
            assert order.warehouse_id == setup_data['warehouse1_id']
            assert order.customer_id == setup_data['customer_id']
            assert order.order_no.startswith('OUT-SALES-')
            
            # 验证明细
            items = order.items.all()
            assert len(items) == 2
    
    def test_create_sales_outbound_insufficient_inventory(self, app, setup_data):
        """测试创建订单出库单 - 库存不足"""
        with app.app_context():
            data = {
                'warehouse_id': setup_data['warehouse1_id'],
                'customer_id': setup_data['customer_id'],
                'items': [
                    {
                        'product_id': setup_data['product1_id'],
                        'location_id': setup_data['location1_id'],
                        'quantity': 300  # 超过库存200
                    }
                ]
            }
            
            with pytest.raises(ValueError, match="库存不足"):
                OutboundService.create_sales_outbound(data, user_id=1)
    
    def test_create_transfer_outbound_success(self, app, setup_data):
        """测试创建调拨出库单 - 成功"""
        with app.app_context():
            data = {
                'warehouse_id': setup_data['warehouse1_id'],
                'target_warehouse_id': setup_data['warehouse2_id'],
                'items': [
                    {
                        'product_id': setup_data['product1_id'],
                        'location_id': setup_data['location1_id'],
                        'quantity': 50
                    }
                ],
                'remark': '测试调拨出库'
            }
            
            order = OutboundService.create_transfer_outbound(data, user_id=1)
            
            assert order is not None
            assert order.order_type == 'TRANSFER'
            assert order.status == 'PENDING'
            assert order.total_quantity == 50
            assert order.warehouse_id == setup_data['warehouse1_id']
            assert order.target_warehouse_id == setup_data['warehouse2_id']
            assert order.order_no.startswith('OUT-TRANSFER-')
    
    def test_create_transfer_outbound_same_warehouse(self, app, setup_data):
        """测试创建调拨出库单 - 源仓库和目标仓库相同"""
        with app.app_context():
            data = {
                'warehouse_id': setup_data['warehouse1_id'],
                'target_warehouse_id': setup_data['warehouse1_id'],  # 相同仓库
                'items': [
                    {
                        'product_id': setup_data['product1_id'],
                        'location_id': setup_data['location1_id'],
                        'quantity': 50
                    }
                ]
            }
            
            with pytest.raises(ValueError, match="源仓库和目标仓库不能相同"):
                OutboundService.create_transfer_outbound(data, user_id=1)
    
    def test_approve_sales_outbound_success(self, app, setup_data):
        """测试审核订单出库单 - 成功"""
        with app.app_context():
            # 先创建一个出库单
            data = {
                'warehouse_id': setup_data['warehouse1_id'],
                'customer_id': setup_data['customer_id'],
                'items': [
                    {
                        'product_id': setup_data['product1_id'],
                        'location_id': setup_data['location1_id'],
                        'quantity': 50
                    }
                ]
            }
            
            order = OutboundService.create_sales_outbound(data, user_id=1)
            order_id = order.id
            
            # 审核出库单
            approved_order = OutboundService.approve_outbound(order_id, user_id=2)
            
            assert approved_order.status == 'COMPLETED'
            assert approved_order.approved_by == 2
            assert approved_order.approved_at is not None
            
            # 验证库存已减少
            inventory = Inventory.query.filter_by(
                location_id=setup_data['location1_id'],
                product_id=setup_data['product1_id']
            ).first()
            assert inventory is not None
            assert inventory.quantity == 150  # 200 - 50
    
    def test_approve_transfer_outbound_success(self, app, setup_data):
        """测试审核调拨出库单 - 成功"""
        with app.app_context():
            # 创建调拨出库单
            data = {
                'warehouse_id': setup_data['warehouse1_id'],
                'target_warehouse_id': setup_data['warehouse2_id'],
                'items': [
                    {
                        'product_id': setup_data['product1_id'],
                        'location_id': setup_data['location1_id'],
                        'quantity': 50
                    }
                ]
            }
            
            order = OutboundService.create_transfer_outbound(data, user_id=1)
            
            # 审核出库单
            approved_order = OutboundService.approve_outbound(order.id, user_id=2)
            
            # 调拨出库单审核后状态应为WAITING_INBOUND
            assert approved_order.status == 'WAITING_INBOUND'
            assert approved_order.approved_by == 2
    
    def test_approve_outbound_insufficient_inventory(self, app, setup_data):
        """测试审核出库单 - 库存不足（并发场景）"""
        with app.app_context():
            # 创建出库单
            data = {
                'warehouse_id': setup_data['warehouse1_id'],
                'customer_id': setup_data['customer_id'],
                'items': [
                    {
                        'product_id': setup_data['product1_id'],
                        'location_id': setup_data['location1_id'],
                        'quantity': 50
                    }
                ]
            }
            
            order = OutboundService.create_sales_outbound(data, user_id=1)
            
            # 模拟库存被其他操作减少
            inventory = Inventory.query.filter_by(
                location_id=setup_data['location1_id'],
                product_id=setup_data['product1_id']
            ).first()
            inventory.quantity = 30  # 减少到30，不足50
            db.session.commit()
            
            # 审核应该失败
            with pytest.raises(ValueError, match="库存不足"):
                OutboundService.approve_outbound(order.id, user_id=2)
    
    def test_get_outbound_trace(self, app, setup_data):
        """测试获取出库单追溯信息"""
        with app.app_context():
            # 创建并审核一个出库单
            data = {
                'warehouse_id': setup_data['warehouse1_id'],
                'customer_id': setup_data['customer_id'],
                'items': [
                    {
                        'product_id': setup_data['product1_id'],
                        'location_id': setup_data['location1_id'],
                        'quantity': 50
                    }
                ],
                'remark': '测试追溯'
            }
            
            order = OutboundService.create_sales_outbound(data, user_id=1)
            OutboundService.approve_outbound(order.id, user_id=2)
            
            # 获取追溯信息
            trace = OutboundService.get_outbound_trace(order.id)
            
            assert 'order' in trace
            assert 'items' in trace
            assert 'lifecycle' in trace
            assert 'related_orders' in trace
            
            # 验证订单信息
            assert trace['order']['order_no'] == order.order_no
            assert trace['order']['order_type'] == 'SALES'
            assert 'warehouse_name' in trace['order']
            assert 'customer_name' in trace['order']
            
            # 验证明细信息
            assert len(trace['items']) == 1
            assert 'product_code' in trace['items'][0]
            assert 'location_code' in trace['items'][0]
            
            # 验证生命周期信息
            assert trace['lifecycle']['current_status'] == 'COMPLETED'
            assert trace['lifecycle']['created_by'] == 1
            assert trace['lifecycle']['approved_by'] == 2
            assert len(trace['lifecycle']['status_history']) == 2
