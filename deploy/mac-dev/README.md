# Mac 端操作指南

本目录的文件需要复制到 **局域网内的 Mac 电脑** 上运行,用于提供 MySQL 和 Redis 服务。

## 一次性操作(Mac 端)

### 1. 准备目录

在 Mac 上随便找个位置建个目录,例如:

```bash
mkdir -p ~/ruoyi-dev && cd ~/ruoyi-dev
```

把下面两个文件复制过去(任选一种方式):
- U 盘 / 网盘 / AirDrop 传过去
- 用 `scp`(如果你 Mac 开了远程登录):
  ```bash
  # Windows PowerShell 端执行
  scp D:\ruoyi-python\deploy\mac-dev\docker-compose.yml user@<Mac_IP>:~/ruoyi-dev/
  scp D:\ruoyi-python\deploy\mac-dev\init.sql user@<Mac_IP>:~/ruoyi-dev/
  ```
- 直接复制文件内容粘贴

### 2. 启动服务

```bash
cd ~/ruoyi-dev
docker compose up -d          # 后台启动
docker compose ps             # 查看状态
docker compose logs -f mysql  # 看启动日志(首次启动会跑 init.sql,稍等)
```

健康检查通过后:
```bash
docker exec -it ruoyi-mysql mysql -uroot -pruoyi@123 -e "SHOW DATABASES;"
# 应该能看到 ruoyi_python 库

docker exec -it ruoyi-redis redis-cli ping
# 应该返回 PONG
```

### 3. 查看 Mac 的 IP 地址

```bash
# 方法 1:用 ifconfig
ifconfig | grep "inet " | grep -v 127.0.0.1

# 方法 2:更简单
ipconfig getifaddr en0     # Wi-Fi
# 或者
ipconfig getifaddr en1     # 有线网
```

会得到一个类似 `192.168.1.100` 的 IP,**记下来,Windows 那边要用**。

### 4. macOS 防火墙放行(关键!)

如果 Windows 连不上,大概率是防火墙挡住了:

**图形界面:**
`系统设置` → `网络` → `防火墙` → 允许下列应用接受传入连接 → 添加 `Docker` 或 `Python` → 允许

**命令行:**
```bash
# 临时关闭防火墙(测试用,生产环境别这样)
sudo /usr/libexec/ApplicationFirewall/socketfilterfw --setglobalstate off

# 推荐:只放行 3306 和 6379 端口
sudo /usr/libexec/ApplicationFirewall/socketfilterfw --add /Applications/Docker.app/Contents/MacOS/Docker
sudo /usr/libexec/ApplicationFirewall/socketfilterfw --unblock /Applications/Docker.app/Contents/MacOS/Docker
```

### 5. 测试从 Windows 能连上

在 **Windows PowerShell** 端执行:

```powershell
# 测试 MySQL 端口
Test-NetConnection -ComputerName 192.168.1.100 -Port 3306
# 应该看到 TcpTestSucceeded : True

# 测试 Redis 端口
Test-NetConnection -ComputerName 192.168.1.100 -Port 6379
# 应该看到 TcpTestSucceeded : True
```

通了之后,Windows 这边的 `.env` 文件配置:

```env
DATABASE_URL=mysql+aiomysql://ruoyi:ruoyi@123@192.168.1.100:3306/ruoyi_python
REDIS_URL=redis://192.168.1.100:6379/0
```

把 `192.168.1.100` 换成你 Mac 的实际 IP。

## 日常操作

```bash
# 查看运行状态
docker compose ps

# 看日志
docker compose logs -f              # 所有服务
docker compose logs -f mysql        # MySQL 日志
docker compose logs --tail=100 redis # Redis 最近 100 行

# 进入容器调试
docker exec -it ruoyi-mysql bash
docker exec -it ruoyi-redis sh

# 重启某个服务
docker compose restart mysql

# 停止(不删数据)
docker compose stop

# 停止并清理(⚠️ 会删数据卷)
docker compose down -v
```

## 数据备份

```bash
# 备份 MySQL
docker exec ruoyi-mysql mysqldump -uroot -pruoyi@123 ruoyi_python > backup_$(date +%Y%m%d).sql

# 恢复 MySQL
cat backup_20260628.sql | docker exec -i ruoyi-mysql mysql -uroot -pruoyi@123 ruoyi_python

# 备份 Redis(可选,Redis 一般是缓存,丢了能重建)
docker exec ruoyi-redis redis-cli SAVE
docker cp ruoyi-redis:/data/dump.rdb ./redis_backup.rdb
```

## 故障排查

| 症状 | 排查 |
|---|---|
| Windows 连不上 3306 | 看 Mac 防火墙;看 `docker compose ps` MySQL 是否 healthy;看 IP 是否对 |
| MySQL 启动慢 | 首次启动要初始化数据,等 1-2 分钟,看日志 `docker compose logs mysql` |
| MySQL 中文乱码 | 容器已配 utf8mb4,检查 Windows 端连接字符串 `charset=utf8mb4` |
| Redis 连不上 | `protected-mode no` 已设,看端口 `docker port ruoyi-redis` |
| 容器启动失败 | `docker compose logs --tail=200` 看错误 |

## 安全提醒

这个配置是**局域网开发用**,安全措施做了基础级:
- ✅ MySQL 有 root 密码
- ✅ Redis 用 `protected-mode no`(因为绑定了 0.0.0.0)+ 无密码(局域网)

**⚠️ 不要把 Mac 的 3306/6379 端口暴露到公网!**

如果要上生产,必须:
1. 改强密码
2. MySQL 限定允许连接的 IP
3. Redis 加 `requirepass`
4. 上 SSL/TLS

---

有问题随时叫我 🚀