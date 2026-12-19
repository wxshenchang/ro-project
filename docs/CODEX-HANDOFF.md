# Codex 交接文档（RO Project）

> 更新时间：2026-12-19 14:35 (UTC+8)  
> 交接方：AGY（`worker/agy`）→ 接手方：Codex（`worker/codex`）  
> 当前 `main` 与 `worker/agy` 最新提交：**`a1b3cb1`**（已同步并部署上线，工作区干净）

---

## 1. 当前线上状态与分支基线

- **主仓库**：`/srv/ro-project`（`main` = `a1b3cb1`）
- **Codex 工作树**：`/srv/ro-project/.worktrees/codex/`（接手前请先 `git merge --ff-only main` 同步至 `a1b3cb1`）
- **线上服务**：`ro-world.service`、`ro-register.service`、`nginx` 均为 `active`；4 个容器（`ragnarok-db`、`ragnarok-login`、`ragnarok-char`、`ragnarok-map`）均为 `Up`。
- **运行时配置**：
  - `runtime/world/state/settings.json` 已设置 `"custom_battle_conf": "show_mob_info: 5\n"`（怪物名牌显示 `Lv.XX 中文名 (HP/MaxHP)`）。
  - MariaDB `char.inventory_slots` 默认值及存量角色均已扩充为 `200`。
  - 已安装的自定义模组（`runtime/world/state/mods/`）：
    1. `ro-zh-cn`（简中基础汉化与界面适配）
    2. `ro-population-zh`（假人生态简中台词）
    3. `ro-player-speed`（移动设置内嵌 1.0x~2.0x 移速下拉 + `@rospeed`）
    4. `ro-auto-hunt`（`Alt+H` 全职业养老自动挂机 + 随身 600 格仓库 + 登录自动给满级负重 + 坐下/起身双阈值面板）
    5. `ro-quest-helper`（`Alt+J` 养老任务助手：进行中任务攻略/材料来源/地面寻路/一键直达/安全一键完成/过期绑定任务道具清理 + **可接任务**按等级与分类智能推荐）

---

## 2. 本阶段已完成并部署的核心工作（`f699216` ~ `a1b3cb1`）

1. **第 9~12 批全量译文合并上线（`f699216`）**：技能描述（1,394）、物品描述行（55,225）、新增物品（1,446）、任务（11,361）、动态模板（751）、NPC/名牌/UI 均已合入并打包至客户端。
2. **养老任务助手 `ro-quest-helper`（`ebc276f` ~ `7d6dcf4`）**：
   - `tools/build_quest_guide.py` → `localization/quest_guide.json`（5,285 任务攻略、4,710 交付 NPC、671 讨伐、317 材料、238 掉落/商店/采集来源、117 纯绑定任务道具白名单、938 真正起始可接任务）。
   - 修复了原版 `Alt+U` 保留纯中文描述、`<NAVI>` 寻路切地图视图、`ro_quest_helper.txt` 放行室内/学院地图及 rAthena `explode()` 需配合 `getarraysize()` 的问题。
   - 「可接任务」严格过滤连锁中间步骤、隐藏 NPC、GM 地图与超等级/未达标任务，并修复了重入渲染死循环与卡顿。
3. **自动挂机助手 `ro-auto-hunt`（`f783367`）**：
   - 在界面暴露了 **HP / SP 起身恢复阈值**（`restUntilHp` / `restUntilSp`），坐下回血时状态栏显示 `HP 68%→90% / SP 100%→85%`。
4. **怪物等级血量、追踪栏汉化与白鼠统一（`a1b3cb1`）**：
   - 开启 `show_mob_info: 5`，`client/display.js` 新增 `roMobName()` 保留 `Lv.XX` 与 `(HP/MaxHP)` 同时显示中文怪物名。
   - `tools/build_client.py` 在任务讨伐包中自动把 `hunt.mobName` 替换为中文（修复右侧任务追踪栏英文怪名）。
   - 统一 `Tarou` 译名为 `白鼠`（任务 + NPC）。
   - `tools/build_quest_guide.py` 选刷怪点时优先同副本/同区域前缀（如地下水道白鼠定位 `prt_sewb2` 而非 `mjo_dun01`）。

---

## 3. 待 Codex 接手与跟进的事项

### 3.1 验收并合入 DeepSeek 全量译名核对结果（重点）
已导出全量译名核对包给 DeepSeek：
- **目录**：`/srv/ro-project/.worktrees/agy/runtime/deepseek-term-audit/`
- **规范**：`AUDIT_RULES.md`
- **待交付目录**：`output/`（包含 `monsters_patch.json`、`items_patch.json`、`items_extra_patch.json`、`quests_patch.json`、`npc_patch.json`、`AUDIT_REPORT.md`）

**DeepSeek 完成后，Codex 验收与合入流程**：
1. 校验 `output/*.json` 语法合法性、ID/Key 存在性、控制符完整性（`^XXXXXX`、`<NAVI>`、`<ITEM>`、`{character_name}`、`{argN}`、`%s`/`%d` 不得丢失或破坏）。
2. 抽查高危修正（如 `955 Worm Peeling` → `虫皮`、常见素材/怪物/任务/NPC 译名一致性），确认无误报（如不能把 `塔罗牌` 误改成 `白鼠牌`）。
3. 合并补丁至正式 `localization/`：
   - `monsters_patch.json` → `localization/monsters/zh-CN.json`
   - `items_patch.json` → `localization/items/zh-CN.json`
   - `items_extra_patch.json` → `localization/items/extra-zh-CN.json`
   - `quests_patch.json` → `localization/quests.json`
   - `npc_patch.json` → 对应 `localization/npc/<filename>`
4. 运行 `python3 tools/build_quest_guide.py --stats` 重新生成 `localization/quest_guide.json`（确保任务指南里的名称同步更新）。
5. 跑全量校验：`python3 -m unittest discover -s tests -v`（当前 **33/33** 通过）+ `node --check client/display.js`。
6. 提交至 `worker/codex` → 快进合并 `main` → 执行部署：
   ```bash
   sudo -n systemctl stop ro-world.service
   python3 tools/build_client.py --install
   sudo -n systemctl reset-failed ro-world.service || true
   sudo -n systemctl start ro-world.service
   sleep 3
   sudo -n systemctl is-active ro-world.service ro-register.service nginx
   ./tools/stack status
   node tests/browser.cjs
   ```

### 3.2 关键踩坑备忘（务必遵守）
- **插件导出签名**：Ragnarok Offline 客户端插件必须为 `export default function init(parameters, api)`（`api` 是第 2 个参数）。
- **RemoteClient 缓存**：修改 `runtime/world/state/mods/<mod>/client/*.js` 后必须重启 `ro-world.service` 才会刷新内存缓存。
- **systemd 重启限制**：重启前务必执行 `sudo -n systemctl reset-failed ro-world.service || true`。
- **rAthena 脚本 `explode()`**：不返回数组长度（返回 `0`），必须写 `deletearray .@arr$; explode(.@arr$, .@str$, ","); .@n = getarraysize(.@arr$);`。
- **不要新增 `conf/groups.yml`**：除 `ro-player-speed` 仅加 `speed: true` 外，自定义模组用 `bindatcmd` + NPC 脚本实现，避免与 `player-commands` 冲突。
- **数据库查询**：通过 `docker-slim exec` 调 `mariadb` 必须重定向 `</dev/null`，否则会挂起。
- **不要触碰**：Nginx、FRP、`ro-register.service`、`38613` 管理代理、玩家账号与存档；禁止提交 `runtime/`。
