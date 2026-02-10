# WMS系统安装指南

## 前置要求

- Python 3.8 或更高版本
- MySQL 8.0 或更高版本
- pip (Python包管理器)

## 安装步骤

### 1. 验证项目结构

运行设置检查脚本：

```bash
python setup.py
```

这将验证所有必需的文件和目录是否存在。

### 2. 安装Python依赖

```bash
pip install -r requirements.txt
```

### 3. 配置数据库

#### 3.1 创建MySQL数据库

```bash
mysql -u root -p
```

在MySQL中执行：

```sql
CREATE DATABASE wms_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
EXIT;
```

#### 3.2 配置环境变量

编辑 `.env` 文件（已从 `.env.example` 自动创建）：

```bash
# 修改数据库连接字符串
DATABASE_URL=mysql+pymysql://用户名:密码@localhost:3306/wms_db?charset=utf8mb4

# 设置密钥（生产环境必须修改）
SECRET_KEY=your-random-secret-key-here
```

### 4. 初始化数据库

```bash
# 初始化迁移目录
flask db init

# 生成初始迁移脚本
flask db migrate -m "Initial migration"

# 应用迁移到数据库
flask db upgrade
```

### 5. 运行应用

#### 开发模式

```bash
python run.py
```

应用将在 `http://localhost:5000` 启动。

#### 生产模式

```bash
# 设置环境变量
set FLASK_ENV=production  # Windows
export FLASK_ENV=production  # Linux/Mac

# 使用生产级WSGI服务器（需要安装gunicorn）
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 run:app
```

### 6. 验证安装

访问以下URL验证安装：

- API文档: `http://localhost:5000/api/doc`
- 健康检查: `http://localhost:5000/` (如果配置了健康检查端点)

### 7. 运行测试

```bash
# 运行所有测试
pytest

# 运行测试并生成覆盖率报告
pytest --cov=app --cov-report=html

# 查看覆盖率报告
# 打开 htmlcov/index.html
```

## 常见问题

### 问题1: ModuleNotFoundError

**错误**: `ModuleNotFoundError: No module named 'flask'`

**解决**: 确保已安装所有依赖
```bash
pip install -r requirements.txt
```

### 问题2: 数据库连接失败

**错误**: `Can't connect to MySQL server`

**解决**: 
1. 确保MySQL服务正在运行
2. 检查 `.env` 文件中的数据库连接字符串
3. 验证数据库用户名和密码

### 问题3: 端口已被占用

**错误**: `Address already in use`

**解决**: 
1. 修改 `run.py` 中的端口号
2. 或者停止占用5000端口的其他应用

### 问题4: 权限错误

**错误**: `Permission denied` 创建目录时

**解决**: 
1. 确保有写入权限
2. 或使用管理员权限运行

## 目录结构说明

```
WMS/
├── app/                    # 应用主目录
│   ├── __init__.py        # Flask应用工厂
│   ├── models/            # 数据模型（稍后实现）
│   ├── services/          # 业务逻辑层（稍后实现）
│   ├── api/               # API路由（稍后实现）
│   ├── schemas/           # 数据验证模式（稍后实现）
│   └── utils/             # 工具函数（稍后实现）
├── tests/                 # 测试目录
├── logs/                  # 日志目录（自动创建）
├── uploads/               # 上传文件目录（自动创建）
├── exports/               # 导出文件目录（自动创建）
├── config.py              # 配置文件
├── run.py                 # 应用入口
├── requirements.txt       # Python依赖
├── setup.py               # 设置检查脚本
├── .env                   # 环境变量（不提交到版本控制）
├── .env.example           # 环境变量示例
├── .gitignore            # Git忽略文件
├── README.md             # 项目说明
└── INSTALL.md            # 本安装指南
```

## 下一步

安装完成后，可以开始实现具体功能：

1. 实现数据模型（Task 2）
2. 实现业务逻辑服务（Task 5-10）
3. 实现API端点（Task 12-15）
4. 编写测试（贯穿整个开发过程）

## 技术支持

如遇到问题，请检查：
1. Python版本是否符合要求
2. 所有依赖是否正确安装
3. 数据库配置是否正确
4. 日志文件中的错误信息
