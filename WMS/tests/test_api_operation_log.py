"""
操作日志API单元测试
"""
import pytest
from datetime import datetime, timedelta
from app import create_app, db
from app.models.operation_log import OperationLog


@pytest.fixture
def app():
    """创建测试应用"""
    app = create_app('testing')
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    """创建测试客户端"""
    return app.test_client()


@pytest.fixture
def setup_logs(app):
    """设置测试日志数据"""
    with app.app_context():
        # 创建不同类型的操作日志
        now = datetime.utcnow()
        
        log1 = OperationLog(
            user_id=1,
            operation_time=now - timedelta(hours=2),
            operation_type='CREATE',
            target_type='PRODUCT',
            target_id=101,
            operation_content={'name': '商品A', 'code': 'P001'},
            ip_address='192.168.1.100'
        )
        
        log2 = OperationLog(
            user_id=1,
            operation_time=now - timedelta(hours=1),
            operation_type='UPDATE',
            target_type='PRODUCT',
            target_id=101,
            operation_content={'name': '商品A更新', 'code': 'P001'},
            ip_address='192.168.1.100'
        )
        
        log3 = OperationLog(
            user_id=2,
            operation_time=now - timedelta(minutes=30),
            operation_type='APPROVE',
            target_type='INBOUND_ORDER',
            target_id=201,
            operation_content={'order_no': 'IN20240101001'},
            ip_address='192.168.1.101'
        )
        
        log4 = OperationLog(
            user_id=2,
            operation_time=now - timedelta(minutes=15),
            operation_type='APPROVE',
            target_type='OUTBOUND_ORDER',
            target_id=301,
            operation_content={'order_no': 'OUT20240101001'},
            ip_address='192.168.1.101'
        )
        
        log5 = OperationLog(
            user_id=3,
            operation_time=now - timedelta(minutes=5),
            operation_type='DELETE',
            target_type='PRODUCT',
            target_id=102,
            operation_content={'name': '商品B', 'code': 'P002'},
            ip_address='192.168.1.102'
        )
        
        db.session.add_all([log1, log2, log3, log4, log5])
        db.session.commit()
        
        return {
            'log1_id': log1.id,
            'log2_id': log2.id,
            'log3_id': log3.id,
            'log4_id': log4.id,
            'log5_id': log5.id,
            'now': now
        }


class TestOperationLogAPI:
    """操作日志API测试类"""
    
    def test_query_logs_no_filter(self, client, setup_logs):
        """测试查询所有日志 - 无筛选条件"""
        response = client.get('/api/logs')
        
        assert response.status_code == 200
        data = response.get_json()
        
        assert len(data) == 5  # 总共5条日志
        
        # 验证按时间倒序排列（最新的在前）
        assert data[0]['operation_type'] == 'DELETE'
        assert data[4]['operation_type'] == 'CREATE'
    
    def test_query_logs_by_user_id(self, client, setup_logs):
        """测试按用户ID筛选日志"""
        response = client.get('/api/logs?user_id=1')
        
        assert response.status_code == 200
        data = response.get_json()
        
        assert len(data) == 2  # 用户1有2条日志
        assert all(item['user_id'] == 1 for item in data)
    
    def test_query_logs_by_operation_type(self, client, setup_logs):
        """测试按操作类型筛选日志"""
        response = client.get('/api/logs?operation_type=APPROVE')
        
        assert response.status_code == 200
        data = response.get_json()
        
        assert len(data) == 2  # 有2条审核日志
        assert all(item['operation_type'] == 'APPROVE' for item in data)
    
    def test_query_logs_by_target_type(self, client, setup_logs):
        """测试按操作对象类型筛选日志"""
        response = client.get('/api/logs?target_type=PRODUCT')
        
        assert response.status_code == 200
        data = response.get_json()
        
        assert len(data) == 3  # 有3条商品相关日志
        assert all(item['target_type'] == 'PRODUCT' for item in data)
    
    def test_query_logs_by_target_id(self, client, setup_logs):
        """测试按操作对象ID筛选日志"""
        response = client.get('/api/logs?target_id=101')
        
        assert response.status_code == 200
        data = response.get_json()
        
        assert len(data) == 2  # 商品101有2条日志
        assert all(item['target_id'] == 101 for item in data)
    
    def test_query_logs_by_time_range(self, client, setup_logs):
        """测试按时间范围筛选日志"""
        now = setup_logs['now']
        start_time = (now - timedelta(hours=1, minutes=30)).isoformat()
        end_time = (now - timedelta(minutes=10)).isoformat()
        
        response = client.get(f'/api/logs?start_time={start_time}&end_time={end_time}')
        
        assert response.status_code == 200
        data = response.get_json()
        
        # 应该包含log2, log3, log4（在时间范围内）
        assert len(data) == 3
    
    def test_query_logs_by_ip_address(self, client, setup_logs):
        """测试按IP地址筛选日志"""
        response = client.get('/api/logs?ip_address=192.168.1.101')
        
        assert response.status_code == 200
        data = response.get_json()
        
        assert len(data) == 2  # 该IP有2条日志
        assert all(item['ip_address'] == '192.168.1.101' for item in data)
    
    def test_query_logs_multiple_filters(self, client, setup_logs):
        """测试多个筛选条件组合"""
        response = client.get('/api/logs?user_id=2&operation_type=APPROVE')
        
        assert response.status_code == 200
        data = response.get_json()
        
        assert len(data) == 2  # 用户2的审核操作有2条
        assert all(item['user_id'] == 2 for item in data)
        assert all(item['operation_type'] == 'APPROVE' for item in data)
    
    def test_query_logs_response_format(self, client, setup_logs):
        """测试日志查询响应格式的完整性"""
        response = client.get('/api/logs')
        
        assert response.status_code == 200
        data = response.get_json()
        
        # 验证响应包含所有必需字段（需求11.1）
        required_fields = [
            'id', 'user_id', 'operation_time', 'operation_type',
            'target_type', 'target_id', 'operation_content', 'ip_address'
        ]
        
        for item in data:
            for field in required_fields:
                assert field in item, f"缺少字段: {field}"
    
    def test_query_logs_invalid_user_id(self, client, setup_logs):
        """测试无效的用户ID参数"""
        response = client.get('/api/logs?user_id=invalid')
        
        assert response.status_code == 400
        data = response.get_json()
        assert 'message' in data
        assert '用户ID必须是整数' in data['message']
    
    def test_query_logs_invalid_target_id(self, client, setup_logs):
        """测试无效的操作对象ID参数"""
        response = client.get('/api/logs?target_id=invalid')
        
        assert response.status_code == 400
        data = response.get_json()
        assert 'message' in data
        assert '操作对象ID必须是整数' in data['message']
    
    def test_query_logs_invalid_start_time(self, client, setup_logs):
        """测试无效的开始时间格式"""
        response = client.get('/api/logs?start_time=invalid-date')
        
        assert response.status_code == 400
        data = response.get_json()
        assert 'message' in data
        assert '开始时间格式错误' in data['message']
    
    def test_query_logs_invalid_end_time(self, client, setup_logs):
        """测试无效的结束时间格式"""
        response = client.get('/api/logs?end_time=invalid-date')
        
        assert response.status_code == 400
        data = response.get_json()
        assert 'message' in data
        assert '结束时间格式错误' in data['message']
    
    def test_query_logs_empty_result(self, client, setup_logs):
        """测试查询结果为空的情况"""
        response = client.get('/api/logs?user_id=999')
        
        assert response.status_code == 200
        data = response.get_json()
        assert len(data) == 0  # 无匹配的日志
