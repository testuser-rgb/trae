# 仓库管理系统（WMS）

基于Flask和MySQL的仓库管理系统，提供完整的仓库作业管理能力。

## 功能特性

- 入库管理（采购入库、退货入库、调拨入库）
- 出库管理（订单出库、调拨出库）
- 库存查询和管理
- 基础数据管理（商品、仓库、库位、供应商、客户）
- 操作日志记录和追溯
- 数据导入导出

## 技术栈

- **后端框架**: Flask 2.3.3
- **数据库**: MySQL 8.0+
- **ORM**: SQLAlchemy
- **数据验证**: Marshmallow
- **API文档**: Flask-RESTX (Swagger)
- **数据处理**: openpyxl

## 快速开始

### 1. 环境准备

确保已安装：
- Python 3.8+
- MySQL 8.0+

### 2. 安装依赖

```bash
cd WMS
pip install -r requirements.txt
```

### 3. 配置环境变量

复制 `.env.example` 为 `.env` 并修改配置：

```bash
cp .env.example .env
```

编辑 `.env` 文件，配置数据库连接等信息。

### 4. 初始化数据库

```bash
# 创建数据库
mysql -u root -p
CREATE DATABASE wms_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
EXIT;

# 初始化数据库表
flask db init
flask db migrate -m "Initial migration"
flask db upgrade
```

### 5. 运行应用

```bash
python run.py
```

应用将在 `http://localhost:5000` 启动。

### 6. 访问API文档

访问 `http://localhost:5000/api/doc` 查看Swagger API文档。

## 项目结构

```
WMS/
├── app/
│   ├── __init__.py          # Flask应用初始化
│   ├── models/              # 数据模型
│   ├── services/            # 业务逻辑层
│   ├── api/                 # API路由
│   ├── schemas/             # 数据验证模式
│   └── utils/               # 工具函数
├── config.py                # 配置文件
├── requirements.txt         # Python依赖
├── run.py                   # 应用入口
└── README.md               # 项目说明
```

## 开发指南

### 运行测试

```bash
pytest
```

### 代码覆盖率

```bash
pytest --cov=app --cov-report=html
```

### 数据库迁移

```bash
# 生成迁移脚本
flask db migrate -m "描述"

# 应用迁移
flask db upgrade

# 回滚迁移
flask db downgrade
```

## API文档

详细的API文档请访问运行中的应用的 `/api/doc` 端点。

## 许可证

MIT License
