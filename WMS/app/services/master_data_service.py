"""
基础数据服务模块
提供商品、仓库、库位、供应商、客户等基础数据的管理功能
"""
import os
from typing import List, Dict, Any, Optional, Type
from datetime import datetime
from sqlalchemy.exc import IntegrityError
from sqlalchemy import or_

from app import db
from app.models.product import Product
from app.models.warehouse import Warehouse
from app.models.location import Location
from app.models.supplier import Supplier
from app.models.customer import Customer
from app.models.inventory import Inventory
from app.models.inbound_order import InboundOrder
from app.models.outbound_order import OutboundOrder
from app.utils.excel_handler import ExcelHandler
from app.utils.decorators import log_operation
from app.utils.validators import (
    validate_required,
    validate_unique,
    validate_quantity,
    ValidationError
)


def validate_required_fields(data: Dict[str, Any], required_fields: List[str]) -> None:
    """验证必填字段"""
    for field in required_fields:
        if field not in data or data[field] is None or (isinstance(data[field], str) and not data[field].strip()):
            raise ValueError(f"字段 '{field}' 不能为空")


def validate_unique_code(model: Type[db.Model], code: str, exclude_id: Optional[int] = None) -> None:
    """验证编码唯一性"""
    try:
        validate_unique(model, 'code', code, exclude_id)
    except ValidationError as e:
        # 提取模型名称并格式化错误消息
        model_name_map = {
            'Product': '商品',
            'Warehouse': '仓库',
            'Location': '库位',
            'Supplier': '供应商',
            'Customer': '客户'
        }
        model_name = model_name_map.get(model.__name__, model.__name__)
        raise ValueError(f"{model_name}编码 '{code}' 已存在")


def validate_positive_integer(value: Any, field_name: str) -> int:
    """验证正整数"""
    try:
        return validate_quantity(value, field_name)
    except ValidationError as e:
        raise ValueError(e.message)


class MasterDataService:
    """基础数据服务类"""
    
    # ==================== 商品管理 ====================
    
    @staticmethod
    @log_operation('CREATE', 'PRODUCT',
                  get_target_id=lambda result, *args, **kwargs: result.id,
                  get_content=lambda result, *args, **kwargs: result.to_dict())
    def create_product(data: Dict[str, Any], user_id: int) -> Product:
        """
        创建商品
        
        Args:
            data: 商品数据字典，包含code, name, unit等字段
            user_id: 创建人ID
            
        Returns:
            Product: 创建的商品对象
            
        Raises:
            ValueError: 数据验证失败
            IntegrityError: 商品编码重复
            
        需求：6.1
        """
        # 验证必填字段
        required_fields = ['code', 'name', 'unit']
        validate_required_fields(data, required_fields)
        
        # 验证编码唯一性
        validate_unique_code(Product, data['code'])
        
        # 创建商品对象
        product = Product(
            code=data['code'].strip(),
            name=data['name'].strip(),
            specification=data.get('specification', '').strip() if data.get('specification') else None,
            unit=data['unit'].strip(),
            category=data.get('category', '').strip() if data.get('category') else None,
            description=data.get('description', '').strip() if data.get('description') else None,
            is_active=data.get('is_active', True),
            created_by=user_id,
            updated_by=user_id
        )
        
        try:
            db.session.add(product)
            db.session.commit()
            return product
        except IntegrityError as e:
            db.session.rollback()
            raise ValueError(f"商品编码 '{data['code']}' 已存在")
    
    @staticmethod
    @log_operation('UPDATE', 'PRODUCT',
                  get_target_id=lambda result, *args, **kwargs: result.id,
                  get_content=lambda result, *args, **kwargs: result.to_dict())
    def update_product(product_id: int, data: Dict[str, Any], user_id: int) -> Product:
        """
        更新商品信息
        
        Args:
            product_id: 商品ID
            data: 更新的数据字典
            user_id: 更新人ID
            
        Returns:
            Product: 更新后的商品对象
            
        Raises:
            ValueError: 商品不存在或数据验证失败
            
        需求：6.2
        """
        product = Product.query.get(product_id)
        if not product:
            raise ValueError(f"商品ID {product_id} 不存在")
        
        # 如果更新编码，验证唯一性
        if 'code' in data and data['code'] != product.code:
            validate_unique_code(Product, data['code'])
            product.code = data['code'].strip()
        
        # 更新其他字段
        if 'name' in data:
            product.name = data['name'].strip()
        if 'specification' in data:
            product.specification = data['specification'].strip() if data['specification'] else None
        if 'unit' in data:
            product.unit = data['unit'].strip()
        if 'category' in data:
            product.category = data['category'].strip() if data['category'] else None
        if 'description' in data:
            product.description = data['description'].strip() if data['description'] else None
        if 'is_active' in data:
            product.is_active = data['is_active']
        
        product.updated_by = user_id
        product.updated_at = datetime.utcnow()
        
        try:
            db.session.commit()
            return product
        except IntegrityError:
            db.session.rollback()
            raise ValueError(f"商品编码 '{data.get('code')}' 已存在")
    
    @staticmethod
    @log_operation('DELETE', 'PRODUCT',
                  get_target_id=lambda result, *args, **kwargs: args[0],
                  get_content=lambda result, *args, **kwargs: {'product_id': args[0]})
    def delete_product(product_id: int, user_id: int) -> bool:
        """
        删除商品
        
        Args:
            product_id: 商品ID
            user_id: 删除人ID
            
        Returns:
            bool: 删除成功返回True
            
        Raises:
            ValueError: 商品不存在或存在依赖关系
            
        需求：6.3
        """
        product = Product.query.get(product_id)
        if not product:
            raise ValueError(f"商品ID {product_id} 不存在")
        
        # 检查是否存在库存
        inventory_count = Inventory.query.filter_by(product_id=product_id).filter(
            Inventory.quantity > 0
        ).count()
        if inventory_count > 0:
            raise ValueError(f"商品 '{product.name}' 存在库存，无法删除")
        
        # 检查是否存在未完成的入库单
        pending_inbound = InboundOrder.query.join(
            InboundOrder.items
        ).filter(
            InboundOrder.items.any(product_id=product_id),
            InboundOrder.status.in_(['PENDING', 'APPROVED'])
        ).count()
        if pending_inbound > 0:
            raise ValueError(f"商品 '{product.name}' 存在未完成的入库单，无法删除")
        
        # 检查是否存在未完成的出库单
        pending_outbound = OutboundOrder.query.join(
            OutboundOrder.items
        ).filter(
            OutboundOrder.items.any(product_id=product_id),
            OutboundOrder.status.in_(['PENDING', 'APPROVED', 'WAITING_INBOUND'])
        ).count()
        if pending_outbound > 0:
            raise ValueError(f"商品 '{product.name}' 存在未完成的出库单，无法删除")
        
        db.session.delete(product)
        db.session.commit()
        return True
    
    @staticmethod
    def get_product(product_id: int) -> Optional[Product]:
        """
        查询商品详情
        
        Args:
            product_id: 商品ID
            
        Returns:
            Product: 商品对象，不存在返回None
        """
        return Product.query.get(product_id)
    
    @staticmethod
    def list_products(filters: Optional[Dict[str, Any]] = None) -> List[Product]:
        """
        查询商品列表
        
        Args:
            filters: 筛选条件字典，支持code, name, category, is_active等
            
        Returns:
            List[Product]: 商品列表
        """
        query = Product.query
        
        if filters:
            if 'code' in filters:
                query = query.filter(Product.code.like(f"%{filters['code']}%"))
            if 'name' in filters:
                query = query.filter(Product.name.like(f"%{filters['name']}%"))
            if 'category' in filters:
                query = query.filter(Product.category == filters['category'])
            if 'is_active' in filters:
                query = query.filter(Product.is_active == filters['is_active'])
        
        return query.order_by(Product.created_at.desc()).all()

    
    @staticmethod
    def import_products(file_path: str, user_id: int) -> Dict[str, Any]:
        """
        批量导入商品
        
        Args:
            file_path: Excel文件路径
            user_id: 导入人ID
            
        Returns:
            Dict: 导入结果，包含成功数量、失败数量和错误详情
            
        Raises:
            ValueError: 文件格式错误或验证失败
            
        需求：6.5
        """
        # 验证Excel文件结构
        required_headers = ['code', 'name', 'unit']
        is_valid, error_msg = ExcelHandler.validate_excel_structure(
            file_path, required_headers
        )
        if not is_valid:
            raise ValueError(error_msg)
        
        # 读取Excel数据
        data = ExcelHandler.read_excel(file_path)
        
        # 验证数据
        def validate_product_row(row_data: Dict[str, Any]) -> tuple[bool, Optional[str]]:
            """验证单行商品数据"""
            try:
                # 验证必填字段
                if not row_data.get('code') or not str(row_data['code']).strip():
                    return False, "商品编码不能为空"
                if not row_data.get('name') or not str(row_data['name']).strip():
                    return False, "商品名称不能为空"
                if not row_data.get('unit') or not str(row_data['unit']).strip():
                    return False, "单位不能为空"
                
                # 验证编码唯一性（在数据库中）
                code = str(row_data['code']).strip()
                existing = Product.query.filter_by(code=code).first()
                if existing:
                    return False, f"商品编码 '{code}' 已存在"
                
                return True, None
            except Exception as e:
                return False, str(e)
        
        valid_data, invalid_data = ExcelHandler.batch_validate_data(data, validate_product_row)
        
        # 导入有效数据
        success_count = 0
        failed_count = len(invalid_data)
        errors = []
        
        for row_data in valid_data:
            try:
                product_data = {
                    'code': str(row_data['code']).strip(),
                    'name': str(row_data['name']).strip(),
                    'unit': str(row_data['unit']).strip(),
                    'specification': str(row_data.get('specification', '')).strip() if row_data.get('specification') else None,
                    'category': str(row_data.get('category', '')).strip() if row_data.get('category') else None,
                    'description': str(row_data.get('description', '')).strip() if row_data.get('description') else None,
                    'is_active': True
                }
                
                MasterDataService.create_product(product_data, user_id)
                success_count += 1
                
            except Exception as e:
                failed_count += 1
                errors.append({
                    'row': row_data.get('_row_number', '?'),
                    'code': row_data.get('code'),
                    'error': str(e)
                })
        
        # 添加验证失败的记录到错误列表
        for row_data in invalid_data:
            errors.append({
                'row': row_data.get('_row_number', '?'),
                'code': row_data.get('code'),
                'error': row_data.get('_error', '未知错误')
            })
        
        return {
            'success_count': success_count,
            'failed_count': failed_count,
            'total_count': len(data),
            'errors': errors
        }
    
    @staticmethod
    def export_products(filters: Optional[Dict[str, Any]] = None, output_dir: str = 'exports') -> str:
        """
        导出商品数据到Excel
        
        Args:
            filters: 筛选条件
            output_dir: 输出目录
            
        Returns:
            str: 生成的Excel文件路径
            
        需求：6.6
        """
        # 查询商品数据
        products = MasterDataService.list_products(filters)
        
        if not products:
            raise ValueError("没有可导出的商品数据")
        
        # 转换为字典列表
        data = []
        for product in products:
            data.append({
                '商品编码': product.code,
                '商品名称': product.name,
                '规格': product.specification or '',
                '单位': product.unit,
                '分类': product.category or '',
                '描述': product.description or '',
                '是否启用': '是' if product.is_active else '否',
                '创建时间': product.created_at.strftime('%Y-%m-%d %H:%M:%S') if product.created_at else ''
            })
        
        # 生成文件名
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        file_name = f'products_export_{timestamp}.xlsx'
        file_path = os.path.join(output_dir, file_name)
        
        # 写入Excel
        ExcelHandler.write_excel(
            data=data,
            file_path=file_path,
            sheet_name='商品数据',
            title='商品数据导出'
        )
        
        return file_path

    
    # ==================== 仓库管理 ====================
    
    @staticmethod
    @log_operation('CREATE', 'WAREHOUSE',
                  get_target_id=lambda result, *args, **kwargs: result.id,
                  get_content=lambda result, *args, **kwargs: result.to_dict())
    def create_warehouse(data: Dict[str, Any], user_id: int) -> Warehouse:
        """
        创建仓库
        
        Args:
            data: 仓库数据字典
            user_id: 创建人ID
            
        Returns:
            Warehouse: 创建的仓库对象
            
        Raises:
            ValueError: 数据验证失败
            
        需求：10.1
        """
        # 验证必填字段
        required_fields = ['code', 'name']
        validate_required_fields(data, required_fields)
        
        # 验证编码唯一性
        validate_unique_code(Warehouse, data['code'])
        
        # 创建仓库对象
        warehouse = Warehouse(
            code=data['code'].strip(),
            name=data['name'].strip(),
            address=data.get('address', '').strip() if data.get('address') else None,
            manager=data.get('manager', '').strip() if data.get('manager') else None,
            contact=data.get('contact', '').strip() if data.get('contact') else None,
            is_active=data.get('is_active', True),
            created_by=user_id,
            updated_by=user_id
        )
        
        try:
            db.session.add(warehouse)
            db.session.commit()
            return warehouse
        except IntegrityError:
            db.session.rollback()
            raise ValueError(f"仓库编码 '{data['code']}' 已存在")
    
    @staticmethod
    @log_operation('UPDATE', 'WAREHOUSE',
                  get_target_id=lambda result, *args, **kwargs: result.id,
                  get_content=lambda result, *args, **kwargs: result.to_dict())
    def update_warehouse(warehouse_id: int, data: Dict[str, Any], user_id: int) -> Warehouse:
        """
        更新仓库信息
        
        Args:
            warehouse_id: 仓库ID
            data: 更新的数据字典
            user_id: 更新人ID
            
        Returns:
            Warehouse: 更新后的仓库对象
            
        Raises:
            ValueError: 仓库不存在或数据验证失败
            
        需求：10.2
        """
        warehouse = Warehouse.query.get(warehouse_id)
        if not warehouse:
            raise ValueError(f"仓库ID {warehouse_id} 不存在")
        
        # 如果更新编码，验证唯一性
        if 'code' in data and data['code'] != warehouse.code:
            validate_unique_code(Warehouse, data['code'])
            warehouse.code = data['code'].strip()
        
        # 更新其他字段
        if 'name' in data:
            warehouse.name = data['name'].strip()
        if 'address' in data:
            warehouse.address = data['address'].strip() if data['address'] else None
        if 'manager' in data:
            warehouse.manager = data['manager'].strip() if data['manager'] else None
        if 'contact' in data:
            warehouse.contact = data['contact'].strip() if data['contact'] else None
        if 'is_active' in data:
            warehouse.is_active = data['is_active']
        
        warehouse.updated_by = user_id
        warehouse.updated_at = datetime.utcnow()
        
        try:
            db.session.commit()
            return warehouse
        except IntegrityError:
            db.session.rollback()
            raise ValueError(f"仓库编码 '{data.get('code')}' 已存在")
    
    @staticmethod
    @log_operation('DELETE', 'WAREHOUSE',
                  get_target_id=lambda result, *args, **kwargs: args[0],
                  get_content=lambda result, *args, **kwargs: {'warehouse_id': args[0]})
    def delete_warehouse(warehouse_id: int, user_id: int) -> bool:
        """
        删除仓库
        
        Args:
            warehouse_id: 仓库ID
            user_id: 删除人ID
            
        Returns:
            bool: 删除成功返回True
            
        Raises:
            ValueError: 仓库不存在或存在依赖关系
            
        需求：10.3
        """
        warehouse = Warehouse.query.get(warehouse_id)
        if not warehouse:
            raise ValueError(f"仓库ID {warehouse_id} 不存在")
        
        # 检查是否存在库位
        location_count = Location.query.filter_by(warehouse_id=warehouse_id).count()
        if location_count > 0:
            raise ValueError(f"仓库 '{warehouse.name}' 存在库位，无法删除")
        
        # 检查是否存在库存
        inventory_count = Inventory.query.join(Location).filter(
            Location.warehouse_id == warehouse_id,
            Inventory.quantity > 0
        ).count()
        if inventory_count > 0:
            raise ValueError(f"仓库 '{warehouse.name}' 存在库存，无法删除")
        
        db.session.delete(warehouse)
        db.session.commit()
        return True
    
    @staticmethod
    def get_warehouse(warehouse_id: int) -> Optional[Warehouse]:
        """查询仓库详情"""
        return Warehouse.query.get(warehouse_id)
    
    @staticmethod
    def list_warehouses(filters: Optional[Dict[str, Any]] = None) -> List[Warehouse]:
        """查询仓库列表"""
        query = Warehouse.query
        
        if filters:
            if 'code' in filters:
                query = query.filter(Warehouse.code.like(f"%{filters['code']}%"))
            if 'name' in filters:
                query = query.filter(Warehouse.name.like(f"%{filters['name']}%"))
            if 'is_active' in filters:
                query = query.filter(Warehouse.is_active == filters['is_active'])
        
        return query.order_by(Warehouse.created_at.desc()).all()
    
    # ==================== 库位管理 ====================
    
    @staticmethod
    @log_operation('CREATE', 'LOCATION',
                  get_target_id=lambda result, *args, **kwargs: result.id,
                  get_content=lambda result, *args, **kwargs: result.to_dict())
    def create_location(data: Dict[str, Any], user_id: int) -> Location:
        """
        创建库位
        
        Args:
            data: 库位数据字典
            user_id: 创建人ID
            
        Returns:
            Location: 创建的库位对象
            
        Raises:
            ValueError: 数据验证失败
            
        需求：7.1
        """
        # 验证必填字段
        required_fields = ['code', 'warehouse_id', 'name']
        validate_required_fields(data, required_fields)
        
        # 验证编码唯一性
        validate_unique_code(Location, data['code'])
        
        # 验证仓库是否存在
        warehouse = Warehouse.query.get(data['warehouse_id'])
        if not warehouse:
            raise ValueError(f"仓库ID {data['warehouse_id']} 不存在")
        
        # 验证容量（如果提供）
        if 'capacity' in data and data['capacity'] is not None:
            validate_positive_integer(data['capacity'], '容量')
        
        # 创建库位对象
        location = Location(
            code=data['code'].strip(),
            warehouse_id=data['warehouse_id'],
            name=data['name'].strip(),
            location_type=data.get('location_type', '').strip() if data.get('location_type') else None,
            capacity=data.get('capacity'),
            is_active=data.get('is_active', True),
            created_by=user_id,
            updated_by=user_id
        )
        
        try:
            db.session.add(location)
            db.session.commit()
            return location
        except IntegrityError:
            db.session.rollback()
            raise ValueError(f"库位编码 '{data['code']}' 已存在")
    
    @staticmethod
    @log_operation('UPDATE', 'LOCATION',
                  get_target_id=lambda result, *args, **kwargs: result.id,
                  get_content=lambda result, *args, **kwargs: result.to_dict())
    def update_location(location_id: int, data: Dict[str, Any], user_id: int) -> Location:
        """
        更新库位信息
        
        Args:
            location_id: 库位ID
            data: 更新的数据字典
            user_id: 更新人ID
            
        Returns:
            Location: 更新后的库位对象
            
        Raises:
            ValueError: 库位不存在或数据验证失败
            
        需求：7.2
        """
        location = Location.query.get(location_id)
        if not location:
            raise ValueError(f"库位ID {location_id} 不存在")
        
        # 如果更新编码，验证唯一性
        if 'code' in data and data['code'] != location.code:
            validate_unique_code(Location, data['code'])
            location.code = data['code'].strip()
        
        # 如果更新仓库，验证仓库是否存在
        if 'warehouse_id' in data and data['warehouse_id'] != location.warehouse_id:
            warehouse = Warehouse.query.get(data['warehouse_id'])
            if not warehouse:
                raise ValueError(f"仓库ID {data['warehouse_id']} 不存在")
            location.warehouse_id = data['warehouse_id']
        
        # 更新其他字段
        if 'name' in data:
            location.name = data['name'].strip()
        if 'location_type' in data:
            location.location_type = data['location_type'].strip() if data['location_type'] else None
        if 'capacity' in data:
            if data['capacity'] is not None:
                validate_positive_integer(data['capacity'], '容量')
            location.capacity = data['capacity']
        if 'is_active' in data:
            location.is_active = data['is_active']
        
        location.updated_by = user_id
        location.updated_at = datetime.utcnow()
        
        try:
            db.session.commit()
            return location
        except IntegrityError:
            db.session.rollback()
            raise ValueError(f"库位编码 '{data.get('code')}' 已存在")
    
    @staticmethod
    @log_operation('DELETE', 'LOCATION',
                  get_target_id=lambda result, *args, **kwargs: args[0],
                  get_content=lambda result, *args, **kwargs: {'location_id': args[0]})
    def delete_location(location_id: int, user_id: int) -> bool:
        """
        删除库位
        
        Args:
            location_id: 库位ID
            user_id: 删除人ID
            
        Returns:
            bool: 删除成功返回True
            
        Raises:
            ValueError: 库位不存在或存在依赖关系
            
        需求：7.3
        """
        location = Location.query.get(location_id)
        if not location:
            raise ValueError(f"库位ID {location_id} 不存在")
        
        # 检查是否存在库存
        inventory_count = Inventory.query.filter_by(location_id=location_id).filter(
            Inventory.quantity > 0
        ).count()
        if inventory_count > 0:
            raise ValueError(f"库位 '{location.name}' 存在库存，无法删除")
        
        db.session.delete(location)
        db.session.commit()
        return True
    
    @staticmethod
    @log_operation('DISABLE', 'LOCATION',
                  get_target_id=lambda result, *args, **kwargs: result.id,
                  get_content=lambda result, *args, **kwargs: result.to_dict())
    def disable_location(location_id: int, user_id: int) -> Location:
        """
        禁用库位
        
        Args:
            location_id: 库位ID
            user_id: 操作人ID
            
        Returns:
            Location: 禁用后的库位对象
            
        Raises:
            ValueError: 库位不存在
            
        需求：7.5
        """
        location = Location.query.get(location_id)
        if not location:
            raise ValueError(f"库位ID {location_id} 不存在")
        
        location.is_active = False
        location.updated_by = user_id
        location.updated_at = datetime.utcnow()
        
        db.session.commit()
        return location
    
    @staticmethod
    def get_location(location_id: int) -> Optional[Location]:
        """查询库位详情"""
        return Location.query.get(location_id)
    
    @staticmethod
    def list_locations(filters: Optional[Dict[str, Any]] = None) -> List[Location]:
        """查询库位列表"""
        query = Location.query
        
        if filters:
            if 'code' in filters:
                query = query.filter(Location.code.like(f"%{filters['code']}%"))
            if 'name' in filters:
                query = query.filter(Location.name.like(f"%{filters['name']}%"))
            if 'warehouse_id' in filters:
                query = query.filter(Location.warehouse_id == filters['warehouse_id'])
            if 'location_type' in filters:
                query = query.filter(Location.location_type == filters['location_type'])
            if 'is_active' in filters:
                query = query.filter(Location.is_active == filters['is_active'])
        
        return query.order_by(Location.created_at.desc()).all()

    
    # ==================== 供应商管理 ====================
    
    @staticmethod
    @log_operation('CREATE', 'SUPPLIER',
                  get_target_id=lambda result, *args, **kwargs: result.id,
                  get_content=lambda result, *args, **kwargs: result.to_dict())
    def create_supplier(data: Dict[str, Any], user_id: int) -> Supplier:
        """
        创建供应商
        
        Args:
            data: 供应商数据字典
            user_id: 创建人ID
            
        Returns:
            Supplier: 创建的供应商对象
            
        Raises:
            ValueError: 数据验证失败
            
        需求：8.1
        """
        # 验证必填字段
        required_fields = ['code', 'name']
        validate_required_fields(data, required_fields)
        
        # 验证编码唯一性
        validate_unique_code(Supplier, data['code'])
        
        # 创建供应商对象
        supplier = Supplier(
            code=data['code'].strip(),
            name=data['name'].strip(),
            contact_person=data.get('contact_person', '').strip() if data.get('contact_person') else None,
            contact_phone=data.get('contact_phone', '').strip() if data.get('contact_phone') else None,
            contact_email=data.get('contact_email', '').strip() if data.get('contact_email') else None,
            address=data.get('address', '').strip() if data.get('address') else None,
            is_active=data.get('is_active', True),
            created_by=user_id,
            updated_by=user_id
        )
        
        try:
            db.session.add(supplier)
            db.session.commit()
            return supplier
        except IntegrityError:
            db.session.rollback()
            raise ValueError(f"供应商编码 '{data['code']}' 已存在")
    
    @staticmethod
    @log_operation('UPDATE', 'SUPPLIER',
                  get_target_id=lambda result, *args, **kwargs: result.id,
                  get_content=lambda result, *args, **kwargs: result.to_dict())
    def update_supplier(supplier_id: int, data: Dict[str, Any], user_id: int) -> Supplier:
        """
        更新供应商信息
        
        Args:
            supplier_id: 供应商ID
            data: 更新的数据字典
            user_id: 更新人ID
            
        Returns:
            Supplier: 更新后的供应商对象
            
        Raises:
            ValueError: 供应商不存在或数据验证失败
            
        需求：8.2
        """
        supplier = Supplier.query.get(supplier_id)
        if not supplier:
            raise ValueError(f"供应商ID {supplier_id} 不存在")
        
        # 如果更新编码，验证唯一性
        if 'code' in data and data['code'] != supplier.code:
            validate_unique_code(Supplier, data['code'])
            supplier.code = data['code'].strip()
        
        # 更新其他字段
        if 'name' in data:
            supplier.name = data['name'].strip()
        if 'contact_person' in data:
            supplier.contact_person = data['contact_person'].strip() if data['contact_person'] else None
        if 'contact_phone' in data:
            supplier.contact_phone = data['contact_phone'].strip() if data['contact_phone'] else None
        if 'contact_email' in data:
            supplier.contact_email = data['contact_email'].strip() if data['contact_email'] else None
        if 'address' in data:
            supplier.address = data['address'].strip() if data['address'] else None
        if 'is_active' in data:
            supplier.is_active = data['is_active']
        
        supplier.updated_by = user_id
        supplier.updated_at = datetime.utcnow()
        
        try:
            db.session.commit()
            return supplier
        except IntegrityError:
            db.session.rollback()
            raise ValueError(f"供应商编码 '{data.get('code')}' 已存在")
    
    @staticmethod
    @log_operation('DELETE', 'SUPPLIER',
                  get_target_id=lambda result, *args, **kwargs: args[0],
                  get_content=lambda result, *args, **kwargs: {'supplier_id': args[0]})
    def delete_supplier(supplier_id: int, user_id: int) -> bool:
        """
        删除供应商
        
        Args:
            supplier_id: 供应商ID
            user_id: 删除人ID
            
        Returns:
            bool: 删除成功返回True
            
        Raises:
            ValueError: 供应商不存在或存在依赖关系
            
        需求：8.3
        """
        supplier = Supplier.query.get(supplier_id)
        if not supplier:
            raise ValueError(f"供应商ID {supplier_id} 不存在")
        
        # 检查是否存在未完成的入库单
        pending_inbound = InboundOrder.query.filter_by(
            supplier_id=supplier_id
        ).filter(
            InboundOrder.status.in_(['PENDING', 'APPROVED'])
        ).count()
        if pending_inbound > 0:
            raise ValueError(f"供应商 '{supplier.name}' 存在未完成的入库单，无法删除")
        
        db.session.delete(supplier)
        db.session.commit()
        return True
    
    @staticmethod
    def get_supplier(supplier_id: int) -> Optional[Supplier]:
        """查询供应商详情"""
        return Supplier.query.get(supplier_id)
    
    @staticmethod
    def list_suppliers(filters: Optional[Dict[str, Any]] = None) -> List[Supplier]:
        """查询供应商列表"""
        query = Supplier.query
        
        if filters:
            if 'code' in filters:
                query = query.filter(Supplier.code.like(f"%{filters['code']}%"))
            if 'name' in filters:
                query = query.filter(Supplier.name.like(f"%{filters['name']}%"))
            if 'is_active' in filters:
                query = query.filter(Supplier.is_active == filters['is_active'])
        
        return query.order_by(Supplier.created_at.desc()).all()
    
    @staticmethod
    def import_suppliers(file_path: str, user_id: int) -> Dict[str, Any]:
        """
        批量导入供应商
        
        Args:
            file_path: Excel文件路径
            user_id: 导入人ID
            
        Returns:
            Dict: 导入结果
            
        需求：8.5
        """
        # 验证Excel文件结构
        required_headers = ['code', 'name']
        is_valid, error_msg = ExcelHandler.validate_excel_structure(
            file_path, required_headers
        )
        if not is_valid:
            raise ValueError(error_msg)
        
        # 读取Excel数据
        data = ExcelHandler.read_excel(file_path)
        
        # 验证数据
        def validate_supplier_row(row_data: Dict[str, Any]) -> tuple[bool, Optional[str]]:
            """验证单行供应商数据"""
            try:
                # 验证必填字段
                if not row_data.get('code') or not str(row_data['code']).strip():
                    return False, "供应商编码不能为空"
                if not row_data.get('name') or not str(row_data['name']).strip():
                    return False, "供应商名称不能为空"
                
                # 验证编码唯一性
                code = str(row_data['code']).strip()
                existing = Supplier.query.filter_by(code=code).first()
                if existing:
                    return False, f"供应商编码 '{code}' 已存在"
                
                return True, None
            except Exception as e:
                return False, str(e)
        
        valid_data, invalid_data = ExcelHandler.batch_validate_data(data, validate_supplier_row)
        
        # 导入有效数据
        success_count = 0
        failed_count = len(invalid_data)
        errors = []
        
        for row_data in valid_data:
            try:
                supplier_data = {
                    'code': str(row_data['code']).strip(),
                    'name': str(row_data['name']).strip(),
                    'contact_person': str(row_data.get('contact_person', '')).strip() if row_data.get('contact_person') else None,
                    'contact_phone': str(row_data.get('contact_phone', '')).strip() if row_data.get('contact_phone') else None,
                    'contact_email': str(row_data.get('contact_email', '')).strip() if row_data.get('contact_email') else None,
                    'address': str(row_data.get('address', '')).strip() if row_data.get('address') else None,
                    'is_active': True
                }
                
                MasterDataService.create_supplier(supplier_data, user_id)
                success_count += 1
                
            except Exception as e:
                failed_count += 1
                errors.append({
                    'row': row_data.get('_row_number', '?'),
                    'code': row_data.get('code'),
                    'error': str(e)
                })
        
        # 添加验证失败的记录到错误列表
        for row_data in invalid_data:
            errors.append({
                'row': row_data.get('_row_number', '?'),
                'code': row_data.get('code'),
                'error': row_data.get('_error', '未知错误')
            })
        
        return {
            'success_count': success_count,
            'failed_count': failed_count,
            'total_count': len(data),
            'errors': errors
        }
    
    @staticmethod
    def export_suppliers(filters: Optional[Dict[str, Any]] = None, output_dir: str = 'exports') -> str:
        """
        导出供应商数据到Excel
        
        Args:
            filters: 筛选条件
            output_dir: 输出目录
            
        Returns:
            str: 生成的Excel文件路径
            
        需求：8.6
        """
        # 查询供应商数据
        suppliers = MasterDataService.list_suppliers(filters)
        
        if not suppliers:
            raise ValueError("没有可导出的供应商数据")
        
        # 转换为字典列表
        data = []
        for supplier in suppliers:
            data.append({
                '供应商编码': supplier.code,
                '供应商名称': supplier.name,
                '联系人': supplier.contact_person or '',
                '联系电话': supplier.contact_phone or '',
                '联系邮箱': supplier.contact_email or '',
                '地址': supplier.address or '',
                '是否启用': '是' if supplier.is_active else '否',
                '创建时间': supplier.created_at.strftime('%Y-%m-%d %H:%M:%S') if supplier.created_at else ''
            })
        
        # 生成文件名
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        file_name = f'suppliers_export_{timestamp}.xlsx'
        file_path = os.path.join(output_dir, file_name)
        
        # 写入Excel
        ExcelHandler.write_excel(
            data=data,
            file_path=file_path,
            sheet_name='供应商数据',
            title='供应商数据导出'
        )
        
        return file_path
    
    # ==================== 客户管理 ====================
    
    @staticmethod
    @log_operation('CREATE', 'CUSTOMER',
                  get_target_id=lambda result, *args, **kwargs: result.id,
                  get_content=lambda result, *args, **kwargs: result.to_dict())
    def create_customer(data: Dict[str, Any], user_id: int) -> Customer:
        """
        创建客户
        
        Args:
            data: 客户数据字典
            user_id: 创建人ID
            
        Returns:
            Customer: 创建的客户对象
            
        Raises:
            ValueError: 数据验证失败
            
        需求：9.1
        """
        # 验证必填字段
        required_fields = ['code', 'name']
        validate_required_fields(data, required_fields)
        
        # 验证编码唯一性
        validate_unique_code(Customer, data['code'])
        
        # 创建客户对象
        customer = Customer(
            code=data['code'].strip(),
            name=data['name'].strip(),
            contact_person=data.get('contact_person', '').strip() if data.get('contact_person') else None,
            contact_phone=data.get('contact_phone', '').strip() if data.get('contact_phone') else None,
            contact_email=data.get('contact_email', '').strip() if data.get('contact_email') else None,
            address=data.get('address', '').strip() if data.get('address') else None,
            is_active=data.get('is_active', True),
            created_by=user_id,
            updated_by=user_id
        )
        
        try:
            db.session.add(customer)
            db.session.commit()
            return customer
        except IntegrityError:
            db.session.rollback()
            raise ValueError(f"客户编码 '{data['code']}' 已存在")
    
    @staticmethod
    @log_operation('UPDATE', 'CUSTOMER',
                  get_target_id=lambda result, *args, **kwargs: result.id,
                  get_content=lambda result, *args, **kwargs: result.to_dict())
    def update_customer(customer_id: int, data: Dict[str, Any], user_id: int) -> Customer:
        """
        更新客户信息
        
        Args:
            customer_id: 客户ID
            data: 更新的数据字典
            user_id: 更新人ID
            
        Returns:
            Customer: 更新后的客户对象
            
        Raises:
            ValueError: 客户不存在或数据验证失败
            
        需求：9.2
        """
        customer = Customer.query.get(customer_id)
        if not customer:
            raise ValueError(f"客户ID {customer_id} 不存在")
        
        # 如果更新编码，验证唯一性
        if 'code' in data and data['code'] != customer.code:
            validate_unique_code(Customer, data['code'])
            customer.code = data['code'].strip()
        
        # 更新其他字段
        if 'name' in data:
            customer.name = data['name'].strip()
        if 'contact_person' in data:
            customer.contact_person = data['contact_person'].strip() if data['contact_person'] else None
        if 'contact_phone' in data:
            customer.contact_phone = data['contact_phone'].strip() if data['contact_phone'] else None
        if 'contact_email' in data:
            customer.contact_email = data['contact_email'].strip() if data['contact_email'] else None
        if 'address' in data:
            customer.address = data['address'].strip() if data['address'] else None
        if 'is_active' in data:
            customer.is_active = data['is_active']
        
        customer.updated_by = user_id
        customer.updated_at = datetime.utcnow()
        
        try:
            db.session.commit()
            return customer
        except IntegrityError:
            db.session.rollback()
            raise ValueError(f"客户编码 '{data.get('code')}' 已存在")
    
    @staticmethod
    @log_operation('DELETE', 'CUSTOMER',
                  get_target_id=lambda result, *args, **kwargs: args[0],
                  get_content=lambda result, *args, **kwargs: {'customer_id': args[0]})
    def delete_customer(customer_id: int, user_id: int) -> bool:
        """
        删除客户
        
        Args:
            customer_id: 客户ID
            user_id: 删除人ID
            
        Returns:
            bool: 删除成功返回True
            
        Raises:
            ValueError: 客户不存在或存在依赖关系
            
        需求：9.3
        """
        customer = Customer.query.get(customer_id)
        if not customer:
            raise ValueError(f"客户ID {customer_id} 不存在")
        
        # 检查是否存在未完成的出库单
        pending_outbound = OutboundOrder.query.filter_by(
            customer_id=customer_id
        ).filter(
            OutboundOrder.status.in_(['PENDING', 'APPROVED', 'WAITING_INBOUND'])
        ).count()
        if pending_outbound > 0:
            raise ValueError(f"客户 '{customer.name}' 存在未完成的出库单，无法删除")
        
        # 检查是否存在未完成的退货入库单
        pending_return = InboundOrder.query.filter_by(
            customer_id=customer_id,
            order_type='RETURN'
        ).filter(
            InboundOrder.status.in_(['PENDING', 'APPROVED'])
        ).count()
        if pending_return > 0:
            raise ValueError(f"客户 '{customer.name}' 存在未完成的退货入库单，无法删除")
        
        db.session.delete(customer)
        db.session.commit()
        return True
    
    @staticmethod
    def get_customer(customer_id: int) -> Optional[Customer]:
        """查询客户详情"""
        return Customer.query.get(customer_id)
    
    @staticmethod
    def list_customers(filters: Optional[Dict[str, Any]] = None) -> List[Customer]:
        """查询客户列表"""
        query = Customer.query
        
        if filters:
            if 'code' in filters:
                query = query.filter(Customer.code.like(f"%{filters['code']}%"))
            if 'name' in filters:
                query = query.filter(Customer.name.like(f"%{filters['name']}%"))
            if 'is_active' in filters:
                query = query.filter(Customer.is_active == filters['is_active'])
        
        return query.order_by(Customer.created_at.desc()).all()
    
    @staticmethod
    def import_customers(file_path: str, user_id: int) -> Dict[str, Any]:
        """
        批量导入客户
        
        Args:
            file_path: Excel文件路径
            user_id: 导入人ID
            
        Returns:
            Dict: 导入结果
            
        需求：9.5
        """
        # 验证Excel文件结构
        required_headers = ['code', 'name']
        is_valid, error_msg = ExcelHandler.validate_excel_structure(
            file_path, required_headers
        )
        if not is_valid:
            raise ValueError(error_msg)
        
        # 读取Excel数据
        data = ExcelHandler.read_excel(file_path)
        
        # 验证数据
        def validate_customer_row(row_data: Dict[str, Any]) -> tuple[bool, Optional[str]]:
            """验证单行客户数据"""
            try:
                # 验证必填字段
                if not row_data.get('code') or not str(row_data['code']).strip():
                    return False, "客户编码不能为空"
                if not row_data.get('name') or not str(row_data['name']).strip():
                    return False, "客户名称不能为空"
                
                # 验证编码唯一性
                code = str(row_data['code']).strip()
                existing = Customer.query.filter_by(code=code).first()
                if existing:
                    return False, f"客户编码 '{code}' 已存在"
                
                return True, None
            except Exception as e:
                return False, str(e)
        
        valid_data, invalid_data = ExcelHandler.batch_validate_data(data, validate_customer_row)
        
        # 导入有效数据
        success_count = 0
        failed_count = len(invalid_data)
        errors = []
        
        for row_data in valid_data:
            try:
                customer_data = {
                    'code': str(row_data['code']).strip(),
                    'name': str(row_data['name']).strip(),
                    'contact_person': str(row_data.get('contact_person', '')).strip() if row_data.get('contact_person') else None,
                    'contact_phone': str(row_data.get('contact_phone', '')).strip() if row_data.get('contact_phone') else None,
                    'contact_email': str(row_data.get('contact_email', '')).strip() if row_data.get('contact_email') else None,
                    'address': str(row_data.get('address', '')).strip() if row_data.get('address') else None,
                    'is_active': True
                }
                
                MasterDataService.create_customer(customer_data, user_id)
                success_count += 1
                
            except Exception as e:
                failed_count += 1
                errors.append({
                    'row': row_data.get('_row_number', '?'),
                    'code': row_data.get('code'),
                    'error': str(e)
                })
        
        # 添加验证失败的记录到错误列表
        for row_data in invalid_data:
            errors.append({
                'row': row_data.get('_row_number', '?'),
                'code': row_data.get('code'),
                'error': row_data.get('_error', '未知错误')
            })
        
        return {
            'success_count': success_count,
            'failed_count': failed_count,
            'total_count': len(data),
            'errors': errors
        }
    
    @staticmethod
    def export_customers(filters: Optional[Dict[str, Any]] = None, output_dir: str = 'exports') -> str:
        """
        导出客户数据到Excel
        
        Args:
            filters: 筛选条件
            output_dir: 输出目录
            
        Returns:
            str: 生成的Excel文件路径
            
        需求：9.6
        """
        # 查询客户数据
        customers = MasterDataService.list_customers(filters)
        
        if not customers:
            raise ValueError("没有可导出的客户数据")
        
        # 转换为字典列表
        data = []
        for customer in customers:
            data.append({
                '客户编码': customer.code,
                '客户名称': customer.name,
                '联系人': customer.contact_person or '',
                '联系电话': customer.contact_phone or '',
                '联系邮箱': customer.contact_email or '',
                '地址': customer.address or '',
                '是否启用': '是' if customer.is_active else '否',
                '创建时间': customer.created_at.strftime('%Y-%m-%d %H:%M:%S') if customer.created_at else ''
            })
        
        # 生成文件名
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        file_name = f'customers_export_{timestamp}.xlsx'
        file_path = os.path.join(output_dir, file_name)
        
        # 写入Excel
        ExcelHandler.write_excel(
            data=data,
            file_path=file_path,
            sheet_name='客户数据',
            title='客户数据导出'
        )
        
        return file_path
