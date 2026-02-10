# 设计文档

## 概述

仓库管理系统（WMS）是一个基于Flask和MySQL的Web应用程序，提供完整的仓库作业管理能力。系统采用RESTful API架构，支持入库、出库、基础数据管理和作业记录追溯等核心功能。

### 技术栈

- **后端框架**：Flask 2.x
- **数据库**：MySQL 8.0+
- **ORM**：SQLAlchemy
- **数据验证**：Marshmallow
- **API文档**：Flask-RESTX (Swagger)
- **数据导入导出**：openpyxl

### 设计原则

1. **关注点分离**：业务逻辑、数据访问和API层分离
2. **事务一致性**：所有库存变更操作使用数据库事务保证原子性
3. **审计追踪**：所有关键操作记录操作日志
4. **数据完整性**：通过外键约束和应用层验证保证数据一致性

## 架构

### 系统架构

系统采用三层架构：

```
┌─────────────────────────────────────┐
│         API Layer (Flask)           │
│  - RESTful Endpoints                │
│  - Request Validation               │
│  - Response Serialization           │
└─────────────────────────────────────┘
              ↓
┌─────────────────────────────────────┐
│      Business Logic Layer           │
│  - Service Classes                  │
│  - Business Rules                   │
│  - Transaction Management           │
└─────────────────────────────────────┘
              ↓
┌─────────────────────────────────────┐
│      Data Access Layer              │
│  - SQLAlchemy Models                │
│  - Repository Pattern               │
│  - Database Operations              │
└─────────────────────────────────────┘
              ↓
┌─────────────────────────────────────┐
│          MySQL Database             │
└─────────────────────────────────────┘
```

### 目录结构

```
wms-system/
├── app/
│   ├── __init__.py              # Flask应用初始化
│   ├── models/                  # 数据模型
│   │   ├── __init__.py
│   │   ├── product.py           # 商品模型
│   │   ├── warehouse.py         # 仓库模型
│   │   ├── location.py          # 库位模型
│   │   ├── inventory.py         # 库存模型
│   │   ├── supplier.py          # 供应商模型
│   │   ├── customer.py          # 客户模型
│   │   ├── inbound_order.py     # 入库单模型
│   │   ├── outbound_order.py    # 出库单模型
│   │   └── operation_log.py     # 操作日志模型
│   ├── services/                # 业务逻辑层
│   │   ├── __init__.py
│   │   ├── inbound_service.py   # 入库业务逻辑
│   │   ├── outbound_service.py  # 出库业务逻辑
│   │   ├── inventory_service.py # 库存业务逻辑
│   │   ├── master_data_service.py # 基础数据业务逻辑
│   │   └── log_service.py       # 日志业务逻辑
│   ├── api/                     # API路由
│   │   ├── __init__.py
│   │   ├── inbound.py           # 入库API
│   │   ├── outbound.py          # 出库API
│   │   ├── inventory.py         # 库存API
│   │   ├── product.py           # 商品API
│   │   ├── warehouse.py         # 仓库API
│   │   ├── location.py          # 库位API
│   │   ├── supplier.py          # 供应商API
│   │   ├── customer.py          # 客户API
│   │   └── operation_log.py     # 操作日志API
│   ├── schemas/                 # 数据验证模式
│   │   ├── __init__.py
│   │   └── ...
│   └── utils/                   # 工具函数
│       ├── __init__.py
│       ├── validators.py        # 数据验证
│       ├── excel_handler.py     # Excel导入导出
│       └── decorators.py        # 装饰器（日志记录等）
├── config.py                    # 配置文件
├── requirements.txt             # Python依赖
└── run.py                       # 应用入口
```

## 组件和接口

### 核心服务组件

#### 1. InboundService（入库服务）

负责处理所有入库业务逻辑。

**接口**：

```python
class InboundService:
    def create_purchase_inbound(self, data: dict, user_id: int) -> InboundOrder:
        """创建采购入库单"""
        
    def create_return_inbound(self, data: dict, user_id: int) -> InboundOrder:
        """创建退货入库单"""
        
    def create_transfer_inbound(self, data: dict, user_id: int) -> InboundOrder:
        """创建调拨入库单"""
        
    def approve_inbound(self, order_id: int, user_id: int) -> InboundOrder:
        """审核入库单"""
        
    def get_inbound_order(self, order_id: int) -> InboundOrder:
        """查询入库单"""
        
    def get_inbound_trace(self, order_id: int) -> dict:
        """获取入库单追溯信息"""
```

#### 2. OutboundService（出库服务）

负责处理所有出库业务逻辑。

**接口**：

```python
class OutboundService:
    def create_sales_outbound(self, data: dict, user_id: int) -> OutboundOrder:
        """创建订单出库单"""
        
    def create_transfer_outbound(self, data: dict, user_id: int) -> OutboundOrder:
        """创建调拨出库单"""
        
    def approve_outbound(self, order_id: int, user_id: int) -> OutboundOrder:
        """审核出库单"""
        
    def get_outbound_order(self, order_id: int) -> OutboundOrder:
        """查询出库单"""
        
    def get_outbound_trace(self, order_id: int) -> dict:
        """获取出库单追溯信息"""
```

#### 3. InventoryService（库存服务）

负责库存查询和管理。

**接口**：

```python
class InventoryService:
    def get_inventory_by_product(self, product_id: int) -> List[Inventory]:
        """按商品查询库存"""
        
    def get_inventory_by_warehouse(self, warehouse_id: int) -> List[Inventory]:
        """按仓库查询库存"""
        
    def get_inventory_by_location(self, location_id: int) -> List[Inventory]:
        """按库位查询库存"""
        
    def update_inventory(self, location_id: int, product_id: int, 
                        quantity_change: int, transaction_type: str) -> Inventory:
        """更新库存（内部方法，由入库/出库服务调用）"""
        
    def check_inventory_sufficient(self, location_id: int, product_id: int, 
                                   required_quantity: int) -> bool:
        """检查库存是否充足"""
```

#### 4. MasterDataService（基础数据服务）

负责基础数据的CRUD操作。

**接口**：

```python
class MasterDataService:
    # 商品管理
    def create_product(self, data: dict, user_id: int) -> Product:
    def update_product(self, product_id: int, data: dict, user_id: int) -> Product:
    def delete_product(self, product_id: int, user_id: int) -> bool:
    def get_product(self, product_id: int) -> Product:
    def list_products(self, filters: dict) -> List[Product]:
    def import_products(self, file_path: str, user_id: int) -> dict:
    def export_products(self, filters: dict) -> str:
    
    # 仓库管理
    def create_warehouse(self, data: dict, user_id: int) -> Warehouse:
    def update_warehouse(self, warehouse_id: int, data: dict, user_id: int) -> Warehouse:
    def delete_warehouse(self, warehouse_id: int, user_id: int) -> bool:
    
    # 库位管理
    def create_location(self, data: dict, user_id: int) -> Location:
    def update_location(self, location_id: int, data: dict, user_id: int) -> Location:
    def delete_location(self, location_id: int, user_id: int) -> bool:
    def disable_location(self, location_id: int, user_id: int) -> Location:
    
    # 供应商管理
    def create_supplier(self, data: dict, user_id: int) -> Supplier:
    def update_supplier(self, supplier_id: int, data: dict, user_id: int) -> Supplier:
    def delete_supplier(self, supplier_id: int, user_id: int) -> bool:
    def import_suppliers(self, file_path: str, user_id: int) -> dict:
    def export_suppliers(self, filters: dict) -> str:
    
    # 客户管理
    def create_customer(self, data: dict, user_id: int) -> Customer:
    def update_customer(self, customer_id: int, data: dict, user_id: int) -> Customer:
    def delete_customer(self, customer_id: int, user_id: int) -> bool:
    def import_customers(self, file_path: str, user_id: int) -> dict:
    def export_customers(self, filters: dict) -> str:
```

#### 5. LogService（日志服务）

负责操作日志的记录和查询。

**接口**：

```python
class LogService:
    def log_operation(self, user_id: int, operation_type: str, 
                     target_type: str, target_id: int, 
                     operation_content: dict) -> OperationLog:
        """记录操作日志"""
        
    def query_logs(self, filters: dict) -> List[OperationLog]:
        """查询操作日志"""
        
    def archive_old_logs(self, days: int) -> int:
        """归档旧日志"""
```

### API端点设计

所有API端点遵循RESTful设计原则：

#### 入库管理API

- `POST /api/inbound/purchase` - 创建采购入库单
- `POST /api/inbound/return` - 创建退货入库单
- `POST /api/inbound/transfer` - 创建调拨入库单
- `PUT /api/inbound/{id}/approve` - 审核入库单
- `GET /api/inbound/{id}` - 查询入库单
- `GET /api/inbound/{id}/trace` - 查询入库单追溯信息

#### 出库管理API

- `POST /api/outbound/sales` - 创建订单出库单
- `POST /api/outbound/transfer` - 创建调拨出库单
- `PUT /api/outbound/{id}/approve` - 审核出库单
- `GET /api/outbound/{id}` - 查询出库单
- `GET /api/outbound/{id}/trace` - 查询出库单追溯信息

#### 库存管理API

- `GET /api/inventory/product/{product_id}` - 按商品查询库存
- `GET /api/inventory/warehouse/{warehouse_id}` - 按仓库查询库存
- `GET /api/inventory/location/{location_id}` - 按库位查询库存

#### 基础数据API（以商品为例，其他类似）

- `POST /api/products` - 创建商品
- `GET /api/products` - 查询商品列表
- `GET /api/products/{id}` - 查询商品详情
- `PUT /api/products/{id}` - 更新商品
- `DELETE /api/products/{id}` - 删除商品
- `POST /api/products/import` - 批量导入商品
- `GET /api/products/export` - 导出商品数据

#### 操作日志API

- `GET /api/logs` - 查询操作日志

## 数据模型

### 核心实体关系图

```mermaid
erDiagram
    WAREHOUSE ||--o{ LOCATION : contains
    LOCATION ||--o{ INVENTORY : stores
    PRODUCT ||--o{ INVENTORY : tracked_in
    PRODUCT ||--o{ INBOUND_ORDER_ITEM : includes
    PRODUCT ||--o{ OUTBOUND_ORDER_ITEM : includes
    SUPPLIER ||--o{ INBOUND_ORDER : supplies
    CUSTOMER ||--o{ OUTBOUND_ORDER : orders
    CUSTOMER ||--o{ INBOUND_ORDER : returns_from
    INBOUND_ORDER ||--|{ INBOUND_ORDER_ITEM : contains
    OUTBOUND_ORDER ||--|{ OUTBOUND_ORDER_ITEM : contains
    OUTBOUND_ORDER ||--o{ INBOUND_ORDER : may_have_return
    OUTBOUND_ORDER ||--o{ INBOUND_ORDER : may_have_transfer_in
```

### 数据表设计

#### 1. Product（商品表）

```python
class Product(db.Model):
    __tablename__ = 'products'
    
    id = Column(Integer, primary_key=True)
    code = Column(String(50), unique=True, nullable=False, index=True)
    name = Column(String(200), nullable=False)
    specification = Column(String(200))
    unit = Column(String(20), nullable=False)
    category = Column(String(100))
    description = Column(Text)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    created_by = Column(Integer)
    updated_by = Column(Integer)
```

#### 2. Warehouse（仓库表）

```python
class Warehouse(db.Model):
    __tablename__ = 'warehouses'
    
    id = Column(Integer, primary_key=True)
    code = Column(String(50), unique=True, nullable=False, index=True)
    name = Column(String(200), nullable=False)
    address = Column(String(500))
    manager = Column(String(100))
    contact = Column(String(50))
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    created_by = Column(Integer)
    updated_by = Column(Integer)
```

#### 3. Location（库位表）

```python
class Location(db.Model):
    __tablename__ = 'locations'
    
    id = Column(Integer, primary_key=True)
    code = Column(String(50), unique=True, nullable=False, index=True)
    warehouse_id = Column(Integer, ForeignKey('warehouses.id'), nullable=False)
    name = Column(String(200), nullable=False)
    location_type = Column(String(50))  # 货架、地堆、冷库等
    capacity = Column(Integer)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    created_by = Column(Integer)
    updated_by = Column(Integer)
    
    warehouse = relationship('Warehouse', backref='locations')
```

#### 4. Inventory（库存表）

```python
class Inventory(db.Model):
    __tablename__ = 'inventory'
    
    id = Column(Integer, primary_key=True)
    location_id = Column(Integer, ForeignKey('locations.id'), nullable=False)
    product_id = Column(Integer, ForeignKey('products.id'), nullable=False)
    quantity = Column(Integer, nullable=False, default=0)
    last_updated = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    location = relationship('Location', backref='inventories')
    product = relationship('Product', backref='inventories')
    
    __table_args__ = (
        UniqueConstraint('location_id', 'product_id', name='uq_location_product'),
        Index('idx_product_location', 'product_id', 'location_id'),
    )
```

#### 5. Supplier（供应商表）

```python
class Supplier(db.Model):
    __tablename__ = 'suppliers'
    
    id = Column(Integer, primary_key=True)
    code = Column(String(50), unique=True, nullable=False, index=True)
    name = Column(String(200), nullable=False)
    contact_person = Column(String(100))
    contact_phone = Column(String(50))
    contact_email = Column(String(100))
    address = Column(String(500))
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    created_by = Column(Integer)
    updated_by = Column(Integer)
```

#### 6. Customer（客户表）

```python
class Customer(db.Model):
    __tablename__ = 'customers'
    
    id = Column(Integer, primary_key=True)
    code = Column(String(50), unique=True, nullable=False, index=True)
    name = Column(String(200), nullable=False)
    contact_person = Column(String(100))
    contact_phone = Column(String(50))
    contact_email = Column(String(100))
    address = Column(String(500))
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    created_by = Column(Integer)
    updated_by = Column(Integer)
```

#### 7. InboundOrder（入库单表）

```python
class InboundOrder(db.Model):
    __tablename__ = 'inbound_orders'
    
    id = Column(Integer, primary_key=True)
    order_no = Column(String(50), unique=True, nullable=False, index=True)
    order_type = Column(String(20), nullable=False)  # PURCHASE, RETURN, TRANSFER
    warehouse_id = Column(Integer, ForeignKey('warehouses.id'), nullable=False)
    supplier_id = Column(Integer, ForeignKey('suppliers.id'))
    customer_id = Column(Integer, ForeignKey('customers.id'))  # 退货时使用
    source_warehouse_id = Column(Integer, ForeignKey('warehouses.id'))  # 调拨时使用
    related_outbound_order_id = Column(Integer, ForeignKey('outbound_orders.id'))  # 退货或调拨关联
    status = Column(String(20), nullable=False, default='PENDING')  # PENDING, APPROVED, COMPLETED
    total_quantity = Column(Integer, default=0)
    remark = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    created_by = Column(Integer, nullable=False)
    approved_at = Column(DateTime)
    approved_by = Column(Integer)
    
    warehouse = relationship('Warehouse', foreign_keys=[warehouse_id])
    supplier = relationship('Supplier')
    customer = relationship('Customer')
    source_warehouse = relationship('Warehouse', foreign_keys=[source_warehouse_id])
    related_outbound_order = relationship('OutboundOrder', foreign_keys=[related_outbound_order_id])
```

#### 8. InboundOrderItem（入库单明细表）

```python
class InboundOrderItem(db.Model):
    __tablename__ = 'inbound_order_items'
    
    id = Column(Integer, primary_key=True)
    inbound_order_id = Column(Integer, ForeignKey('inbound_orders.id'), nullable=False)
    product_id = Column(Integer, ForeignKey('products.id'), nullable=False)
    location_id = Column(Integer, ForeignKey('locations.id'), nullable=False)
    quantity = Column(Integer, nullable=False)
    
    inbound_order = relationship('InboundOrder', backref='items')
    product = relationship('Product')
    location = relationship('Location')
```

#### 9. OutboundOrder（出库单表）

```python
class OutboundOrder(db.Model):
    __tablename__ = 'outbound_orders'
    
    id = Column(Integer, primary_key=True)
    order_no = Column(String(50), unique=True, nullable=False, index=True)
    order_type = Column(String(20), nullable=False)  # SALES, TRANSFER
    warehouse_id = Column(Integer, ForeignKey('warehouses.id'), nullable=False)
    customer_id = Column(Integer, ForeignKey('customers.id'))
    target_warehouse_id = Column(Integer, ForeignKey('warehouses.id'))  # 调拨时使用
    status = Column(String(20), nullable=False, default='PENDING')  # PENDING, APPROVED, COMPLETED, WAITING_INBOUND
    total_quantity = Column(Integer, default=0)
    remark = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    created_by = Column(Integer, nullable=False)
    approved_at = Column(DateTime)
    approved_by = Column(Integer)
    
    warehouse = relationship('Warehouse', foreign_keys=[warehouse_id])
    customer = relationship('Customer')
    target_warehouse = relationship('Warehouse', foreign_keys=[target_warehouse_id])
```

#### 10. OutboundOrderItem（出库单明细表）

```python
class OutboundOrderItem(db.Model):
    __tablename__ = 'outbound_order_items'
    
    id = Column(Integer, primary_key=True)
    outbound_order_id = Column(Integer, ForeignKey('outbound_orders.id'), nullable=False)
    product_id = Column(Integer, ForeignKey('products.id'), nullable=False)
    location_id = Column(Integer, ForeignKey('locations.id'), nullable=False)
    quantity = Column(Integer, nullable=False)
    
    outbound_order = relationship('OutboundOrder', backref='items')
    product = relationship('Product')
    location = relationship('Location')
```

#### 11. OperationLog（操作日志表）

```python
class OperationLog(db.Model):
    __tablename__ = 'operation_logs'
    
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, nullable=False)
    operation_time = Column(DateTime, default=datetime.utcnow, index=True)
    operation_type = Column(String(50), nullable=False)  # CREATE, UPDATE, DELETE, APPROVE
    target_type = Column(String(50), nullable=False)  # PRODUCT, INBOUND_ORDER, etc.
    target_id = Column(Integer, nullable=False)
    operation_content = Column(JSON)  # 存储操作的详细内容
    ip_address = Column(String(50))
    
    __table_args__ = (
        Index('idx_user_time', 'user_id', 'operation_time'),
        Index('idx_target', 'target_type', 'target_id'),
    )
```

### 数据库索引策略

1. **唯一索引**：所有编码字段（code）
2. **外键索引**：所有外键字段自动创建索引
3. **复合索引**：
   - `inventory`: (product_id, location_id)
   - `operation_logs`: (user_id, operation_time)
   - `operation_logs`: (target_type, target_id)
4. **时间索引**：所有时间查询字段（created_at, operation_time）


## 正确性属性

属性是系统在所有有效执行中都应该保持为真的特征或行为——本质上是关于系统应该做什么的形式化陈述。属性是人类可读规范和机器可验证正确性保证之间的桥梁。

### 属性 1：入库操作增加库存

*对于任何*有效的入库单（采购、退货或调拨），当入库单审核通过后，对应库位的库存数量应该增加入库单中指定的数量。

**验证需求：1.3, 2.3, 3.3**

### 属性 2：出库操作减少库存

*对于任何*有效的出库单（订单或调拨），当出库单审核通过后，对应库位的库存数量应该减少出库单中指定的数量。

**验证需求：4.4, 5.3**

### 属性 3：库存不变量

*对于任何*库位和商品组合，库存数量应该始终等于该库位该商品的所有已审核入库数量之和减去所有已审核出库数量之和。

**验证需求：1.3, 2.3, 3.3, 4.4, 5.3**

### 属性 4：出库前库存充足性验证

*对于任何*出库请求，如果源库位的当前库存数量小于请求出库数量，系统应该拒绝该出库操作。

**验证需求：4.2, 5.2**

### 属性 5：单据编号唯一性

*对于任何*新创建的入库单或出库单，生成的单据编号在系统中应该是唯一的。

**验证需求：1.1, 2.1, 3.1, 4.1, 5.1**

### 属性 6：实体编码唯一性

*对于任何*基础数据实体（商品、仓库、库位、供应商、客户），创建或更新时的编码在同类实体中应该是唯一的。

**验证需求：6.1, 6.2, 7.1, 7.2, 8.1, 8.2, 9.1, 9.2, 10.1, 10.2**

### 属性 7：退货数量限制

*对于任何*退货入库单，退货数量不应该超过原出库单中对应商品的出库数量。

**验证需求：2.2**

### 属性 8：调拨关联验证

*对于任何*调拨入库单，必须存在对应的调拨出库单，且调拨入库单审核通过后，对应的调拨出库单状态应该更新为"已完成"。

**验证需求：3.2, 3.4**

### 属性 9：退货关联更新

*对于任何*退货入库单，审核通过后，原出库单的退货状态应该被更新。

**验证需求：2.4**

### 属性 10：单据状态转换正确性

*对于任何*入库单或出库单，审核通过后状态应该从"待审核"转换为"已完成"（调拨出库单转换为"待入库"）。

**验证需求：1.4, 4.5, 5.4**

### 属性 11：禁用库位拒绝入库

*对于任何*状态为"禁用"的库位，系统应该拒绝所有针对该库位的新入库操作。

**验证需求：1.5, 7.5**

### 属性 12：删除前依赖检查

*对于任何*基础数据实体的删除操作，如果该实体存在依赖关系（商品有库存、库位有库存、供应商有未完成入库单、客户有未完成单据、仓库有库位），系统应该拒绝删除操作。

**验证需求：6.3, 7.3, 8.3, 9.3, 10.3**

### 属性 13：输入验证拒绝无效数据

*对于任何*用户输入，如果数据不符合验证规则（数量非正整数、日期格式错误、必填字段为空、唯一性字段重复），系统应该拒绝该输入并返回明确的错误信息。

**验证需求：1.2, 14.1, 14.2, 14.3, 14.4, 14.5**

### 属性 14：批量导入数据验证

*对于任何*批量导入操作，系统应该验证每条记录的数据完整性和编码唯一性，只有所有记录都通过验证才执行导入。

**验证需求：6.5, 8.5, 9.5**

### 属性 15：数据导出往返一致性

*对于任何*基础数据实体集合，导出为Excel后再导入，应该能够恢复原始数据（在编码不冲突的情况下）。

**验证需求：6.6, 8.6, 9.6**

### 属性 16：操作日志完整记录

*对于任何*创建、更新、删除操作，系统应该记录包含操作时间、操作用户、操作类型、操作对象和操作内容的日志条目。

**验证需求：11.1**

### 属性 17：日志记录失败不影响业务

*对于任何*业务操作，即使日志记录失败，业务操作本身也应该正常完成。

**验证需求：11.3**

### 属性 18：单据追溯信息完整性

*对于任何*入库单或出库单，查询追溯信息应该返回完整的生命周期信息，包括创建时间、创建人、审核时间、审核人、当前状态和所有状态变更历史。

**验证需求：12.1, 12.2, 12.5**

### 属性 19：关联单据追溯

*对于任何*退货入库单，追溯信息应该包含原出库单信息；对于任何调拨出库单，追溯信息应该包含关联的调拨入库单信息。

**验证需求：12.3, 12.4**

### 属性 20：库存查询信息完整性

*对于任何*库存查询请求，返回的结果应该包含商品编码、商品名称、库位、当前数量和最后更新时间。

**验证需求：13.1**

### 属性 21：按维度查询库存正确性

*对于任何*商品，按商品查询应该返回该商品在所有库位的库存分布；对于任何仓库，按仓库查询应该返回该仓库所有商品的库存汇总；对于任何库位，按库位查询应该返回该库位的所有商品及数量。

**验证需求：13.2, 13.3, 13.4**

### 属性 22：并发库存更新原子性

*对于任何*并发的库存更新操作，系统应该使用数据库事务确保每个更新操作的原子性，冲突时应该回滚事务。

**验证需求：15.1, 15.2**

### 属性 23：并发单据审核互斥性

*对于任何*单据，如果多个用户同时尝试审核，系统应该确保只有一个审核操作成功。

**验证需求：15.3**

## 错误处理

### 错误分类

系统错误分为以下几类：

1. **验证错误（400 Bad Request）**
   - 数据格式错误
   - 必填字段缺失
   - 数据类型不匹配
   - 业务规则验证失败

2. **资源不存在错误（404 Not Found）**
   - 查询的实体不存在
   - 关联的资源不存在

3. **冲突错误（409 Conflict）**
   - 唯一性约束冲突
   - 并发操作冲突
   - 业务状态冲突

4. **业务逻辑错误（422 Unprocessable Entity）**
   - 库存不足
   - 删除存在依赖的实体
   - 退货数量超限
   - 禁用库位入库

5. **服务器错误（500 Internal Server Error）**
   - 数据库连接失败
   - 未预期的系统异常

### 错误响应格式

所有错误响应使用统一的JSON格式：

```json
{
  "error": {
    "code": "ERROR_CODE",
    "message": "用户友好的错误描述",
    "details": {
      "field": "具体字段",
      "reason": "详细原因"
    },
    "timestamp": "2024-01-01T12:00:00Z"
  }
}
```

### 错误处理策略

1. **数据库事务**：
   - 所有涉及库存变更的操作使用事务
   - 事务失败自动回滚
   - 记录事务失败日志

2. **输入验证**：
   - API层使用Marshmallow进行数据验证
   - 业务层进行业务规则验证
   - 返回明确的验证错误信息

3. **并发控制**：
   - 使用数据库行级锁防止并发冲突
   - 乐观锁处理单据状态更新
   - 冲突时返回明确的错误信息

4. **日志记录**：
   - 所有错误记录到应用日志
   - 关键错误发送告警
   - 日志记录失败不影响业务

5. **优雅降级**：
   - 日志服务失败不影响业务操作
   - 非关键功能失败不阻塞主流程

## 测试策略

### 双重测试方法

系统测试采用单元测试和基于属性的测试相结合的方法：

- **单元测试**：验证特定示例、边界情况和错误条件
- **基于属性的测试**：验证所有输入的通用属性
- 两者互补，确保全面覆盖

### 单元测试

单元测试专注于：

1. **特定示例**：
   - 创建采购入库单的标准流程
   - 正常的出库操作
   - 基础数据的CRUD操作

2. **边界情况**：
   - 库存为0时的出库请求
   - 退货数量等于原出库数量
   - 禁用库位的入库尝试
   - 删除有依赖的实体

3. **错误条件**：
   - 无效的商品ID
   - 不存在的库位
   - 负数数量
   - 空的必填字段

4. **集成点**：
   - API层与服务层的交互
   - 服务层与数据访问层的交互
   - 数据库事务的正确性

### 基于属性的测试

基于属性的测试专注于验证通用属性：

**测试配置**：
- 使用Python的`hypothesis`库
- 每个属性测试最少运行100次迭代
- 每个测试必须引用设计文档中的属性
- 标签格式：**Feature: wms-system, Property {编号}: {属性文本}**

**测试覆盖**：

1. **库存不变量测试**（属性3）：
   - 生成随机的入库和出库操作序列
   - 验证最终库存等于入库总和减去出库总和

2. **唯一性约束测试**（属性5, 6）：
   - 生成随机的实体创建操作
   - 验证所有编码和单据号的唯一性

3. **业务规则测试**（属性4, 7, 11, 12, 13）：
   - 生成各种业务场景
   - 验证业务规则的正确执行

4. **并发测试**（属性22, 23）：
   - 模拟并发操作
   - 验证事务隔离和互斥性

5. **数据往返测试**（属性15）：
   - 生成随机的基础数据
   - 验证导出后导入能恢复原数据

### 测试数据生成策略

使用`hypothesis`的策略生成测试数据：

```python
from hypothesis import strategies as st

# 商品数据生成策略
product_strategy = st.builds(
    dict,
    code=st.text(min_size=1, max_size=50, alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd'))),
    name=st.text(min_size=1, max_size=200),
    unit=st.sampled_from(['个', '箱', '件', '台', '套']),
    quantity=st.integers(min_value=1, max_value=10000)
)

# 入库单数据生成策略
inbound_order_strategy = st.builds(
    dict,
    order_type=st.sampled_from(['PURCHASE', 'RETURN', 'TRANSFER']),
    items=st.lists(product_strategy, min_size=1, max_size=10)
)
```

### 测试环境

1. **单元测试环境**：
   - 使用SQLite内存数据库
   - 每个测试独立的数据库实例
   - 测试后自动清理

2. **集成测试环境**：
   - 使用Docker容器运行MySQL
   - 测试前初始化数据库
   - 测试后清理测试数据

3. **性能测试环境**：
   - 模拟生产环境配置
   - 使用真实数据量级
   - 监控响应时间和资源使用

### 测试覆盖率目标

- 代码覆盖率：≥ 80%
- 分支覆盖率：≥ 75%
- 关键业务逻辑覆盖率：100%
- 所有正确性属性都有对应的属性测试

### 持续集成

- 每次代码提交自动运行单元测试
- 每日运行完整的属性测试套件
- 测试失败阻止代码合并
- 定期运行性能测试和压力测试
