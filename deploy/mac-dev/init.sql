-- =====================================================
-- RuoYi-Python 初始化数据库脚本
-- 仅在 MySQL 容器首次启动时自动执行(docker-entrypoint-initdb.d)
-- 创建应用专用用户 + 数据库(实际库已通过 MYSQL_DATABASE 自动创建)
-- =====================================================

-- 创建应用用户(代替 root,生产更安全)
CREATE USER IF NOT EXISTS 'ruoyi'@'%' IDENTIFIED BY 'ruoyi@123';

-- 给应用用户授权
GRANT ALL PRIVILEGES ON ruoyi_python.* TO 'ruoyi'@'%';

-- 允许 ruoyi 用户创建数据库(代码生成器可能用到)
GRANT CREATE ON *.* TO 'ruoyi'@'%';

-- 刷新权限
FLUSH PRIVILEGES;

-- =====================================================
-- 备注:
-- - 上面这个 init.sql 是「Docker 首次启动时」执行的
-- - 如果容器已经跑过,要重置可以:
--     docker compose down -v   # 注意 -v 会清空数据卷
--     docker compose up -d
-- - Windows 端连接信息:
--     用户: ruoyi (推荐) 或 root
--     密码: ruoyi@123
--     库名: ruoyi_python
--     地址: <Mac 的局域网 IP>,例如 192.168.1.100
-- =====================================================