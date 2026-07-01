"""数据库初始化 / 种子数据(若依同款)

启动时调用,若表已存在则不重建;若关键数据已存在则不重复插入。
"""
from __future__ import annotations

from loguru import logger
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_password
from app.database import AsyncSessionLocal
from app.models.system.config import SysConfig
from app.models.system.dept import SysDept
from app.models.system.dict_data import SysDictData
from app.models.system.dict_type import SysDictType
from app.models.system.menu import SysMenu
from app.models.system.notice import SysNotice
from app.models.system.post import SysPost
from app.models.system.role import SysRole
from app.models.system.role_menu import SysRoleMenu
from app.models.system.user import SysUser
from app.models.system.user_post import SysUserPost
from app.models.system.user_role import SysUserRole


# ============================================
# 部门数据
# ============================================
INIT_DEPTS = [
    # (dept_id, parent_id, dept_name, order_num, leader, phone, email)
    (1, 0, "若依科技", 0, "若依", "15888888888", "ry@qq.com"),
    (2, 1, "深圳总公司", 1, "若依", "15888888888", "ry@qq.com"),
    (3, 2, "研发部门", 1, "若依", "15888888888", "ry@qq.com"),
    (4, 2, "市场部门", 2, "若依", "15888888888", "ry@qq.com"),
    (5, 2, "测试部门", 3, "若依", "15888888888", "ry@qq.com"),
    (6, 1, "长沙分公司", 2, "若依", "15888888888", "ry@qq.com"),
    (7, 6, "运维部门", 1, "若依", "15888888888", "ry@qq.com"),
    (8, 6, "营销部门", 2, "若依", "15888888888", "ry@qq.com"),
]


# ============================================
# 岗位数据
# ============================================
INIT_POSTS = [
    # (post_code, post_name, post_sort)
    ("ceo", "董事长", 1),
    ("se", "副董事长", 2),
    ("hr", "人力资源", 3),
    ("user", "普通员工", 4),
]


# ============================================
# 菜单数据
# 格式: (menu_id, parent_id, menu_name, order_num, path, component, is_frame, is_cache, menu_type, visible, status, perms, icon, remark)
# 顶级目录的 parent_id = 0
# ============================================
INIT_MENUS = [
    # ---- 系统管理 ----
    (1, 0, "系统管理", 1, "system", None, "1", "0", "M", "0", "0", "", "system", "系统管理目录"),
    (2, 1, "用户管理", 1, "user", "system/user/index", "1", "0", "C", "0", "0", "system:user:list", "user", "用户管理菜单"),
    (3, 1, "角色管理", 2, "role", "system/role/index", "1", "0", "C", "0", "0", "system:role:list", "peoples", "角色管理菜单"),
    (4, 1, "菜单管理", 3, "menu", "system/menu/index", "1", "0", "C", "0", "0", "system:menu:list", "tree-table", "菜单管理菜单"),
    (5, 1, "部门管理", 4, "dept", "system/dept/index", "1", "0", "C", "0", "0", "system:dept:list", "tree", "部门管理菜单"),
    (6, 1, "岗位管理", 5, "post", "system/post/index", "1", "0", "C", "0", "0", "system:post:list", "post", "岗位管理菜单"),
    (150, 1, "字典管理", 6, "dict", "system/dict/index", "1", "0", "C", "0", "0", "system:dict:list", "dict", "字典管理菜单"),
    (151, 1, "参数设置", 7, "config", "system/config/index", "1", "0", "C", "0", "0", "system:config:list", "edit", "参数设置菜单"),
    (152, 1, "通知公告", 8, "notice", "system/notice/index", "1", "0", "C", "0", "0", "system:notice:list", "message", "通知公告菜单"),
    # ---- 系统监控 ----
    (7, 0, "系统监控", 2, "monitor", None, "1", "0", "M", "0", "0", "", "monitor", "系统监控目录"),
    (8, 7, "操作日志", 1, "operlog", "monitor/operlog/index", "1", "0", "C", "0", "0", "monitor:operlog:list", "form", "操作日志菜单"),
    (9, 7, "登录日志", 2, "logininfor", "monitor/logininfor/index", "1", "0", "C", "0", "0", "monitor:logininfor:list", "logininfor", "登录日志菜单"),
    # ---- 系统工具(占位,Phase 4 实现) ----
    (10, 0, "系统工具", 3, "tool", None, "1", "0", "M", "0", "0", "", "tool", "系统工具目录"),
    # ---- 若依官网(外链示例) ----
    (11, 0, "若依官网", 4, "https://ruoyi.vip", None, "0", "0", "M", "0", "0", "", "guide", "若依官网地址"),
    # ---- 用户管理按钮 ----
    (100, 2, "用户查询", 1, "", None, "1", "0", "F", "0", "0", "system:user:query", "#", ""),
    (101, 2, "用户新增", 2, "", None, "1", "0", "F", "0", "0", "system:user:add", "#", ""),
    (102, 2, "用户修改", 3, "", None, "1", "0", "F", "0", "0", "system:user:edit", "#", ""),
    (103, 2, "用户删除", 4, "", None, "1", "0", "F", "0", "0", "system:user:remove", "#", ""),
    (104, 2, "重置密码", 5, "", None, "1", "0", "F", "0", "0", "system:user:resetPwd", "#", ""),
    (105, 2, "角色分配", 6, "", None, "1", "0", "F", "0", "0", "system:user:assignRole", "#", ""),
    # ---- 角色管理按钮 ----
    (110, 3, "角色查询", 1, "", None, "1", "0", "F", "0", "0", "system:role:query", "#", ""),
    (111, 3, "角色新增", 2, "", None, "1", "0", "F", "0", "0", "system:role:add", "#", ""),
    (112, 3, "角色修改", 3, "", None, "1", "0", "F", "0", "0", "system:role:edit", "#", ""),
    (113, 3, "角色删除", 4, "", None, "1", "0", "F", "0", "0", "system:role:remove", "#", ""),
    (114, 3, "菜单分配", 5, "", None, "1", "0", "F", "0", "0", "system:role:assignMenu", "#", ""),
    # ---- 菜单管理按钮 ----
    (120, 4, "菜单查询", 1, "", None, "1", "0", "F", "0", "0", "system:menu:query", "#", ""),
    (121, 4, "菜单新增", 2, "", None, "1", "0", "F", "0", "0", "system:menu:add", "#", ""),
    (122, 4, "菜单修改", 3, "", None, "1", "0", "F", "0", "0", "system:menu:edit", "#", ""),
    (123, 4, "菜单删除", 4, "", None, "1", "0", "F", "0", "0", "system:menu:remove", "#", ""),
    # ---- 部门管理按钮 ----
    (130, 5, "部门查询", 1, "", None, "1", "0", "F", "0", "0", "system:dept:query", "#", ""),
    (131, 5, "部门新增", 2, "", None, "1", "0", "F", "0", "0", "system:dept:add", "#", ""),
    (132, 5, "部门修改", 3, "", None, "1", "0", "F", "0", "0", "system:dept:edit", "#", ""),
    (133, 5, "部门删除", 4, "", None, "1", "0", "F", "0", "0", "system:dept:remove", "#", ""),
    # ---- 岗位管理按钮 ----
    (140, 6, "岗位查询", 1, "", None, "1", "0", "F", "0", "0", "system:post:query", "#", ""),
    (141, 6, "岗位新增", 2, "", None, "1", "0", "F", "0", "0", "system:post:add", "#", ""),
    (142, 6, "岗位修改", 3, "", None, "1", "0", "F", "0", "0", "system:post:edit", "#", ""),
    (143, 6, "岗位删除", 4, "", None, "1", "0", "F", "0", "0", "system:post:remove", "#", ""),
    # ---- 字典管理按钮 ----
    (160, 150, "字典查询", 1, "", None, "1", "0", "F", "0", "0", "system:dict:query", "#", ""),
    (161, 150, "字典新增", 2, "", None, "1", "0", "F", "0", "0", "system:dict:add", "#", ""),
    (162, 150, "字典修改", 3, "", None, "1", "0", "F", "0", "0", "system:dict:edit", "#", ""),
    (163, 150, "字典删除", 4, "", None, "1", "0", "F", "0", "0", "system:dict:remove", "#", ""),
    # ---- 参数设置按钮 ----
    (170, 151, "参数查询", 1, "", None, "1", "0", "F", "0", "0", "system:config:query", "#", ""),
    (171, 151, "参数新增", 2, "", None, "1", "0", "F", "0", "0", "system:config:add", "#", ""),
    (172, 151, "参数修改", 3, "", None, "1", "0", "F", "0", "0", "system:config:edit", "#", ""),
    (173, 151, "参数删除", 4, "", None, "1", "0", "F", "0", "0", "system:config:remove", "#", ""),
    (174, 151, "刷新缓存", 5, "", None, "1", "0", "F", "0", "0", "system:config:refresh", "#", ""),
    # ---- 通知公告按钮 ----
    (180, 152, "公告查询", 1, "", None, "1", "0", "F", "0", "0", "system:notice:query", "#", ""),
    (181, 152, "公告新增", 2, "", None, "1", "0", "F", "0", "0", "system:notice:add", "#", ""),
    (182, 152, "公告修改", 3, "", None, "1", "0", "F", "0", "0", "system:notice:edit", "#", ""),
    (183, 152, "公告删除", 4, "", None, "1", "0", "F", "0", "0", "system:notice:remove", "#", ""),
]


# ============================================
# 角色数据
# ============================================
INIT_ROLES = [
    # (role_id, role_name, role_key, role_sort, data_scope, status)
    (1, "超级管理员", "admin", 1, "1", "0"),
    (2, "普通角色", "common", 2, "5", "0"),
]


# ============================================
# admin 角色 → 全部菜单
# common 角色 → 部分菜单
# ============================================
COMMON_MENU_IDS = [2, 3, 4, 5, 6, 150, 151, 152]  # 用户/角色/菜单/部门/岗位/字典/参数/通知 的查询权限


# ============================================
# 字典类型 + 字典数据(若依内置 7 个字典)
# ============================================
INIT_DICT_TYPES = [
    # (dict_id, dict_name, dict_type, status, remark)
    (1, "用户性别", "sys_user_sex", "0", "用户性别列表"),
    (2, "菜单状态", "sys_show_hide", "0", "菜单状态列表"),
    (3, "系统开关", "sys_normal_disable", "0", "系统开关列表"),
    (4, "系统是否", "sys_yes_no", "0", "系统是否列表"),
    (5, "操作类型", "sys_oper_type", "0", "操作类型列表"),
    (6, "系统状态", "sys_common_status", "0", "登录状态列表"),
    (7, "授权类型", "sys_grant_type", "0", "授权类型列表"),
]

# (dict_type, dict_label, dict_value, dict_sort, css_class, list_class, is_default, status)
INIT_DICT_DATA = {
    "sys_user_sex": [
        ("sys_user_sex", "男", "0", 1, "", "default", "Y", "0"),
        ("sys_user_sex", "女", "1", 2, "", "default", "N", "0"),
        ("sys_user_sex", "未知", "2", 3, "", "default", "N", "0"),
    ],
    "sys_show_hide": [
        ("sys_show_hide", "显示", "0", 1, "", "primary", "Y", "0"),
        ("sys_show_hide", "隐藏", "1", 2, "", "danger", "N", "0"),
    ],
    "sys_normal_disable": [
        ("sys_normal_disable", "正常", "0", 1, "", "primary", "Y", "0"),
        ("sys_normal_disable", "停用", "1", 2, "", "danger", "N", "0"),
    ],
    "sys_yes_no": [
        ("sys_yes_no", "是", "Y", 1, "", "primary", "Y", "0"),
        ("sys_yes_no", "否", "N", 2, "", "danger", "N", "0"),
    ],
    "sys_oper_type": [
        ("sys_oper_type", "新增", "1", 1, "", "info", "N", "0"),
        ("sys_oper_type", "修改", "2", 2, "", "info", "N", "0"),
        ("sys_oper_type", "删除", "3", 3, "", "danger", "N", "0"),
        ("sys_oper_type", "授权", "4", 4, "", "primary", "N", "0"),
        ("sys_oper_type", "导出", "5", 5, "", "warning", "N", "0"),
        ("sys_oper_type", "导入", "6", 6, "", "warning", "N", "0"),
        ("sys_oper_type", "强退", "7", 7, "", "danger", "N", "0"),
        ("sys_oper_type", "生成代码", "8", 8, "", "warning", "N", "0"),
        ("sys_oper_type", "清空数据", "9", 9, "", "danger", "N", "0"),
    ],
    "sys_common_status": [
        ("sys_common_status", "成功", "0", 1, "", "primary", "N", "0"),
        ("sys_common_status", "失败", "1", 2, "", "danger", "N", "0"),
    ],
    "sys_grant_type": [
        ("sys_grant_type", "密码", "password", 1, "", "default", "N", "0"),
        ("sys_grant_type", "短信", "sms", 2, "", "default", "N", "0"),
        ("sys_grant_type", "邮件", "email", 3, "", "default", "N", "0"),
        ("sys_grant_type", "小程序", "mini", 4, "", "default", "N", "0"),
    ],
}


# ============================================
# 参数配置(若依内置 6 条)
# (config_id, config_name, config_key, config_value, config_type, remark)
# config_type: Y 内置(不能删), N 自定义
# ============================================
INIT_CONFIGS = [
    (1, "用户管理-账号初始密码", "sys.user.initPassword", "123456", "Y", "账号管理-账号初始密码"),
    (2, "登录-是否开启验证码", "sys.account.captchaEnabled", "true", "Y", "是否开启登录验证码"),
    (3, "账号自助-是否开启注册", "sys.account.registerUser", "false", "Y", "是否开启用户注册"),
    (4, "用户管理-密码最小长度", "sys.user.passwordMinLength", "5", "Y", "用户密码最小长度"),
    (5, "用户管理-密码最大长度", "sys.user.passwordMaxLength", "20", "Y", "用户密码最大长度"),
    (6, "登录-是否单点登录", "sys.account.ssoEnabled", "false", "Y", "是否开启单点登录"),
]


# ============================================
# 通知公告(若依内置 2 条,首页 widget 直接可显示)
# (notice_id, title, type, content, status, create_by)
# notice_type: 1=通知, 2=公告
# ============================================
INIT_NOTICES = [
    (
        1,
        "RuoYi-Python v1.0.0 正式发布",
        "2",
        "**RuoYi-Python** 已完成 Phase 1+2+3.1 全部功能,欢迎使用!\n\n"
        "- 🎯 完整 RBAC 权限(用户/角色/菜单/部门/岗位)\n"
        "- 📚 字典管理 + 参数配置(带 Redis 缓存)\n"
        "- 📢 通知公告 + 操作日志\n"
        "- 🔐 数据权限 5 种 scope 全部实现\n\n"
        "下一阶段:定时任务 / 代码生成器 / 在线用户",
        "0",
        "admin",
    ),
    (
        2,
        "系统维护通知",
        "1",
        "本系统将于每周日凌晨 02:00-04:00 进行例行维护,期间可能短暂不可用,请合理安排工作时间。",
        "0",
        "admin",
    ),
]


async def seed_data() -> None:
    """启动时调用:建表 + 种子数据(幂等)"""
    async with AsyncSessionLocal() as db:
        try:
            # 1. 部门
            existing = (await db.execute(select(SysDept.dept_id))).scalars().all()
            existing_set = set(existing)
            for did, parent_id, name, order, leader, phone, email in INIT_DEPTS:
                if did in existing_set:
                    continue
                ancestors = "0" if parent_id == 0 else f"0,{parent_id}"
                db.add(
                    SysDept(
                        dept_id=did,
                        parent_id=parent_id,
                        ancestors=ancestors,
                        dept_name=name,
                        order_num=order,
                        leader=leader,
                        phone=phone,
                        email=email,
                        status="0",
                        del_flag="0",
                    )
                )
            await db.commit()

            # 2. 岗位
            existing_posts = (await db.execute(select(SysPost.post_id))).scalars().all()
            existing_post_set = set(existing_posts)
            for code, name, sort in INIT_POSTS:
                if code in existing_post_set:
                    continue
                db.add(SysPost(post_code=code, post_name=name, post_sort=sort, status="0"))
            await db.commit()

            # 3. 菜单
            existing_menus = (await db.execute(select(SysMenu.menu_id))).scalars().all()
            existing_menu_set = set(existing_menus)
            for row in INIT_MENUS:
                (mid, parent_id, name, order, path, component, is_frame, is_cache, mtype, visible, status, perms, icon, remark) = row
                if mid in existing_menu_set:
                    continue
                db.add(
                    SysMenu(
                        menu_id=mid,
                        parent_id=parent_id,
                        menu_name=name,
                        order_num=order,
                        path=path or "",
                        component=component or "",
                        is_frame=is_frame,
                        is_cache=is_cache,
                        menu_type=mtype,
                        visible=visible,
                        status=status,
                        perms=perms or "",
                        icon=icon or "#",
                        remark=remark or "",
                    )
                )
            await db.commit()

            # 4. 角色
            existing_roles = (await db.execute(select(SysRole.role_id))).scalars().all()
            existing_role_set = set(existing_roles)
            for rid, name, key, sort, scope, status in INIT_ROLES:
                if rid in existing_role_set:
                    continue
                db.add(
                    SysRole(
                        role_id=rid,
                        role_name=name,
                        role_key=key,
                        role_sort=sort,
                        data_scope=scope,
                        status=status,
                        del_flag="0",
                    )
                )
            await db.commit()

            # 5. 角色-菜单关联
            existing_rm = (
                await db.execute(select(SysRoleMenu.role_id, SysRoleMenu.menu_id))
            ).all()
            existing_rm_set = {(r[0], r[1]) for r in existing_rm}
            all_menu_ids = [r[0] for r in INIT_MENUS]
            for rid, mid in [(1, m) for m in all_menu_ids] + [(2, m) for m in COMMON_MENU_IDS]:
                if (rid, mid) in existing_rm_set:
                    continue
                db.add(SysRoleMenu(role_id=rid, menu_id=mid))
            await db.commit()

            # 6. 用户
            existing_users = (await db.execute(select(SysUser.user_id))).scalars().all()
            if not existing_users:
                db.add(
                    SysUser(
                        user_id=1,
                        dept_id=1,
                        user_name="admin",
                        nick_name="管理员",
                        email="admin@ry.com",
                        phonenumber="15888888888",
                        sex="0",
                        password=hash_password("admin123"),
                        status="0",
                        user_type="00",
                        del_flag="0",
                    )
                )
                db.add(
                    SysUser(
                        user_id=2,
                        dept_id=3,
                        user_name="ry",
                        nick_name="若依",
                        email="ry@qq.com",
                        phonenumber="15666666666",
                        sex="0",
                        password=hash_password("admin123"),
                        status="0",
                        user_type="00",
                        del_flag="0",
                    )
                )
                await db.commit()

            # 7. 用户-角色
            existing_ur = (await db.execute(select(SysUserRole.user_id, SysUserRole.role_id))).all()
            existing_ur_set = {(r[0], r[1]) for r in existing_ur}
            for uid, rid in [(1, 1), (2, 2)]:
                if (uid, rid) in existing_ur_set:
                    continue
                db.add(SysUserRole(user_id=uid, role_id=rid))
            await db.commit()

            # 8. 用户-岗位
            existing_up = (await db.execute(select(SysUserPost.user_id, SysUserPost.post_id))).all()
            existing_up_set = {(r[0], r[1]) for r in existing_up}
            for uid, pid in [(1, 1), (2, 4)]:
                if (uid, pid) in existing_up_set:
                    continue
                db.add(SysUserPost(user_id=uid, post_id=pid))
            await db.commit()

            # 9. 字典类型
            existing_dict_types = (await db.execute(select(SysDictType.dict_id))).scalars().all()
            existing_dt_set = set(existing_dict_types)
            for did, name, dtype, status, remark in INIT_DICT_TYPES:
                if did in existing_dt_set:
                    continue
                db.add(
                    SysDictType(
                        dict_id=did,
                        dict_name=name,
                        dict_type=dtype,
                        status=status,
                        remark=remark,
                    )
                )
            await db.commit()

            # 10. 字典数据
            existing_dict_data = (await db.execute(select(SysDictData.dict_type, SysDictData.dict_value))).all()
            existing_dd_set = {(r[0], r[1]) for r in existing_dict_data}
            for dtype, items in INIT_DICT_DATA.items():
                for dtype_, label, value, sort, css, list_cls, default, status in items:
                    if (dtype_, value) in existing_dd_set:
                        continue
                    db.add(
                        SysDictData(
                            dict_sort=sort,
                            dict_label=label,
                            dict_value=value,
                            dict_type=dtype_,
                            css_class=css,
                            list_class=list_cls,
                            is_default=default,
                            status=status,
                            remark="",
                        )
                    )
            await db.commit()

            # 11. 参数配置
            existing_configs = (await db.execute(select(SysConfig.config_id))).scalars().all()
            existing_cfg_set = set(existing_configs)
            for cid, name, key, value, ctype, remark in INIT_CONFIGS:
                if cid in existing_cfg_set:
                    continue
                db.add(
                    SysConfig(
                        config_id=cid,
                        config_name=name,
                        config_key=key,
                        config_value=value,
                        config_type=ctype,
                        remark=remark,
                    )
                )
            await db.commit()

            # 12. 通知公告
            existing_notices = (await db.execute(select(SysNotice.notice_id))).scalars().all()
            existing_notice_set = set(existing_notices)
            for nid, title, ntype, content, status, create_by in INIT_NOTICES:
                if nid in existing_notice_set:
                    continue
                db.add(
                    SysNotice(
                        notice_id=nid,
                        notice_title=title,
                        notice_type=ntype,
                        notice_content=content,
                        status=status,
                        create_by=create_by,
                        remark="",
                    )
                )
            await db.commit()

            logger.info(
                f"[init_db] 种子数据就绪:8 部门 / 4 岗位 / {len(INIT_MENUS)} 菜单 / 2 角色 / 2 用户 "
                f"/ {len(INIT_DICT_TYPES)} 字典类型 / {sum(len(v) for v in INIT_DICT_DATA.values())} 字典数据 "
                f"/ {len(INIT_CONFIGS)} 参数配置 / {len(INIT_NOTICES)} 通知公告"
            )
        except Exception as e:
            await db.rollback()
            logger.exception(f"[init_db] 种子数据初始化失败: {e}")
            raise


__all__ = ["seed_data"]
