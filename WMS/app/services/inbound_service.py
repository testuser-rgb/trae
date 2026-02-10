"""
入库服务
负责处理所有入库业务逻辑
"""
from datetime import datetime
from typing import Dict, List, Optional
from sqlalchemy.exc import SQLAlchemyError
from app import db
from app.models.inbound_order import InboundOrder, InboundOrderItem
from app.models.outbound_order import OutboundOrder, OutboundOrderItem
from app.models.product import Product
from app.models.location import Location
from app.models.warehouse import Warehouse
from app.models.supplier import Supplier
from app.models.customer import Customer
from app.models.operation_log import OperationLog
from app.services.inventory_service import InventoryService
from app.utils.decorators import log_operation


class InboundService:
    """入库服务类"""
    
    @staticmethod
    def _generate_order_no(order_type: str) -> str:
        """
        生成入库单号
        格式：IN-{类型}-{日期}-{序号}
        例如：IN-PURCHASE-20240101-0001
        """
        from datetime import datetime
        date_str = datetime.now().strftime('%Y%m%d')
        
        # 查询当天该类型的最大序号
        prefix = f'IN-{order_type}-{date_str}-'
        last_order = InboundOrder.query.filter(
            InboundOrder.order_no.like(f'{prefix}%')
        ).order_by(InboundOrder.order_no.desc()).first()
        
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
        'INBOUND_ORDER',
        get_target_id=lambda result, *args, **kwargs: result.id,
        get_content=lambda result, *args, **kwargs: result.to_dict()
    )
    def create_purchase_inbound(data: dict, user_id: int) -> InboundOrder:
        """
        创建采购入库单
        
        Args:
            data: 入库单数据
                {
                    'warehouse_id': int,  # 目标仓库ID
                    'supplier_id': int,   # 供应商ID
                    'items': [            # 入库明细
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
            InboundOrder: 创建的入库单对象
            
        Raises:
            ValueError: 数据验证失败
            RuntimeError: 创建失败
            
        需求：1.1, 1.2
        """
        try:
            # 验证必填字段
            if not data.get('warehouse_id'):
                raise ValueError("目标仓库ID不能为空")
            if not data.get('supplier_id'):
                raise ValueError("供应商ID不能为空")
            if not data.get('items') or len(data['items']) == 0:
                raise ValueError("入库明细不能为空")
            
            # 验证仓库是否存在
            warehouse = Warehouse.query.get(data['warehouse_id'])
            if not warehouse:
                raise ValueError(f"仓库ID {data['warehouse_id']} 不存在")
            if not warehouse.is_active:
                raise ValueError(f"仓库 {warehouse.code} 已禁用")
            
            # 验证供应商是否存在
            supplier = Supplier.query.get(data['supplier_id'])
            if not supplier:
                raise ValueError(f"供应商ID {data['supplier_id']} 不存在")
            if not supplier.is_active:
                raise ValueError(f"供应商 {supplier.code} 已禁用")
            
            # 验证入库明细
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
                    raise ValueError(f"库位 {location.code} 已禁用，无法入库")
                if location.warehouse_id != data['warehouse_id']:
                    raise ValueError(f"库位 {location.code} 不属于目标仓库")
                
                # 验证数量
                if item['quantity'] <= 0:
                    raise ValueError(f"商品 {product.code} 的入库数量必须大于0")
                
                total_quantity += item['quantity']
            
            # 生成入库单号
            order_no = InboundService._generate_order_no('PURCHASE')
            
            # 创建入库单
            inbound_order = InboundOrder(
                order_no=order_no,
                order_type='PURCHASE',
                warehouse_id=data['warehouse_id'],
                supplier_id=data['supplier_id'],
                status='PENDING',
                total_quantity=total_quantity,
                remark=data.get('remark'),
                created_by=user_id
            )
            db.session.add(inbound_order)
            db.session.flush()
            
            # 创建入库明细
            for item in data['items']:
                order_item = InboundOrderItem(
                    inbound_order_id=inbound_order.id,
                    product_id=item['product_id'],
                    location_id=item['location_id'],
                    quantity=item['quantity']
                )
                db.session.add(order_item)
            
            db.session.commit()
            return inbound_order
            
        except ValueError:
            db.session.rollback()
            raise
        except SQLAlchemyError as e:
            db.session.rollback()
            raise RuntimeError(f"创建采购入库单失败: {str(e)}")

    @staticmethod
    @log_operation(
        'CREATE',
        'INBOUND_ORDER',
        get_target_id=lambda result, *args, **kwargs: result.id,
        get_content=lambda result, *args, **kwargs: result.to_dict()
    )
    def create_return_inbound(data: dict, user_id: int) -> InboundOrder:
        """
        创建退货入库单
        
        Args:
            data: 入库单数据
                {
                    'warehouse_id': int,           # 目标仓库ID
                    'customer_id': int,            # 客户ID
                    'related_outbound_order_id': int,  # 原出库单ID
                    'items': [                     # 入库明细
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
            InboundOrder: 创建的入库单对象
            
        Raises:
            ValueError: 数据验证失败
            RuntimeError: 创建失败
            
        需求：2.1, 2.2
        """
        try:
            # 验证必填字段
            if not data.get('warehouse_id'):
                raise ValueError("目标仓库ID不能为空")
            if not data.get('customer_id'):
                raise ValueError("客户ID不能为空")
            if not data.get('related_outbound_order_id'):
                raise ValueError("原出库单ID不能为空")
            if not data.get('items') or len(data['items']) == 0:
                raise ValueError("入库明细不能为空")
            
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
            
            # 验证原出库单是否存在
            outbound_order = OutboundOrder.query.get(data['related_outbound_order_id'])
            if not outbound_order:
                raise ValueError(f"原出库单ID {data['related_outbound_order_id']} 不存在")
            if outbound_order.status not in ['APPROVED', 'COMPLETED']:
                raise ValueError(f"原出库单状态为 {outbound_order.status}，无法退货")
            
            # 验证退货数量不超过原出库数量
            outbound_items = {item.product_id: item.quantity 
                            for item in outbound_order.items.all()}
            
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
                    raise ValueError(f"库位 {location.code} 已禁用，无法入库")
                if location.warehouse_id != data['warehouse_id']:
                    raise ValueError(f"库位 {location.code} 不属于目标仓库")
                
                # 验证数量
                if item['quantity'] <= 0:
                    raise ValueError(f"商品 {product.code} 的退货数量必须大于0")
                
                # 验证退货数量不超过原出库数量
                if item['product_id'] not in outbound_items:
                    raise ValueError(f"商品 {product.code} 不在原出库单中")
                if item['quantity'] > outbound_items[item['product_id']]:
                    raise ValueError(
                        f"商品 {product.code} 的退货数量 {item['quantity']} "
                        f"超过原出库数量 {outbound_items[item['product_id']]}"
                    )
                
                total_quantity += item['quantity']
            
            # 生成入库单号
            order_no = InboundService._generate_order_no('RETURN')
            
            # 创建入库单
            inbound_order = InboundOrder(
                order_no=order_no,
                order_type='RETURN',
                warehouse_id=data['warehouse_id'],
                customer_id=data['customer_id'],
                related_outbound_order_id=data['related_outbound_order_id'],
                status='PENDING',
                total_quantity=total_quantity,
                remark=data.get('remark'),
                created_by=user_id
            )
            db.session.add(inbound_order)
            db.session.flush()
            
            # 创建入库明细
            for item in data['items']:
                order_item = InboundOrderItem(
                    inbound_order_id=inbound_order.id,
                    product_id=item['product_id'],
                    location_id=item['location_id'],
                    quantity=item['quantity']
                )
                db.session.add(order_item)
            
            db.session.commit()
            return inbound_order
            
        except ValueError:
            db.session.rollback()
            raise
        except SQLAlchemyError as e:
            db.session.rollback()
            raise RuntimeError(f"创建退货入库单失败: {str(e)}")

    @staticmethod
    @log_operation(
        'CREATE',
        'INBOUND_ORDER',
        get_target_id=lambda result, *args, **kwargs: result.id,
        get_content=lambda result, *args, **kwargs: result.to_dict()
    )
    def create_transfer_inbound(data: dict, user_id: int) -> InboundOrder:
        """
        创建调拨入库单
        
        Args:
            data: 入库单数据
                {
                    'warehouse_id': int,           # 目标仓库ID
                    'source_warehouse_id': int,    # 源仓库ID
                    'related_outbound_order_id': int,  # 关联调拨出库单ID
                    'items': [                     # 入库明细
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
            InboundOrder: 创建的入库单对象
            
        Raises:
            ValueError: 数据验证失败
            RuntimeError: 创建失败
            
        需求：3.1, 3.2
        """
        try:
            # 验证必填字段
            if not data.get('warehouse_id'):
                raise ValueError("目标仓库ID不能为空")
            if not data.get('source_warehouse_id'):
                raise ValueError("源仓库ID不能为空")
            if not data.get('related_outbound_order_id'):
                raise ValueError("关联调拨出库单ID不能为空")
            if not data.get('items') or len(data['items']) == 0:
                raise ValueError("入库明细不能为空")
            
            # 验证目标仓库是否存在
            warehouse = Warehouse.query.get(data['warehouse_id'])
            if not warehouse:
                raise ValueError(f"目标仓库ID {data['warehouse_id']} 不存在")
            if not warehouse.is_active:
                raise ValueError(f"目标仓库 {warehouse.code} 已禁用")
            
            # 验证源仓库是否存在
            source_warehouse = Warehouse.query.get(data['source_warehouse_id'])
            if not source_warehouse:
                raise ValueError(f"源仓库ID {data['source_warehouse_id']} 不存在")
            if not source_warehouse.is_active:
                raise ValueError(f"源仓库 {source_warehouse.code} 已禁用")
            
            # 验证调拨出库单是否存在
            outbound_order = OutboundOrder.query.get(data['related_outbound_order_id'])
            if not outbound_order:
                raise ValueError(f"调拨出库单ID {data['related_outbound_order_id']} 不存在")
            if outbound_order.order_type != 'TRANSFER':
                raise ValueError(f"出库单 {outbound_order.order_no} 不是调拨出库单")
            if outbound_order.status != 'WAITING_INBOUND':
                raise ValueError(f"调拨出库单状态为 {outbound_order.status}，无法创建调拨入库单")
            
            # 验证入库明细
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
                    raise ValueError(f"库位 {location.code} 已禁用，无法入库")
                if location.warehouse_id != data['warehouse_id']:
                    raise ValueError(f"库位 {location.code} 不属于目标仓库")
                
                # 验证数量
                if item['quantity'] <= 0:
                    raise ValueError(f"商品 {product.code} 的入库数量必须大于0")
                
                total_quantity += item['quantity']
            
            # 生成入库单号
            order_no = InboundService._generate_order_no('TRANSFER')
            
            # 创建入库单
            inbound_order = InboundOrder(
                order_no=order_no,
                order_type='TRANSFER',
                warehouse_id=data['warehouse_id'],
                source_warehouse_id=data['source_warehouse_id'],
                related_outbound_order_id=data['related_outbound_order_id'],
                status='PENDING',
                total_quantity=total_quantity,
                remark=data.get('remark'),
                created_by=user_id
            )
            db.session.add(inbound_order)
            db.session.flush()
            
            # 创建入库明细
            for item in data['items']:
                order_item = InboundOrderItem(
                    inbound_order_id=inbound_order.id,
                    product_id=item['product_id'],
                    location_id=item['location_id'],
                    quantity=item['quantity']
                )
                db.session.add(order_item)
            
            db.session.commit()
            return inbound_order
            
        except ValueError:
            db.session.rollback()
            raise
        except SQLAlchemyError as e:
            db.session.rollback()
            raise RuntimeError(f"创建调拨入库单失败: {str(e)}")

    @staticmethod
    @log_operation(
        'APPROVE',
        'INBOUND_ORDER',
        get_target_id=lambda result, *args, **kwargs: result.id,
        get_content=lambda result, *args, **kwargs: result.to_dict()
    )
    def approve_inbound(order_id: int, user_id: int) -> InboundOrder:
        """
        审核入库单，更新库存
        使用数据库事务和行级锁确保操作的原子性和互斥性
        
        Args:
            order_id: 入库单ID
            user_id: 审核人ID
            
        Returns:
            InboundOrder: 审核后的入库单对象
            
        Raises:
            ValueError: 数据验证失败
            RuntimeError: 审核失败
            
        需求：1.3, 1.4, 2.3, 2.4, 3.3, 3.4, 15.1, 15.2, 15.3
        """
        try:
            # 开始事务（Flask-SQLAlchemy默认开启事务）
            # 使用悲观锁查询入库单，防止并发审核
            # with_for_update() 确保在事务提交前，其他事务无法修改这条记录
            inbound_order = InboundOrder.query.filter_by(id=order_id).with_for_update().first()
            if not inbound_order:
                raise ValueError(f"入库单ID {order_id} 不存在")
            
            # 验证状态（锁定后再次检查状态，防止并发审核）
            if inbound_order.status != 'PENDING':
                raise ValueError(f"入库单 {inbound_order.order_no} 状态为 {inbound_order.status}，无法审核")
            
            # 获取入库明细
            items = inbound_order.items.all()
            if not items:
                raise ValueError(f"入库单 {inbound_order.order_no} 没有明细数据")
            
            # 更新库存（每个update_inventory内部使用行级锁）
            for item in items:
                InventoryService.update_inventory(
                    location_id=item.location_id,
                    product_id=item.product_id,
                    quantity_change=item.quantity,
                    transaction_type='INBOUND'
                )
            
            # 更新入库单状态
            inbound_order.status = 'COMPLETED'
            inbound_order.approved_at = datetime.utcnow()
            inbound_order.approved_by = user_id
            
            # 如果是退货入库，更新原出库单的退货状态
            if inbound_order.order_type == 'RETURN' and inbound_order.related_outbound_order_id:
                outbound_order = OutboundOrder.query.get(inbound_order.related_outbound_order_id)
                if outbound_order:
                    # 这里可以添加退货状态字段，暂时在备注中记录
                    if not outbound_order.remark:
                        outbound_order.remark = ''
                    outbound_order.remark += f'\n已退货，退货入库单号：{inbound_order.order_no}'
            
            # 如果是调拨入库，更新调拨出库单状态为已完成
            if inbound_order.order_type == 'TRANSFER' and inbound_order.related_outbound_order_id:
                outbound_order = OutboundOrder.query.get(inbound_order.related_outbound_order_id)
                if outbound_order:
                    outbound_order.status = 'COMPLETED'
            
            # 提交事务
            db.session.commit()
            return inbound_order
            
        except ValueError:
            # 回滚事务
            db.session.rollback()
            raise
        except SQLAlchemyError as e:
            # 回滚事务
            db.session.rollback()
            raise RuntimeError(f"审核入库单失败: {str(e)}")

    @staticmethod
    def get_inbound_order(order_id: int) -> Optional[InboundOrder]:
        """
        查询入库单
        
        Args:
            order_id: 入库单ID
            
        Returns:
            InboundOrder: 入库单对象，不存在返回None
        """
        return InboundOrder.query.get(order_id)
    
    @staticmethod
    def get_inbound_trace(order_id: int) -> dict:
        """
        获取入库单追溯信息
        返回完整的生命周期信息和关联单据信息
        
        Args:
            order_id: 入库单ID
            
        Returns:
            dict: 追溯信息
                {
                    'order': {...},           # 入库单基本信息
                    'items': [...],           # 入库明细
                    'lifecycle': {...},       # 生命周期信息
                    'related_orders': {...},  # 关联单据信息
                    'operation_logs': [...]   # 操作日志（完整审计追踪）
                }
            
        Raises:
            ValueError: 入库单不存在
            
        需求：12.1, 12.3, 12.5
        """
        # 查询入库单
        inbound_order = InboundOrder.query.get(order_id)
        if not inbound_order:
            raise ValueError(f"入库单ID {order_id} 不存在")
        
        # 基本信息
        order_info = inbound_order.to_dict()
        
        # 补充关联实体信息
        if inbound_order.warehouse:
            order_info['warehouse_name'] = inbound_order.warehouse.name
            order_info['warehouse_code'] = inbound_order.warehouse.code
        
        if inbound_order.supplier:
            order_info['supplier_name'] = inbound_order.supplier.name
            order_info['supplier_code'] = inbound_order.supplier.code
        
        if inbound_order.customer:
            order_info['customer_name'] = inbound_order.customer.name
            order_info['customer_code'] = inbound_order.customer.code
        
        if inbound_order.source_warehouse:
            order_info['source_warehouse_name'] = inbound_order.source_warehouse.name
            order_info['source_warehouse_code'] = inbound_order.source_warehouse.code
        
        # 入库明细
        items = []
        for item in inbound_order.items.all():
            item_info = item.to_dict()
            item_info['product_code'] = item.product.code
            item_info['product_name'] = item.product.name
            item_info['product_unit'] = item.product.unit
            item_info['location_code'] = item.location.code
            item_info['location_name'] = item.location.name
            items.append(item_info)
        
        # 生命周期信息
        lifecycle = {
            'created_at': inbound_order.created_at.isoformat() if inbound_order.created_at else None,
            'created_by': inbound_order.created_by,
            'approved_at': inbound_order.approved_at.isoformat() if inbound_order.approved_at else None,
            'approved_by': inbound_order.approved_by,
            'current_status': inbound_order.status,
            'status_history': [
                {
                    'status': 'PENDING',
                    'timestamp': inbound_order.created_at.isoformat() if inbound_order.created_at else None,
                    'user_id': inbound_order.created_by,
                    'description': '入库单创建'
                }
            ]
        }
        
        # 如果已审核，添加审核状态
        if inbound_order.status in ['APPROVED', 'COMPLETED'] and inbound_order.approved_at:
            lifecycle['status_history'].append({
                'status': inbound_order.status,
                'timestamp': inbound_order.approved_at.isoformat(),
                'user_id': inbound_order.approved_by,
                'description': '入库单审核通过'
            })
        
        # 查询操作日志，提供完整的审计追踪
        operation_logs = OperationLog.query.filter_by(
            target_type='INBOUND_ORDER',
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
        
        # 如果是退货入库，获取原出库单信息
        if inbound_order.order_type == 'RETURN' and inbound_order.related_outbound_order:
            outbound = inbound_order.related_outbound_order
            related_orders['original_outbound_order'] = {
                'id': outbound.id,
                'order_no': outbound.order_no,
                'order_type': outbound.order_type,
                'status': outbound.status,
                'created_at': outbound.created_at.isoformat() if outbound.created_at else None,
                'approved_at': outbound.approved_at.isoformat() if outbound.approved_at else None,
                'customer_id': outbound.customer_id,
                'warehouse_id': outbound.warehouse_id
            }
            
            # 添加原出库单的明细信息
            if outbound.items:
                related_orders['original_outbound_order']['items'] = []
                for item in outbound.items.all():
                    related_orders['original_outbound_order']['items'].append({
                        'product_id': item.product_id,
                        'product_code': item.product.code,
                        'product_name': item.product.name,
                        'quantity': item.quantity,
                        'location_id': item.location_id,
                        'location_code': item.location.code
                    })
        
        # 如果是调拨入库，获取调拨出库单信息
        if inbound_order.order_type == 'TRANSFER' and inbound_order.related_outbound_order:
            outbound = inbound_order.related_outbound_order
            related_orders['transfer_outbound_order'] = {
                'id': outbound.id,
                'order_no': outbound.order_no,
                'order_type': outbound.order_type,
                'status': outbound.status,
                'created_at': outbound.created_at.isoformat() if outbound.created_at else None,
                'approved_at': outbound.approved_at.isoformat() if outbound.approved_at else None,
                'warehouse_id': outbound.warehouse_id,
                'target_warehouse_id': outbound.target_warehouse_id
            }
            
            # 添加调拨出库单的明细信息
            if outbound.items:
                related_orders['transfer_outbound_order']['items'] = []
                for item in outbound.items.all():
                    related_orders['transfer_outbound_order']['items'].append({
                        'product_id': item.product_id,
                        'product_code': item.product.code,
                        'product_name': item.product.name,
                        'quantity': item.quantity,
                        'location_id': item.location_id,
                        'location_code': item.location.code
                    })
        
        return {
            'order': order_info,
            'items': items,
            'lifecycle': lifecycle,
            'related_orders': related_orders,
            'operation_logs': logs
        }
