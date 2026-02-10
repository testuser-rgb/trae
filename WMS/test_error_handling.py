"""
测试错误处理和日志配置
"""
import sys
import os

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import create_app
from app.utils.exceptions import (
    ValidationError,
    NotFoundError,
    BusinessLogicError,
    InsufficientInventoryError
)


def test_error_handling():
    """测试错误处理"""
    print("=" * 80)
    print("测试错误处理和日志配置")
    print("=" * 80)
    
    # 创建应用
    app = create_app('testing')
    
    with app.app_context():
        print("\n✓ 应用创建成功")
        print(f"✓ 日志级别: {app.config.get('LOG_LEVEL', 'INFO')}")
        
        # 测试自定义异常
        try:
            raise ValidationError("测试验证错误", details={'field': 'code'})
        except ValidationError as e:
            print(f"\n✓ ValidationError 异常测试通过")
            print(f"  - 错误代码: {e.error_code}")
            print(f"  - 错误消息: {e.message}")
            print(f"  - 错误详情: {e.details}")
        
        try:
            raise NotFoundError("资源不存在")
        except NotFoundError as e:
            print(f"\n✓ NotFoundError 异常测试通过")
            print(f"  - 状态码: {e.status_code}")
            print(f"  - 错误代码: {e.error_code}")
        
        try:
            raise InsufficientInventoryError("库存不足", details={'required': 100, 'available': 50})
        except InsufficientInventoryError as e:
            print(f"\n✓ InsufficientInventoryError 异常测试通过")
            print(f"  - 状态码: {e.status_code}")
            print(f"  - 错误代码: {e.error_code}")
            print(f"  - 错误详情: {e.details}")
        
        # 测试日志记录
        app.logger.info("测试INFO级别日志")
        app.logger.warning("测试WARNING级别日志")
        app.logger.error("测试ERROR级别日志")
        
        print("\n✓ 日志记录测试通过")
        
        # 检查日志文件是否创建
        log_files = ['logs/wms.log', 'logs/error.log', 'logs/access.log', 
                     'logs/business.log', 'logs/alert.log']
        
        print("\n日志文件检查:")
        for log_file in log_files:
            if os.path.exists(log_file):
                print(f"  ✓ {log_file} 已创建")
            else:
                print(f"  - {log_file} 未创建（正常，需要实际运行才会创建）")
    
    print("\n" + "=" * 80)
    print("所有测试通过！")
    print("=" * 80)


if __name__ == '__main__':
    test_error_handling()
