"""
库位管理API
提供库位CRUD、禁用等操作
"""
from flask import request
from flask_restx import Namespace, Resource, fields
from marshmallow import ValidationError

from app.services.master_data_service import MasterDataService
from app.schemas.location_schema import LocationSchema, LocationUpdateSchema

# 创建命名空间
api = Namespace('locations', description='库位管理相关操作')

# 定义API模型用于Swagger文档
location_model = api.model('Location', {
    'id': fields.Integer(description='库位ID'),
    'code': fields.String(required=True, description='库位编码'),
    'warehouse_id': fields.Integer(required=True, description='仓库ID'),
    'name': fields.String(required=True, description='库位名称'),
    'location_type': fields.String(description='库位类型'),
    'capacity': fields.Integer(description='容量'),
    'is_active': fields.Boolean(description='是否启用'),
    'created_at': fields.String(description='创建时间'),
    'updated_at': fields.String(description='更新时间'),
    'created_by': fields.Integer(description='创建人ID'),
    'updated_by': fields.Integer(description='更新人ID')
})

location_create_model = api.model('LocationCreate', {
    'code': fields.String(required=True, description='库位编码'),
    'warehouse_id': fields.Integer(required=True, description='仓库ID'),
    'name': fields.String(required=True, description='库位名称'),
    'location_type': fields.String(description='库位类型'),
    'capacity': fields.Integer(description='容量'),
    'is_active': fields.Boolean(description='是否启用', default=True)
})

location_update_model = api.model('LocationUpdate', {
    'code': fields.String(description='库位编码'),
    'warehouse_id': fields.Integer(description='仓库ID'),
    'name': fields.String(description='库位名称'),
    'location_type': fields.String(description='库位类型'),
    'capacity': fields.Integer(description='容量'),
    'is_active': fields.Boolean(description='是否启用')
})


def serialize_location(location):
    """序列化库位对象"""
    return {
        'id': location.id,
        'code': location.code,
        'warehouse_id': location.warehouse_id,
        'name': location.name,
        'location_type': location.location_type,
        'capacity': location.capacity,
        'is_active': location.is_active,
        'created_at': location.created_at.isoformat() if location.created_at else None,
        'updated_at': location.updated_at.isoformat() if location.updated_at else None,
        'created_by': location.created_by,
        'updated_by': location.updated_by
    }


@api.route('')
class LocationList(Resource):
    """库位列表"""
    
    @api.doc('list_locations')
    @api.param('code', '库位编码（模糊查询）')
    @api.param('name', '库位名称（模糊查询）')
    @api.param('warehouse_id', '仓库ID')
    @api.param('location_type', '库位类型')
    @api.param('is_active', '是否启用')
    @api.marshal_list_with(location_model)
    @api.response(200, '查询成功')
    def get(self):
        """查询库位列表"""
        try:
            # 获取查询参数
            filters = {}
            if request.args.get('code'):
                filters['code'] = request.args.get('code')
            if request.args.get('name'):
                filters['name'] = request.args.get('name')
            if request.args.get('warehouse_id'):
                filters['warehouse_id'] = int(request.args.get('warehouse_id'))
            if request.args.get('location_type'):
                filters['location_type'] = request.args.get('location_type')
            if request.args.get('is_active'):
                filters['is_active'] = request.args.get('is_active').lower() == 'true'
            
            # 查询库位列表
            locations = MasterDataService.list_locations(filters)
            
            return [serialize_location(l) for l in locations], 200
            
        except Exception as e:
            api.abort(500, f'查询库位列表失败: {str(e)}')
    
    @api.doc('create_location')
    @api.expect(location_create_model)
    @api.marshal_with(location_model, code=201)
    @api.response(201, '创建成功')
    @api.response(400, '请求参数错误')
    @api.response(422, '业务逻辑错误')
    def post(self):
        """创建库位"""
        try:
            # 获取用户ID
            user_id = request.headers.get('X-User-ID', 1, type=int)
            
            # 验证请求数据
            schema = LocationSchema()
            data = schema.load(request.json)
            
            # 调用服务层创建库位
            location = MasterDataService.create_location(data, user_id)
            
            return serialize_location(location), 201
            
        except ValidationError as e:
            api.abort(400, f'数据验证失败: {e.messages}')
        except ValueError as e:
            api.abort(422, str(e))
        except Exception as e:
            api.abort(500, f'创建库位失败: {str(e)}')


@api.route('/<int:id>')
@api.param('id', '库位ID')
class LocationDetail(Resource):
    """库位详情"""
    
    @api.doc('get_location')
    @api.marshal_with(location_model)
    @api.response(200, '查询成功')
    @api.response(404, '库位不存在')
    def get(self, id):
        """查询库位详情"""
        location = MasterDataService.get_location(id)
        
        if not location:
            api.abort(404, f'库位ID {id} 不存在')
        
        return serialize_location(location), 200
    
    @api.doc('update_location')
    @api.expect(location_update_model)
    @api.marshal_with(location_model)
    @api.response(200, '更新成功')
    @api.response(400, '请求参数错误')
    @api.response(404, '库位不存在')
    @api.response(422, '业务逻辑错误')
    def put(self, id):
        """更新库位"""
        try:
            # 获取用户ID
            user_id = request.headers.get('X-User-ID', 1, type=int)
            
            # 验证请求数据
            schema = LocationUpdateSchema()
            data = schema.load(request.json)
            
            # 调用服务层更新库位
            location = MasterDataService.update_location(id, data, user_id)
            
            return serialize_location(location), 200
            
        except ValidationError as e:
            api.abort(400, f'数据验证失败: {e.messages}')
        except ValueError as e:
            if '不存在' in str(e):
                api.abort(404, str(e))
            else:
                api.abort(422, str(e))
        except Exception as e:
            api.abort(500, f'更新库位失败: {str(e)}')
    
    @api.doc('delete_location')
    @api.response(200, '删除成功')
    @api.response(404, '库位不存在')
    @api.response(422, '业务逻辑错误')
    def delete(self, id):
        """删除库位"""
        try:
            # 获取用户ID
            user_id = request.headers.get('X-User-ID', 1, type=int)
            
            # 调用服务层删除库位
            MasterDataService.delete_location(id, user_id)
            
            return {'message': '删除成功'}, 200
            
        except ValueError as e:
            if '不存在' in str(e):
                api.abort(404, str(e))
            else:
                api.abort(422, str(e))
        except Exception as e:
            api.abort(500, f'删除库位失败: {str(e)}')


@api.route('/<int:id>/disable')
@api.param('id', '库位ID')
class LocationDisable(Resource):
    """库位禁用"""
    
    @api.doc('disable_location')
    @api.marshal_with(location_model)
    @api.response(200, '禁用成功')
    @api.response(404, '库位不存在')
    @api.response(422, '业务逻辑错误')
    def put(self, id):
        """禁用库位"""
        try:
            # 获取用户ID
            user_id = request.headers.get('X-User-ID', 1, type=int)
            
            # 调用服务层禁用库位
            location = MasterDataService.disable_location(id, user_id)
            
            return serialize_location(location), 200
            
        except ValueError as e:
            if '不存在' in str(e):
                api.abort(404, str(e))
            else:
                api.abort(422, str(e))
        except Exception as e:
            api.abort(500, f'禁用库位失败: {str(e)}')
