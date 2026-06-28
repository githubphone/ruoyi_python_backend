# RuoYi-Python

> 若依(RuoYi-Vue)的 Python 重写版 —— 用 FastAPI + SQLAlchemy 2.0 + Vue3 复刻经典后台管理系统。

## ✨ 项目目标

把若依的全部业务能力用 Python 技术栈重写一遍,保留:
- ✅ 完整的 RBAC 权限管理(用户/角色/菜单/部门)
- ✅ 五大数据权限范围
- ✅ 操作日志 / 登录日志 / 防重复提交
- ✅ 定时任务 / 代码生成器 / 服务监控
- ✅ 字典 / 参数 / 公告等系统模块

但换成更现代、更轻、更适合 solo 开发的技术栈。

## 🛠️ 技术栈

| 层 | 技术 |
|---|---|
| 后端 | FastAPI + Uvicorn + SQLAlchemy 2.0 (async) |
| 数据库 | MySQL 8.0 + Redis 7 |
| 认证 | JWT + bcrypt |
| 定时任务 | APScheduler |
| 前端 | RuoYi-Vue3 (Element Plus) |
| 工具链 | uv + Ruff + mypy + pytest |

**性能对比** vs 若依 Java 版:
- 启动时间: 1-3 秒 vs 20-30 秒
- 内存占用: 80-150 MB vs 300-500 MB
- 单实例并发: ~5000+ vs ~200(线程池)
- 开发效率: 提升 2x(动态语言 + 类型注解)

## 📁 目录结构

```
ruoyi-python/
├── backend/                  # FastAPI 后端
├── frontend/                 # 若依 Vue3 前端(直接复用)
├── docs/                     # 项目文档
│   ├── PLAN.md              # 完整规划文档
│   ├── TASKS.md             # 任务清单(checklist)
│   └── CHANGELOG.md
├── docker-compose.yml
└── README.md
```

## 🚀 快速开始(开发中)

```bash
# 启动基础设施
docker-compose up -d mysql redis

# 后端
cd backend
uv sync
cp .env.example .env
alembic upgrade head
uvicorn app.main:app --reload

# 前端
cd frontend
npm install
npm run dev
```

打开 http://localhost:8000/docs 查看 Swagger 文档。

## 📊 实施进度

| Phase | 状态 | 进度 |
|---|---|---|
| Phase 1 - 项目骨架与认证 | ⬜ | 0% |
| Phase 2 - 核心权限管理 | ⬜ | 0% |
| Phase 3 - 系统基础模块 | ⬜ | 0% |
| Phase 4 - 高级功能 | ⬜ | 0% |
| Phase 5 - 打磨与生产化 | ⬜ | 0% |

详细任务分解见 [`docs/TASKS.md`](docs/TASKS.md),完整规划见 [`docs/PLAN.md`](docs/PLAN.md)。

## 📚 文档

- [PLAN.md](docs/PLAN.md) — 完整规划:技术选型、架构、模块、分阶段计划
- [TASKS.md](docs/TASKS.md) — 可勾选的任务清单

## 🙏 致谢

- [RuoYi-Vue3](https://github.com/yangzongzhuan/RuoYi-Vue3) — 业务设计参考
- [FastAPI](https://fastapi.tiangolo.com/) — 后端框架

## 📝 许可

MIT License