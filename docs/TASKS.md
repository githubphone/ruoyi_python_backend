# RuoYi-Python 任务清单

> 与 `PLAN.md` 配套的可勾选任务列表。每完成一项,改成 `- [x]`。
> 状态标记:⬜ 未开始 / 🟡 进行中 / ✅ 已完成 / ⚠️ 阻塞

---

## Phase 1 - 项目骨架与认证 ✅

**目标**:能跑起来、能登录、能调通 Swagger ✅

### 环境准备(Windows + Mac 局域网模式)
- [x] **Mac 端**:安装 Docker Desktop
- [x] **Mac 端**:把 `deploy/mac-dev/` 目录下的 `docker-compose.yml` 和 `init.sql` 复制到 Mac
- [x] **Mac 端**:`cd ~/ruoyi-dev && docker compose up -d`
- [x] **Mac 端**:查看 IP(`ipconfig getifaddr en0`),记下来
- [x] **Mac 端**:防火墙放行 3306、6379
- [x] **Windows 端**:安装 Python 3.11+
- [x] **Windows 端**:安装 uv(`pip install uv` 或独立安装)
- [x] **Windows 端**:`Test-NetConnection <Mac_IP> -Port 3306` 验证连通
- [x] **Windows 端**:复制 `backend/.env.example` 为 `backend/.env`,填入 Mac IP

### 项目初始化
- [x] `uv init` 创建项目
- [x] 配置 `pyproject.toml`(依赖、工具链、pytest、ruff)
- [x] 创建目录结构(参见 PLAN.md 第四章)
- [x] 配置 `.env.example` 和 `.env`
- [ ] 配置 `alembic.ini`(开发用 init_db 自动建表,生产再上)
- [x] 配置 `.gitignore` 和 `.editorconfig`

### 基础设施
- [x] `app/config.py` — pydantic-settings 配置管理
- [x] `app/database.py` — SQLAlchemy 异步引擎 + Session
- [x] `app/redis_client.py` — Redis 异步客户端
- [x] `app/models/base.py` — ORM 基类(BaseModel + 时间戳 + 逻辑删除)

### 核心模块
- [x] `app/core/response.py` — 统一响应 `R(code, msg, data)`
- [x] `app/core/exceptions.py` — 自定义异常类(BusinessException + 全局处理)
- [x] `app/core/security.py` — JWT 编解码 + bcrypt 密码哈希
- [x] `app/core/decorators.py` — `@Log` / `@RepeatSubmit` / `BusinessType`
- [x] `app/core/middleware.py` — 请求日志中间件

### 认证接口
- [x] `app/api/v1/auth.py` — `/login` 接口
- [x] `app/api/v1/auth.py` — `/logout` 接口(@Log 装饰)
- [x] `app/api/v1/auth.py` — `/captchaImage` 接口(算术验证码)
- [x] `app/api/v1/auth.py` — `/getInfo` 获取当前用户信息
- [x] `app/dependencies.py` — `get_current_user` 依赖
- [x] 登录限流(连续失败 5 次锁定 10 分钟)

### 日志模块
- [x] `app/models/system/oper_log.py` — sys_oper_log 模型
- [x] `app/models/system/login_log.py` — sys_login_log 模型
- [x] `app/services/audit.py` — 登录日志 / 操作日志落库服务
- [x] `app/api/v1/monitor/operlog.py` — 操作日志列表/清空/删除
- [x] `app/api/v1/monitor/loginlog.py` — 登录日志列表/清空/删除 + 解锁账号

### 用户表 + 初始化
- [x] `app/models/system/user.py` — sys_user 模型
- [x] `app/schemas/system/auth.py` — LoginSchema / UserInfoSchema
- [x] `scripts/init_data.py` — 初始化 admin 用户(admin/admin123)

### Swagger / 文档
- [x] FastAPI 配置 JWT 鉴权按钮(persistAuthorization)
- [x] 配置 API 标签分组(认证/监控)
- [x] 配置 CORS(允许前端域名)

### 测试
- [x] `tests/conftest.py` — 测试 fixture(httpx client + redis)
- [x] `tests/test_auth.py` — 8 个 auth 测试(全部通过)
- [x] `tests/test_audit.py` — 7 个 audit 测试(全部通过)
- [x] pytest 16/16 全过(8.21s)

**交付**: ✅ `curl -X POST /api/v1/auth/login` 返回 token,Swagger UI 能加 token 调后续接口,操作日志自动落库,pytest 16 项全过

---

## Phase 2 - 核心权限管理 ✅

**目标**:用户/角色/菜单/部门全流程跑通 ✅

### 用户管理
- [x] sys_user 表迁移(继承 Phase 1 模型)
- [x] `crud/system/user.py` — 分页查询 + 关键字搜索 + 部门过滤
- [x] `crud/system/user.py` — 新增 / 修改 / 删除 / 重置密码
- [x] `crud/system/user.py` — 修改用户状态 / 分配角色
- [ ] `crud/system/user.py` — 用户导入 / 导出(Excel) → Phase 4
- [x] `api/v1/system/user.py` — 完整 CRUD 路由(8 个端点)
- [x] 权限字符:`system:user:list` / `system:user:add` / `system:user:edit` / `system:user:remove` / `system:user:resetPwd` / `system:user:query` / `system:user:assignRole`

### 角色管理
- [x] sys_role + sys_user_role + sys_role_menu + sys_role_dept 表迁移
- [x] `crud/system/role.py` — CRUD + 分配菜单 + 分配用户 + 分配部门
- [x] `api/v1/system/role.py` — 完整 CRUD 路由(8 个端点)
- [x] 角色状态切换 + 权限字符

### 菜单管理
- [x] sys_menu + sys_role_menu 表迁移
- [x] `crud/system/menu.py` — 树形 CRUD(支持目录/菜单/按钮)
- [x] `api/v1/auth.getRouters` — 根据用户 ID 查询菜单树(供前端动态路由)
- [x] `api/v1/system/menu.py` — 完整 CRUD + 角色菜单树(6 个端点)
- [x] 权限字符管理(33 个菜单/按钮 perms)

### 部门管理
- [x] sys_dept 表迁移(self-ref parent_id + ancestors 路径)
- [x] `crud/system/dept.py` — 树形 CRUD
- [x] `api/v1/system/dept.py` — 完整 CRUD + 下拉树(6 个端点)
- [x] 部门过滤查询用户(`list_paged_with_scope` 走 ancestors 路径)

### 岗位管理
- [x] sys_post 表迁移
- [x] `crud/system/post.py` — 简单 CRUD
- [x] `api/v1/system/post.py` — 完整 CRUD 路由(5 个端点)

### 数据权限(关键难点)
- [x] `core/data_scope.py` — 5 种数据权限范围实现
  - [x] 1:全部数据权限
  - [x] 2:自定数据权限(角色绑定的部门,sys_role_dept)
  - [x] 3:本部门数据权限
  - [x] 4:本部门及以下数据权限(基于 ancestors)
  - [x] 5:仅本人数据权限
- [x] `crud/__init__.py` (CRUDBase) — 通用 CRUD 基类,支持数据权限钩子
- [ ] 单元测试覆盖 5 种场景 → Phase 5

### 通用功能
- [x] `utils/tree.py` — 列表转树形结构(深拷贝,不修改原数据)
- [ ] `utils/excel.py` — Excel 导入导出(openpyxl) → Phase 4
- [x] `@RepeatSubmit` 装饰器(`core/decorators.py`,Redis 实现)— Phase 1 已建,Phase 2 沿用

### 前端接入
- [x] clone RuoYi-Vue3 源码到 `frontend/`(Phase 1 已建)
- [x] 修改 `utils/request.js` 的 baseURL(Phase 1 已建)
- [x] 调整响应拦截器适配 `{code, msg, data}` 格式(Phase 1 已建)
- [x] 跑通:登录 → 首页 → 用户管理 → 新增用户 → 给用户分配角色(等用户前端验证)

**交付**: ✅ 完整 RBAC 流程跑通,30+ 个新接口,数据权限 5 种 scope 全实现,前端若依 Vue3 接口对齐

---

## Phase 3 - 系统基础模块 ⬜

### 字典管理 ✅
- [x] sys_dict_type + sys_dict_data 迁移(ORM models)
- [x] `crud/system/dict_type.py` + `dict_data.py` 双表 CRUD
- [x] `api/v1/system/dict.py` 共 13 个路由(type/list/optionselect/data/list/type/{type}/detail)
- [x] Redis 缓存字典数据(dict:{type}, 3600s, 写时自动失效)
- [x] 7 个内置字典类型 + 33 条字典数据(性别/开关/状态/操作类型等)
- [x] `system:dict:list/query/add/edit/remove` 权限标识(5 按钮 + 1 菜单)

### 参数配置
- [ ] sys_config 表迁移
- [ ] `crud/system/config.py` — CRUD
- [ ] `api/v1/system/config.py` — 完整路由
- [ ] Redis 缓存配置项
- [ ] `utils/config_utils.py` — 根据 config_key 查 value

### 通知公告 ✅
- [x] sys_notice 迁移(ORM model: notice_title / notice_type / notice_content / status)
- [x] `crud/system/notice.py` CRUD + list_top(首页 widget)
- [x] `api/v1/system/notice.py` 6 个路由(list / listTop / detail / add / edit / batch delete)
- [x] 2 条内置公告(项目发布说明 + 系统维护通知)
- [x] `system:notice:list/query/add/edit/remove` 权限标识(4 按钮 + 1 菜单)
- [x] 首页 widget 的 /system/notice/listTop 红 404 修复

### 日志管理
- [ ] sys_oper_log 表迁移
- [ ] `core/decorators.py` — `@Log(title, business_type)` 装饰器
- [ ] 异步记录操作日志(asyncio.create_task)
- [ ] sys_login_log 表迁移
- [ ] 中间件自动记录登录日志
- [ ] `api/v1/monitor/operlog.py` + `loginlog.py` — 列表 / 详情 / 清空

### 监控
- [ ] `api/v1/monitor/online.py` — 在线用户列表 + 强制下线
- [ ] Redis 黑名单机制(JWT 失效)

### 其他
- [ ] 防重复提交装饰器(`@RepeatSubmit`)
- [ ] 单元测试

**交付**: ✅ 系统管理菜单下所有页面可用,操作日志自动记录

---

## Phase 4 - 高级功能 ⬜

### 定时任务
- [ ] sys_job + sys_job_log 表迁移
- [ ] `tasks/scheduler.py` — APScheduler 初始化
- [ ] 任务 CRUD
- [ ] 立即执行一次
- [ ] 暂停 / 恢复
- [ ] 调度日志查询
- [ ] 任务并发控制(`@ConcurrentControl`)

### 代码生成器(杀手锏)
- [ ] gen_table + gen_table_column 表迁移
- [ ] `crud/generator/table.py` — 导入表结构(从 information_schema)
- [ ] `crud/generator/table.py` — 编辑表生成配置
- [ ] `services/generator/code_generator.py` — 渲染 Python 代码
- [ ] Jinja2 模板:
  - [ ] `templates/python/model.py.j2`(SQLAlchemy 模型)
  - [ ] `templates/python/schema.py.j2`(Pydantic Schema)
  - [ ] `templates/python/crud.py.j2`
  - [ ] `templates/python/service.py.j2`
  - [ ] `templates/python/api.py.j2`(FastAPI 路由)
  - [ ] `templates/vue/api.js.j2`
  - [ ] `templates/vue/index.vue.j2`
  - [ ] `templates/sql/sql.sql.j2`(菜单 SQL)
- [ ] 一键下载 ZIP(包含前后端代码 + SQL)
- [ ] 同步表结构(从数据库读取)
- [ ] 预览代码功能

### 服务监控
- [ ] `api/v1/monitor/server.py` — CPU / 内存 / 磁盘 / Python 版本
- [ ] 使用 `psutil` 采集

### 缓存监控
- [ ] `api/v1/monitor/cache.py` — Redis info 命令
- [ ] 列出所有 key + 内存占用

### 文件管理
- [ ] `api/v1/system/upload.py` — 文件上传接口
- [ ] 本地存储(开发) + MinIO(生产)
- [ ] 文件预览 / 下载

### 数据导入导出
- [ ] Excel 通用导入导出工具
- [ ] 字典翻译(导出时把数字转中文)

**交付**: ✅ 代码生成器能生成完整 CRUD,定时任务能跑,监控页面可用

---

## Phase 5 - 打磨与生产化 ⬜

### 测试
- [ ] pytest 单元测试覆盖率 ≥ 70%
- [ ] 关键业务(权限、数据范围、代码生成)100% 覆盖
- [ ] HTTP 集成测试

### 部署
- [ ] 多阶段 Dockerfile(`python:3.11-slim`)
- [ ] docker-compose.yml(完整服务编排)
- [ ] Nginx 配置示例(反向代理 + 静态资源)
- [ ] Supervisor 配置示例
- [ ] systemd service 文件示例

### CI/CD
- [ ] GitHub Actions:Lint + Type Check + Test
- [ ] 自动构建 Docker 镜像(可选)

### 安全与稳定性
- [ ] SlowAPI 限流(IP 级 / 用户级)
- [ ] 慢 SQL 监控
- [ ] Prometheus metrics 端点(`/metrics`)
- [ ] APScheduler 分布式锁(Redis)

### 文档
- [ ] API.md — 完整 API 文档
- [ ] DEPLOY.md — 部署指南
- [ ] CONTRIBUTING.md — 贡献指南
- [ ] 录制 demo 视频 / 截图

### 杂项
- [ ] README.md 完善(logo、快速开始、截图)
- [ ] CHANGELOG.md 维护
- [ ] GitHub Issue 模板

**交付**: ✅ 生产可用,文档齐全,可一键部署

---

## 进度统计

| Phase | 任务数 | 状态 | 完成度 |
|---|---|---|---|
| Phase 1 - 骨架与认证 | ~35 | ✅ | 100% |
| Phase 2 - 核心权限 | ~35 | ✅ | ~95% (Excel导入导出/单测留到 Phase 4/5) |
| Phase 3 - 系统基础 | ~25 | ⬜ | 0% |
| Phase 4 - 高级功能 | ~30 | ⬜ | 0% |
| Phase 5 - 打磨生产化 | ~25 | ⬜ | 0% |
| **合计** | **~150** | **🟡** | **~38%** |

---

## 当前 Sprint

**Sprint 1**:Phase 1 前 10 项
- [ ] 安装 Python + uv
- [ ] 启动 MySQL + Redis(Docker)
- [ ] 项目初始化(`uv init`)
- [ ] 配置 pyproject.toml
- [ ] 创建目录结构
- [ ] 写 .env 和 .env.example
- [ ] SQLAlchemy 异步引擎
- [ ] Redis 客户端
- [ ] FastAPI 入口 + Swagger
- [ ] 第一个 `/api/v1/auth/captchaImage` 接口跑通

---

## 备注

- 每完成一项,在 `- [ ]` 改成 `- [x]`,并记录在 `CHANGELOG.md`
- 每个 Phase 结束,跑一次完整的 smoke test
- 遇到阻塞,在任务后面加 ⚠️ 标记并在备注里说明