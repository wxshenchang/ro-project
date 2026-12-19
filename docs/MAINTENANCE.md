# RO Project 开发与运维维护手册

> 适用对象：后续接手开发、汉化维护、模组扩展及线上运维的工程师  
> 基线提交：`f2a8d5b`（2026-12-19，`main` 分支）  
> 上游底座：Ragnarok Offline v1.8.8（rAthena Renewal + roBrowserLegacy + MariaDB）

---

## 1. 项目定位与整体架构

本项目基于开源 **Ragnarok Offline** 与 **rAthena / roBrowserLegacy**，打造面向亲友与养老玩家的 **全简体中文 Web 端仙境传说（Renewal）服务器**，核心原则：

- **非侵入式扩展**：绝不修改上游商业资产或 `app.asar`，所有汉化与功能均通过**补丁注入（`tools/build_client.py`）**、**独立模组（`client/`、`server/`）**、**Nginx 反向代理覆盖层**实现，可随时灰度开关或回滚。
- **数据与代码分离**：`runtime/` 目录存放数据库卷、账号存档、商业 GRF 客户端资源与运行状态，**严禁提交到 Git**。
- **网络与权限最小化**：公网入口仅暴露游戏 WebSocket/静态资源与受限自助注册接口；后台管理与点券充值接口严格限定于回环/局域网端口（`38613`）及独立密码认证。

```text
[浏览器用户]
   ├─ 游戏主站 (https://ro.example.com / :38612)
   │    ├─ /                  -> Nginx -> RemoteClient (:3338) -> WebSocket -> ragnarok-login/char/map
   │    └─ /register, /api/register -> Nginx -> ro-register.service (127.0.0.1:3340)
   └─ 管理后台 (https://roadmin.example.com / :38613，仅内网/受控代理)
        ├─ /                  -> Nginx (sub_filter 注入 /zh-admin.js) -> Ragnarok Offline Admin (:3339 / :38614)
        └─ /api/admin/cashpoints -> Nginx (注入 X-RO-Admin-Proxy: 1) -> ro-register.service (127.0.0.1:3340) -> ragnarok-db
```

---

## 2. 仓库目录结构

| 目录 / 文件 | 用途说明 |
| --- | --- |
| `localization/` | 全部简体中文词库（Git 版本管理，禁止放商业 GRF） |
| `localization/ui/` | 客户端 UI 与内置模组界面译文（共 4,484 条） |
| `localization/npc/` | 全量 NPC 对话与菜单译文（分批 + `common-npcs.json` + `missing-menus-and-mods.json`，共 205,819 条） |
| `localization/items/` | 物品名（`zh-CN.json` 29,439 条 + `extra-zh-CN.json` 1,446 条）与物品描述行（`desc-lines-zh-CN.json` 55,225 条） |
| `localization/monsters/zh-CN.json` | 魔物中文名（2,749 条） |
| `localization/skills/` | 技能名（1,858 条）与多行技能说明（`desc-zh-CN.json` 1,394 条） |
| `localization/maps/zh-CN.json` | 地图中文名（1,464 条）与进图横幅/世界地图配置（`map-signs.json`） |
| `localization/quests.json` | 任务三字段 `[标题, 摘要, 描述]`（11,361 条） |
| `localization/quest_guide.json` | 离线生成的任务攻略索引（交付 NPC、讨伐怪与刷怪点、材料来源、纯绑定道具白名单、938 个可接起始任务） |
| `localization/nameplates.json` | NPC 头顶名牌中文映射（5,663 条） |
| `localization/signboards.json` | GRF 浮空标牌韩/英→简中映射（122 条键，覆盖全部 `SignBoardList.lub` 与 `Sign_Data.lub`） |
| `localization/dynamic_templates.json` | 带 `{argN}` 占位符的动态 NPC 对话模板（751 条） |
| `client/display.js` | 注入至 `Online.js` 的核心显示层汉化与桥接代码（`roNPC`、`roMobName`、`roSignBoard`、`roQuest`、`roAutoHuntBridge`、`roQuestBridge`） |
| `client/ro-zh-cn/` | 简中界面 DOM 观察器模组（中文字体栈、登录页/角色页汉化、登录与切图背景原比例防拉伸） |
| `client/ro-population-zh/` | 假人生态（Population Engine）简体中文聊天词库与露天招牌 |
| `client/ro-auto-hunt/` | 全职业养老自动挂机模组（`Alt+H`）+ 随身仓库 + 满级负重 |
| `client/ro-quest-helper/` | 养老任务助手模组（`Alt+J`）：进行中攻略 / 可接任务推荐 / 过期任务道具清理 |
| `client/ro-town-services/` | 普隆德拉中央广场便民服务排布模组（挪移传送员等 + 洗点/无损拆卡/租借/铂金技能/三商店） |
| `client/ro-cash-shop/` | 独立在线点券商城模组（`db/item_cash.yml` + 只读水位自动到账 NPC + 商城大使） |
| `client/admin-zh-cn/` | 管理后台中文词表与前端注入脚本源文件（线上部署于 `/var/www/ro-admin-zh/`） |
| `server/` | 服务端配置与纯服务端模组（如 `ro-mob-info`、`ro-solo-quests` 等） |
| `tools/` | 构建、校验、备份、账号注册与运维脚本 |
| `tests/` | 单元测试（39 个 `unittest` 用例）与 Chrome 无头浏览器冒烟测试（`tests/browser.cjs`） |
| `docs/` | 专题文档与交接记录（`network.md`、`map-signs.md`、`terminology-audit.md`、`CODEX-HANDOFF.md`） |
| `runtime/` | **仅运行态，严禁入库**：游戏世界、容器数据卷、GRF、日志与临时任务目录 |

---

## 3. 已开发功能与模组总览

### 3.1 全量简体中文汉化体系
1. **显示边界注入（`tools/build_client.py` + `client/display.js`）**：
   - 在 `roBrowserLegacy` 打包产物 `Online.js` 上按 SHA-256 锁定版本校验后精确打补丁，绝不破坏协议字节、装备属性或菜单索引。
   - **NPC 对话与菜单（`roNPC`）**：支持精确查表、自动去首尾空格保留缩进（修复 `common-npcs` 的 `" ~ Towns"` 等带空格菜单）、多行拆行翻译、`{character_name}` 替换、常见动态句式（`roCommonNpcDynamic`）及 751 条前缀索引正则模板（`roNpcTemplateMatch`）。
   - **怪物等级与血量（`roMobName` + `ro-mob-info` / `show_mob_info: 5`）**：服务端开启等级+血量显示，客户端保留 `Lv.XX` 前缀与 `(HP/MaxHP)` 后缀并翻译怪物名（如 `Lv.22 白鼠 (356/356)`）。
   - **右侧任务追踪栏汉化**：在任务讨伐包中按 `mobGID` 将 `mobName` 自动替换为中文。
   - **浮空标牌全汉化（`roSignBoard` + `localization/signboards.json`）**：钩住 `DB.getTranslatedSignBoard`，覆盖全部韩文/英文浮空招牌（如 `낙원단 주화서비스` → 乐园团硬币服务、`Paramarket` → 帕拉市场）。
   - **登录与切图背景原比例显示（`client/ro-zh-cn/client/index.js`）**：单图采用 `background-size: contain` 居中，4×3 分块登录图锁定 `4:3` CSS Grid 无缝居中，四周深色衬底（`#0b0d12`），消除宽屏拉伸变形。
   - **全量译名核对（DeepSeek 全量核对已合入 `8023378`）**：已清理 10,213 条硬音译物品名（如 `955 Worm Peeling` → 虫皮）、44 条错译怪物名、91 条任务与 1,089 条 NPC 怪物名分裂。

### 3.2 养老与体验增强模组（均位于 `runtime/world/state/mods/`，可在后台独立开关）

| 模组名 | 快捷键 / 入口 | 核心功能说明 |
| --- | --- | --- |
| `ro-zh-cn` | 自动生效 | 简中界面、中文字体栈、登录/角色界面汉化、登录与切图背景防拉伸 |
| `ro-population-zh` | 自动生效 | 假人生态中文聊天与中文露天商店招牌 |
| `ro-player-speed` | 移动设置面板 / `@rospeed` | 在「移动设置」中内嵌 `1.0x / 1.25x / 1.5x / 2.0x` 移速下拉选择 |
| `ro-auto-hunt` | `Alt + H` / 右上角按钮 | 全职业自动挂机（普攻+技能/纯技能、指向/地面/自身技能、咏唱保护、喝红喝蓝/治愈/逃脱、脱战坐下与可调起身阈值、地面掉落与宝箱自动拾取、防卡怪黑名单、城镇/切图/阵亡安全停机）、一键 600 格随身仓库、登录自动满级负重（`ALL_INCCARRY Lv.10`） |
| `ro-quest-helper` | `Alt + J` / 右上角按钮 | **进行中任务**（交付 NPC 坐标、击杀怪等级与同副本优先刷怪点、材料掉落/商店/采集来源、一键地面寻路、一键直达、主线二次确认安全完结/放弃）；**可接任务**（938 个过滤中间步骤与 GM 地图的起始任务，按角色等级与 4 大分类智能推荐，服务端 `avail` 实时排除已接/已完成）；**清理道具**（仅白名单 + 服务端 `IT_ETC` 二次校验）。原版 `Alt+U` 保留纯净原版中文描述方便核对 |
| `ro-town-services` | 普隆德拉广场 `y=182` | 自动将 `common-npcs` 的传送员/治疗师/转职大师/造型师移至宽阔空地防遮挡；新增全中文**洗点导师**（免费）、**无损拆卡工匠**（5,000 赞尼不爆装不爆卡）、**坐骑推车租借**（免费）、**铂金技能导师**、以及广场西侧三大补给商店（杂货药水、箭矢属性卷轴、精炼矿石） |
| `ro-cash-shop` | 右上角「商城」 / `@cash` / `(170,182)` 商城大使 | 独立在线点券商城（`db/item_cash.yml` 六大专区：热销、强化卷轴、补给消耗、永久装备、限定外观、新人特惠）；使用只读 `SELECT` + `#RO_CASH_LAST_ID` 水位防重机制，对接管理后台实时发放 `#CASHPOINTS` |
| `ro-solo-quests` | 自动生效 | 复兴后副本与任务的单人化门槛调整及中文引导覆盖 |
| `ro-mob-info` | 自动生效 | 地图服启动时启用 `show_mob_info: 5`（怪物等级 + 血量数值） |

### 3.3 账号自助注册与管理后台点券充值
- **自助注册服务（`ro-register.service`，`tools/register_server.py`，仅监听 `127.0.0.1:3340`）**：
  - 提供 `/register` 与 `/api/register`（支持邀请码、频率限制、账号上限，仅创建非 GM 账号）。
  - 提供内部管理接口 `/api/admin/cashpoints`（**强制校验 `X-RO-Admin-Proxy: 1`**，仅由 `38613` 管理端口 Nginx 注入；公网 `38612` 端口返回 `403` 严格拦截）。
- **管理后台中文界面与点券充值（`/var/www/ro-admin-zh/zh-admin.js` + `/etc/nginx/conf.d/ro-admin.conf`）**：
  - 访问 `https://roadmin.example.com`（或 `http://10.0.0.10:38613/`），右上角金色 **`💎 点券充值`** 按钮即可查看全部账号/角色/在线状态/点券余额，支持 `+100 / +500 / +1000 / +5000` 快捷充值、自定义正负数增减、备注及最近 25 条充值流水。
  - **离线账号**：直接写入 MariaDB `acc_reg_num`（同步更新 `#CASHPOINTS` 与 `#RO_CASH_LAST_ID` 防重复发放）。
  - **在线账号**：写入 `ro_cash_topup` 队列，由 `ro-cash-shop` 每 5 秒轮询（或登录 / `@cash` / 商城大使）在地图服内存中实时入账并弹出金色提示，杜绝下线覆盖回滚。

---

## 4. 线上服务、端口与常用运维命令

### 4.1 服务与端口清单
| 服务 / 组件 | 类型 | 监听地址 | 职责 |
| --- | --- | --- | --- |
| `ro-world.service` | systemd | `:3338` (游戏) / `:3339` (后台) | Ragnarok Offline 主进程，托管 4 个容器（`ragnarok-db`/`login`/`char`/`map`）与 RemoteClient |
| `ro-register.service` | systemd | `127.0.0.1:3340` | 玩家自助注册与管理后台点券充值 API |
| `nginx` | systemd | `:38612` (游戏) / `:38613` (管理后台) | 反向代理、访问控制、管理页中文脚本注入 |

### 4.2 日常检查与启停命令
```bash
# 1. 查看系统服务与 4 个游戏容器状态
sudo systemctl is-active ro-world.service ro-register.service nginx
./tools/stack status

# 2. 查看地图服 / 登录服日志（排查 NPC 脚本或 DB 加载问题）
./tools/stack logs map | tail -n 50
env RAGNAROK_OFFLINE_HOME="$PWD/runtime/world" \
    RAGNAROKMAC_STATE="$PWD/runtime/world/state" \
    NEBULA_HOME="$PWD/runtime/world/nebula" \
    ./runtime/world/runtime/bin/docker-slim logs ragnarok-map 2>&1 | grep -iE 'error|warning' | tail -n 30

# 3. 安全重启游戏世界（务必先 reset-failed 防止触发 systemd 重启次数上限）
sudo systemctl reset-failed ro-world.service || true
sudo systemctl restart ro-world.service

# 4. 只读查询 MariaDB（必须重定向 </dev/null 防止 docker-slim exec 挂起）
env RAGNAROK_OFFLINE_HOME="$PWD/runtime/world" \
    RAGNAROKMAC_STATE="$PWD/runtime/world/state" \
    NEBULA_HOME="$PWD/runtime/world/nebula" \
    ./runtime/world/runtime/bin/docker-slim exec -i ragnarok-db \
    mariadb --defaults-extra-file=/run/ragnarok-private/database.cnf \
    --protocol=TCP -h127.0.0.1 ragnarok -e "SELECT account_id, userid FROM login LIMIT 10;" </dev/null
```

---

## 5. 标准开发、测试与发布流程

### 5.1 修改汉化词库或 `client/display.js` / `tools/build_client.py`
```bash
# 1. 若修改了任务/怪物/物品词库，建议同步重建任务攻略索引
python3 tools/build_quest_guide.py --stats

# 2. 运行语法校验与全量单元测试（当前 39/39 通过）
node --check client/display.js
python3 -m unittest discover -s tests -v

# 3. 停服 -> 重建并安装客户端补丁 -> 启动服务 -> 浏览器冒烟测试
sudo systemctl stop ro-world.service
python3 tools/build_client.py --install
sudo systemctl reset-failed ro-world.service || true
sudo systemctl start ro-world.service
sleep 4
./tools/stack status
node tests/browser.cjs
```

### 5.2 新增或更新自定义模组（`client/<mod-name>/`）
```bash
# 1. 校验模组结构与清单（mod.json / npc / db / client）
./tools/stack mod-check "$PWD/client/<mod-name>"

# 2. 同步至运行态目录并确保写入 enabled.txt
rm -rf runtime/world/state/mods/<mod-name>
cp -a client/<mod-name> runtime/world/state/mods/<mod-name>
grep -qx '<mod-name>' runtime/world/state/mods/enabled.txt || echo '<mod-name>' >> runtime/world/state/mods/enabled.txt

# 3. 重启 ro-world.service（必须重启以刷新 RemoteClient 内存缓存和地图服 NPC/DB）
sudo systemctl reset-failed ro-world.service || true
sudo systemctl restart ro-world.service
```

### 5.3 修改管理后台中文层或点券 API
- 修改 `tools/register_server.py` 后：跑 `python3 -m unittest tests/test_register_server.py -v`，再 `sudo systemctl restart ro-register.service`。
- 修改 `/var/www/ro-admin-zh/zh-admin.js` 后：跑 `node --check /var/www/ro-admin-zh/zh-admin.js`，必要时更新 `/etc/nginx/conf.d/ro-admin.conf` 中 `?v=` 版本号后执行 `sudo nginx -t && sudo systemctl reload nginx`。

---

## 6. 关键开发规范与踩坑备忘（维护必读）

1. **客户端插件导出签名**：Ragnarok Offline 插件入口必须是 `export default function init(parameters, api)`，`api` 是**第 2 个参数**（写反会导致静默不生效）。
2. **RemoteClient 静态缓存**：`runtime/world/state/assets/plugins/` 下的 JS 会被 RemoteClient 缓存在内存中，更新插件后**必须重启 `ro-world.service`**，且玩家浏览器需 `Ctrl + F5` 强刷。
3. **rAthena 模组 SQL 沙箱限制**：地图服执行 `query_sql` 使用只读账号 `ragnarok_mods`（仅允许对非 `login` 表执行 `SELECT`，禁止 `CREATE/INSERT/UPDATE`）。需要写回状态的模组请使用 rAthena 账号/角色持久化变量（如 `#CASHPOINTS`、`#RO_CASH_LAST_ID`）配合只读 `SELECT` 水位机制。
4. **rAthena `explode()` 返回值陷阱**：`explode(.@arr$, .@str$, ",")` 返回 `0`（不返回数组长度），必须先 `deletearray .@arr$;` 再用 `.@n = getarraysize(.@arr$);`。
5. **避免 `conf/groups.yml` 冲突**：rAthena 不允许多个模组在 group 0 重复声明同名指令，自定义玩家指令统一在 NPC 脚本里使用 `bindatcmd "<cmd>", "...", 0, 99;` 实现（无需写 `groups.yml`）。
6. **词表键冲突校验**：`tools/build_client.py` 加载 `localization/ui/*.json` 和 `localization/npc/*.json` 时会检查跨文件同名键冲突，新增词条前先检查是否已存在，并跑 `python3 -m unittest discover -s tests -v` 验证。
7. **玩家背包容量**：数据库 `char.inventory_slots` 已统一扩充为 `200`（列默认值与存量角色同步修改），随身仓库 600 格通过 `ro-auto-hunt` 的 `@roautohunt storage` 打开。
8. **待持续优化项（已知非阻塞）**：
   - `localization/monsters/zh-CN.json` 与部分台服/国服旧端存在习惯译名差异（详见 `runtime/deepseek-term-audit/output/AUDIT_REPORT.md` §7），后续可按需微调。
   - 极少数脚本运行时拼接玩家名/数值的动态对话若偶遇英文，可直接补充到 `localization/dynamic_templates.json` 或 `client/display.js`。
