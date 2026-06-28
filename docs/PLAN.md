# RuoYi-Python 实施规划

> 把若依(RuoYi-Vue)用 Python 技术栈重写的项目规划。目标是 **保留若依的全部业务能力,把 Java 栈换成更轻、更快、更适合 solo 开发的 Python 栈**。

---

## 一、项目目标

| 维度 | 目标 |
|---|---|
| **功能对等** | 复刻若依-Vue 的全部后台管理模块 |
| **API 兼容** | 输出与若依一致的 `{code, msg, data}` 响应格式,前端可零改动复用 |
| **性能** | 单实例支撑 5000+ 并发连接,简单 CRUD ≥ 1 万 QPS |
| **开发效率** | 后端代码量比若依 Java 版减少 40-50% |
| **部署** | 镜像 < 200MB,启动 < 5 秒,支持 Docker / systemd |
| **代码生成** | 实现若依同款"代码生成器",从表结构生成 Python 实体 + 路由 + Vue 页面 |

---

## 二、技术栈选型

### 后端

| 组件 | 选型 | 替代方案 | 理由 |
|---|---|---|---|
| **Web 框架** | FastAPI 0.115+ | Django/Flask | 异步、自动 OpenAPI、Pydantic、依赖注入 |
| **ASGI 服务器** | Uvicorn | Hypercorn/Gunicorn+Uvicorn | 性能最强,FastAPI 官方推荐 |
| **ORM** | SQLAlchemy 2.0 (async) | Tortoise ORM / Piccolo | 成熟稳定,2.0 异步 API 完善 |
| **迁移工具** | Alembic | — | SQLAlchemy 官方 |
| **数据校验** | Pydantic v2 | — | FastAPI 同门,性能比 v1 快 5-50 倍 |
| **JWT** | PyJWT | python-jose | 维护活跃,API 干净 |
| **密码哈希** | Passlib (bcrypt) | bcrypt / argon2-cffi | 若依原配 BCrypt |
| **Redis 客户端** | redis-py (asyncio) | aioredis(已合并) | 官方异步客户端 |
| **定时任务** | APScheduler 3.x | Celery(beat)/ARQ | 持久化、数据库存储任务 |
| **日志** | Loguru + structlog | loguru / 标准 logging | 结构化、易排查 |
| **测试** | pytest + pytest-asyncio + httpx | unittest | 异步测试首选 |

### 数据库与基础设施

| 组件 | 选型 | 备注 |
|---|---|---|
| **主数据库** | MySQL 8.0 | 与若依保持一致,SQL/数据结构直接复用 |
| **缓存** | Redis 7+ | Session、限流、字典缓存、验证码 |
| **文件存储** | 本地存储(初期)/ MinIO(后期) | 若依本地版用本地,OSS 版用 MinIO |
| **消息队列** | Redis Stream(初期)/ RabbitMQ(后期) | 异步日志、通知公告 |

### 前端

| 方案 | 选项 | 备注 |
|---|---|---|
| **A 复用若依 Vue3** | RuoYi-Vue3 (Element Plus) | **推荐**:零前端工作,改 API 适配层即可 |
| **B 全新 Vue3 + TS** | 自建 | 工作量大,但类型安全更好 |
| **C 只要后端** | 不做前端 | 适合纯 API 场景 |

> **默认采用方案 A**:把若依 Vue3 前端 clone 过来,只调整 `request.js` 的 baseURL 和响应拦截器适配 Python 端的 `{code, msg, data}` 格式。

### 开发工具

- **包管理**: uv(替代 pip/poetry,速度快 10 倍)
- **代码格式化**: Ruff(替代 black + flake8 + isort,一个工具搞定)
- **类型检查**: mypy 严格模式
- **API 调试**: FastAPI 自带 Swagger UI + ReDoc
- **进程管理**: Supervisor(部署)/ uvicorn --reload(开发)

---

## 三、系统架构

```
┌─────────────────────────────────────────────────────────────┐
│                      Vue3 Frontend (RuoYi-Vue3)            │
│         Element Plus + Vue Router + Pinia + Axios          │
└───────────────────────────┬─────────────────────────────────┘
                            │ HTTPS / REST / JSON
                            ▼
┌─────────────────────────────────────────────────────────────┐
│                  Nginx (反向代理 + 静态资源)                │
└───────────────────────────┬─────────────────────────────────┘
                            ▼
┌─────────────────────────────────────────────────────────────┐
│              FastAPI Application (uvicorn 多 worker)        │
│  ┌────────────┬─────────────┬──────────────┬──────────────┐│
│  │ Middleware │   Router    │  Dependency  │  Pydantic    ││
│  │ (Auth/Log) │ (API 层)    │  Injection   │  Schema      ││
│  └────────────┴─────────────┴──────────────┴──────────────┘│
│                          Service / Repository Layer         │
└──────────┬──────────────────────────┬──────────────────────┘
           ▼                          ▼
   ┌──────────────┐           ┌──────────────┐
   │   MySQL 8    │           │   Redis 7    │
   └──────────────┘           └──────────────┘
```

### 请求处理流程

```
HTTP Request
    ↓
[中间件] 跨域 / 请求日志 / 异常捕获 / 操作日志
    ↓
[JWT 认证] Depends(get_current_user)
    ↓
[权限校验] Depends(require_permission("system:user:list"))
    ↓
[数据权限] Depends(data_scope_filter)
    ↓
[Pydantic 校验] Request Body / Query
    ↓
[Service 层] 业务逻辑
    ↓
[Repository 层] SQLAlchemy CRUD
    ↓
[响应封装] R(code=200, msg="ok", data=...)
    ↓
HTTP Response
```

---

## 四、目录结构

```
D:\ruoyi-python/
├── backend/                       # FastAPI 后端
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                # FastAPI 入口
│   │   ├── config.py              # 配置(pydantic-settings)
│   │   ├── database.py            # SQLAlchemy 异步引擎
│   │   ├── redis_client.py        # Redis 客户端
│   │   ├── dependencies.py        # 全局依赖(当前用户/权限)
│   │   │
│   │   ├── core/                  # 核心模块
│   │   │   ├── security.py        # JWT / 密码哈希
│   │   │   ├── exceptions.py      # 自定义异常
│   │   │   ├── response.py        # 统一响应封装 R()
│   │   │   ├── pagination.py      # 分页
│   │   │   ├── decorators.py      # @Log / @RepeatSubmit / @PreAuthorize
│   │   │   └── middleware.py      # 中间件
│   │   │
│   │   ├── models/                # SQLAlchemy ORM 模型
│   │   │   ├── base.py            # 基础模型
│   │   │   ├── system/
│   │   │   │   ├── user.py        # sys_user
│   │   │   │   ├── role.py        # sys_role
│   │   │   │   ├── menu.py        # sys_menu
│   │   │   │   ├── dept.py        # sys_dept
│   │   │   │   ├── post.py        # sys_post
│   │   │   │   ├── dict.py        # sys_dict_type / sys_dict_data
│   │   │   │   ├── config.py      # sys_config
│   │   │   │   ├── notice.py      # sys_notice
│   │   │   │   ├── oper_log.py    # sys_oper_log
│   │   │   │   ├── login_log.py   # sys_login_log
│   │   │   │   └── job.py         # sys_job(定时任务)
│   │   │   └── generator/
│   │   │       └── gen_table.py   # 代码生成表
│   │   │
│   │   ├── schemas/               # Pydantic Schema(请求/响应)
│   │   │   ├── system/
│   │   │   └── common.py          # 通用分页/响应 schema
│   │   │
│   │   ├── api/                   # API 路由
│   │   │   ├── v1/
│   │   │   │   ├── auth.py        # 登录/登出/验证码
│   │   │   │   ├── system/
│   │   │   │   │   ├── user.py
│   │   │   │   │   ├── role.py
│   │   │   │   │   ├── menu.py
│   │   │   │   │   ├── dept.py
│   │   │   │   │   └── ...
│   │   │   │   └── monitor/       # 监控(在线用户/缓存/SQL)
│   │   │   └── deps.py            # 路由级依赖
│   │   │
│   │   ├── services/              # 业务逻辑层
│   │   │   └── system/
│   │   │
│   │   ├── crud/                  # 数据库操作层
│   │   │   └── system/
│   │   │
│   │   ├── utils/                 # 工具函数
│   │   │   ├── captcha.py         # 验证码
│   │   │   ├── ip_utils.py
│   │   │   ├── tree.py            # 构建树形结构
│   │   │   └── excel.py           # Excel 导入导出
│   │   │
│   │   └── tasks/                 # 定时任务
│   │       └── scheduler.py
│   │
│   ├── alembic/                   # 数据库迁移
│   │   ├── versions/
│   │   └── env.py
│   │
│   ├── tests/                     # 测试
│   │   ├── conftest.py
│   │   ├── test_auth.py
│   │   └── test_system/
│   │
│   ├── scripts/                   # 脚本
│   │   └── init_data.py           # 初始化数据
│   │
│   ├── pyproject.toml             # uv / 项目配置
│   ├── alembic.ini
│   ├── .env.example
│   └── README.md
│
├── frontend/                      # 前端(直接 clone 若依 Vue3)
│   └── (RuoYi-Vue3 源码)
│
├── docs/                          # 项目文档
│   ├── PLAN.md                    # 本文档
│   ├── TASKS.md                   # 任务清单
│   ├── API.md                     # API 对接说明
│   └── CHANGELOG.md               # 变更日志
│
├── docker-compose.yml             # 一键启动开发环境
├── .gitignore
├── .editorconfig
└── README.md
```

---

## 五、数据库设计

直接复用若依的表结构,字段命名保持 `snake_case`(Python 习惯),SQL/字段含义与若依 Java 版一致。

### 核心表清单

| 表名 | 中文 | 说明 |
|---|---|---|
| `sys_user` | 用户表 | 含 dept_id、password、status 等 |
| `sys_role` | 角色表 | 含 role_key、role_sort、data_scope |
| `sys_user_role` | 用户-角色关联 | 多对多 |
| `sys_menu` | 菜单/权限表 | 支持目录/菜单/按钮三种类型 |
| `sys_role_menu` | 角色-菜单关联 | 多对多 |
| `sys_dept` | 部门表 | 树形结构 |
| `sys_post` | 岗位表 | |
| `sys_dict_type` / `sys_dict_data` | 字典 | |
| `sys_config` | 参数配置 | |
| `sys_notice` | 通知公告 | |
| `sys_oper_log` | 操作日志 | |
| `sys_login_log` | 登录日志 | |
| `sys_job` / `sys_job_log` | 定时任务 | |
| `gen_table` / `gen_table_column` | 代码生成 | |

### 若依 Java 字段名 → Python 命名

| Java (camelCase) | Python (snake_case) |
|---|---|
| `userId` | `user_id` |
| `createTime` | `create_time` |
| `delFlag` | `del_flag` |

> 数据库列名沿用 snake_case(`user_id`),Python 属性也用 snake_case,与 ORM 天然一致,不用额外映射。

---

## 六、模块清单(若依 → Python 映射)

| 若依模块 | Python 实现 | 状态 |
|---|---|---|
| 登录认证 | JWT + 验证码 + 登录限制 | ☐ |
| 用户管理 | 增删改查 + 角色分配 + 重置密码 | ☐ |
| 角色管理 | 增删改查 + 菜单权限 + 数据权限 | ☐ |
| 菜单管理 | 树形 CRUD + 权限字符 | ☐ |
| 部门管理 | 树形 CRUD | ☐ |
| 岗位管理 | 简单 CRUD | ☐ |
| 字典管理 | 双表 CRUD + 缓存 | ☐ |
| 参数管理 | 简单 CRUD + 缓存 | ☐ |
| 通知公告 | CRUD + 富文本 | ☐ |
| 操作日志 | 装饰器 + 异步入库 | ☐ |
| 登录日志 | 中间件自动记录 | ☐ |
| 在线用户 | Redis Session + JWT 黑名单 | ☐ |
| 定时任务 | APScheduler + 数据库持久化 | ☐ |
| 代码生成 | Jinja2 模板 + 元数据 | ☐ |
| 系统接口 | Swagger UI(自带) | ☐ |
| 服务监控 | CPU/内存/磁盘/Python info | ☐ |
| 缓存监控 | Redis info 命令 | ☐ |
| 数据权限 | SQLAlchemy query filter 钩子 | ☐ |
| 防重复提交 | 装饰器 + Redis | ☐ |
| 限流 | SlowAPI 或自实现 | ☐ |
| 异常处理 | 全局异常处理器 | ☐ |
| 数据导入导出 | openpyxl | ☐ |

---

## 七、分阶段实施

### Phase 1 - 项目骨架与认证(预计 2 周)

**目标**:能跑起来、能登录、能调通 Swagger

- [x] 项目脚手架(uv init + 目录结构)
- [x] 配置管理(pydantic-settings + .env)
- [x] 数据库连接(SQLAlchemy async)
- [x] Redis 连接
- [x] JWT 认证模块
- [x] 登录/登出/获取用户信息接口
- [x] 验证码接口(若依同款算术验证码)
- [x] Swagger UI 配置(JWT 鉴权)
- [x] 全局异常处理
- [x] 统一响应封装 `R(code, msg, data)`
- [x] 操作日志中间件(sys_oper_log + sys_login_log + @Log 装饰器)
- [x] **Mac 局域网启动 MySQL + Redis**(参见 `deploy/mac-dev/README.md`)
- [x] pytest 测试套件(16/16 通过)

**交付物**:`curl` 能登录、Swagger 能看接口、操作日志自动记录、pytest 16 项全过

### Phase 2 - 核心权限管理(预计 2 周)

**目标**:用户/角色/菜单/部门全流程跑通

- [ ] sys_user CRUD(含分页、搜索、状态切换)
- [ ] sys_role CRUD + 分配菜单 + 分配用户
- [ ] sys_menu 树形 CRUD + 权限字符
- [ ] sys_dept 树形 CRUD
- [ ] sys_post 简单 CRUD
- [ ] 数据权限过滤(5 种范围:全部/本部门/本部门及下级/本人/自定义)
- [ ] 前端若依 Vue3 接入,跑通登录 → 首页 → 用户管理

**交付物**:能完整跑通"用户登录 → 给用户分配角色 → 角色分配菜单 → 登录后看到对应菜单"

### Phase 3 - 系统基础模块(预计 2 周)

**目标**:把若依的辅助模块全做出来

- [ ] 字典类型 + 字典数据 CRUD(Redis 缓存)
- [ ] 参数配置 CRUD(Redis 缓存)
- [ ] 通知公告 CRUD
- [ ] 操作日志(列表/详情/清空)
- [ ] 登录日志(列表/清空)
- [ ] 在线用户(强制下线)
- [ ] 防重复提交装饰器

**交付物**:系统管理菜单下所有页面都能用

### Phase 4 - 高级功能(预计 2 周)

**目标**:锦上添花的功能

- [ ] 定时任务(APScheduler + 数据库持久化 + 日志)
- [ ] 代码生成器(Jinja2 模板)
  - [ ] 表导入 + 字段配置
  - [ ] 生成 Python 实体/Schema/CRUD/Service/路由
  - [ ] 生成 Vue 页面(若依格式)
  - [ ] 一键下载 ZIP
- [ ] 服务监控(CPU/内存/Python 信息)
- [ ] 缓存监控(Redis 信息)
- [ ] 文件上传(本地 + MinIO)
- [ ] 数据导入导出(Excel)

### Phase 5 - 打磨与生产化(预计 1-2 周)

- [ ] pytest 测试覆盖率 ≥ 70%
- [ ] Dockerfile + 多阶段构建
- [ ] Nginx 配置示例
- [ ] CI/CD(GitHub Actions)
- [ ] 限流(SlowAPI)
- [ ] Prometheus metrics(可选)
- [ ] 部署文档

---

## 八、开发规范

### Python 风格

- **类型注解**:所有公开函数必须带类型注解,内部函数尽量带
- **格式化**:Ruff format(行宽 100)
- **Lint**:Ruff + mypy strict
- **命名**:`snake_case`(变量/函数)、`PascalCase`(类)、`UPPER_SNAKE`(常量)
- **导入顺序**:标准库 → 第三方 → 本地,Ruff 自动排序
- **不要用** `from xxx import *`

### Git 提交规范

```
feat: 新功能
fix: 修复 bug
refactor: 重构(无新功能/无 bug 修复)
docs: 文档
test: 测试
chore: 构建/工具链/杂项
```

### API 设计

- 路径:`/api/v1/system/user/list`
- 方法:`GET`(查询) / `POST`(新增) / `PUT`(修改) / `DELETE`(删除)
- 响应:统一 `R(code, msg, data)`
- 鉴权:`Authorization: Bearer <token>`
- 分页参数:`pageNum` / `pageSize`(若依风格,前端零改动)

### 错误码

| code | 含义 |
|---|---|
| 200 | 成功 |
| 401 | 未登录/token 过期 |
| 403 | 无权限 |
| 404 | 资源不存在 |
| 500 | 服务器错误 |
| 1001 | 业务异常(用户名已存在等) |
| 1002 | 数据校验失败 |

---

## 九、风险与应对

| 风险 | 影响 | 应对 |
|---|---|---|
| 数据权限过滤逻辑复杂 | 高 | 优先实现 5 种基础范围,自定义范围放 Phase 5 |
| 代码生成器模板多变 | 中 | 第一版只支持单表 + 树表,其余按需扩展 |
| 若依前端个别 API 格式差异 | 中 | 在后端做适配层,不修改前端源码 |
| Python 异步代码调试经验不足 | 中 | 关键路径加单元测试,本地用 `--reload` 快速迭代 |
| APScheduler 多实例重复执行 | 中 | Phase 5 加 Redis 分布式锁 |

---

## 十、参考资料

- 若依官方文档:https://doc.ruoyi.vip/
- RuoYi-Vue3 GitHub:https://github.com/yangzongzhuan/RuoYi-Vue3
- FastAPI 官方文档:https://fastapi.tiangolo.com/zh/
- SQLAlchemy 2.0 异步:https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html

---

## 九、开发环境(Mac 局域网模式)

> 本机无 Docker 时,使用 **Mac 局域网 Docker** 模式:Mac 跑 MySQL/Redis,Windows 跑 FastAPI/Vue。

### 架构

```
┌──────────────────────────┐    LAN    ┌──────────────────────────┐
│ Windows 开发机             │◄────────►│ 局域网内任意一台 Mac     │
│ D:\ruoyi-python            │          │ (Docker Desktop)         │
│                           │          │                          │
│ Python 3.11+ (uv)         │          │  MySQL 8   :3306         │
│ FastAPI (uvicorn :8000)   │          │  Redis 7   :6379         │
│ Vue3 dev server (:5173)   │          │                          │
└──────────────────────────┘          └──────────────────────────┘
```

### 一次性配置

**Mac 端:**
1. 安装 Docker Desktop
2. 把 `deploy/mac-dev/` 目录下的两个文件复制到 Mac(任意方式)
3. `cd ~/ruoyi-dev && docker compose up -d`
4. 记录 Mac 的 IP(`ipconfig getifaddr en0`)
5. 防火墙放行 3306、6379

**Windows 端:**
1. `cp backend/.env.example backend/.env`
2. 修改 `.env` 中的 `DATABASE_URL` 和 `REDIS_URL`,把 IP 改成 Mac 的 IP
3. `Test-NetConnection -ComputerName <Mac_IP> -Port 3306` 验证连通
4. 开始 `uvicorn app.main:app --reload`

详细步骤参见 `deploy/mac-dev/README.md`。

### 优势

- ✅ Windows 不用装 Docker、WSL、Hyper-V
- ✅ Mac 机器性能通常强,数据库响应快
- ✅ 一台 Mac 可服务多台开发机(团队友好)
- ✅ 容器数据持久化在 Mac 上,重启不丢

---

**文档维护**:每次 Phase 结束,更新本文件对应章节勾选状态,并在 `CHANGELOG.md` 记录变更。