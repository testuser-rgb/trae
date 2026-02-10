"""
API模型定义
用于Swagger文档生成的通用模型
"""
from flask_restx import fields


def create_error_model(api):
    """创建错误响应模型"""
    return api.model('Error', {
        'error': fields.Nested(api.model('ErrorDetail', {
            'code': fields.String(description='错误代码'),
            'message': fields.String(description='错误描述'),
            'details': fields.Raw(description='错误详情'),
            'timestamp': fields.String(description='错误时间戳')
        }))
    })


def create_success_message_model(api):
    """创建成功消息模型"""
    return api.model('SuccessMessage', {
        'message': fields.String(description='成功消息')
    })


def create_pagination_model(api):
    """创建分页模型"""
    return api.model('Pagination', {
        'page': fields.Integer(description='当前页码'),
        'per_page': fields.Integer(description='每页数量'),
        'total': fields.Integer(description='总记录数'),
        'pages': fields.Integer(description='总页数')
    })


def create_import_result_model(api):
    """创建导入结果模型"""
    return api.model('ImportResult', {
        'message': fields.String(description='导入消息'),
        'success_count': fields.Integer(description='成功导入数量'),
        'failed_count': fields.Integer(description='失败数量'),
        'total_count': fields.Integer(description='总记录数'),
        'errors': fields.List(fields.Raw, description='错误详情列表')
    })


# 通用响应文档
common_responses = {
    400: 'Bad Request - 请求参数错误',
    401: 'Unauthorized - 未授权',
    404: 'Not Found - 资源不存在',
    409: 'Conflict - 资源冲突',
    422: 'Unprocessable Entity - 业务逻辑错误',
    500: 'Internal Server Error - 服务器内部错误'
}


def add_common_responses(resource_method):
    """为资源方法添加通用响应文档的装饰器"""
    for code, description in common_responses.items():
        resource_method = resource_method.doc(responses={code: description})
    return resource_method
