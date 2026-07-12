# Card Vault

基于 Figma Community `car-selector` 参考设计实现的全栈卡片收藏应用。前端使用 React + Vite，后端使用 Python、FastAPI、SQLAlchemy、Alembic 和 PostgreSQL。

## 功能

- 从数据库读取收藏总价值、藏卡数、评级比例、ROI 与健康度
- 7 天、30 天、年度资产趋势
- 藏卡游标分页、分类筛选与搜索
- 集合和藏卡增删改查
- 添加藏卡时自动创建购买交易并刷新当日资产快照
- 软删除藏卡
- 用户手动维护购买价和当前估值，不依赖外部行情数据源

## 1. 启动 PostgreSQL

项目根目录执行：

```bash
docker compose up -d postgres
```

默认数据库连接：

```text
postgresql+psycopg://card_vault:card_vault@127.0.0.1:5432/card_vault
```

## 2. 启动 Python 后端

```bash
cd backend
python -m venv .venv
```

Windows PowerShell：

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
Copy-Item .env.example .env
alembic upgrade head
python -m app.seed
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

API 文档位于 `http://127.0.0.1:8000/docs`。

## 3. 启动 React 前端

新终端中执行：

```bash
pnpm install
pnpm dev -- --port 4173
```

前端地址：`http://127.0.0.1:4173`。

## 测试

```bash
cd backend
python -m pytest
```

自动化测试使用隔离的内存 SQLite 数据库，不会修改 PostgreSQL 数据。实际开发和生产运行使用 PostgreSQL。

前端生产构建：

```bash
pnpm build
```

## 主要 API

```text
GET    /api/health
GET    /api/dashboard?range=30d
GET    /api/collections
POST   /api/collections
PATCH  /api/collections/{id}
DELETE /api/collections/{id}
GET    /api/cards
POST   /api/cards
GET    /api/cards/{id}
PATCH  /api/cards/{id}
DELETE /api/cards/{id}
GET    /api/cards/{id}/transactions
POST   /api/cards/{id}/transactions
```

当前版本为单用户模式。所有数据表均已保留 `user_id`，后续可加入登录认证和用户隔离。
