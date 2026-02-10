"""
入库管理API
"""
from flask import request
from flask_restx import Namespace, Resource, fields
from marshmallow import ValidationError
from app.services.inbound_service import InboundService
from app.schemas.inbound_order_schema import (
    PurchaseInboundOrderSchema,
    ReturnInboundOrderSchema,
    TransferInboundOrderSchema,
    InboundOrderSchema
)
from datetime import datetime

# 创建命名空间
api = Namespace('inbound', description='入库管理相关操作')

# 定义API模型用于Swagger文档
inbound_item_model = api.model('InboundOrderItem', {
    'product_id': fields.Integer(required=True, description='商品ID'),
    'location_id': fields.Integer(required=True, description='库位ID'),
    'quantity': fields.Integer(required=True, description='数量')
})

purchase_inbound_model = api.model('PurchaseInboundOrder', {
    'warehouse_id': fields.Integer(required=True, description='目标仓库ID'),
    'supplier_id': fields.Integer(required=True, description='供应商ID'),
    'remark': fields.String(description='备注'),
    'items': fields.List(fields.Nested(inbound_item_model), required=True, description='入库单明细')
})

return_inbound_model = api.model('ReturnInboundOrder', {
    'warehouse_id': fields.Integer(required=True, description='目标仓库ID'),
    'customer_id': fields.Integer(required=True, description='客户ID'),
    'related_outbound_order_id': fields.Integer(required=True, description='关联出库单ID'),
    'remark': fields.String(description='备注'),
    'items': fields.List(fields.Nested(inbound_item_model), required=True, description='入库单明细')
})

transfer_inbound_model = api.model('TransferInboundOrder', {
    'warehouse_id': fields.Integer(required=True, description='目标仓库ID'),
    'source_warehouse_id': fields.Integer(required=True, description='源仓库ID'),
    'related_outbound_order_id': fields.Integer(required=True, description='关联出库单ID'),
    'remark': fields.String(description='备注'),
    'items': fields.List(fields.Nested(inbound_item_model), required=True, description='入库单明细')
})


def serialize_inbound_order(order):
    """序列化入库单对象"""
    return {
        'id': order.id,
        'order_no': order.order_no,
        'order_type': order.order_type,
        'warehouse_id': order.warehouse_id,
        'supplier_id': order.supplier_id,
        'customer_id': order.customer_id,
        'source_warehouse_id': order.source_warehouse_id,
        'related_outbound_order_id': order.related_outbound_order_id,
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


@api.route('/purchase')
class PurchaseInbound(Resource):
    """采购入库"""
    
    @api.doc('create_purchase_inbound')
    @api.expect(purchase_inbound_model)
    @api.response(201, '创建成功')
    @api.response(400, '请求参数错误')
    @api.response(422, '业务逻辑错误')
    def post(self):
        """创建采购入库单"""
        try:
            # 获取用户ID（实际应用中应从认证token中获取）
            user_id = request.headers.get('X-User-ID', 1, type=int)
            
            # 验证请求数据
            schema = PurchaseInboundOrderSchema()
            data = schema.load(request.json)
            
            # 调用服务层创建入库单
            order = InboundService.create_purchase_inbound(data, user_id)
            
            return serialize_inbound_order(order), 201
            
        except ValidationError as e:
            api.abort(400, f'数据验证失败: {e.messages}')
        except ValueError as e:
            api.abort(422, str(e))
        except Exception as e:
            api.abort(500, f'服务器内部错误: {str(e)}')


@api.route('/return')
class ReturnInbound(Resource):
    """退货入库"""
    
    @api.doc('create_return_inbound')
    @api.expect(return_inbound_model)
    @api.response(201, '创建成功')
    @api.response(400, '请求参数错误')
    @api.response(422, '业务逻辑错误')
    def post(self):
        """创建退货入库单"""
        try:
            # 获取用户ID
            user_id = request.headers.get('X-User-ID', 1, type=int)
            
            # 验证请求数据
            schema = ReturnInboundOrderSchema()
            data = schema.load(request.json)
            
            # 调用服务层创建入库单
            order = InboundService.create_return_inbound(data, user_id)
            
            return serialize_inbound_order(order), 201
            
        except ValidationError as e:
            api.abort(400, f'数据验证失败: {e.messages}')
        except ValueError as e:
            api.abort(422, str(e))
        except Exception as e:
            api.abort(500, f'服务器内部错误: {str(e)}')


@api.route('/transfer')
class TransferInbound(Resource):
    """调拨入库"""
    
    @api.doc('create_transfer_inbound')
    @api.expect(transfer_inbound_model)
    @api.response(201, '创建成功')
    @api.response(400, '请求参数错误')
    @api.response(422, '业务逻辑错误')
    def post(self):
        """创建调拨入库单"""
        try:
            # 获取用户ID
            user_id = request.headers.get('X-User-ID', 1, type=int)
            
            # 验证请求数据
            schema = TransferInboundOrderSchema()
            data = schema.load(request.json)
            
            # 调用服务层创建入库单
            order = InboundService.create_transfer_inbound(data, user_id)
            
            return serialize_inbound_order(order), 201
            
        except ValidationError as e:
            api.abort(400, f'数据验证失败: {e.messages}')
        except ValueError as e:
            api.abort(422, str(e))
        except Exception as e:
            api.abort(500, f'服务器内部错误: {str(e)}')


@api.route('/<int:id>')
@api.param('id', '入库单ID')
class InboundOrderDetail(Resource):
    """入库单详情"""
    
    @api.doc('get_inbound_order')
    @api.response(200, '查询成功')
    @api.response(404, '入库单不存在')
    def get(self, id):
        """查询入库单"""
        order = InboundService.get_inbound_order(id)
        
        if not order:
            api.abort(404, f'入库单ID {id} 不存在')
        
        return serialize_inbound_order(order), 200


@api.route('/<int:id>/approve')
@api.param('id', '入库单ID')
class InboundOrderApprove(Resource):
    """入库单审核"""
    
    @api.doc('approve_inbound_order')
    @api.response(200, '审核成功')
    @api.response(404, '入库单不存在')
    @api.response(422, '业务逻辑错误')
    def put(self, id):
        """审核入库单"""
        try:
            # 获取用户ID
            user_id = request.headers.get('X-User-ID', 1, type=int)
            
            # 调用服务层审核入库单
            order = InboundService.approve_inbound(id, user_id)
            
            return serialize_inbound_order(order), 200
            
        except ValueError as e:
            if '不存在' in str(e):
                api.abort(404, str(e))
            else:
                api.abort(422, str(e))
        except Exception as e:
            api.abort(500, f'服务器内部错误: {str(e)}')


@api.route('/<int:id>/trace')
@api.param('id', '入库单ID')
class InboundOrderTrace(Resource):
    """入库单追溯"""
    
    @api.doc('get_inbound_trace')
    @api.response(200, '查询成功')
    @api.response(404, '入库单不存在')
    def get(self, id):
        """查询入库单追溯信息"""
        trace_info = InboundService.get_inbound_trace(id)
        
        if not trace_info or 'error' in trace_info:
            api.abort(404, f'入库单ID {id} 不存在')
        
        # 序列化追溯信息中的日期时间
        if trace_info.get('created_at'):
            trace_info['created_at'] = trace_info['created_at'].isoformat()
        if trace_info.get('approved_at'):
            trace_info['approved_at'] = trace_info['approved_at'].isoformat()
        
        return trace_info, 200
