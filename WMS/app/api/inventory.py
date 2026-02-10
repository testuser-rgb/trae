"""
库存查询API
提供库存查询相关的RESTful接口
"""
from flask import request
from flask_restx import Namespace, Resource, fields
from app.services.inventory_service import InventoryService

# 创建命名空间
api = Namespace('inventory', description='库存查询相关操作')

# 定义响应模型
inventory_model = api.model('Inventory', {
    'id': fields.Integer(description='库存ID'),
    'product_id': fields.Integer(description='商品ID'),
    'product_code': fields.String(description='商品编码'),
    'product_name': fields.String(description='商品名称'),
    'location_id': fields.Integer(description='库位ID'),
    'location_code': fields.String(description='库位编码'),
    'location_name': fields.String(description='库位名称'),
    'warehouse_id': fields.Integer(description='仓库ID'),
    'warehouse_code': fields.String(description='仓库编码'),
    'warehouse_name': fields.String(description='仓库名称'),
    'quantity': fields.Integer(description='库存数量'),
    'last_updated': fields.String(description='最后更新时间')
})


@api.route('/product/<int:product_id>')
@api.param('product_id', '商品ID')
class InventoryByProduct(Resource):
    """按商品查询库存"""
    
    @api.doc('get_inventory_by_product')
    @api.marshal_list_with(inventory_model)
    @api.response(200, '查询成功')
    @api.response(400, '参数错误')
    @api.response(404, '商品不存在')
    def get(self, product_id):
        """
        按商品查询库存
        返回该商品在所有库位的库存分布
        """
        try:
            inventories = InventoryService.get_inventory_by_product(product_id)
            return inventories, 200
        except ValueError as e:
            api.abort(404, str(e))
        except Exception as e:
            api.abort(500, f"查询库存失败: {str(e)}")


@api.route('/warehouse/<int:warehouse_id>')
@api.param('warehouse_id', '仓库ID')
class InventoryByWarehouse(Resource):
    """按仓库查询库存"""
    
    @api.doc('get_inventory_by_warehouse')
    @api.marshal_list_with(inventory_model)
    @api.response(200, '查询成功')
    @api.response(400, '参数错误')
    @api.response(404, '仓库不存在')
    def get(self, warehouse_id):
        """
        按仓库查询库存
        返回该仓库所有商品的库存汇总
        """
        try:
            inventories = InventoryService.get_inventory_by_warehouse(warehouse_id)
            return inventories, 200
        except ValueError as e:
            api.abort(404, str(e))
        except Exception as e:
            api.abort(500, f"查询库存失败: {str(e)}")


@api.route('/location/<int:location_id>')
@api.param('location_id', '库位ID')
class InventoryByLocation(Resource):
    """按库位查询库存"""
    
    @api.doc('get_inventory_by_location')
    @api.marshal_list_with(inventory_model)
    @api.response(200, '查询成功')
    @api.response(400, '参数错误')
    @api.response(404, '库位不存在')
    def get(self, location_id):
        """
        按库位查询库存
        返回该库位存储的所有商品及数量
        """
        try:
            inventories = InventoryService.get_inventory_by_location(location_id)
            return inventories, 200
        except ValueError as e:
            api.abort(404, str(e))
        except Exception as e:
            api.abort(500, f"查询库存失败: {str(e)}")
