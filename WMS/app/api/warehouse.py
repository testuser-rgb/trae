"""
仓库管理API
提供仓库CRUD等操作
"""
from flask import request
from flask_restx import Namespace, Resource, fields
from marshmallow import ValidationError

from app.services.master_data_service import MasterDataService
from app.schemas.warehouse_schema import WarehouseSchema, WarehouseUpdateSchema

# 创建命名空间
api = Namespace('warehouses', description='仓库管理相关操作')

# 定义API模型用于Swagger文档
warehouse_model = api.model('Warehouse', {
    'id': fields.Integer(description='仓库ID'),
    'code': fields.String(required=True, description='仓库编码'),
    'name': fields.String(required=True, description='仓库名称'),
    'address': fields.String(description='地址'),
    'manager': fields.String(description='负责人'),
    'contact': fields.String(description='联系方式'),
    'is_active': fields.Boolean(description='是否启用'),
    'created_at': fields.String(description='创建时间'),
    'updated_at': fields.String(description='更新时间'),
    'created_by': fields.Integer(description='创建人ID'),
    'updated_by': fields.Integer(description='更新人ID')
})

warehouse_create_model = api.model('WarehouseCreate', {
    'code': fields.String(required=True, description='仓库编码'),
    'name': fields.String(required=True, description='仓库名称'),
    'address': fields.String(description='地址'),
    'manager': fields.String(description='负责人'),
    'contact': fields.String(description='联系方式'),
    'is_active': fields.Boolean(description='是否启用', default=True)
})

warehouse_update_model = api.model('WarehouseUpdate', {
    'code': fields.String(description='仓库编码'),
    'name': fields.String(description='仓库名称'),
    'address': fields.String(description='地址'),
    'manager': fields.String(description='负责人'),
    'contact': fields.String(description='联系方式'),
    'is_active': fields.Boolean(description='是否启用')
})


def serialize_warehouse(warehouse):
    """序列化仓库对象"""
    return {
        'id': warehouse.id,
        'code': warehouse.code,
        'name': warehouse.name,
        'address': warehouse.address,
        'manager': warehouse.manager,
        'contact': warehouse.contact,
        'is_active': warehouse.is_active,
        'created_at': warehouse.created_at.isoformat() if warehouse.created_at else None,
        'updated_at': warehouse.updated_at.isoformat() if warehouse.updated_at else None,
        'created_by': warehouse.created_by,
        'updated_by': warehouse.updated_by
    }


@api.route('')
class WarehouseList(Resource):
    """仓库列表"""
    
    @api.doc('list_warehouses')
    @api.param('code', '仓库编码（模糊查询）')
    @api.param('name', '仓库名称（模糊查询）')
    @api.param('is_active', '是否启用')
    @api.marshal_list_with(warehouse_model)
    @api.response(200, '查询成功')
    def get(self):
        """查询仓库列表"""
        try:
            # 获取查询参数
            filters = {}
            if request.args.get('code'):
                filters['code'] = request.args.get('code')
            if request.args.get('name'):
                filters['name'] = request.args.get('name')
            if request.args.get('is_active'):
                filters['is_active'] = request.args.get('is_active').lower() == 'true'
            
            # 查询仓库列表
            warehouses = MasterDataService.list_warehouses(filters)
            
            return [serialize_warehouse(w) for w in warehouses], 200
            
        except Exception as e:
            api.abort(500, f'查询仓库列表失败: {str(e)}')
    
    @api.doc('create_warehouse')
    @api.expect(warehouse_create_model)
    @api.marshal_with(warehouse_model, code=201)
    @api.response(201, '创建成功')
    @api.response(400, '请求参数错误')
    @api.response(422, '业务逻辑错误')
    def post(self):
        """创建仓库"""
        try:
            # 获取用户ID
            user_id = request.headers.get('X-User-ID', 1, type=int)
            
            # 验证请求数据
            schema = WarehouseSchema()
            data = schema.load(request.json)
            
            # 调用服务层创建仓库
            warehouse = MasterDataService.create_warehouse(data, user_id)
            
            return serialize_warehouse(warehouse), 201
            
        except ValidationError as e:
            api.abort(400, f'数据验证失败: {e.messages}')
        except ValueError as e:
            api.abort(422, str(e))
        except Exception as e:
            api.abort(500, f'创建仓库失败: {str(e)}')


@api.route('/<int:id>')
@api.param('id', '仓库ID')
class WarehouseDetail(Resource):
    """仓库详情"""
    
    @api.doc('get_warehouse')
    @api.marshal_with(warehouse_model)
    @api.response(200, '查询成功')
    @api.response(404, '仓库不存在')
    def get(self, id):
        """查询仓库详情"""
        warehouse = MasterDataService.get_warehouse(id)
        
        if not warehouse:
            api.abort(404, f'仓库ID {id} 不存在')
        
        return serialize_warehouse(warehouse), 200
    
    @api.doc('update_warehouse')
    @api.expect(warehouse_update_model)
    @api.marshal_with(warehouse_model)
    @api.response(200, '更新成功')
    @api.response(400, '请求参数错误')
    @api.response(404, '仓库不存在')
    @api.response(422, '业务逻辑错误')
    def put(self, id):
        """更新仓库"""
        try:
            # 获取用户ID
            user_id = request.headers.get('X-User-ID', 1, type=int)
            
            # 验证请求数据
            schema = WarehouseUpdateSchema()
            data = schema.load(request.json)
            
            # 调用服务层更新仓库
            warehouse = MasterDataService.update_warehouse(id, data, user_id)
            
            return serialize_warehouse(warehouse), 200
            
        except ValidationError as e:
            api.abort(400, f'数据验证失败: {e.messages}')
        except ValueError as e:
            if '不存在' in str(e):
                api.abort(404, str(e))
            else:
                api.abort(422, str(e))
        except Exception as e:
            api.abort(500, f'更新仓库失败: {str(e)}')
    
    @api.doc('delete_warehouse')
    @api.response(200, '删除成功')
    @api.response(404, '仓库不存在')
    @api.response(422, '业务逻辑错误')
    def delete(self, id):
        """删除仓库"""
        try:
            # 获取用户ID
            user_id = request.headers.get('X-User-ID', 1, type=int)
            
            # 调用服务层删除仓库
            MasterDataService.delete_warehouse(id, user_id)
            
            return {'message': '删除成功'}, 200
            
        except ValueError as e:
            if '不存在' in str(e):
                api.abort(404, str(e))
            else:
                api.abort(422, str(e))
        except Exception as e:
            api.abort(500, f'删除仓库失败: {str(e)}')
