# InventoryManager - 库存管理系统

一个功能完整的库存管理系统，使用 FastAPI、Tortoise-ORM 和 SQLite 构建。

## 技术栈

- **Python 3.10** - 编程语言
- **FastAPI** - Web 框架
- **Tortoise-ORM** - 异步 ORM
- **SQLite** - 数据库
- **uv** - 依赖管理工具
- **JWT** - 认证机制
- **Jinja2** - 模板引擎
- **Pandas** - 数据处理
- **Rich** - 控制台美化

## 核心功能

### 用户认证与授权
- 支持注册和登录
- JWT 令牌机制（访问令牌和刷新令牌）
- 角色区分：管理员（admin）和仓库员（warehouser）
- 基于角色的权限控制（RBAC）

### 商品管理
- 商品的创建、读取、更新、删除（CRUD）
- 批量导入（支持 CSV 文件）
- 搜索和分页功能
- 按类别和名称过滤

### 库存操作
- 入库和出库管理
- 库存阈值警报（自动生成日志）
- 负库存校验
- 完整的库存历史日志

### 报表生成
- 库存汇总（按类别聚合）
- 导出 CSV/JSON 文件
- 低库存报告
- 仪表盘统计

### Web UI
- 登录页面
- 仪表盘（角色特定）
- 商品列表页面
- 库存管理页面
- 日志查询页面
- 报表页面

## 安装和运行

### 1. 安装依赖

```bash
uv install
```

### 2. 启动应用

```bash
uv run uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

或使用脚本：

```bash
uv run start
```

### 3. 访问应用

- **API 文档**：http://localhost:8000/docs
- **Web UI**：http://localhost:8000/dashboard

## 初始用户

应用启动时会自动创建初始用户：

- **管理员**：
  - 用户名：admin
  - 密码：admin123
  - 邮箱：admin@example.com

- **仓库员**：
  - 用户名：warehouser
  - 密码：warehouse123
  - 邮箱：warehouser@example.com

## API 端点

### 认证
- `POST /api/register` - 注册用户
- `POST /api/token` - 获取访问令牌
- `POST /api/refresh` - 刷新访问令牌

### 商品管理
- `POST /api/products` - 创建商品
- `GET /api/products` - 获取商品列表
- `GET /api/products/{product_id}` - 获取单个商品
- `PUT /api/products/{product_id}` - 更新商品
- `DELETE /api/products/{product_id}` - 删除商品
- `POST /api/products/bulk-import` - 批量导入商品

### 库存管理
- `POST /api/inventory` - 创建库存记录
- `GET /api/inventory` - 获取库存列表
- `GET /api/inventory/{inventory_id}` - 获取单个库存记录
- `PUT /api/inventory/{inventory_id}` - 更新库存记录
- `POST /api/inventory/in` - 入库操作
- `POST /api/inventory/out` - 出库操作
- `GET /api/inventory/logs` - 获取库存日志

### 报表
- `GET /api/reports/inventory-summary` - 库存汇总
- `GET /api/reports/export/csv` - 导出 CSV
- `GET /api/reports/export/json` - 导出 JSON
- `GET /api/reports/low-stock` - 低库存报告

## Web UI 页面

- `/login` - 登录页面
- `/dashboard` - 仪表盘
- `/products` - 商品列表
- `/inventory` - 库存管理
- `/inventory/logs` - 库存日志
- `/reports` - 报表页面
- `/logout` - 登出

## 项目结构

```
.
├── main.py                 # 主应用程序文件
├── pyproject.toml         # 项目配置文件
├── uv.lock                # uv 依赖锁定文件
├── README.md              # 项目说明文档
├── models/                # 数据库模型
│   ├── __init__.py
│   ├── user.py
│   ├── product.py
│   ├── inventory.py
│   └── log.py
├── schemas/               # Pydantic 模型
│   ├── __init__.py
│   ├── user.py
│   ├── product.py
│   └── inventory.py
├── utils/                 # 工具函数
│   ├── __init__.py
│   ├── auth.py
│   ├── database.py
│   └── seed.py
├── routes/                # API 路由
│   ├── __init__.py
│   ├── auth.py
│   ├── products.py
│   ├── inventory.py
│   ├── reports.py
│   └── dashboard.py
├── templates/             # Jinja2 模板
│   ├── base.html
│   ├── login.html
│   ├── dashboard_admin.html
│   ├── dashboard_warehouser.html
│   ├── products.html
│   ├── inventory.html
│   ├── inventory_logs.html
│   └── reports.html
└── static/                # 静态文件（CSS、JS 等）
```

## 配置

### JWT 密钥

在 `utils/auth.py` 中修改 `SECRET_KEY`：

```python
SECRET_KEY = "your-secret-key-change-this-in-production"
```

### 数据库

默认使用 SQLite 数据库，文件路径为 `./inventory.db`。可以在 `utils/database.py` 中修改数据库配置。

## 批量导入 CSV 格式

CSV 文件需要包含以下列：

- `name` - 商品名称
- `category` - 商品类别
- `price` - 商品价格
- `description` - 商品描述（可选）
- `quantity` - 库存量（可选，默认 0）
- `threshold` - 库存阈值（可选，默认 10）

示例：

```csv
name,category,price,description,quantity,threshold
Laptop,Electronics,999.99,Dell XPS 13,50,10
Smartphone,Electronics,699.99,iPhone 14,100,20
```

## 注意事项

1. 应用启动时会自动创建初始数据
2. 库存低于阈值时会自动生成警报日志
3. 批量导入支持处理大量数据（1000+ 条）
4. API 支持分页和过滤
5. Web UI 是响应式设计

## 开发

### 运行测试

```bash
uv run pytest
```

### 格式化代码

```bash
uv run black .
```

### 检查代码

```bash
uv run flake8 .
```

## 生产部署

1. 修改 `SECRET_KEY` 为安全的随机字符串
2. 配置合适的数据库（如 PostgreSQL 或 MySQL）
3. 使用 gunicorn 或 uvicorn 部署
4. 配置 Nginx 或 Apache 作为反向代理
5. 启用 HTTPS

## 许可证

MIT License
