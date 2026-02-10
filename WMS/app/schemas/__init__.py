"""
数据验证模式包
"""
# 基础数据验证模式
from app.schemas.product_schema import ProductSchema, ProductUpdateSchema
from app.schemas.warehouse_schema import WarehouseSchema, WarehouseUpdateSchema
from app.schemas.location_schema import LocationSchema, LocationUpdateSchema
from app.schemas.supplier_schema import SupplierSchema, SupplierUpdateSchema
from app.schemas.customer_schema import CustomerSchema, CustomerUpdateSchema

# 单据验证模式
from app.schemas.inbound_order_schema import (
    InboundOrderSchema,
    InboundOrderItemSchema,
    PurchaseInboundOrderSchema,
    ReturnInboundOrderSchema,
    TransferInboundOrderSchema
)
from app.schemas.outbound_order_schema import (
    OutboundOrderSchema,
    OutboundOrderItemSchema,
    SalesOutboundOrderSchema,
    TransferOutboundOrderSchema
)

__all__ = [
    # 基础数据
    'ProductSchema',
    'ProductUpdateSchema',
    'WarehouseSchema',
    'WarehouseUpdateSchema',
    'LocationSchema',
    'LocationUpdateSchema',
    'SupplierSchema',
    'SupplierUpdateSchema',
    'CustomerSchema',
    'CustomerUpdateSchema',
    # 入库单
    'InboundOrderSchema',
    'InboundOrderItemSchema',
    'PurchaseInboundOrderSchema',
    'ReturnInboundOrderSchema',
    'TransferInboundOrderSchema',
    # 出库单
    'OutboundOrderSchema',
    'OutboundOrderItemSchema',
    'SalesOutboundOrderSchema',
    'TransferOutboundOrderSchema',
]
