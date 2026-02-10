"""
配置测试
"""
import sys
import os

# 添加项目根目录到路径
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))


def test_config_import():
    """测试配置文件可以正确导入"""
    from config import config, DevelopmentConfig, TestingConfig, ProductionConfig
    
    assert 'development' in config
    assert 'testing' in config
    assert 'production' in config
    assert 'default' in config
    
    assert config['development'] == DevelopmentConfig
    assert config['testing'] == TestingConfig
    assert config['production'] == ProductionConfig
    assert config['default'] == DevelopmentConfig


def test_development_config():
    """测试开发环境配置"""
    from config import DevelopmentConfig
    
    assert DevelopmentConfig.DEBUG is True
    assert DevelopmentConfig.SQLALCHEMY_ECHO is True
    assert DevelopmentConfig.SQLALCHEMY_TRACK_MODIFICATIONS is False


def test_testing_config():
    """测试测试环境配置"""
    from config import TestingConfig
    
    assert TestingConfig.TESTING is True
    assert TestingConfig.SQLALCHEMY_DATABASE_URI == 'sqlite:///:memory:'


def test_production_config():
    """测试生产环境配置"""
    from config import ProductionConfig
    
    assert ProductionConfig.DEBUG is False
    assert ProductionConfig.SQLALCHEMY_ECHO is False


if __name__ == '__main__':
    test_config_import()
    test_development_config()
    test_testing_config()
    test_production_config()
    print('所有配置测试通过！')
