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

## 单机任务减负

仅用于 Renewal。用 Python 3 和 PyYAML 在本地从当前镜像的原始 /rathena 快照生成独立 Mod，源目录须包含 db/re 下的 quest_db.yml、mob_db.yml 和清单中的原始 NPC 文件。输出目录必须尚不存在。

```bash
python3 tools/solo_quests.py "$SOURCE" runtime/build/ro-solo-quests
./tools/stack mod-check "$PWD/runtime/build/ro-solo-quests"
```

任务库按 Mob 或目标 Id 仅覆盖 Count。普通目标 1～3 保留，其他向上取五分之一，单目标上限 10，多目标每项和材料上限 5。Boss、禁杀和未核实的材料逻辑保留。solo_materials.json 依次记录任务号、物品号、原数量和行号，负行号为共用检查和扣除的参数行。脚本哈希变化时需重新核对。生成目录包含第三方脚本，仅留在本机。

由 RO-00 在无人在线的维护窗口备份现有客户端三文件、ro-zh-cn 和 enabled.txt，停服后将生成目录装入 runtime/world/state/mods/，启用 ro-solo-quests，运行 python3 tools/build_client.py --install 再启动。构建时从已启用 Mod 的 counts.json 同步任务日志与助手。回滚时停服移出 Mod、还原启用列表和客户端备份再启动。无需修改玩家数据库。检查地图服加载条数、NPC 重复报错、Alt+U 与 Alt+J。

## 怪物等级与血量

独立模组 `server/ro-mob-info` 通过地图服 OnInit 脚本设置 `show_mob_info: 5`（等级 4 加当前／最大 HP 1）。不依赖任务减负或中文词库，无需重建客户端。RO-00 用 `./tools/stack mod-check "$PWD/server/ro-mob-info"` 校验，停服后将整个目录放入 `runtime/world/state/mods/`，在模组列表启用 `ro-mob-info` 并启动世界。关闭后重启即撤销本层配置。

验收时检查地图服启动日志回读 `[ro-mob-info] show_mob_info=5`，并检查普通魔物的名牌。当前版本的 Mod 配置层不接受 battle_conf.txt。不要编辑自动生成的战斗配置，也不要在高级配置或其他 Mod 中重复覆盖这个键。
