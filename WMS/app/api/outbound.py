"""
出库管理API
"""
from flask import request
from flask_restx import Namespace, Resource, fields
from marshmallow import ValidationError
from app.services.outbound_service import OutboundService
from app.schemas.outbound_order_schema import (
    SalesOutboundOrderSchema,
    TransferOutboundOrderSchema,
    OutboundOrderSchema
)
from datetime import datetime

# 创建命名空间
api = Namespace('outbound', description='出库管理相关操作')

# 定义API模型用于Swagger文档
outbound_item_model = api.model('OutboundOrderItem', {
    'product_id': fields.Integer(required=True, description='商品ID'),
    'location_id': fields.Integer(required=True, description='库位ID'),
    'quantity': fields.Integer(required=True, description='数量')
})

sales_outbound_model = api.model('SalesOutboundOrder', {
    'warehouse_id': fields.Integer(required=True, description='源仓库ID'),
    'customer_id': fields.Integer(required=True, description='客户ID'),
    'remark': fields.String(description='备注'),
    'items': fields.List(fields.Nested(outbound_item_model), required=True, description='出库单明细')
})

transfer_outbound_model = api.model('TransferOutboundOrder', {
    'warehouse_id': fields.Integer(required=True, description='源仓库ID'),
    'target_warehouse_id': fields.Integer(required=True, description='目标仓库ID'),
    'remark': fields.String(description='备注'),
    'items': fields.List(fields.Nested(outbound_item_model), required=True, description='出库单明细')
})


def serialize_outbound_order(order):
    """序列化出库单对象"""
    return {
        'id': order.id,
        'order_no': order.order_no,
        'order_type': order.order_type,
        'warehouse_id': order.warehouse_id,
        'customer_id': order.customer_id,
        'target_warehouse_id': order.target_warehouse_id,
        'status': order.status,
        'total_quantity': order.total_quantity,
        'remark': order.remark,
        'created_at': order.created_at.isoformat() if order.created_at else None,
        'created_by': order.created_by,
        'approved_at': order.approved_at.isoformat() if order.approved_at else None,
        'approved_by': order.approved_by,
        'items': [
            {
                'id': item.id,
                'product_id': item.product_id,
                'location_id': item.location_id,
                'quantity': item.quantity
            }
            for item in order.items
        ]
    }


@api.route('/sales')
class SalesOutbound(Resource):
    """订单出库"""
    
    @api.doc('create_sales_outbound')
    @api.expect(sales_outbound_model)
    @api.response(201, '创建成功')
    @api.response(400, '请求参数错误')
    @api.response(422, '业务逻辑错误')
    def post(self):
        """创建订单出库单"""
        try:
            # 获取用户ID（实际应用中应从认证token中获取）
            user_id = request.headers.get('X-User-ID', 1, type=int)
            
            # 验证请求数据
            schema = SalesOutboundOrderSchema()
            data = schema.load(request.json)
            
            # 调用服务层创建出库单
            order = OutboundService.create_sales_outbound(data, user_id)
            
            return serialize_outbound_order(order), 201
            
        except ValidationError as e:
            api.abort(400, f'数据验证失败: {e.messages}')
        except ValueError as e:
            api.abort(422, str(e))
        except Exception as e:
            api.abort(500, f'服务器内部错误: {str(e)}')


@api.route('/transfer')
class TransferOutbound(Resource):
    """调拨出库"""
    
    @api.doc('create_transfer_outbound')
    @api.expect(transfer_outbound_model)
    @api.response(201, '创建成功')
    @api.response(400, '请求参数错误')
    @api.response(422, '业务逻辑错误')
    def post(self):
        """创建调拨出库单"""
        try:
            # 获取用户ID
            user_id = request.headers.get('X-User-ID', 1, type=int)
            
            # 验证请求数据
            schema = TransferOutboundOrderSchema()
            data = schema.load(request.json)
            
            # 调用服务层创建出库单
            order = OutboundService.create_transfer_outbound(data, user_id)
            
            return serialize_outbound_order(order), 201
            
        except ValidationError as e:
            api.abort(400, f'数据验证失败: {e.messages}')
        except ValueError as e:
            api.abort(422, str(e))
        except Exception as e:
            api.abort(500, f'服务器内部错误: {str(e)}')


@api.route('/<int:id>')
@api.param('id', '出库单ID')
class OutboundOrderDetail(Resource):
    """出库单详情"""
    
    @api.doc('get_outbound_order')
    @api.response(200, '查询成功')
    @api.response(404, '出库单不存在')
    def get(self, id):
        """查询出库单"""
        order = OutboundService.get_outbound_order(id)
        
        if not order:
            api.abort(404, f'出库单ID {id} 不存在')
        
        return serialize_outbound_order(order), 200


@api.route('/<int:id>/approve')
@api.param('id', '出库单ID')
class OutboundOrderApprove(Resource):
    """出库单审核"""
    
    @api.doc('approve_outbound_order')
    @api.response(200, '审核成功')
    @api.response(404, '出库单不存在')
    @api.response(422, '业务逻辑错误')
    def put(self, id):
        """审核出库单"""
        try:
            # 获取用户ID
            user_id = request.headers.get('X-User-ID', 1, type=int)
            
            # 调用服务层审核出库单
            order = OutboundService.approve_outbound(id, user_id)
            
            return serialize_outbound_order(order), 200
            
        except ValueError as e:
            if '不存在' in str(e):
                api.abort(404, str(e))
            else:
                api.abort(422, str(e))
        except Exception as e:
            api.abort(500, f'服务器内部错误: {str(e)}')


@api.route('/<int:id>/trace')
@api.param('id', '出库单ID')
class OutboundOrderTrace(Resource):
    """出库单追溯"""
    
    @api.doc('get_outbound_trace')
    @api.response(200, '查询成功')
    @api.response(404, '出库单不存在')
    def get(self, id):
        """查询出库单追溯信息"""
        trace_info = OutboundService.get_outbound_trace(id)
        
        if not trace_info or 'error' in trace_info:
            api.abort(404, f'出库单ID {id} 不存在')
        
        # 序列化追溯信息中的日期时间
        if trace_info.get('created_at'):
            trace_info['created_at'] = trace_info['created_at'].isoformat()
        if trace_info.get('approved_at'):
            trace_info['approved_at'] = trace_info['approved_at'].isoformat()
        
        return trace_info, 200
