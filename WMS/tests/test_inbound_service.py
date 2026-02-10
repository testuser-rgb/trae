"""
入库服务单元测试
"""
import pytest
from datetime import datetime
from app import create_app, db
from app.models.product import Product
from app.models.warehouse import Warehouse
from app.models.location import Location
from app.models.inventory import Inventory
from app.models.supplier import Supplier
from app.models.customer import Customer
from app.models.inbound_order import InboundOrder, InboundOrderItem
from app.models.outbound_order import OutboundOrder, OutboundOrderItem
from app.services.inbound_service import InboundService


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
            warehouse_id=warehouse1.id,
            name='A区03号',
            location_type='货架',
            capacity=1000,
            is_active=False,  # 禁用的库位
            created_by=1
        )
        location4 = Location(
            code='LOC004',
            warehouse_id=warehouse2.id,
            name='B区01号',
            location_type='货架',
            capacity=1000,
            is_active=True,
            created_by=1
        )
        db.session.add_all([location1, location2, location3, location4])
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
        
        # 创建供应商
        supplier = Supplier(
            code='SUP001',
            name='供应商A',
            contact_person='王五',
            contact_phone='13800138002',
            is_active=True,
            created_by=1
        )
        db.session.add(supplier)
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
        
        # 创建一个已完成的出库单（用于测试退货）
        outbound_order = OutboundOrder(
            order_no='OUT-SALES-20240101-0001',
            order_type='SALES',
            warehouse_id=warehouse1.id,
            customer_id=customer.id,
            status='COMPLETED',
            total_quantity=100,
            created_by=1,
            approved_by=1,
            approved_at=datetime.utcnow()
        )
        db.session.add(outbound_order)
        db.session.flush()
        
        # 创建出库单明细
        outbound_item = OutboundOrderItem(
            outbound_order_id=outbound_order.id,
            product_id=product1.id,
            location_id=location1.id,
            quantity=100
        )
        db.session.add(outbound_item)
        
        # 创建一个待入库的调拨出库单
        transfer_outbound = OutboundOrder(
            order_no='OUT-TRANSFER-20240101-0001',
            order_type='TRANSFER',
            warehouse_id=warehouse1.id,
            target_warehouse_id=warehouse2.id,
            status='WAITING_INBOUND',
            total_quantity=50,
            created_by=1,
            approved_by=1,
            approved_at=datetime.utcnow()
        )
        db.session.add(transfer_outbound)
        db.session.flush()
        
        # 创建调拨出库单明细
        transfer_item = OutboundOrderItem(
            outbound_order_id=transfer_outbound.id,
            product_id=product1.id,
            location_id=location1.id,
            quantity=50
        )
        db.session.add(transfer_item)
        
        db.session.commit()
        
        return {
            'warehouse1_id': warehouse1.id,
            'warehouse2_id': warehouse2.id,
            'location1_id': location1.id,
            'location2_id': location2.id,
            'location3_id': location3.id,
            'location4_id': location4.id,
            'product1_id': product1.id,
            'product2_id': product2.id,
            'supplier_id': supplier.id,
            'customer_id': customer.id,
            'outbound_order_id': outbound_order.id,
            'transfer_outbound_id': transfer_outbound.id
        }


class TestInboundService:
    """入库服务测试类"""
    
    def test_create_purchase_inbound_success(self, app, setup_data):
        """测试创建采购入库单 - 成功"""
        with app.app_context():
            data = {
                'warehouse_id': setup_data['warehouse1_id'],
                'supplier_id': setup_data['supplier_id'],
                'items': [
                    {
                        'product_id': setup_data['product1_id'],
                        'location_id': setup_data['location1_id'],
                        'quantity': 100
                    },
                    {
                        'product_id': setup_data['product2_id'],
                        'location_id': setup_data['location2_id'],
                        'quantity': 50
                    }
                ],
                'remark': '测试采购入库'
            }
            
            order = InboundService.create_purchase_inbound(data, user_id=1)
            
            assert order is not None
            assert order.order_type == 'PURCHASE'
            assert order.status == 'PENDING'
            assert order.total_quantity == 150
            assert order.warehouse_id == setup_data['warehouse1_id']
            assert order.supplier_id == setup_data['supplier_id']
            assert order.order_no.startswith('IN-PURCHASE-')
            
            # 验证明细
            items = order.items.all()
            assert len(items) == 2

    def test_create_purchase_inbound_missing_warehouse(self, app, setup_data):
        """测试创建采购入库单 - 缺少仓库ID"""
        with app.app_context():
            data = {
                'supplier_id': setup_data['supplier_id'],
                'items': [
                    {
                        'product_id': setup_data['product1_id'],
                        'location_id': setup_data['location1_id'],
                        'quantity': 100
                    }
                ]
            }
            
            with pytest.raises(ValueError, match="目标仓库ID不能为空"):
                InboundService.create_purchase_inbound(data, user_id=1)
    
    def test_create_purchase_inbound_disabled_location(self, app, setup_data):
        """测试创建采购入库单 - 禁用的库位"""
        with app.app_context():
            data = {
                'warehouse_id': setup_data['warehouse1_id'],
                'supplier_id': setup_data['supplier_id'],
                'items': [
                    {
                        'product_id': setup_data['product1_id'],
                        'location_id': setup_data['location3_id'],  # 禁用的库位
                        'quantity': 100
                    }
                ]
            }
            
            with pytest.raises(ValueError, match="已禁用，无法入库"):
                InboundService.create_purchase_inbound(data, user_id=1)
    
    def test_create_purchase_inbound_invalid_quantity(self, app, setup_data):
        """测试创建采购入库单 - 无效数量"""
        with app.app_context():
            data = {
                'warehouse_id': setup_data['warehouse1_id'],
                'supplier_id': setup_data['supplier_id'],
                'items': [
                    {
                        'product_id': setup_data['product1_id'],
                        'location_id': setup_data['location1_id'],
                        'quantity': -10  # 负数
                    }
                ]
            }
            
            with pytest.raises(ValueError, match="入库数量必须大于0"):
                InboundService.create_purchase_inbound(data, user_id=1)
    
    def test_create_return_inbound_success(self, app, setup_data):
        """测试创建退货入库单 - 成功"""
        with app.app_context():
            data = {
                'warehouse_id': setup_data['warehouse1_id'],
                'customer_id': setup_data['customer_id'],
                'related_outbound_order_id': setup_data['outbound_order_id'],
                'items': [
                    {
                        'product_id': setup_data['product1_id'],
                        'location_id': setup_data['location1_id'],
                        'quantity': 50  # 退货50个，原出库100个
                    }
                ],
                'remark': '测试退货入库'
            }
            
            order = InboundService.create_return_inbound(data, user_id=1)
            
            assert order is not None
            assert order.order_type == 'RETURN'
            assert order.status == 'PENDING'
            assert order.total_quantity == 50
            assert order.customer_id == setup_data['customer_id']
            assert order.related_outbound_order_id == setup_data['outbound_order_id']
            assert order.order_no.startswith('IN-RETURN-')
    
    def test_create_return_inbound_exceed_quantity(self, app, setup_data):
        """测试创建退货入库单 - 退货数量超限"""
        with app.app_context():
            data = {
                'warehouse_id': setup_data['warehouse1_id'],
                'customer_id': setup_data['customer_id'],
                'related_outbound_order_id': setup_data['outbound_order_id'],
                'items': [
                    {
                        'product_id': setup_data['product1_id'],
                        'location_id': setup_data['location1_id'],
                        'quantity': 150  # 超过原出库数量100
                    }
                ]
            }
            
            with pytest.raises(ValueError, match="退货数量.*超过原出库数量"):
                InboundService.create_return_inbound(data, user_id=1)
    
    def test_create_return_inbound_invalid_outbound(self, app, setup_data):
        """测试创建退货入库单 - 无效的出库单ID"""
        with app.app_context():
            data = {
                'warehouse_id': setup_data['warehouse1_id'],
                'customer_id': setup_data['customer_id'],
                'related_outbound_order_id': 99999,  # 不存在的出库单
                'items': [
                    {
                        'product_id': setup_data['product1_id'],
                        'location_id': setup_data['location1_id'],
                        'quantity': 50
                    }
                ]
            }
            
            with pytest.raises(ValueError, match="原出库单ID .* 不存在"):
                InboundService.create_return_inbound(data, user_id=1)
    
    def test_create_transfer_inbound_success(self, app, setup_data):
        """测试创建调拨入库单 - 成功"""
        with app.app_context():
            data = {
                'warehouse_id': setup_data['warehouse2_id'],
                'source_warehouse_id': setup_data['warehouse1_id'],
                'related_outbound_order_id': setup_data['transfer_outbound_id'],
                'items': [
                    {
                        'product_id': setup_data['product1_id'],
                        'location_id': setup_data['location4_id'],
                        'quantity': 50
                    }
                ],
                'remark': '测试调拨入库'
            }
            
            order = InboundService.create_transfer_inbound(data, user_id=1)
            
            assert order is not None
            assert order.order_type == 'TRANSFER'
            assert order.status == 'PENDING'
            assert order.total_quantity == 50
            assert order.source_warehouse_id == setup_data['warehouse1_id']
            assert order.related_outbound_order_id == setup_data['transfer_outbound_id']
            assert order.order_no.startswith('IN-TRANSFER-')
    
    def test_create_transfer_inbound_invalid_outbound_type(self, app, setup_data):
        """测试创建调拨入库单 - 出库单类型错误"""
        with app.app_context():
            data = {
                'warehouse_id': setup_data['warehouse2_id'],
                'source_warehouse_id': setup_data['warehouse1_id'],
                'related_outbound_order_id': setup_data['outbound_order_id'],  # 这是销售出库单，不是调拨出库单
                'items': [
                    {
                        'product_id': setup_data['product1_id'],
                        'location_id': setup_data['location4_id'],
                        'quantity': 50
                    }
                ]
            }
            
            with pytest.raises(ValueError, match="不是调拨出库单"):
                InboundService.create_transfer_inbound(data, user_id=1)
    
    def test_approve_inbound_success(self, app, setup_data):
        """测试审核入库单 - 成功"""
        with app.app_context():
            # 先创建一个入库单
            data = {
                'warehouse_id': setup_data['warehouse1_id'],
                'supplier_id': setup_data['supplier_id'],
                'items': [
                    {
                        'product_id': setup_data['product1_id'],
                        'location_id': setup_data['location1_id'],
                        'quantity': 100
                    }
                ]
            }
            
            order = InboundService.create_purchase_inbound(data, user_id=1)
            order_id = order.id
            
            # 审核入库单
            approved_order = InboundService.approve_inbound(order_id, user_id=2)
            
            assert approved_order.status == 'COMPLETED'
            assert approved_order.approved_by == 2
            assert approved_order.approved_at is not None
            
            # 验证库存已更新
            inventory = Inventory.query.filter_by(
                location_id=setup_data['location1_id'],
                product_id=setup_data['product1_id']
            ).first()
            assert inventory is not None
            assert inventory.quantity == 100
    
    def test_approve_inbound_invalid_status(self, app, setup_data):
        """测试审核入库单 - 状态错误"""
        with app.app_context():
            # 创建并审核一个入库单
            data = {
                'warehouse_id': setup_data['warehouse1_id'],
                'supplier_id': setup_data['supplier_id'],
                'items': [
                    {
                        'product_id': setup_data['product1_id'],
                        'location_id': setup_data['location1_id'],
                        'quantity': 100
                    }
                ]
            }
            
            order = InboundService.create_purchase_inbound(data, user_id=1)
            InboundService.approve_inbound(order.id, user_id=2)
            
            # 尝试再次审核
            with pytest.raises(ValueError, match="无法审核"):
                InboundService.approve_inbound(order.id, user_id=2)
    
    def test_approve_transfer_inbound_updates_outbound(self, app, setup_data):
        """测试审核调拨入库单 - 更新出库单状态"""
        with app.app_context():
            # 创建调拨入库单
            data = {
                'warehouse_id': setup_data['warehouse2_id'],
                'source_warehouse_id': setup_data['warehouse1_id'],
                'related_outbound_order_id': setup_data['transfer_outbound_id'],
                'items': [
                    {
                        'product_id': setup_data['product1_id'],
                        'location_id': setup_data['location4_id'],
                        'quantity': 50
                    }
                ]
            }
            
            order = InboundService.create_transfer_inbound(data, user_id=1)
            
            # 审核入库单
            InboundService.approve_inbound(order.id, user_id=2)
            
            # 验证调拨出库单状态已更新为COMPLETED
            outbound = OutboundOrder.query.get(setup_data['transfer_outbound_id'])
            assert outbound.status == 'COMPLETED'
    
    def test_get_inbound_trace(self, app, setup_data):
        """测试获取入库单追溯信息"""
        with app.app_context():
            # 创建并审核一个入库单
            data = {
                'warehouse_id': setup_data['warehouse1_id'],
                'supplier_id': setup_data['supplier_id'],
                'items': [
                    {
                        'product_id': setup_data['product1_id'],
                        'location_id': setup_data['location1_id'],
                        'quantity': 100
                    }
                ],
                'remark': '测试追溯'
            }
            
            order = InboundService.create_purchase_inbound(data, user_id=1)
            InboundService.approve_inbound(order.id, user_id=2)
            
            # 获取追溯信息
            trace = InboundService.get_inbound_trace(order.id)
            
            assert 'order' in trace
            assert 'items' in trace
            assert 'lifecycle' in trace
            assert 'related_orders' in trace
            
            # 验证订单信息
            assert trace['order']['order_no'] == order.order_no
            assert trace['order']['order_type'] == 'PURCHASE'
            assert 'warehouse_name' in trace['order']
            assert 'supplier_name' in trace['order']
            
            # 验证明细信息
            assert len(trace['items']) == 1
            assert 'product_code' in trace['items'][0]
            assert 'location_code' in trace['items'][0]
            
            # 验证生命周期信息
            assert trace['lifecycle']['current_status'] == 'COMPLETED'
            assert trace['lifecycle']['created_by'] == 1
            assert trace['lifecycle']['approved_by'] == 2
            assert len(trace['lifecycle']['status_history']) == 2
    
    def test_get_inbound_trace_with_return(self, app, setup_data):
        """测试获取退货入库单追溯信息 - 包含关联出库单"""
        with app.app_context():
            # 创建退货入库单
            data = {
                'warehouse_id': setup_data['warehouse1_id'],
                'customer_id': setup_data['customer_id'],
                'related_outbound_order_id': setup_data['outbound_order_id'],
                'items': [
                    {
                        'product_id': setup_data['product1_id'],
                        'location_id': setup_data['location1_id'],
                        'quantity': 50
                    }
                ]
            }
            
            order = InboundService.create_return_inbound(data, user_id=1)
            
            # 获取追溯信息
            trace = InboundService.get_inbound_trace(order.id)
            
            # 验证关联单据信息
            assert 'original_outbound_order' in trace['related_orders']
            assert trace['related_orders']['original_outbound_order']['order_no'] == 'OUT-SALES-20240101-0001'
    
    def test_get_inbound_trace_invalid_order(self, app, setup_data):
        """测试获取追溯信息 - 无效的入库单ID"""
        with app.app_context():
            with pytest.raises(ValueError, match="入库单ID .* 不存在"):
                InboundService.get_inbound_trace(99999)
