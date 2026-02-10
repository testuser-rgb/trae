"""
项目设置脚本
"""
import os
import sys


def check_python_version():
    """检查Python版本"""
    if sys.version_info < (3, 8):
        print("错误: 需要Python 3.8或更高版本")
        return False
    print(f"✓ Python版本: {sys.version.split()[0]}")
    return True


def check_directory_structure():
    """检查目录结构"""
    required_dirs = [
        'app',
        'app/models',
        'app/services',
        'app/api',
        'app/schemas',
        'app/utils',
        'tests'
    ]
    
    all_exist = True
    for dir_path in required_dirs:
        if os.path.exists(dir_path):
            print(f"✓ 目录存在: {dir_path}")
        else:
            print(f"✗ 目录缺失: {dir_path}")
            all_exist = False
    
    return all_exist


def check_required_files():
    """检查必需文件"""
    required_files = [
        'config.py',
        'run.py',
        'requirements.txt',
        'app/__init__.py',
        '.env.example',
        'README.md'
    ]
    
    all_exist = True
    for file_path in required_files:
        if os.path.exists(file_path):
            print(f"✓ 文件存在: {file_path}")
        else:
            print(f"✗ 文件缺失: {file_path}")
            all_exist = False
    
    return all_exist


def create_env_file():
    """创建.env文件（如果不存在）"""
    if not os.path.exists('.env'):
        if os.path.exists('.env.example'):
            import shutil
            shutil.copy('.env.example', '.env')
            print("✓ 已创建.env文件（从.env.example复制）")
            print("  请编辑.env文件配置数据库连接")
        else:
            print("✗ .env.example文件不存在")
            return False
    else:
        print("✓ .env文件已存在")
    return True


def create_directories():
    """创建必要的目录"""
    dirs = ['logs', 'uploads', 'exports']
    for dir_name in dirs:
        os.makedirs(dir_name, exist_ok=True)
        print(f"✓ 创建目录: {dir_name}")


def main():
    """主函数"""
    print("=" * 50)
    print("WMS项目设置检查")
    print("=" * 50)
    print()
    
    print("1. 检查Python版本...")
    if not check_python_version():
        return False
    print()
    
    print("2. 检查目录结构...")
    if not check_directory_structure():
        print("警告: 部分目录缺失")
    print()
    
    print("3. 检查必需文件...")
    if not check_required_files():
        print("错误: 部分必需文件缺失")
        return False
    print()
    
    print("4. 创建运行时目录...")
    create_directories()
    print()
    
    print("5. 检查环境配置文件...")
    create_env_file()
    print()
    
    print("=" * 50)
    print("设置检查完成！")
    print("=" * 50)
    print()
    print("下一步:")
    print("1. 安装依赖: pip install -r requirements.txt")
    print("2. 配置数据库: 编辑.env文件")
    print("3. 初始化数据库: flask db init && flask db migrate && flask db upgrade")
    print("4. 运行应用: python run.py")
    print()
    
    return True


if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)
