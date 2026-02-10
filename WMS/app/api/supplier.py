"""
供应商管理API
提供供应商CRUD、批量导入导出等操作
"""
from flask import request, send_file
from flask_restx import Namespace, Resource, fields
from marshmallow import ValidationError
from werkzeug.datastructures import FileStorage
import os

from app.services.master_data_service import MasterDataService
from app.schemas.supplier_schema import SupplierSchema, SupplierUpdateSchema

# 创建命名空间
api = Namespace('suppliers', description='供应商管理相关操作')

# 定义API模型用于Swagger文档
supplier_model = api.model('Supplier', {
    'id': fields.Integer(description='供应商ID'),
    'code': fields.String(required=True, description='供应商编码'),
    'name': fields.String(required=True, description='供应商名称'),
    'contact_person': fields.String(description='联系人'),
    'contact_phone': fields.String(description='联系电话'),
    'contact_email': fields.String(description='联系邮箱'),
    'address': fields.String(description='地址'),
    'is_active': fields.Boolean(description='是否启用'),
    'created_at': fields.String(description='创建时间'),
    'updated_at': fields.String(description='更新时间'),
    'created_by': fields.Integer(description='创建人ID'),
    'updated_by': fields.Integer(description='更新人ID')
})

supplier_create_model = api.model('SupplierCreate', {
    'code': fields.String(required=True, description='供应商编码'),
    'name': fields.String(required=True, description='供应商名称'),
    'contact_person': fields.String(description='联系人'),
    'contact_phone': fields.String(description='联系电话'),
    'contact_email': fields.String(description='联系邮箱'),
    'address': fields.String(description='地址'),
    'is_active': fields.Boolean(description='是否启用', default=True)
})

supplier_update_model = api.model('SupplierUpdate', {
    'code': fields.String(description='供应商编码'),
    'name': fields.String(description='供应商名称'),
    'contact_person': fields.String(description='联系人'),
    'contact_phone': fields.String(description='联系电话'),
    'contact_email': fields.String(description='联系邮箱'),
    'address': fields.String(description='地址'),
    'is_active': fields.Boolean(description='是否启用')
})

# 文件上传解析器
upload_parser = api.parser()
upload_parser.add_argument('file', location='files', type=FileStorage, required=True, help='Excel文件')


def serialize_supplier(supplier):
    """序列化供应商对象"""
    return {
        'id': supplier.id,
        'code': supplier.code,
        'name': supplier.name,
        'contact_person': supplier.contact_person,
        'contact_phone': supplier.contact_phone,
        'contact_email': supplier.contact_email,
        'address': supplier.address,
        'is_active': supplier.is_active,
        'created_at': supplier.created_at.isoformat() if supplier.created_at else None,
        'updated_at': supplier.updated_at.isoformat() if supplier.updated_at else None,
        'created_by': supplier.created_by,
        'updated_by': supplier.updated_by
    }


@api.route('')
class SupplierList(Resource):
    """供应商列表"""
    
    @api.doc('list_suppliers')
    @api.param('code', '供应商编码（模糊查询）')
    @api.param('name', '供应商名称（模糊查询）')
    @api.param('is_active', '是否启用')
    @api.marshal_list_with(supplier_model)
    @api.response(200, '查询成功')
    def get(self):
        """查询供应商列表"""
        try:
            # 获取查询参数
            filters = {}
            if request.args.get('code'):
                filters['code'] = request.args.get('code')
            if request.args.get('name'):
                filters['name'] = request.args.get('name')
            if request.args.get('is_active'):
                filters['is_active'] = request.args.get('is_active').lower() == 'true'
            
            # 查询供应商列表
            suppliers = MasterDataService.list_suppliers(filters)
            
            return [serialize_supplier(s) for s in suppliers], 200
            
        except Exception as e:
            api.abort(500, f'查询供应商列表失败: {str(e)}')
    
    @api.doc('create_supplier')
    @api.expect(supplier_create_model)
    @api.marshal_with(supplier_model, code=201)
    @api.response(201, '创建成功')
    @api.response(400, '请求参数错误')
    @api.response(422, '业务逻辑错误')
    def post(self):
        """创建供应商"""
        try:
            # 获取用户ID
            user_id = request.headers.get('X-User-ID', 1, type=int)
            
            # 验证请求数据
            schema = SupplierSchema()
            data = schema.load(request.json)
            
            # 调用服务层创建供应商
            supplier = MasterDataService.create_supplier(data, user_id)
            
            return serialize_supplier(supplier), 201
            
        except ValidationError as e:
            api.abort(400, f'数据验证失败: {e.messages}')
        except ValueError as e:
            api.abort(422, str(e))
        except Exception as e:
            api.abort(500, f'创建供应商失败: {str(e)}')


@api.route('/<int:id>')
@api.param('id', '供应商ID')
class SupplierDetail(Resource):
    """供应商详情"""
    
    @api.doc('get_supplier')
    @api.marshal_with(supplier_model)
    @api.response(200, '查询成功')
    @api.response(404, '供应商不存在')
    def get(self, id):
        """查询供应商详情"""
        supplier = MasterDataService.get_supplier(id)
        
        if not supplier:
            api.abort(404, f'供应商ID {id} 不存在')
        
        return serialize_supplier(supplier), 200
    
    @api.doc('update_supplier')
    @api.expect(supplier_update_model)
    @api.marshal_with(supplier_model)
    @api.response(200, '更新成功')
    @api.response(400, '请求参数错误')
    @api.response(404, '供应商不存在')
    @api.response(422, '业务逻辑错误')
    def put(self, id):
        """更新供应商"""
        try:
            # 获取用户ID
            user_id = request.headers.get('X-User-ID', 1, type=int)
            
            # 验证请求数据
            schema = SupplierUpdateSchema()
            data = schema.load(request.json)
            
            # 调用服务层更新供应商
            supplier = MasterDataService.update_supplier(id, data, user_id)
            
            return serialize_supplier(supplier), 200
            
        except ValidationError as e:
            api.abort(400, f'数据验证失败: {e.messages}')
        except ValueError as e:
            if '不存在' in str(e):
                api.abort(404, str(e))
            else:
                api.abort(422, str(e))
        except Exception as e:
            api.abort(500, f'更新供应商失败: {str(e)}')
    
    @api.doc('delete_supplier')
    @api.response(200, '删除成功')
    @api.response(404, '供应商不存在')
    @api.response(422, '业务逻辑错误')
    def delete(self, id):
        """删除供应商"""
        try:
            # 获取用户ID
            user_id = request.headers.get('X-User-ID', 1, type=int)
            
            # 调用服务层删除供应商
            MasterDataService.delete_supplier(id, user_id)
            
            return {'message': '删除成功'}, 200
            
        except ValueError as e:
            if '不存在' in str(e):
                api.abort(404, str(e))
            else:
                api.abort(422, str(e))
        except Exception as e:
            api.abort(500, f'删除供应商失败: {str(e)}')


@api.route('/import')
class SupplierImport(Resource):
    """供应商批量导入"""
    
    @api.doc('import_suppliers')
    @api.expect(upload_parser)
    @api.response(200, '导入成功')
    @api.response(400, '文件格式错误')
    @api.response(422, '数据验证失败')
    def post(self):
        """批量导入供应商"""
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
                # 调用服务层导入供应商
                result = MasterDataService.import_suppliers(file_path, user_id)
                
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
            api.abort(500, f'导入供应商失败: {str(e)}')


@api.route('/export')
class SupplierExport(Resource):
    """供应商数据导出"""
    
    @api.doc('export_suppliers')
    @api.param('code', '供应商编码（模糊查询）')
    @api.param('name', '供应商名称（模糊查询）')
    @api.param('is_active', '是否启用')
    @api.response(200, '导出成功')
    @api.response(422, '业务逻辑错误')
    def get(self):
        """导出供应商数据"""
        try:
            # 获取查询参数
            filters = {}
            if request.args.get('code'):
                filters['code'] = request.args.get('code')
            if request.args.get('name'):
                filters['name'] = request.args.get('name')
            if request.args.get('is_active'):
                filters['is_active'] = request.args.get('is_active').lower() == 'true'
            
            # 调用服务层导出供应商
            file_path = MasterDataService.export_suppliers(filters)
            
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
            api.abort(500, f'导出供应商失败: {str(e)}')
