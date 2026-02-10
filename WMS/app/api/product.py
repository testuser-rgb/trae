"""
商品管理API
提供商品CRUD、批量导入导出等操作
"""
from flask import request, send_file
from flask_restx import Namespace, Resource, fields
from marshmallow import ValidationError
from werkzeug.datastructures import FileStorage
import os

from app.services.master_data_service import MasterDataService
from app.schemas.product_schema import ProductSchema, ProductUpdateSchema

# 创建命名空间
api = Namespace('products', description='商品管理相关操作')

# 定义API模型用于Swagger文档
product_model = api.model('Product', {
    'id': fields.Integer(description='商品ID'),
    'code': fields.String(required=True, description='商品编码'),
    'name': fields.String(required=True, description='商品名称'),
    'specification': fields.String(description='规格'),
    'unit': fields.String(required=True, description='单位'),
    'category': fields.String(description='分类'),
    'description': fields.String(description='描述'),
    'is_active': fields.Boolean(description='是否启用'),
    'created_at': fields.String(description='创建时间'),
    'updated_at': fields.String(description='更新时间'),
    'created_by': fields.Integer(description='创建人ID'),
    'updated_by': fields.Integer(description='更新人ID')
})

product_create_model = api.model('ProductCreate', {
    'code': fields.String(required=True, description='商品编码'),
    'name': fields.String(required=True, description='商品名称'),
    'specification': fields.String(description='规格'),
    'unit': fields.String(required=True, description='单位'),
    'category': fields.String(description='分类'),
    'description': fields.String(description='描述'),
    'is_active': fields.Boolean(description='是否启用', default=True)
})

product_update_model = api.model('ProductUpdate', {
    'code': fields.String(description='商品编码'),
    'name': fields.String(description='商品名称'),
    'specification': fields.String(description='规格'),
    'unit': fields.String(description='单位'),
    'category': fields.String(description='分类'),
    'description': fields.String(description='描述'),
    'is_active': fields.Boolean(description='是否启用')
})

# 文件上传解析器
upload_parser = api.parser()
upload_parser.add_argument('file', location='files', type=FileStorage, required=True, help='Excel文件')


def serialize_product(product):
    """序列化商品对象"""
    return {
        'id': product.id,
        'code': product.code,
        'name': product.name,
        'specification': product.specification,
        'unit': product.unit,
        'category': product.category,
        'description': product.description,
        'is_active': product.is_active,
        'created_at': product.created_at.isoformat() if product.created_at else None,
        'updated_at': product.updated_at.isoformat() if product.updated_at else None,
        'created_by': product.created_by,
        'updated_by': product.updated_by
    }


@api.route('')
class ProductList(Resource):
    """商品列表"""
    
    @api.doc('list_products')
    @api.param('code', '商品编码（模糊查询）')
    @api.param('name', '商品名称（模糊查询）')
    @api.param('category', '分类')
    @api.param('is_active', '是否启用')
    @api.marshal_list_with(product_model)
    @api.response(200, '查询成功')
    def get(self):
        """查询商品列表"""
        try:
            # 获取查询参数
            filters = {}
            if request.args.get('code'):
                filters['code'] = request.args.get('code')
            if request.args.get('name'):
                filters['name'] = request.args.get('name')
            if request.args.get('category'):
                filters['category'] = request.args.get('category')
            if request.args.get('is_active'):
                filters['is_active'] = request.args.get('is_active').lower() == 'true'
            
            # 查询商品列表
            products = MasterDataService.list_products(filters)
            
            return [serialize_product(p) for p in products], 200
            
        except Exception as e:
            api.abort(500, f'查询商品列表失败: {str(e)}')
    
    @api.doc('create_product')
    @api.expect(product_create_model)
    @api.marshal_with(product_model, code=201)
    @api.response(201, '创建成功')
    @api.response(400, '请求参数错误')
    @api.response(422, '业务逻辑错误')
    def post(self):
        """创建商品"""
        try:
            # 获取用户ID（实际应用中应从认证token中获取）
            user_id = request.headers.get('X-User-ID', 1, type=int)
            
            # 验证请求数据
            schema = ProductSchema()
            data = schema.load(request.json)
            
            # 调用服务层创建商品
            product = MasterDataService.create_product(data, user_id)
            
            return serialize_product(product), 201
            
        except ValidationError as e:
            api.abort(400, f'数据验证失败: {e.messages}')
        except ValueError as e:
            api.abort(422, str(e))
        except Exception as e:
            api.abort(500, f'创建商品失败: {str(e)}')


@api.route('/<int:id>')
@api.param('id', '商品ID')
class ProductDetail(Resource):
    """商品详情"""
    
    @api.doc('get_product')
    @api.marshal_with(product_model)
    @api.response(200, '查询成功')
    @api.response(404, '商品不存在')
    def get(self, id):
        """查询商品详情"""
        product = MasterDataService.get_product(id)
        
        if not product:
            api.abort(404, f'商品ID {id} 不存在')
        
        return serialize_product(product), 200
    
    @api.doc('update_product')
    @api.expect(product_update_model)
    @api.marshal_with(product_model)
    @api.response(200, '更新成功')
    @api.response(400, '请求参数错误')
    @api.response(404, '商品不存在')
    @api.response(422, '业务逻辑错误')
    def put(self, id):
        """更新商品"""
        try:
            # 获取用户ID
            user_id = request.headers.get('X-User-ID', 1, type=int)
            
            # 验证请求数据
            schema = ProductUpdateSchema()
            data = schema.load(request.json)
            
            # 调用服务层更新商品
            product = MasterDataService.update_product(id, data, user_id)
            
            return serialize_product(product), 200
            
        except ValidationError as e:
            api.abort(400, f'数据验证失败: {e.messages}')
        except ValueError as e:
            if '不存在' in str(e):
                api.abort(404, str(e))
            else:
                api.abort(422, str(e))
        except Exception as e:
            api.abort(500, f'更新商品失败: {str(e)}')
    
    @api.doc('delete_product')
    @api.response(200, '删除成功')
    @api.response(404, '商品不存在')
    @api.response(422, '业务逻辑错误')
    def delete(self, id):
        """删除商品"""
        try:
            # 获取用户ID
            user_id = request.headers.get('X-User-ID', 1, type=int)
            
            # 调用服务层删除商品
            MasterDataService.delete_product(id, user_id)
            
            return {'message': '删除成功'}, 200
            
        except ValueError as e:
            if '不存在' in str(e):
                api.abort(404, str(e))
            else:
                api.abort(422, str(e))
        except Exception as e:
            api.abort(500, f'删除商品失败: {str(e)}')


@api.route('/import')
class ProductImport(Resource):
    """商品批量导入"""
    
    @api.doc('import_products')
    @api.expect(upload_parser)
    @api.response(200, '导入成功')
    @api.response(400, '文件格式错误')
    @api.response(422, '数据验证失败')
    def post(self):
        """批量导入商品"""
        try:
            # 获取用户ID
            user_id = request.headers.get('X-User-ID', 1, type=int)
            
            # 检查文件是否存在
            if 'file' not in request.files:
                api.abort(400, '未上传文件')
            
            file = request.files['file']
            
            # 检查文件名
            if file.filename == '':
                api.abort(400, '文件名为空')
            
            # 检查文件扩展名
            if not file.filename.endswith(('.xlsx', '.xls')):
                api.abort(400, '文件格式错误，仅支持Excel文件')
            
            # 保存上传的文件
            upload_folder = 'uploads'
            os.makedirs(upload_folder, exist_ok=True)
            file_path = os.path.join(upload_folder, file.filename)
            file.save(file_path)
            
            try:
                # 调用服务层导入商品
                result = MasterDataService.import_products(file_path, user_id)
                
                return {
                    'message': '导入完成',
                    'success_count': result['success_count'],
                    'failed_count': result['failed_count'],
                    'total_count': result['total_count'],
                    'errors': result['errors']
                }, 200
                
            finally:
                # 删除临时文件
                if os.path.exists(file_path):
                    os.remove(file_path)
            
        except ValueError as e:
            api.abort(422, str(e))
        except Exception as e:
            api.abort(500, f'导入商品失败: {str(e)}')


@api.route('/export')
class ProductExport(Resource):
    """商品数据导出"""
    
    @api.doc('export_products')
    @api.param('code', '商品编码（模糊查询）')
    @api.param('name', '商品名称（模糊查询）')
    @api.param('category', '分类')
    @api.param('is_active', '是否启用')
    @api.response(200, '导出成功')
    @api.response(422, '业务逻辑错误')
    def get(self):
        """导出商品数据"""
        try:
            # 获取查询参数
            filters = {}
            if request.args.get('code'):
                filters['code'] = request.args.get('code')
            if request.args.get('name'):
                filters['name'] = request.args.get('name')
            if request.args.get('category'):
                filters['category'] = request.args.get('category')
            if request.args.get('is_active'):
                filters['is_active'] = request.args.get('is_active').lower() == 'true'
            
            # 调用服务层导出商品
            file_path = MasterDataService.export_products(filters)
            
            # 返回文件
            return send_file(
                file_path,
                as_attachment=True,
                download_name=os.path.basename(file_path),
                mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
            )
            
        except ValueError as e:
            api.abort(422, str(e))
        except Exception as e:
            api.abort(500, f'导出商品失败: {str(e)}')
