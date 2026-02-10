"""
自定义异常类
"""
from datetime import datetime


class WMSException(Exception):
    """WMS系统基础异常类"""
    status_code = 500
    error_code = 'INTERNAL_ERROR'
    
    def __init__(self, message, details=None):
        super().__init__(message)
        self.message = message
        self.details = details or {}
        self.timestamp = datetime.utcnow().isoformat() + 'Z'
    
    def to_dict(self):
        """转换为字典格式"""
        return {
            'error': {
                'code': self.error_code,
                'message': self.message,
                'details': self.details,
                'timestamp': self.timestamp
            }
        }


class ValidationError(WMSException):
    """数据验证错误 (400)"""
    status_code = 400
    error_code = 'VALIDATION_ERROR'


class NotFoundError(WMSException):
    """资源不存在错误 (404)"""
    status_code = 404
    error_code = 'NOT_FOUND'


class ConflictError(WMSException):
    """冲突错误 (409)"""
    status_code = 409
    error_code = 'CONFLICT'


class BusinessLogicError(WMSException):
    """业务逻辑错误 (422)"""
    status_code = 422
    error_code = 'BUSINESS_LOGIC_ERROR'


class InsufficientInventoryError(BusinessLogicError):
    """库存不足错误"""
    error_code = 'INSUFFICIENT_INVENTORY'


class DependencyExistsError(BusinessLogicError):
    """依赖关系存在错误"""
    error_code = 'DEPENDENCY_EXISTS'


class DisabledLocationError(BusinessLogicError):
    """禁用库位错误"""
    error_code = 'DISABLED_LOCATION'


class ExceedReturnQuantityError(BusinessLogicError):
    """退货数量超限错误"""
    error_code = 'EXCEED_RETURN_QUANTITY'


class InvalidStatusTransitionError(BusinessLogicError):
    """无效的状态转换错误"""
    error_code = 'INVALID_STATUS_TRANSITION'


class DuplicateCodeError(ConflictError):
    """编码重复错误"""
    error_code = 'DUPLICATE_CODE'


class ConcurrencyError(ConflictError):
    """并发冲突错误"""
    error_code = 'CONCURRENCY_ERROR'
