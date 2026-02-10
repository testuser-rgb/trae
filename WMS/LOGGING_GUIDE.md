# WMS系统日志使用指南

## 概述

WMS系统实现了完善的日志记录机制，包括应用日志、错误日志、访问日志、业务日志和告警日志。

## 日志文件

所有日志文件存储在 `logs/` 目录下：

| 日志文件 | 描述 | 轮转策略 | 保留期限 |
|---------|------|---------|---------|
| `wms.log` | 应用主日志，记录所有级别的日志 | 10MB轮转 | 保留10个备份 |
| `error.log` | 错误日志，只记录ERROR及以上级别 | 10MB轮转 | 保留10个备份 |
| `access.log` | API访问日志，记录所有HTTP请求 | 每日轮转 | 保留30天 |
| `business.log` | 业务操作日志，记录关键业务操作 | 每日轮转 | 保留90天 |
| `alert.log` | 告警日志，记录严重错误和告警 | 10MB轮转 | 保留5个备份 |

## 日志级别

系统支持以下日志级别（从低到高）：

- `DEBUG`: 详细的调试信息
- `INFO`: 一般信息
- `WARNING`: 警告信息
- `ERROR`: 错误信息
- `CRITICAL`: 严重错误

### 配置日志级别

通过环境变量 `LOG_LEVEL` 设置：

```bash
# Linux/Mac
export LOG_LEVEL=DEBUG

# Windows
set LOG_LEVEL=DEBUG
```

或在 `config.py` 中修改：

```python
LOG_LEVEL = 'INFO'
```

## 日志格式

### 详细格式（文件日志）

```
[2024-01-01 12:00:00] INFO in module_name (function_name:123): Log message
```

### 简单格式（控制台日志）

```
[2024-01-01 12:00:00] INFO: Log message
```

## 使用方法

### 1. 在代码中记录日志

```python
import logging

logger = logging.getLogger(__name__)

# 记录不同级别的日志
logger.debug('调试信息')
logger.info('一般信息')
logger.warning('警告信息')
logger.error('错误信息')
logger.critical('严重错误')

# 记录异常信息
try:
    # 业务代码
    pass
except Exception as e:
    logger.error(f'操作失败: {str(e)}', exc_info=True)
```

### 2. 记录业务操作

```python
from app.utils.logging_config import log_business_operation

# 记录业务操作
log_business_operation(
    operation_type='CREATE',
    user_id=1,
    target_type='PRODUCT',
    target_id=123,
    details={'code': 'P001', 'name': '商品A'}
)
```

### 3. 记录错误及上下文

```python
from app.utils.logging_config import log_error_with_context

try:
    # 业务代码
    pass
except Exception as e:
    log_error_with_context(e, context={'user_id': 1, 'action': 'create_product'})
```

### 4. 记录严重告警

```python
from app.utils.logging_config import log_critical_alert

# 记录严重告警（会触发告警机制）
log_critical_alert(
    '数据库连接失败',
    context={'database': 'wms_db', 'host': 'localhost'}
)
```

## 访问日志

访问日志自动记录所有HTTP请求和响应：

```
[2024-01-01 12:00:00] 127.0.0.1 - GET /api/products - User-Agent: Mozilla/5.0
[2024-01-01 12:00:01] 127.0.0.1 - GET /api/products - Status: 200 - Size: 1024 bytes
```

每个请求的响应头中会包含处理时间：

```
X-Request-Duration: 0.123
```

## 业务日志

业务日志记录关键业务操作，便于审计和追溯：

```
[2024-01-01 12:00:00] INFO: User 1 - CREATE PRODUCT 123 - Details: {'code': 'P001', 'name': '商品A'}
[2024-01-01 12:00:01] INFO: User 1 - APPROVE INBOUND_ORDER 456 - Details: {'order_no': 'IN20240101001'}
```

## 错误日志

错误日志记录所有ERROR及以上级别的日志，包括详细的堆栈跟踪：

```
[2024-01-01 12:00:00] ERROR in inbound_service (approve_inbound:123): 库存不足
Traceback (most recent call last):
  File "app/services/inbound_service.py", line 123, in approve_inbound
    ...
InsufficientInventoryError: 库存不足
```

## 告警机制

系统会对以下情况触发告警：

1. **数据库连接失败**
2. **未处理的异常**
3. **严重的业务错误**

告警日志会记录到 `alert.log`，在生产环境中可以配置邮件、短信等告警方式。

### 配置邮件告警（生产环境）

在 `app/utils/logging_config.py` 中配置：

```python
from logging.handlers import SMTPHandler

if not app.config.get('DEBUG'):
    mail_handler = SMTPHandler(
        mailhost=('smtp.example.com', 587),
        fromaddr='alert@example.com',
        toaddrs=['admin@example.com'],
        subject='WMS系统告警',
        credentials=('username', 'password'),
        secure=()
    )
    mail_handler.setLevel(logging.CRITICAL)
    alert_logger.addHandler(mail_handler)
```

## 日志查询

### 查看实时日志

```bash
# 查看应用日志
tail -f logs/wms.log

# 查看错误日志
tail -f logs/error.log

# 查看访问日志
tail -f logs/access.log

# 查看业务日志
tail -f logs/business.log
```

### 搜索日志

```bash
# 搜索特定用户的操作
grep "User 1" logs/business.log

# 搜索错误信息
grep "ERROR" logs/wms.log

# 搜索特定时间段的日志
grep "2024-01-01 12:" logs/wms.log
```

### 统计分析

```bash
# 统计错误数量
grep -c "ERROR" logs/error.log

# 统计API访问次数
grep -c "GET /api/products" logs/access.log

# 统计不同操作类型的数量
grep "CREATE" logs/business.log | wc -l
grep "UPDATE" logs/business.log | wc -l
grep "DELETE" logs/business.log | wc -l
```

## 日志轮转

日志文件会自动轮转，避免单个文件过大：

- **大小轮转**: 当文件达到指定大小（如10MB）时自动轮转
- **时间轮转**: 每日午夜自动轮转

轮转后的文件会自动添加后缀：

```
wms.log
wms.log.1
wms.log.2
...
```

## 日志清理

系统会自动保留指定数量的备份文件，超过数量的旧文件会被自动删除。

手动清理日志：

```bash
# 清理30天前的日志
find logs/ -name "*.log.*" -mtime +30 -delete

# 清理所有备份日志
rm logs/*.log.*
```

## 性能考虑

1. **异步日志**: 日志写入是异步的，不会阻塞业务操作
2. **日志级别**: 生产环境建议使用INFO级别，避免DEBUG级别产生过多日志
3. **日志轮转**: 及时轮转和清理日志，避免磁盘空间不足

## 最佳实践

1. **使用合适的日志级别**:
   - DEBUG: 开发调试时使用
   - INFO: 记录正常的业务流程
   - WARNING: 记录潜在问题
   - ERROR: 记录错误但不影响系统运行
   - CRITICAL: 记录严重错误需要立即处理

2. **记录关键信息**:
   - 用户ID
   - 操作类型
   - 操作对象
   - 操作结果
   - 错误原因

3. **避免敏感信息**:
   - 不要记录密码
   - 不要记录完整的信用卡号
   - 不要记录个人隐私信息

4. **使用结构化日志**:
   - 使用统一的格式
   - 包含足够的上下文信息
   - 便于后续分析和查询

5. **定期检查日志**:
   - 监控错误日志
   - 分析访问模式
   - 审计业务操作

## 故障排查

### 日志文件不存在

检查 `logs/` 目录是否存在，系统会自动创建。

### 日志没有输出

1. 检查日志级别配置
2. 检查文件权限
3. 检查磁盘空间

### 日志文件过大

1. 检查日志轮转配置
2. 降低日志级别
3. 增加轮转频率

## 技术支持

如有问题，请查看日志文件或联系系统管理员。
