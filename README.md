# RO 简体中文亲友服

Renewal 服务端与简中浏览器客户端已在 Ubuntu 上运行。本机通过 http://127.0.0.1:3338/ 打开游戏。同一可信局域网的玩家用 Edge 或 Chrome 打开 http://10.0.0.10:38612/ ，仅允许 10.0.0.0/24，HTTP 未加密。公网映射未启用。不要把管理地址、账户文件或备份发到群里。

## 查看当前状态

在这台主机的项目目录执行以下命令。

```bash
systemctl status ro-world.service --no-pager
./tools/stack status
./tools/stack hosting-check
systemctl list-timers ro-backup.timer
```

管理地址保存在 `runtime/world/state/headless-admin.url`，只供本机所有者使用，每次启动都会变更。远程管理先做 SSH 端口转发 `ssh -L 3339:127.0.0.1:3339 ro@10.0.0.10`，再通过安全渠道在本机读取地址。不要映射 3339。玩家登录使用单独的普通账号，已建的 player01、player02 和 GM 凭据分文件存于 `runtime/credentials/`，目录仅本机用户可读。创建其他玩家可执行 `python3 tools/accounts.py --create 用户名`，用户名使用 4 到 23 个英文字母、数字、连字符或下划线。此操作可能会短暂停服，请避开游玩时间。

## 游戏资源与联机

1. 本机已导入用户提供的 kRO data.grf，日常启动无需重复导入。更换资源时仅导入允许在此环境使用的资源。可把客户端存放在 `runtime/assets/` 或其他长期可读目录。主文件为 data.grf，可选 rdata.grf、official_data.grf、BGM。资源仅按路径引用，导入后不要移走。
2. 执行 `./tools/import-assets runtime/assets` 检查索引和起始地图。检查通过且处于维护时段时，用 `./tools/import-assets runtime/assets --apply` 停服、应用配置并验证本机资源服务。配置失败时脚本恢复原设置并重新启动。格式检查无法证明资源完整、兼容或具有使用授权。
3. 先在本机用 Chrome 打开 http://127.0.0.1:3338/ ，创建账号对应的角色，验证新手船、任务、存档和中文。该地址在缺少资源时不会监听。检查 `./tools/stack hosting-check` 的账号安全检查，确认无默认密码。
4. 局域网已开放，配置和回退见 [联机步骤](docs/network.md)。用 [Windows 实机用例](tests/windows.json) 分别检查 Win10、Win11 上的 Edge 和 Chrome。新用户默认帧率上限为 60，已有用户的画面设置保留。上限不保证在所有显卡上都能达到。
5. 低密度假人默认开启，密度为 25%，上限 100。实际数量随玩家位置变化。进入地图后验证城镇摆摊、野外活动，向假人发送私聊 `party` 并在 60 秒内邀请入队。服务端默认经验、掉落倍率未改。

## 维护

- 开机启动由 ro-world.service 管理。使用 `sudo systemctl restart ro-world.service` 重启，正常关闭需要等角色及数据库写入完成。仅此服务获得 kvm 附加组。无素材时只启动管理页与后端服务，运行时由项目内的 tools/stack 管理。
- 每天本地时间 04:30 备份，保留最近七个备份日。上游全量备份会短暂停止并恢复游戏服务。可用 `sudo systemctl start ro-backup.service` 手动触发，同日新备份通过验证后会替换旧备份。备份只在本机，无法防止主机硬盘故障。
- `python3 tests/restore.py` 把最近备份恢复到隔离 Docker 临时数据库，核对账号和角色数后清理。正式恢复会覆盖当前存档，应先另存当前备份，维护时通过本机管理页的 Save data 恢复经检查的归档。游戏素材、主机凭据和部署单元需单独保管。
- 更新词库后运行 `python3 tools/check_translations.py` 查看 `runtime/build/missing.json`。它扫描新手学院和乐园团教程脚本中的静态对话、任务编号、NPC 名称及各组件 HTML 文本。结果是待核对项，未覆盖动态文本与图片，不能据此计算全游戏翻译率。执行 `python3 tools/build_client.py` 构建校验，维护停机后加 `--install` 安装。若发行包的浏览器代码指纹变化，构建会停止。先审核新版本再调整补丁。
- `./tools/test` 测试配置、词库、上游资源服务、Chrome 和两个本机测试账户。需要已启动的世界、项目内的上游源码、Google Chrome 和 Playwright Core。避免在玩家在线或备份期间运行真实登录测试。

## 复现部署

本机安装已完成。下列命令仅供同路径、同用户的新 Ubuntu 环境重建，要求 x86-64、KVM、systemd、Python 3.12、Node 22、curl 和带沙箱助手的 Google Chrome。上游无界面模式仍标为实验性。脚本未改动全局沙箱策略。

```bash
python3 tools/bootstrap.py
npm install --prefix runtime/browser --no-audit --no-fund playwright-core@1.66.1
python3 tools/build_client.py --install
./tools/stack mod-enable ro-zh-cn
sudo install -m 644 deploy/ro-{world.service,backup.service,backup.timer} /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now ro-world.service ro-backup.timer
# 仅首次初始化空白世界
python3 tools/accounts.py --secure-gm
./tools/stack secure-services --ram 4096
python3 tools/accounts.py --create player01
python3 tools/accounts.py --create player02
```

版本与来源见 [锁定清单](deploy/release.json) 和 [上游 v1.8.8](https://github.com/Flux159/ragnarokoffline.app/releases/tag/v1.8.8)。项目将运行时与源码分开。应用安装在用户目录下的 .local/opt/ragnarok-offline-1.8.8，避免 Chromium 的沙箱助手解析带空格的程序路径失败。配置、数据库虚拟盘、词库构建结果和凭据都在本项目忽略的 runtime 内。上游源文件在 upstream 中。相关上游组件及改编词库遵循各自开源许可，参考 [来源说明](localization/glossary/README.md)。项目不包含商业客户端 GRF、图像或音乐。
