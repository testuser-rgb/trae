# WMS系统API文档

## 概述

仓库管理系统（WMS）提供完整的RESTful API，支持仓库作业的全流程管理。

## 访问API文档

启动应用后，访问以下URL查看交互式API文档：

- **Swagger UI**: `http://localhost:5000/api/doc`

## 认证

当前版本使用简单的Header认证机制：

```
X-User-ID: <用户ID>
```

在所有需要认证的请求中，添加此Header。

## API端点概览

### 入库管理 (`/api/inbound`)

- `POST /api/inbound/purchase` - 创建采购入库单
- `POST /api/inbound/return` - 创建退货入库单
- `POST /api/inbound/transfer` - 创建调拨入库单
- `PUT /api/inbound/{id}/approve` - 审核入库单
- `GET /api/inbound/{id}` - 查询入库单详情
- `GET /api/inbound/{id}/trace` - 查询入库单追溯信息

### 出库管理 (`/api/outbound`)

- `POST /api/outbound/sales` - 创建订单出库单
- `POST /api/outbound/transfer` - 创建调拨出库单
- `PUT /api/outbound/{id}/approve` - 审核出库单
- `GET /api/outbound/{id}` - 查询出库单详情
- `GET /api/outbound/{id}/trace` - 查询出库单追溯信息

### 库存管理 (`/api/inventory`)

- `GET /api/inventory/product/{product_id}` - 按商品查询库存
- `GET /api/inventory/warehouse/{warehouse_id}` - 按仓库查询库存
- `GET /api/inventory/location/{location_id}` - 按库位查询库存

### 商品管理 (`/api/products`)

- `POST /api/products` - 创建商品
- `GET /api/products` - 查询商品列表
- `GET /api/products/{id}` - 查询商品详情
- `PUT /api/products/{id}` - 更新商品
- `DELETE /api/products/{id}` - 删除商品
- `POST /api/products/import` - 批量导入商品
- `GET /api/products/export` - 导出商品数据

### 仓库管理 (`/api/warehouses`)

- `POST /api/warehouses` - 创建仓库
- `GET /api/warehouses` - 查询仓库列表
- `GET /api/warehouses/{id}` - 查询仓库详情
- `PUT /api/warehouses/{id}` - 更新仓库
- `DELETE /api/warehouses/{id}` - 删除仓库

### 库位管理 (`/api/locations`)

- `POST /api/locations` - 创建库位
- `GET /api/locations` - 查询库位列表
- `GET /api/locations/{id}` - 查询库位详情
- `PUT /api/locations/{id}` - 更新库位
- `DELETE /api/locations/{id}` - 删除库位
- `PUT /api/locations/{id}/disable` - 禁用库位

### 供应商管理 (`/api/suppliers`)

- `POST /api/suppliers` - 创建供应商
- `GET /api/suppliers` - 查询供应商列表
- `GET /api/suppliers/{id}` - 查询供应商详情
- `PUT /api/suppliers/{id}` - 更新供应商
- `DELETE /api/suppliers/{id}` - 删除供应商
- `POST /api/suppliers/import` - 批量导入供应商
- `GET /api/suppliers/export` - 导出供应商数据

### 客户管理 (`/api/customers`)

- `POST /api/customers` - 创建客户
- `GET /api/customers` - 查询客户列表
- `GET /api/customers/{id}` - 查询客户详情
- `PUT /api/customers/{id}` - 更新客户
- `DELETE /api/customers/{id}` - 删除客户
- `POST /api/customers/import` - 批量导入客户
- `GET /api/customers/export` - 导出客户数据

### 操作日志 (`/api/logs`)

- `GET /api/logs` - 查询操作日志

## 错误响应格式

所有错误响应遵循统一格式：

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

## 错误代码

| 错误代码 | HTTP状态码 | 描述 |
|---------|-----------|------|
| `VALIDATION_ERROR` | 400 | 数据验证失败 |
| `BAD_REQUEST` | 400 | 请求参数错误 |
| `UNAUTHORIZED` | 401 | 未授权 |
| `FORBIDDEN` | 403 | 禁止访问 |
| `NOT_FOUND` | 404 | 资源不存在 |
| `CONFLICT` | 409 | 资源冲突 |
| `DUPLICATE_CODE` | 409 | 编码重复 |
| `DUPLICATE_ENTRY` | 409 | 数据重复 |
| `BUSINESS_LOGIC_ERROR` | 422 | 业务逻辑错误 |
| `INSUFFICIENT_INVENTORY` | 422 | 库存不足 |
| `DEPENDENCY_EXISTS` | 422 | 存在依赖关系 |
| `DISABLED_LOCATION` | 422 | 库位已禁用 |
| `EXCEED_RETURN_QUANTITY` | 422 | 退货数量超限 |
| `INVALID_STATUS_TRANSITION` | 422 | 无效的状态转换 |
| `INTERNAL_SERVER_ERROR` | 500 | 服务器内部错误 |
| `DATABASE_ERROR` | 500 | 数据库错误 |

## 请求示例

### 创建商品

```bash
curl -X POST http://localhost:5000/api/products \
  -H "Content-Type: application/json" \
  -H "X-User-ID: 1" \
  -d '{
    "code": "P001",
    "name": "商品A",
    "specification": "规格1",
    "unit": "个",
    "category": "分类1",
    "description": "商品描述"
  }'
```

### 创建采购入库单

```bash
curl -X POST http://localhost:5000/api/inbound/purchase \
  -H "Content-Type: application/json" \
  -H "X-User-ID: 1" \
  -d '{
    "warehouse_id": 1,
    "supplier_id": 1,
    "items": [
      {
        "product_id": 1,
        "location_id": 1,
        "quantity": 100
      }
    ],
    "remark": "采购入库"
  }'
```

### 查询库存

```bash
curl -X GET http://localhost:5000/api/inventory/product/1 \
  -H "X-User-ID: 1"
```

## 批量导入

批量导入功能支持Excel文件上传。Excel文件格式要求：

### 商品导入模板

| 商品编码 | 商品名称 | 规格 | 单位 | 分类 | 描述 |
|---------|---------|------|------|------|------|
| P001 | 商品A | 规格1 | 个 | 分类1 | 描述1 |
| P002 | 商品B | 规格2 | 箱 | 分类2 | 描述2 |

### 供应商导入模板

| 供应商编码 | 供应商名称 | 联系人 | 联系电话 | 联系邮箱 | 地址 |
|-----------|-----------|--------|---------|---------|------|
| S001 | 供应商A | 张三 | 13800138000 | zhang@example.com | 地址1 |
| S002 | 供应商B | 李四 | 13900139000 | li@example.com | 地址2 |

### 客户导入模板

| 客户编码 | 客户名称 | 联系人 | 联系电话 | 联系邮箱 | 地址 |
|---------|---------|--------|---------|---------|------|
| C001 | 客户A | 王五 | 13700137000 | wang@example.com | 地址1 |
| C002 | 客户B | 赵六 | 13600136000 | zhao@example.com | 地址2 |

## 数据导出

数据导出功能返回Excel文件，可以直接下载。支持按条件筛选导出。

## 单据状态

### 入库单状态

- `PENDING` - 待审核
- `APPROVED` - 已审核
- `COMPLETED` - 已完成

### 出库单状态

- `PENDING` - 待审核
- `APPROVED` - 已审核
- `COMPLETED` - 已完成
- `WAITING_INBOUND` - 待入库（调拨出库）

## 单据类型

### 入库单类型

- `PURCHASE` - 采购入库
- `RETURN` - 退货入库
- `TRANSFER` - 调拨入库

### 出库单类型

- `SALES` - 订单出库
- `TRANSFER` - 调拨出库

## 最佳实践

1. **事务处理**: 所有涉及库存变更的操作都在数据库事务中执行，确保数据一致性。

2. **错误处理**: 始终检查API响应的状态码，并根据错误代码进行相应处理。

3. **并发控制**: 系统使用数据库锁机制防止并发冲突，如果遇到冲突错误，建议重试。

4. **日志记录**: 所有关键操作都会记录操作日志，可通过日志API查询。

5. **数据验证**: 在提交数据前，确保数据符合验证规则（如数量为正整数、必填字段不为空等）。

## 技术支持

如有问题，请联系系统管理员。
