"""
日志配置模块
配置应用日志、错误日志和告警
"""
import logging
import os
from logging.handlers import RotatingFileHandler, TimedRotatingFileHandler
from datetime import datetime


def setup_logging(app):
    """
    配置应用日志系统
    
    Args:
        app: Flask应用实例
    """
    # 创建日志目录
    log_dir = 'logs'
    os.makedirs(log_dir, exist_ok=True)
    
    # 获取日志级别
    log_level_str = app.config.get('LOG_LEVEL', 'INFO')
    log_level = getattr(logging, log_level_str.upper(), logging.INFO)
    
    # 设置根日志记录器
    root_logger = logging.getLogger()
    root_logger.setLevel(log_level)
    
    # 清除现有的处理器
    root_logger.handlers.clear()
    
    # 创建日志格式
    detailed_formatter = logging.Formatter(
        '[%(asctime)s] %(levelname)s in %(module)s (%(funcName)s:%(lineno)d): %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    simple_formatter = logging.Formatter(
        '[%(asctime)s] %(levelname)s: %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    # 1. 控制台处理器 - 输出到终端
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(simple_formatter)
    root_logger.addHandler(console_handler)
    
    # 2. 应用日志文件处理器 - 记录所有日志
    app_log_file = os.path.join(log_dir, 'wms.log')
    app_file_handler = RotatingFileHandler(
        app_log_file,
        maxBytes=10 * 1024 * 1024,  # 10MB
        backupCount=10,
        encoding='utf-8'
    )
    app_file_handler.setLevel(log_level)
    app_file_handler.setFormatter(detailed_formatter)
    root_logger.addHandler(app_file_handler)
    
    # 3. 错误日志文件处理器 - 只记录ERROR及以上级别
    error_log_file = os.path.join(log_dir, 'error.log')
    error_file_handler = RotatingFileHandler(
        error_log_file,
        maxBytes=10 * 1024 * 1024,  # 10MB
        backupCount=10,
        encoding='utf-8'
    )
    error_file_handler.setLevel(logging.ERROR)
    error_file_handler.setFormatter(detailed_formatter)
    root_logger.addHandler(error_file_handler)
    
    # 4. 访问日志文件处理器 - 记录API访问
    access_log_file = os.path.join(log_dir, 'access.log')
    access_file_handler = TimedRotatingFileHandler(
        access_log_file,
        when='midnight',
        interval=1,
        backupCount=30,
        encoding='utf-8'
    )
    access_file_handler.setLevel(logging.INFO)
    access_file_handler.setFormatter(logging.Formatter(
        '[%(asctime)s] %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    ))
    
    # 创建访问日志记录器
    access_logger = logging.getLogger('access')
    access_logger.setLevel(logging.INFO)
    access_logger.addHandler(access_file_handler)
    access_logger.propagate = False  # 不传播到根日志记录器
    
    # 5. 业务日志文件处理器 - 记录业务操作
    business_log_file = os.path.join(log_dir, 'business.log')
    business_file_handler = TimedRotatingFileHandler(
        business_log_file,
        when='midnight',
        interval=1,
        backupCount=90,  # 保留90天
        encoding='utf-8'
    )
    business_file_handler.setLevel(logging.INFO)
    business_file_handler.setFormatter(detailed_formatter)
    
    # 创建业务日志记录器
    business_logger = logging.getLogger('business')
    business_logger.setLevel(logging.INFO)
    business_logger.addHandler(business_file_handler)
    business_logger.propagate = False
    
    # 配置第三方库的日志级别
    logging.getLogger('werkzeug').setLevel(logging.WARNING)
    logging.getLogger('sqlalchemy.engine').setLevel(logging.WARNING)
    
    # 在开发环境中，SQLAlchemy日志级别可以更详细
    if app.config.get('DEBUG'):
        logging.getLogger('sqlalchemy.engine').setLevel(logging.INFO)
    
    # 记录启动信息
    app.logger.info('=' * 80)
    app.logger.info(f'WMS系统启动 - 环境: {app.config.get("ENV", "unknown")}')
    app.logger.info(f'日志级别: {log_level_str}')
    app.logger.info(f'日志目录: {os.path.abspath(log_dir)}')
    app.logger.info('=' * 80)
    
    return app


def log_request_info(request):
    """
    记录请求信息到访问日志
    
    Args:
        request: Flask请求对象
    """
    access_logger = logging.getLogger('access')
    access_logger.info(
        f'{request.remote_addr} - {request.method} {request.path} - '
        f'User-Agent: {request.headers.get("User-Agent", "Unknown")}'
    )


def log_response_info(request, response):
    """
    记录响应信息到访问日志
    
    Args:
        request: Flask请求对象
        response: Flask响应对象
    """
    access_logger = logging.getLogger('access')
    access_logger.info(
        f'{request.remote_addr} - {request.method} {request.path} - '
        f'Status: {response.status_code} - '
        f'Size: {response.content_length or 0} bytes'
    )


def log_business_operation(operation_type, user_id, target_type, target_id, details=None):
    """
    记录业务操作到业务日志
    
    Args:
        operation_type: 操作类型（CREATE, UPDATE, DELETE, APPROVE等）
        user_id: 用户ID
        target_type: 目标类型（PRODUCT, INBOUND_ORDER等）
        target_id: 目标ID
        details: 操作详情（可选）
    """
    business_logger = logging.getLogger('business')
    message = f'User {user_id} - {operation_type} {target_type} {target_id}'
    if details:
        message += f' - Details: {details}'
    business_logger.info(message)


def log_error_with_context(error, context=None):
    """
    记录错误及上下文信息
    
    Args:
        error: 错误对象
        context: 上下文信息（可选）
    """
    logger = logging.getLogger(__name__)
    error_msg = f'Error: {type(error).__name__} - {str(error)}'
    if context:
        error_msg += f' - Context: {context}'
    logger.error(error_msg, exc_info=True)


class RequestLogger:
    """请求日志中间件"""
    
    def __init__(self, app=None):
        self.app = app
        if app is not None:
            self.init_app(app)
    
    def init_app(self, app):
        """初始化应用"""
        app.before_request(self.before_request)
        app.after_request(self.after_request)
    
    @staticmethod
    def before_request():
        """请求前记录"""
        from flask import request, g
        g.start_time = datetime.utcnow()
        log_request_info(request)
    
    @staticmethod
    def after_request(response):
        """请求后记录"""
        from flask import request, g
        
        # 计算请求处理时间
        if hasattr(g, 'start_time'):
            duration = (datetime.utcnow() - g.start_time).total_seconds()
            response.headers['X-Request-Duration'] = str(duration)
        
        log_response_info(request, response)
        return response


def setup_alert_handler(app):
    """
    配置告警处理器
    在生产环境中，可以配置邮件、短信或其他告警方式
    
    Args:
        app: Flask应用实例
    """
    # 创建告警日志文件
    alert_log_file = os.path.join('logs', 'alert.log')
    alert_file_handler = RotatingFileHandler(
        alert_log_file,
        maxBytes=10 * 1024 * 1024,  # 10MB
        backupCount=5,
        encoding='utf-8'
    )
    alert_file_handler.setLevel(logging.CRITICAL)
    alert_file_handler.setFormatter(logging.Formatter(
        '[%(asctime)s] ALERT: %(message)s\n%(pathname)s:%(lineno)d\n%(exc_info)s\n',
        datefmt='%Y-%m-%d %H:%M:%S'
    ))
    
    # 创建告警日志记录器
    alert_logger = logging.getLogger('alert')
    alert_logger.setLevel(logging.CRITICAL)
    alert_logger.addHandler(alert_file_handler)
    alert_logger.propagate = False
    
    # 在生产环境中，可以添加邮件处理器
    if not app.config.get('DEBUG'):
        # TODO: 配置邮件告警
        # from logging.handlers import SMTPHandler
        # mail_handler = SMTPHandler(...)
        # alert_logger.addHandler(mail_handler)
        pass
    
    app.logger.info('告警处理器配置完成')


def log_critical_alert(message, context=None):
    """
    记录严重告警
    
    Args:
        message: 告警消息
        context: 上下文信息（可选）
    """
    alert_logger = logging.getLogger('alert')
    alert_msg = message
    if context:
        alert_msg += f'\nContext: {context}'
    alert_logger.critical(alert_msg)
