"""
操作日志API
提供操作日志查询功能
"""
from flask import request
from flask_restx import Namespace, Resource, fields
from datetime import datetime

from app.services.log_service import LogService

# 创建命名空间
api = Namespace('logs', description='操作日志相关操作')

# 定义API模型用于Swagger文档
operation_log_model = api.model('OperationLog', {
    'id': fields.Integer(description='日志ID'),
    'user_id': fields.Integer(description='操作用户ID'),
    'operation_time': fields.String(description='操作时间'),
    'operation_type': fields.String(description='操作类型（CREATE-创建, UPDATE-更新, DELETE-删除, APPROVE-审核）'),
    'target_type': fields.String(description='操作对象类型（PRODUCT-商品, INBOUND_ORDER-入库单等）'),
    'target_id': fields.Integer(description='操作对象ID'),
    'operation_content': fields.Raw(description='操作内容详情'),
    'ip_address': fields.String(description='IP地址')
})


def serialize_log(log):
    """序列化日志对象"""
    return {
        'id': log.id,
        'user_id': log.user_id,
        'operation_time': log.operation_time.isoformat() if log.operation_time else None,
        'operation_type': log.operation_type,
        'target_type': log.target_type,
        'target_id': log.target_id,
        'operation_content': log.operation_content,
        'ip_address': log.ip_address
    }


@api.route('')
class OperationLogList(Resource):
    """操作日志列表"""
    
    @api.doc('query_logs')
    @api.param('user_id', '操作用户ID', type='integer')
    @api.param('operation_type', '操作类型（CREATE, UPDATE, DELETE, APPROVE）')
    @api.param('target_type', '操作对象类型（PRODUCT, INBOUND_ORDER, OUTBOUND_ORDER等）')
    @api.param('target_id', '操作对象ID', type='integer')
    @api.param('start_time', '开始时间（ISO格式，如：2024-01-01T00:00:00）')
    @api.param('end_time', '结束时间（ISO格式，如：2024-12-31T23:59:59）')
    @api.param('ip_address', 'IP地址')
    @api.marshal_list_with(operation_log_model)
    @api.response(200, '查询成功')
    @api.response(400, '请求参数错误')
    def get(self):
        """查询操作日志（支持筛选）"""
        # 获取查询参数
        filters = {}
        
        # 用户ID
        if request.args.get('user_id'):
            try:
                filters['user_id'] = int(request.args.get('user_id'))
            except ValueError:
                api.abort(400, '用户ID必须是整数')
        
        # 操作类型
        if request.args.get('operation_type'):
            filters['operation_type'] = request.args.get('operation_type')
        
        # 操作对象类型
        if request.args.get('target_type'):
            filters['target_type'] = request.args.get('target_type')
        
        # 操作对象ID
        if request.args.get('target_id'):
            try:
                filters['target_id'] = int(request.args.get('target_id'))
            except ValueError:
                api.abort(400, '操作对象ID必须是整数')
        
        # 开始时间
        if request.args.get('start_time'):
            try:
                filters['start_time'] = datetime.fromisoformat(request.args.get('start_time'))
            except ValueError:
                api.abort(400, '开始时间格式错误，请使用ISO格式（如：2024-01-01T00:00:00）')
        
        # 结束时间
        if request.args.get('end_time'):
            try:
                filters['end_time'] = datetime.fromisoformat(request.args.get('end_time'))
            except ValueError:
                api.abort(400, '结束时间格式错误，请使用ISO格式（如：2024-12-31T23:59:59）')
        
        # IP地址
        if request.args.get('ip_address'):
            filters['ip_address'] = request.args.get('ip_address')
        
        try:
            # 查询日志列表
            logs = LogService.query_logs(filters)
            
            return [serialize_log(log) for log in logs], 200
            
        except Exception as e:
            api.abort(500, f'查询操作日志失败: {str(e)}')
