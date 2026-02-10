"""
应用入口文件
"""
from app import create_app, db
import os

app = create_app(os.environ.get('FLASK_ENV', 'development'))


@app.shell_context_processor
def make_shell_context():
    """Flask shell上下文"""
    return {
        'db': db,
        # 'Product': Product,
        # 'Warehouse': Warehouse,
        # 其他模型...
    }


@app.cli.command()
def init_db():
    """初始化数据库"""
    db.create_all()
    print('数据库初始化完成')


@app.cli.command()
def drop_db():
    """删除所有数据库表"""
    db.drop_all()
    print('数据库表已删除')


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
