"""
Flask应用初始化
"""
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_restx import Api
from config import config
import os

# 初始化扩展
db = SQLAlchemy()
migrate = Migrate()


def create_app(config_name=None):
    """应用工厂函数"""
    if config_name is None:
        config_name = os.environ.get('FLASK_ENV', 'development')
    
    app = Flask(__name__)
    app.config.from_object(config[config_name])
    
    # 初始化扩展
    db.init_app(app)
    migrate.init_app(app, db)
    
    # 配置日志系统
    from app.utils.logging_config import setup_logging, RequestLogger, setup_alert_handler
    setup_logging(app)
    RequestLogger(app)
    setup_alert_handler(app)
    
    # 创建必要的目录
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    os.makedirs(app.config['EXPORT_FOLDER'], exist_ok=True)
    os.makedirs('logs', exist_ok=True)
    
    # 初始化API
    api = Api(
        app,
        version='1.0',
        title='仓库管理系统 API',
        description='''
        # WMS系统RESTful API文档
        
        ## 概述
        仓库管理系统（WMS）提供完整的仓库作业管理能力，包括：
        - 入库管理（采购入库、退货入库、调拨入库）
        - 出库管理（订单出库、调拨出库）
        - 库存查询和管理
        - 基础数据管理（商品、仓库、库位、供应商、客户）
        - 操作日志查询
        
        ## 认证
        当前版本使用简单的Header认证：
        - 在请求头中添加 `X-User-ID` 字段，值为用户ID
        
        ## 错误响应格式
        所有错误响应遵循统一格式：
        ```json
        {
          "error": {
            "code": "ERROR_CODE",
            "message": "错误描述",
            "details": {},
            "timestamp": "2024-01-01T12:00:00Z"
          }
        }
        ```
        
        ## 错误代码
        - `VALIDATION_ERROR` (400): 数据验证失败
        - `NOT_FOUND` (404): 资源不存在
        - `CONFLICT` (409): 资源冲突（如编码重复）
        - `BUSINESS_LOGIC_ERROR` (422): 业务逻辑错误
        - `INSUFFICIENT_INVENTORY` (422): 库存不足
        - `DEPENDENCY_EXISTS` (422): 存在依赖关系
        - `DISABLED_LOCATION` (422): 库位已禁用
        - `INTERNAL_SERVER_ERROR` (500): 服务器内部错误
        ''',
        doc='/api/doc',
        authorizations={
            'UserID': {
                'type': 'apiKey',
                'in': 'header',
                'name': 'X-User-ID',
                'description': '用户ID，用于标识操作人员'
            }
        },
        security='UserID'
    )
    
    # 注册API命名空间
    from app.api import inbound, outbound, inventory, product, warehouse, location, supplier, customer, operation_log
    api.add_namespace(inbound.api, path='/api/inbound')
    api.add_namespace(outbound.api, path='/api/outbound')
    api.add_namespace(inventory.api, path='/api/inventory')
    api.add_namespace(product.api, path='/api/products')
    api.add_namespace(warehouse.api, path='/api/warehouses')
    api.add_namespace(location.api, path='/api/locations')
    api.add_namespace(supplier.api, path='/api/suppliers')
    api.add_namespace(customer.api, path='/api/customers')
    api.add_namespace(operation_log.api, path='/api/logs')
    
    # 注册错误处理器
    from app.utils.error_handlers import register_error_handlers
    register_error_handlers(app)
    
    return app
