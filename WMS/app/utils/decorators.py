"""
装饰器模块
提供自动记录操作日志等装饰器功能
"""
import functools
from typing import Optional, Callable, Any
from flask import request, g
from app import db
from app.models.operation_log import OperationLog


def log_operation(
    operation_type: str,
    target_type: str,
    get_target_id: Optional[Callable] = None,
    get_content: Optional[Callable] = None
):
    """
    操作日志装饰器
    自动记录函数执行的操作日志
    
    Args:
        operation_type: 操作类型（CREATE, UPDATE, DELETE, APPROVE等）
        target_type: 操作对象类型（PRODUCT, INBOUND_ORDER等）
        get_target_id: 获取目标ID的函数，接收函数的返回值和参数
        get_content: 获取操作内容的函数，接收函数的返回值和参数
        
    使用示例：
        @log_operation('CREATE', 'PRODUCT', 
                      get_target_id=lambda result, *args, **kwargs: result.id,
                      get_content=lambda result, *args, **kwargs: {'name': result.name})
        def create_product(data, user_id):
            # 创建商品逻辑
            return product
            
    需求：11.1
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            # 执行原函数
            result = func(*args, **kwargs)
            
            # 尝试记录日志（失败不影响业务）
            try:
                # 获取用户ID
                user_id = _get_user_id(*args, **kwargs)
                
                # 获取目标ID
                target_id = None
                if get_target_id:
                    target_id = get_target_id(result, *args, **kwargs)
                elif hasattr(result, 'id'):
                    target_id = result.id
                
                # 获取操作内容
                operation_content = None
                if get_content:
                    operation_content = get_content(result, *args, **kwargs)
                elif hasattr(result, 'to_dict'):
                    operation_content = result.to_dict()
                
                # 获取IP地址
                ip_address = _get_client_ip()
                
                # 创建日志记录
                log = OperationLog(
                    user_id=user_id,
                    operation_type=operation_type,
                    target_type=target_type,
                    target_id=target_id,
                    operation_content=operation_content,
                    ip_address=ip_address
                )
                
                db.session.add(log)
                db.session.commit()
                
            except Exception as e:
                # 日志记录失败不影响业务操作
                # 可以记录到应用日志中
                import logging
                logger = logging.getLogger(__name__)
                logger.error(f"操作日志记录失败: {str(e)}")
                
                # 回滚日志事务，但不影响业务事务
                try:
                    db.session.rollback()
                except:
                    pass
            
            return result
        
        return wrapper
    return decorator


def _get_user_id(*args, **kwargs) -> int:
    """
    从参数中获取用户ID
    
    优先级：
    1. Flask的g对象中的user_id
    2. kwargs中的user_id
    3. args中的user_id（假设是第二个参数）
    4. 默认值0（系统操作）
    """
    # 尝试从Flask的g对象获取
    if hasattr(g, 'user_id'):
        return g.user_id
    
    # 尝试从kwargs获取
    if 'user_id' in kwargs:
        return kwargs['user_id']
    
    # 尝试从args获取（通常是第二个参数）
    if len(args) >= 2 and isinstance(args[1], int):
        return args[1]
    
    # 默认返回0（系统操作）
    return 0


def _get_client_ip() -> Optional[str]:
    """
    获取客户端IP地址
    """
    try:
        if request:
            # 考虑代理情况
            if request.headers.get('X-Forwarded-For'):
                return request.headers.get('X-Forwarded-For').split(',')[0].strip()
            elif request.headers.get('X-Real-IP'):
                return request.headers.get('X-Real-IP')
            else:
                return request.remote_addr
    except:
        pass
    
    return None


def require_transaction(func: Callable) -> Callable:
    """
    事务装饰器
    确保函数在数据库事务中执行
    
    使用示例：
        @require_transaction
        def update_inventory(location_id, product_id, quantity):
            # 更新库存逻辑
            pass
    """
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        try:
            result = func(*args, **kwargs)
            db.session.commit()
            return result
        except Exception as e:
            db.session.rollback()
            raise e
    
    return wrapper


def validate_input(validator_func: Callable) -> Callable:
    """
    输入验证装饰器
    在函数执行前验证输入数据
    
    Args:
        validator_func: 验证函数，接收与被装饰函数相同的参数
        
    使用示例：
        def validate_product_data(data, user_id):
            if not data.get('name'):
                raise ValueError('商品名称不能为空')
        
        @validate_input(validate_product_data)
        def create_product(data, user_id):
            # 创建商品逻辑
            pass
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            # 执行验证
            validator_func(*args, **kwargs)
            # 执行原函数
            return func(*args, **kwargs)
        
        return wrapper
    return decorator


def handle_errors(error_handler: Optional[Callable] = None) -> Callable:
    """
    错误处理装饰器
    统一处理函数执行中的异常
    
    Args:
        error_handler: 自定义错误处理函数，接收异常对象
        
    使用示例：
        @handle_errors()
        def some_function():
            # 函数逻辑
            pass
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                if error_handler:
                    return error_handler(e)
                else:
                    # 默认错误处理
                    import logging
                    logger = logging.getLogger(__name__)
                    logger.error(f"函数 {func.__name__} 执行失败: {str(e)}")
                    raise
        
        return wrapper
    return decorator


def retry_on_failure(max_retries: int = 3, delay: float = 1.0) -> Callable:
    """
    失败重试装饰器
    在函数执行失败时自动重试
    
    Args:
        max_retries: 最大重试次数
        delay: 重试延迟（秒）
        
    使用示例：
        @retry_on_failure(max_retries=3, delay=1.0)
        def unreliable_function():
            # 可能失败的函数逻辑
            pass
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            import time
            import logging
            
            logger = logging.getLogger(__name__)
            last_exception = None
            
            for attempt in range(max_retries):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    last_exception = e
                    if attempt < max_retries - 1:
                        logger.warning(
                            f"函数 {func.__name__} 执行失败 (尝试 {attempt + 1}/{max_retries}): {str(e)}"
                        )
                        time.sleep(delay)
                    else:
                        logger.error(
                            f"函数 {func.__name__} 执行失败，已达到最大重试次数: {str(e)}"
                        )
            
            # 所有重试都失败，抛出最后一个异常
            raise last_exception
        
        return wrapper
    return decorator


def cache_result(ttl: int = 300) -> Callable:
    """
    结果缓存装饰器
    缓存函数的返回结果
    
    Args:
        ttl: 缓存过期时间（秒）
        
    注意：这是一个简单的内存缓存实现，不适用于分布式环境
    
    使用示例：
        @cache_result(ttl=300)
        def expensive_query():
            # 耗时的查询逻辑
            pass
    """
    def decorator(func: Callable) -> Callable:
        cache = {}
        
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            import time
            import hashlib
            import json
            
            # 生成缓存键
            cache_key = hashlib.md5(
                json.dumps({'args': args, 'kwargs': kwargs}, sort_keys=True).encode()
            ).hexdigest()
            
            # 检查缓存
            if cache_key in cache:
                result, timestamp = cache[cache_key]
                if time.time() - timestamp < ttl:
                    return result
            
            # 执行函数并缓存结果
            result = func(*args, **kwargs)
            cache[cache_key] = (result, time.time())
            
            return result
        
        return wrapper
    return decorator
