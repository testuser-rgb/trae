"""
出库服务
负责处理所有出库业务逻辑
"""
from datetime import datetime
from typing import Dict, List, Optional
from sqlalchemy.exc import SQLAlchemyError
from app import db
from app.models.outbound_order import OutboundOrder, OutboundOrderItem
from app.models.inbound_order import InboundOrder
from app.models.product import Product
from app.models.location import Location
from app.models.warehouse import Warehouse
from app.models.customer import Customer
from app.models.operation_log import OperationLog
from app.services.inventory_service import InventoryService
from app.utils.decorators import log_operation


class OutboundService:
    """出库服务类"""
    
    @staticmethod
    def _generate_order_no(order_type: str) -> str:
        """
        生成出库单号
        格式：OUT-{类型}-{日期}-{序号}
        例如：OUT-SALES-20240101-0001
        """
        from datetime import datetime
        date_str = datetime.now().strftime('%Y%m%d')
        
        # 查询当天该类型的最大序号
        prefix = f'OUT-{order_type}-{date_str}-'
        last_order = OutboundOrder.query.filter(
            OutboundOrder.order_no.like(f'{prefix}%')
        ).order_by(OutboundOrder.order_no.desc()).first()
        
        if last_order:
            # 提取序号并加1
            last_seq = int(last_order.order_no.split('-')[-1])
            seq = last_seq + 1
        else:
            seq = 1
        
        return f'{prefix}{seq:04d}'
    
    @staticmethod
    @log_operation(
        'CREATE',
        'OUTBOUND_ORDER',
        get_target_id=lambda result, *args, **kwargs: result.id,
        get_content=lambda result, *args, **kwargs: result.to_dict()
    )
    def create_sales_outbound(data: dict, user_id: int) -> OutboundOrder:
        """
        创建订单出库单
        
        Args:
            data: 出库单数据
                {
                    'warehouse_id': int,  # 源仓库ID
                    'customer_id': int,   # 客户ID
                    'items': [            # 出库明细
                        {
                            'product_id': int,
                            'location_id': int,
                            'quantity': int
                        }
                    ],
                    'remark': str (可选)
                }
            user_id: 创建人ID
            
        Returns:
            OutboundOrder: 创建的出库单对象
            
        Raises:
            ValueError: 数据验证失败
            RuntimeError: 创建失败
            
        需求：4.1, 4.2
        """
        try:
            # 验证必填字段
            if not data.get('warehouse_id'):
                raise ValueError("源仓库ID不能为空")
            if not data.get('customer_id'):
                raise ValueError("客户ID不能为空")
            if not data.get('items') or len(data['items']) == 0:
                raise ValueError("出库明细不能为空")
            
            # 验证仓库是否存在
            warehouse = Warehouse.query.get(data['warehouse_id'])
            if not warehouse:
                raise ValueError(f"仓库ID {data['warehouse_id']} 不存在")
            if not warehouse.is_active:
                raise ValueError(f"仓库 {warehouse.code} 已禁用")
            
            # 验证客户是否存在
            customer = Customer.query.get(data['customer_id'])
            if not customer:
                raise ValueError(f"客户ID {data['customer_id']} 不存在")
            if not customer.is_active:
                raise ValueError(f"客户 {customer.code} 已禁用")
            
            # 验证出库明细
            total_quantity = 0
            for item in data['items']:
                # 验证商品
                product = Product.query.get(item['product_id'])
                if not product:
                    raise ValueError(f"商品ID {item['product_id']} 不存在")
                if not product.is_active:
                    raise ValueError(f"商品 {product.code} 已禁用")
                
                # 验证库位
                location = Location.query.get(item['location_id'])
                if not location:
                    raise ValueError(f"库位ID {item['location_id']} 不存在")
                if not location.is_active:
                    raise ValueError(f"库位 {location.code} 已禁用")
                if location.warehouse_id != data['warehouse_id']:
                    raise ValueError(f"库位 {location.code} 不属于源仓库")
                
                # 验证数量
                if item['quantity'] <= 0:
                    raise ValueError(f"商品 {product.code} 的出库数量必须大于0")
                
                # 验证库存是否充足
                if not InventoryService.check_inventory_sufficient(
                    item['location_id'], 
                    item['product_id'], 
                    item['quantity']
                ):
                    raise ValueError(
                        f"库位 {location.code} 中商品 {product.code} 库存不足"
                    )
                
                total_quantity += item['quantity']
            
            # 生成出库单号
            order_no = OutboundService._generate_order_no('SALES')
            
            # 创建出库单
            outbound_order = OutboundOrder(
                order_no=order_no,
                order_type='SALES',
                warehouse_id=data['warehouse_id'],
                customer_id=data['customer_id'],
                status='PENDING',
                total_quantity=total_quantity,
                remark=data.get('remark'),
                created_by=user_id
            )
            db.session.add(outbound_order)
            db.session.flush()
            
            # 创建出库明细
            for item in data['items']:
                order_item = OutboundOrderItem(
                    outbound_order_id=outbound_order.id,
                    product_id=item['product_id'],
                    location_id=item['location_id'],
                    quantity=item['quantity']
                )
                db.session.add(order_item)
            
            db.session.commit()
            return outbound_order
            
        except ValueError:
            db.session.rollback()
            raise
        except SQLAlchemyError as e:
            db.session.rollback()
            raise RuntimeError(f"创建订单出库单失败: {str(e)}")

    @staticmethod
    @log_operation(
        'CREATE',
        'OUTBOUND_ORDER',
        get_target_id=lambda result, *args, **kwargs: result.id,
        get_content=lambda result, *args, **kwargs: result.to_dict()
    )
    def create_transfer_outbound(data: dict, user_id: int) -> OutboundOrder:
        """
        创建调拨出库单
        
        Args:
            data: 出库单数据
                {
                    'warehouse_id': int,        # 源仓库ID
                    'target_warehouse_id': int, # 目标仓库ID
                    'items': [                  # 出库明细
                        {
                            'product_id': int,
                            'location_id': int,
                            'quantity': int
                        }
                    ],
                    'remark': str (可选)
                }
            user_id: 创建人ID
            
        Returns:
            OutboundOrder: 创建的出库单对象
            
        Raises:
            ValueError: 数据验证失败
            RuntimeError: 创建失败
            
        需求：5.1, 5.2
        """
        try:
            # 验证必填字段
            if not data.get('warehouse_id'):
                raise ValueError("源仓库ID不能为空")
            if not data.get('target_warehouse_id'):
                raise ValueError("目标仓库ID不能为空")
            if not data.get('items') or len(data['items']) == 0:
                raise ValueError("出库明细不能为空")
            
            # 验证源仓库是否存在
            warehouse = Warehouse.query.get(data['warehouse_id'])
            if not warehouse:
                raise ValueError(f"源仓库ID {data['warehouse_id']} 不存在")
            if not warehouse.is_active:
                raise ValueError(f"源仓库 {warehouse.code} 已禁用")
            
            # 验证目标仓库是否存在
            target_warehouse = Warehouse.query.get(data['target_warehouse_id'])
            if not target_warehouse:
                raise ValueError(f"目标仓库ID {data['target_warehouse_id']} 不存在")
            if not target_warehouse.is_active:
                raise ValueError(f"目标仓库 {target_warehouse.code} 已禁用")
            
            # 验证源仓库和目标仓库不能相同
            if data['warehouse_id'] == data['target_warehouse_id']:
                raise ValueError("源仓库和目标仓库不能相同")
            
            # 验证出库明细
            total_quantity = 0
            for item in data['items']:
                # 验证商品
                product = Product.query.get(item['product_id'])
                if not product:
                    raise ValueError(f"商品ID {item['product_id']} 不存在")
                if not product.is_active:
                    raise ValueError(f"商品 {product.code} 已禁用")
                
                # 验证库位
                location = Location.query.get(item['location_id'])
                if not location:
                    raise ValueError(f"库位ID {item['location_id']} 不存在")
                if not location.is_active:
                    raise ValueError(f"库位 {location.code} 已禁用")
                if location.warehouse_id != data['warehouse_id']:
                    raise ValueError(f"库位 {location.code} 不属于源仓库")
                
                # 验证数量
                if item['quantity'] <= 0:
                    raise ValueError(f"商品 {product.code} 的出库数量必须大于0")
                
                # 验证库存是否充足
                if not InventoryService.check_inventory_sufficient(
                    item['location_id'], 
                    item['product_id'], 
                    item['quantity']
                ):
                    raise ValueError(
                        f"库位 {location.code} 中商品 {product.code} 库存不足"
                    )
                
                total_quantity += item['quantity']
            
            # 生成出库单号
            order_no = OutboundService._generate_order_no('TRANSFER')
            
            # 创建出库单
            outbound_order = OutboundOrder(
                order_no=order_no,
                order_type='TRANSFER',
                warehouse_id=data['warehouse_id'],
                target_warehouse_id=data['target_warehouse_id'],
                status='PENDING',
                total_quantity=total_quantity,
                remark=data.get('remark'),
                created_by=user_id
            )
            db.session.add(outbound_order)
            db.session.flush()
            
            # 创建出库明细
            for item in data['items']:
                order_item = OutboundOrderItem(
                    outbound_order_id=outbound_order.id,
                    product_id=item['product_id'],
                    location_id=item['location_id'],
                    quantity=item['quantity']
                )
                db.session.add(order_item)
            
            db.session.commit()
            return outbound_order
            
        except ValueError:
            db.session.rollback()
            raise
        except SQLAlchemyError as e:
            db.session.rollback()
            raise RuntimeError(f"创建调拨出库单失败: {str(e)}")

    @staticmethod
    @log_operation(
        'APPROVE',
        'OUTBOUND_ORDER',
        get_target_id=lambda result, *args, **kwargs: result.id,
        get_content=lambda result, *args, **kwargs: result.to_dict()
    )
    def approve_outbound(order_id: int, user_id: int) -> OutboundOrder:
        """
        审核出库单，更新库存
        使用数据库事务和行级锁确保操作的原子性和互斥性
        
        Args:
            order_id: 出库单ID
            user_id: 审核人ID
            
        Returns:
            OutboundOrder: 审核后的出库单对象
            
        Raises:
            ValueError: 数据验证失败
            RuntimeError: 审核失败
            
        需求：4.4, 4.5, 5.3, 5.4, 15.1, 15.2, 15.3
        """
        try:
            # 开始事务（Flask-SQLAlchemy默认开启事务）
            # 使用悲观锁查询出库单，防止并发审核
            # with_for_update() 确保在事务提交前，其他事务无法修改这条记录
            outbound_order = OutboundOrder.query.filter_by(id=order_id).with_for_update().first()
            if not outbound_order:
                raise ValueError(f"出库单ID {order_id} 不存在")
            
            # 验证状态（锁定后再次检查状态，防止并发审核）
            if outbound_order.status != 'PENDING':
                raise ValueError(f"出库单 {outbound_order.order_no} 状态为 {outbound_order.status}，无法审核")
            
            # 获取出库明细
            items = outbound_order.items.all()
            if not items:
                raise ValueError(f"出库单 {outbound_order.order_no} 没有明细数据")
            
            # 再次验证库存是否充足（防止并发问题）
            for item in items:
                if not InventoryService.check_inventory_sufficient(
                    item.location_id, 
                    item.product_id, 
                    item.quantity
                ):
                    product = Product.query.get(item.product_id)
                    location = Location.query.get(item.location_id)
                    raise ValueError(
                        f"库位 {location.code} 中商品 {product.code} 库存不足，无法出库"
                    )
            
            # 更新库存（减少库存，每个update_inventory内部使用行级锁）
            for item in items:
                InventoryService.update_inventory(
                    location_id=item.location_id,
                    product_id=item.product_id,
                    quantity_change=-item.quantity,  # 负数表示减少
                    transaction_type='OUTBOUND'
                )
            
            # 更新出库单状态
            if outbound_order.order_type == 'SALES':
                # 订单出库完成
                outbound_order.status = 'COMPLETED'
            elif outbound_order.order_type == 'TRANSFER':
                # 调拨出库等待入库
                outbound_order.status = 'WAITING_INBOUND'
            
            outbound_order.approved_at = datetime.utcnow()
            outbound_order.approved_by = user_id
            
            # 提交事务
            db.session.commit()
            return outbound_order
            
        except ValueError:
            # 回滚事务
            db.session.rollback()
            raise
        except SQLAlchemyError as e:
            # 回滚事务
            db.session.rollback()
            raise RuntimeError(f"审核出库单失败: {str(e)}")
    
    @staticmethod
    def get_outbound_order(order_id: int) -> Optional[OutboundOrder]:
        """
        查询出库单
        
        Args:
            order_id: 出库单ID
            
        Returns:
            OutboundOrder: 出库单对象，不存在返回None
        """
        return OutboundOrder.query.get(order_id)

    @staticmethod
    def get_outbound_trace(order_id: int) -> dict:
        """
        获取出库单追溯信息
        返回完整的生命周期信息和关联单据信息
        
        Args:
            order_id: 出库单ID
            
        Returns:
            dict: 追溯信息
                {
                    'order': {...},           # 出库单基本信息
                    'items': [...],           # 出库明细
                    'lifecycle': {...},       # 生命周期信息
                    'related_orders': {...},  # 关联单据信息
                    'operation_logs': [...]   # 操作日志（完整审计追踪）
                }
            
        Raises:
            ValueError: 出库单不存在
            
        需求：12.2, 12.4, 12.5
        """
        # 查询出库单
        outbound_order = OutboundOrder.query.get(order_id)
        if not outbound_order:
            raise ValueError(f"出库单ID {order_id} 不存在")
        
        # 基本信息
        order_info = outbound_order.to_dict()
        
        # 补充关联实体信息
        if outbound_order.warehouse:
            order_info['warehouse_name'] = outbound_order.warehouse.name
            order_info['warehouse_code'] = outbound_order.warehouse.code
        
        if outbound_order.customer:
            order_info['customer_name'] = outbound_order.customer.name
            order_info['customer_code'] = outbound_order.customer.code
        
        if outbound_order.target_warehouse:
            order_info['target_warehouse_name'] = outbound_order.target_warehouse.name
            order_info['target_warehouse_code'] = outbound_order.target_warehouse.code
        
        # 出库明细
        items = []
        for item in outbound_order.items.all():
            item_info = item.to_dict()
            item_info['product_code'] = item.product.code
            item_info['product_name'] = item.product.name
            item_info['product_unit'] = item.product.unit
            item_info['location_code'] = item.location.code
            item_info['location_name'] = item.location.name
            items.append(item_info)
        
        # 生命周期信息
        lifecycle = {
            'created_at': outbound_order.created_at.isoformat() if outbound_order.created_at else None,
            'created_by': outbound_order.created_by,
            'approved_at': outbound_order.approved_at.isoformat() if outbound_order.approved_at else None,
            'approved_by': outbound_order.approved_by,
            'current_status': outbound_order.status,
            'status_history': [
                {
                    'status': 'PENDING',
                    'timestamp': outbound_order.created_at.isoformat() if outbound_order.created_at else None,
                    'user_id': outbound_order.created_by,
                    'description': '出库单创建'
                }
            ]
        }
        
        # 如果已审核，添加审核状态
        if outbound_order.status in ['APPROVED', 'COMPLETED', 'WAITING_INBOUND'] and outbound_order.approved_at:
            status_desc = '出库单审核通过'
            if outbound_order.status == 'WAITING_INBOUND':
                status_desc = '出库单审核通过，等待调拨入库'
            elif outbound_order.status == 'COMPLETED':
                status_desc = '出库单已完成'
            
            lifecycle['status_history'].append({
                'status': outbound_order.status,
                'timestamp': outbound_order.approved_at.isoformat(),
                'user_id': outbound_order.approved_by,
                'description': status_desc
            })
        
        # 查询操作日志，提供完整的审计追踪
        operation_logs = OperationLog.query.filter_by(
            target_type='OUTBOUND_ORDER',
            target_id=order_id
        ).order_by(OperationLog.operation_time.asc()).all()
        
        logs = []
        for log in operation_logs:
            log_info = {
                'id': log.id,
                'user_id': log.user_id,
                'operation_time': log.operation_time.isoformat() if log.operation_time else None,
                'operation_type': log.operation_type,
                'operation_content': log.operation_content,
                'ip_address': log.ip_address
            }
            logs.append(log_info)
        
        # 关联单据信息
        related_orders = {}
        
        # 如果是调拨出库，查找关联的调拨入库单
        if outbound_order.order_type == 'TRANSFER':
            # 查找关联的调拨入库单
            inbound_order = InboundOrder.query.filter_by(
                related_outbound_order_id=outbound_order.id,
                order_type='TRANSFER'
            ).first()
            
            if inbound_order:
                related_orders['transfer_inbound_order'] = {
                    'id': inbound_order.id,
                    'order_no': inbound_order.order_no,
                    'order_type': inbound_order.order_type,
                    'status': inbound_order.status,
                    'created_at': inbound_order.created_at.isoformat() if inbound_order.created_at else None,
                    'approved_at': inbound_order.approved_at.isoformat() if inbound_order.approved_at else None,
                    'warehouse_id': inbound_order.warehouse_id,
                    'source_warehouse_id': inbound_order.source_warehouse_id
                }
                
                # 添加调拨入库单的明细信息
                if inbound_order.items:
                    related_orders['transfer_inbound_order']['items'] = []
                    for item in inbound_order.items.all():
                        related_orders['transfer_inbound_order']['items'].append({
                            'product_id': item.product_id,
                            'product_code': item.product.code,
                            'product_name': item.product.name,
                            'quantity': item.quantity,
                            'location_id': item.location_id,
                            'location_code': item.location.code
                        })
        
        # 查找退货入库单（如果有客户退货）
        if outbound_order.order_type == 'SALES':
            return_inbound_orders = InboundOrder.query.filter_by(
                related_outbound_order_id=outbound_order.id,
                order_type='RETURN'
            ).all()
            
            if return_inbound_orders:
                related_orders['return_inbound_orders'] = []
                for inbound in return_inbound_orders:
                    return_info = {
                        'id': inbound.id,
                        'order_no': inbound.order_no,
                        'order_type': inbound.order_type,
                        'status': inbound.status,
                        'created_at': inbound.created_at.isoformat() if inbound.created_at else None,
                        'approved_at': inbound.approved_at.isoformat() if inbound.approved_at else None,
                        'customer_id': inbound.customer_id,
                        'warehouse_id': inbound.warehouse_id
                    }
                    
                    # 添加退货入库单的明细信息
                    if inbound.items:
                        return_info['items'] = []
                        for item in inbound.items.all():
                            return_info['items'].append({
                                'product_id': item.product_id,
                                'product_code': item.product.code,
                                'product_name': item.product.name,
                                'quantity': item.quantity,
                                'location_id': item.location_id,
                                'location_code': item.location.code
                            })
                    
                    related_orders['return_inbound_orders'].append(return_info)
        
        return {
            'order': order_info,
            'items': items,
            'lifecycle': lifecycle,
            'related_orders': related_orders,
            'operation_logs': logs
        }
