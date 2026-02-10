"""
统一错误处理中间件
"""
from flask import jsonify
from datetime import datetime
from sqlalchemy.exc import IntegrityError, OperationalError
from marshmallow import ValidationError as MarshmallowValidationError
from werkzeug.exceptions import HTTPException
from app.utils.exceptions import WMSException
from app.utils.logging_config import log_error_with_context, log_critical_alert
import logging

logger = logging.getLogger(__name__)


def register_error_handlers(app):
    """注册所有错误处理器"""
    
    @app.errorhandler(WMSException)
    def handle_wms_exception(error):
        """处理自定义WMS异常"""
        logger.warning(f"WMS Exception: {error.error_code} - {error.message}", 
                      extra={'details': error.details})
        return jsonify(error.to_dict()), error.status_code
    
    @app.errorhandler(MarshmallowValidationError)
    def handle_marshmallow_validation_error(error):
        """处理Marshmallow验证错误"""
        logger.warning(f"Validation Error: {error.messages}")
        return jsonify({
            'error': {
                'code': 'VALIDATION_ERROR',
                'message': '数据验证失败',
                'details': error.messages,
                'timestamp': datetime.utcnow().isoformat() + 'Z'
            }
        }), 400
    
    @app.errorhandler(IntegrityError)
    def handle_integrity_error(error):
        """处理数据库完整性错误"""
        logger.error(f"Database Integrity Error: {str(error)}")
        
        # 解析常见的完整性错误
        error_msg = str(error.orig) if hasattr(error, 'orig') else str(error)
        
        if 'Duplicate entry' in error_msg or 'UNIQUE constraint' in error_msg:
            return jsonify({
                'error': {
                    'code': 'DUPLICATE_ENTRY',
                    'message': '数据重复，违反唯一性约束',
                    'details': {'reason': '该记录已存在'},
                    'timestamp': datetime.utcnow().isoformat() + 'Z'
                }
            }), 409
        elif 'foreign key constraint' in error_msg.lower():
            return jsonify({
                'error': {
                    'code': 'FOREIGN_KEY_VIOLATION',
                    'message': '外键约束违反',
                    'details': {'reason': '关联的记录不存在或无法删除'},
                    'timestamp': datetime.utcnow().isoformat() + 'Z'
                }
            }), 422
        else:
            return jsonify({
                'error': {
                    'code': 'DATABASE_ERROR',
                    'message': '数据库操作失败',
                    'details': {'reason': '数据完整性错误'},
                    'timestamp': datetime.utcnow().isoformat() + 'Z'
                }
            }), 500
    
    @app.errorhandler(OperationalError)
    def handle_operational_error(error):
        """处理数据库操作错误"""
        logger.error(f"Database Operational Error: {str(error)}")
        log_critical_alert('数据库连接或操作失败', {'error': str(error)})
        return jsonify({
            'error': {
                'code': 'DATABASE_ERROR',
                'message': '数据库连接或操作失败',
                'details': {'reason': '请稍后重试'},
                'timestamp': datetime.utcnow().isoformat() + 'Z'
            }
        }), 500
    
    @app.errorhandler(HTTPException)
    def handle_http_exception(error):
        """处理HTTP异常"""
        logger.warning(f"HTTP Exception: {error.code} - {error.description}")
        
        error_codes = {
            400: 'BAD_REQUEST',
            401: 'UNAUTHORIZED',
            403: 'FORBIDDEN',
            404: 'NOT_FOUND',
            405: 'METHOD_NOT_ALLOWED',
            500: 'INTERNAL_SERVER_ERROR'
        }
        
        return jsonify({
            'error': {
                'code': error_codes.get(error.code, 'HTTP_ERROR'),
                'message': error.description or error.name,
                'details': {},
                'timestamp': datetime.utcnow().isoformat() + 'Z'
            }
        }), error.code
    
    @app.errorhandler(ValueError)
    def handle_value_error(error):
        """处理值错误"""
        logger.warning(f"Value Error: {str(error)}")
        return jsonify({
            'error': {
                'code': 'INVALID_VALUE',
                'message': '无效的参数值',
                'details': {'reason': str(error)},
                'timestamp': datetime.utcnow().isoformat() + 'Z'
            }
        }), 400
    
    @app.errorhandler(KeyError)
    def handle_key_error(error):
        """处理键错误"""
        logger.warning(f"Key Error: {str(error)}")
        return jsonify({
            'error': {
                'code': 'MISSING_FIELD',
                'message': '缺少必需的字段',
                'details': {'field': str(error)},
                'timestamp': datetime.utcnow().isoformat() + 'Z'
            }
        }), 400
    
    @app.errorhandler(Exception)
    def handle_generic_exception(error):
        """处理所有未捕获的异常"""
        logger.error(f"Unhandled Exception: {type(error).__name__} - {str(error)}", 
                    exc_info=True)
        log_error_with_context(error, {'type': 'unhandled_exception'})
        log_critical_alert(f'未处理的异常: {type(error).__name__}', {'error': str(error)})
        return jsonify({
            'error': {
                'code': 'INTERNAL_SERVER_ERROR',
                'message': '服务器内部错误',
                'details': {'reason': '请联系系统管理员'},
                'timestamp': datetime.utcnow().isoformat() + 'Z'
            }
        }), 500
    
    return app
