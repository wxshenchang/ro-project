# 局域网与外网验收

当前仅开放局域网玩家入口 http://10.0.0.10:38612/ 。应用与管理服务仍绑定回环。第 3 步起为可选公网方案，尚未启用。

1. 检查 `./tools/stack hosting-check`、`./tools/stack status`、`./tools/stack mods` 和本机管理页。确认本机账号策略通过、客户端加载中文包、普通玩家能进地图。检查防火墙，确保 3339、3306、5121、6121、6900、8888 均只允许回环。不要打开应用的 LAN 开关。
2. 局域网使用 `deploy/ro-lan.nginx.conf`，安装到 `/etc/nginx/conf.d/ro-lan.conf` 后执行 `sudo nginx -t && sudo systemctl reload nginx`。只允许 10.0.0.0/24，HTTP 不加密。关闭局域网时移除该站点配置并校验、重载。用两台 Windows 设备分别登录，验证切图、组队、中文聊天、重新登录。检查三个 WebSocket 连接均为同源路径。
3. 若另行授权公网部署，先用 `deploy/ro.nginx.conf` 替换局域网站点配置并校验、重载，勿同时加载两份配置。在 VPS 检查 Caddy 已有站点与端口。先限制 FRP 的 38612 仅 VPS 回环可访问，包括 IPv6，避免绕过 Caddy。保留原有 443 和其他服务。通过 Caddy 的 hash-password 交互输入独立访问口令，用每人一行“用户名 密码哈希”的形式保存到 /etc/caddy/ro-users，限 Caddy 和管理员读取。访问口令与游戏密码分开。
4. 将 `deploy/ro.caddy` 作为独立站点并入 VPS 的 Caddyfile。先备份、执行 caddy validate，成功后再平滑重载。检查无凭据请求为 401。通过主机既有 FRP 管理器导入 `deploy/frp.json`，先确认映射未启用且端口无冲突。不要手改自动生成的 frpc.toml。
5. 内网验证完成后才启用这一条映射并应用。外网使用 https://ro.example.com/ 和独立认证。验证没有凭据就无法获取文件或建立 WebSocket、外部不能直连 38612、管理端口不可达、两个普通账号可登录同一地图。检查其他映射仍在线。上游内置的 Cloudflare 邀请网关和 FRP 是独立机制，前者的邀请撤销及限流不会自动应用到 FRP。
6. 回退时先关闭并应用这一条映射，恢复 Caddy 原有站点配置，移除本次新增的 Nginx 站点。分别校验并重载，检查原有服务和本机角色存档仍可用。
