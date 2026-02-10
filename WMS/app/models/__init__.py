"""
数据模型包
"""
from app import db

# 导入所有模型
from app.models.product import Product
from app.models.warehouse import Warehouse
from app.models.location import Location
from app.models.inventory import Inventory
from app.models.supplier import Supplier
from app.models.customer import Customer
from app.models.inbound_order import InboundOrder, InboundOrderItem
from app.models.outbound_order import OutboundOrder, OutboundOrderItem
from app.models.operation_log import OperationLog

__all__ = [
    'Product',
    'Warehouse',
    'Location',
    'Inventory',
    'Supplier',
    'Customer',
    'InboundOrder',
    'InboundOrderItem',
    'OutboundOrder',
    'OutboundOrderItem',
    'OperationLog'
]
