"""
库存服务
负责库存查询和管理
"""
from typing import List, Optional
from sqlalchemy.exc import SQLAlchemyError
from app import db
from app.models.inventory import Inventory
from app.models.product import Product
from app.models.location import Location
from app.models.warehouse import Warehouse


class InventoryService:
    """库存服务类"""
    
    @staticmethod
    def update_inventory(location_id: int, product_id: int, 
                        quantity_change: int, transaction_type: str) -> Inventory:
        """
        更新库存（内部方法，由入库/出库服务调用）
        使用行级锁防止并发冲突
        
        Args:
            location_id: 库位ID
            product_id: 商品ID
            quantity_change: 数量变化（正数为增加，负数为减少）
            transaction_type: 事务类型（INBOUND, OUTBOUND等）
            
        Returns:
            Inventory: 更新后的库存对象
            
        Raises:
            ValueError: 参数验证失败
            RuntimeError: 库存更新失败
            
        需求：15.1, 15.2
        """
        # 验证参数
        if not location_id or not product_id:
            raise ValueError("库位ID和商品ID不能为空")
        
        # 验证库位是否存在且启用
        location = Location.query.get(location_id)
        if not location:
            raise ValueError(f"库位ID {location_id} 不存在")
        if not location.is_active:
            raise ValueError(f"库位 {location.code} 已禁用，无法更新库存")
        
        # 验证商品是否存在且启用
        product = Product.query.get(product_id)
        if not product:
            raise ValueError(f"商品ID {product_id} 不存在")
        if not product.is_active:
            raise ValueError(f"商品 {product.code} 已禁用，无法更新库存")
        
        try:
            # 使用悲观锁（行级锁）查询库存记录
            # with_for_update() 会在查询时加上 SELECT ... FOR UPDATE 锁
            # 这确保在事务提交前，其他事务无法修改这条记录
            inventory = Inventory.query.filter_by(
                location_id=location_id,
                product_id=product_id
            ).with_for_update().first()
            
            if inventory is None:
                # 创建新的库存记录
                if quantity_change < 0:
                    raise ValueError("库存不存在，无法减少库存")
                inventory = Inventory(
                    location_id=location_id,
                    product_id=product_id,
                    quantity=quantity_change
                )
                db.session.add(inventory)
            else:
                # 更新现有库存
                new_quantity = inventory.quantity + quantity_change
                if new_quantity < 0:
                    raise ValueError(
                        f"库存不足：当前库存 {inventory.quantity}，"
                        f"请求变化 {quantity_change}，结果为 {new_quantity}"
                    )
                inventory.quantity = new_quantity
            
            db.session.flush()
            return inventory
            
        except SQLAlchemyError as e:
            db.session.rollback()
            raise RuntimeError(f"库存更新失败: {str(e)}")
    
    @staticmethod
    def check_inventory_sufficient(location_id: int, product_id: int, 
                                   required_quantity: int) -> bool:
        """
        检查库存是否充足
        
        Args:
            location_id: 库位ID
            product_id: 商品ID
            required_quantity: 需求数量
            
        Returns:
            bool: 库存是否充足
        """
        if required_quantity <= 0:
            return True
        
        inventory = Inventory.query.filter_by(
            location_id=location_id,
            product_id=product_id
        ).first()
        
        if inventory is None:
            return False
        
        return inventory.quantity >= required_quantity
    
    @staticmethod
    def get_inventory_by_product(product_id: int) -> List[dict]:
        """
        按商品查询库存
        返回该商品在所有库位的库存分布
        
        Args:
            product_id: 商品ID
            
        Returns:
            List[dict]: 库存信息列表
        """
        # 验证商品是否存在
        product = Product.query.get(product_id)
        if not product:
            raise ValueError(f"商品ID {product_id} 不存在")
        
        inventories = Inventory.query.filter_by(product_id=product_id).all()
        
        result = []
        for inv in inventories:
            result.append({
                'id': inv.id,
                'product_id': inv.product_id,
                'product_code': inv.product.code,
                'product_name': inv.product.name,
                'location_id': inv.location_id,
                'location_code': inv.location.code,
                'location_name': inv.location.name,
                'warehouse_id': inv.location.warehouse_id,
                'warehouse_code': inv.location.warehouse.code,
                'warehouse_name': inv.location.warehouse.name,
                'quantity': inv.quantity,
                'last_updated': inv.last_updated.isoformat() if inv.last_updated else None
            })
        
        return result
    
    @staticmethod
    def get_inventory_by_warehouse(warehouse_id: int) -> List[dict]:
        """
        按仓库查询库存
        返回该仓库所有商品的库存汇总
        
        Args:
            warehouse_id: 仓库ID
            
        Returns:
            List[dict]: 库存信息列表
        """
        # 验证仓库是否存在
        warehouse = Warehouse.query.get(warehouse_id)
        if not warehouse:
            raise ValueError(f"仓库ID {warehouse_id} 不存在")
        
        # 查询该仓库下所有库位的库存
        inventories = db.session.query(Inventory).join(
            Location, Inventory.location_id == Location.id
        ).filter(
            Location.warehouse_id == warehouse_id
        ).all()
        
        result = []
        for inv in inventories:
            result.append({
                'id': inv.id,
                'product_id': inv.product_id,
                'product_code': inv.product.code,
                'product_name': inv.product.name,
                'location_id': inv.location_id,
                'location_code': inv.location.code,
                'location_name': inv.location.name,
                'warehouse_id': inv.location.warehouse_id,
                'warehouse_code': inv.location.warehouse.code,
                'warehouse_name': inv.location.warehouse.name,
                'quantity': inv.quantity,
                'last_updated': inv.last_updated.isoformat() if inv.last_updated else None
            })
        
        return result
    
    @staticmethod
    def get_inventory_by_location(location_id: int) -> List[dict]:
        """
        按库位查询库存
        返回该库位存储的所有商品及数量
        
        Args:
            location_id: 库位ID
            
        Returns:
            List[dict]: 库存信息列表
        """
        # 验证库位是否存在
        location = Location.query.get(location_id)
        if not location:
            raise ValueError(f"库位ID {location_id} 不存在")
        
        inventories = Inventory.query.filter_by(location_id=location_id).all()
        
        result = []
        for inv in inventories:
            result.append({
                'id': inv.id,
                'product_id': inv.product_id,
                'product_code': inv.product.code,
                'product_name': inv.product.name,
                'location_id': inv.location_id,
                'location_code': inv.location.code,
                'location_name': inv.location.name,
                'warehouse_id': inv.location.warehouse_id,
                'warehouse_code': inv.location.warehouse.code,
                'warehouse_name': inv.location.warehouse.name,
                'quantity': inv.quantity,
                'last_updated': inv.last_updated.isoformat() if inv.last_updated else None
            })
        
        return result
