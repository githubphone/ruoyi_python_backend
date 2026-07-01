# RuoYi-Python 变更日志

> 本文件记录本项目的所有重要变更。每次修改代码、配置、文档都要追加一条。
>
> **格式**:
> ```
> ## [日期] - 简述
>
> ### 新增
> - ...
>
> ### 修改
> - ...
>
> ### 修复
> - ...
>
> ### 移除/废弃
> - ...
> ```
>
> **触发时机**:
> - 完成 TASKS.md 中某个 `- [ ]` → 勾选为 `- [x]` + 在此记一笔
> - 修改 pyproject.toml / .env.example / alembic / Docker / 部署脚本
> - 数据库 schema 变更
> - 重大 refactor(模块重命名、目录结构调整)
> - 修复 bug
>
> **不需要记**:
> - 纯文案 typo
> - 单行 typo fix
> - 不影响行为的格式化(Ruff 自动改的)

---

## [2026-06-30] - Phase 3.2 完成:通知公告

### 新增
- **1 个新 SQLAlchemy 模型**: `sys_notice` (标题 / 类型 1通知 2公告 / 长文本内容 / 状态)
- **CRUD**: `crud/system/notice.py` (list_paged + list_top)
- **Service**: `services/system/notice.py` (create 时记录 create_by, update 时记录 update_by)
- **API router**: `api/v1/system/notice.py` 共 6 个路由:
  - `GET /list` 分页 (支持 title/type/status 过滤)
  - `GET /listTop?limit=N` 首页 widget 用,返回最新 N 条 status=0
  - `GET /{id}` 详情
  - `POST /` 新增
  - `PUT /?notice_id=N` 修改
  - `DELETE /{ids}` 批量删除
- **种子数据**: 2 条内置公告 (1 条项目发布说明 + 1 条系统维护通知)
- **1 个新菜单**: 通知公告(152), 带 4 个按钮 (查询/新增/修改/删除)
- **4 个新权限字符串**: `system:notice:query/add/edit/remove` (admin 全有, common role 也开)

### 修复
- 首页 widget `listTop` 红 404 消失 → 现在能正确显示公告列表

### 验证
- smoke test 全绿: listTop 排序正确 (新建的 notice_id=3 排在最前), 删除后 listTop 空
- 业务校验: 删除不存在的 notice_id → 业务 1001「通知公告不存在」(不是 500)

---

## [2026-06-30] - Phase 3.1 完成:字典管理 + 参数配置

### 新增
- **3 个新 SQLAlchemy 模型**:
  - `sys_dict_type` (字典类型)
  - `sys_dict_data` (字典数据,按 type 分组)
  - `sys_config` (参数配置,key-value)
- **3 个 CRUD 集**: `crud/system/{dict_type,dict_data,config}.py`
- **2 个 Service 层**: `services/system/{dict,config}.py` — 都带 Redis 缓存 (`dict:{type}` / `config:{key}`, 默认 3600s, 写时自动失效)
- **2 个 API router**: `api/v1/system/dict.py` (20+ 路由, 含 type + data + 缓存刷新) + `api/v1/system/config.py` (9 路由, 含按 key 读取 + 刷新缓存)
- **种子数据**:
  - 7 个内置字典类型 (sys_user_sex / sys_show_hide / sys_normal_disable / sys_yes_no / sys_oper_type / sys_common_status / sys_grant_type)
  - 33 条字典数据
  - 6 个内置参数 (initPassword / captchaEnabled / registerUser / passwordMinLength / passwordMaxLength / ssoEnabled)
- **2 个新菜单**: 字典管理(150) + 参数设置(151), 各带 5 个按钮(查询/新增/修改/删除 + 配置的「刷新缓存」)
- **10 个新权限字符串**: `system:dict:*` / `system:config:*` (admin 全有, common role 也开)

### 修复
- `/system/dict/type/{id}` GET 与 DELETE 的路由冲突 — 把 `/optionselect` 放在 `/{dict_id}` 之前注册避免冲突 (FastAPI 按声明顺序匹配)
- dict 数据删除时强制校验: 类型下还有数据时, 不允许删类型
- config 删除时强制校验: `config_type=Y` 内置参数不允许删除

### 验证
- 23 个端点 smoke test 全绿 (HTTP 200 + 业务 code=200)
- 缓存机制验证: 首次 GET 走 DB, 后续 GET 命中 Redis; DELETE 后缓存自动失效, 重新查 DB

---

## [2026-06-29] - Phase 2 完成:RBAC 核心权限管理

## [2026-06-29] - Phase 2 完成:RBAC 核心权限管理

### 新增
- **6 个新 SQLAlchemy 模型**: `sys_role` / `sys_user_role` / `sys_role_menu` / `sys_role_dept` / `sys_menu` / `sys_dept` / `sys_post` / `sys_user_post` (若依字段 1:1 对齐,snake_case)
- **CRUD 通用基类** (`crud/__init__.py`): 分页 + 软删 + 批量操作 + 唯一性校验
- **5 个具体 CRUD**: `crud/system/{user,role,menu,dept,post}.py`
- **数据权限核心** (`core/data_scope.py`): 实现 5 种 scope (全部/自定/本部门/本部门及下级/仅本人) + 超管豁免 + 多角色并集
- **5 个 Pydantic Schema 集**: `schemas/system/{user,role,menu,dept,post}.py` + `schemas/common.py`
- **5 个 Service 层**: `services/system/{user,role,menu,dept,post}.py` (校验、密码哈希、关联表管理)
- **30+ 个新 REST 接口**: `api/v1/system/{user,role,menu,dept,post}.py` (若依 URL 风格)
- **utils 工具集**: `utils/tree.py` (通用 list_to_tree 树形构建)
- **启动种子数据** (`scripts/init_db.py`): 8 部门 / 4 岗位 / 33 菜单 / 2 角色 / 2 用户 (admin/admin123, ry/admin123) — 幂等,重启不重复
- 重新设计的 `auth.getInfo` — 从 DB 实时取角色 + 权限字符串 (`sys:user:list` 之类)
- 重新设计的 `auth.getRouters` — 从 DB 构建前端动态路由树 (按角色过滤,超管看全部)

### 修改
- `database.py` 启动时显式 import 全部模型 + 调用 `seed_data()` 灌种子
- `api/v1/auth.py` 登录时拉取真实角色/权限写进 JWT

### 修复
- `crud/system/user.py` 的 `list_paged_with_scope` 漏加 `del_flag='0'` 过滤,导致软删用户仍在列表中(已修)

### 接口冒烟测试(全 200)
- `GET /api/v1/auth/getInfo` — 返回 roles=['admin'] + permissions=['*:*:*']
- `GET /api/v1/auth/getRouters` — 返回完整菜单树(系统管理 / 系统监控 / 系统工具 / 若依官网,各子菜单+按钮权限)
- `GET /api/v1/system/user/list` — 分页+数据权限
- `GET /api/v1/system/role/list` + `/all` (下拉用)
- `GET /api/v1/system/menu/list` + `/treeselect`
- `GET /api/v1/system/dept/list` + `/treeselect`
- `GET /api/v1/system/post/list` + `/all`
- POST/PUT/DELETE 均通过 create-user-lifecycle 测试

---

## [2026-06-28] - Phase 1 完成:项目骨架 + 认证 + 日志

### 新增
- FastAPI 后端骨架(uv + pyproject.toml + Ruff + mypy)
- SQLAlchemy 2.0 异步引擎 + Alembic 入口
- Redis 7 异步客户端
- 统一响应封装 `R(code, msg, data)`
- 全局异常处理(`BusinessException` + handler)
- JWT 鉴权(`get_current_user` 依赖)
- 算术验证码接口(若依同款)
- 登录/登出/获取用户信息接口
- `@Log` / `@RepeatSubmit` 装饰器
- 请求日志中间件
- 操作日志(`sys_oper_log`)+ 登录日志(`sys_login_log`)落库
- 操作日志/登录日志查询/清空/删除 API
- Swagger UI(JWT 鉴权按钮 + persistAuthorization)
- Mac 局域网 Docker 开发模式(MySQL/Redis 跑在 Mac 上)
- 初始化数据脚本(`admin/admin123`)
- pytest 测试套件:**16/16 通过**(auth 8 项 + audit 7 项 + 1 conftest)

### 修复
- (无)

---

## [2026-06-29] - 补建 CHANGELOG.md 文档规范

### 新增
- 本文件(`docs/CHANGELOG.md`),定义变更记录格式与触发时机
- 同步把"修改必须更新 docs/"写入 AI 助手长期 memory,跨 session 不丢

### 修改
- 无

### 待办(下一阶段)
- Phase 3 - 系统基础模块(字典/参数/通知公告/防重复提交)
- Phase 4 - 高级功能(代码生成器/定时任务/监控/缓存监控)
- Phase 5 - 打磨与生产化
