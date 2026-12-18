# Linux 离线配置

针对 [Flux159/ragnarokoffline.app v1.8.8](https://github.com/Flux159/ragnarokoffline.app/tree/v1.8.8)，仅用 Python 3.8+ 标准库。由 RO-00 在应用完全退出后操作。先备份已有世界。以下路径按实际位置替换。

```bash
export RAGNAROK_OFFLINE_HOME="$HOME/.local/share/Ragnarok Offline"
unset RAGNAROKMAC_STATE
python3 server/configure.py --data-dir "$RAGNAROK_OFFLINE_HOME" --assets-dir "/path/to/client"
```

默认只列出变更字段。复核后在同一命令末尾加 `--apply`。启动时保持相同环境，给上游程序传 `--headless --admin-host 127.0.0.1`。管理页默认 3339，游戏页默认 3338。终端及 `state/headless-admin.url` 中的地址带管理令牌，不要公开或写入共享日志。首次进入管理页的 Accounts 创建账号，游戏内注册已关闭。工具本身不启动程序、不访问网络、不创建账号。

- `client.json` 设置本机托管和 VM 4096 MiB。资源目录顶层必须有非空可读的 data.grf，可选 rdata.grf、official_data.grf 和 BGM，忽略大小写。重新指定目录会清空缺失的可选路径和旧 fallback_grf。仅检查路径和可读性，未验证 GRF 格式或版本。
- `state/settings.json` 选择 Renewal，关闭开放注册、自动更新、退出安装更新、Discord 状态及世界公告。仅本机托管控制游戏监听范围，不保证上游程序无出站流量。保留未管理字段，包括文本编码和倍率。
- `population/low.json` 采用上游界面可选的 25% 密度、100 人上限。上限不代表实际在线数。检测到高级人口覆盖项或 `state/prerenewal` 标记时拒绝写入，请先在应用里确认高级配置及世界版本。
- 原文件备份在 `state/ro-backup-*/`，仅备份有改动的已有文件。逐个文件原子替换，两个文件之间没有事务。异常中断后保持停机，复核并重跑或将备份中的 settings.json 还原到 state/、client.json 还原到数据根目录。首次创建的文件没有旧版备份。备份同样可能含敏感信息。

配置依据为上游 electron/main.js、electron/settings-store.js、electron/hosting-policy.js、electron/population-conf.js、src/settings.html 和 stack/src/cmds.rs。

```bash
python3 -m unittest discover -s tests -p 'test_server*.py' -v
```
