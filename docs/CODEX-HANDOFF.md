# 给 Codex 的交接：合并第 8 批清尾译文、遗留项清零与假人中文 Mod 适配

用户将在 DeepSeek 跑完第 8 批后，手动把后续合并、质检、遗留项清零和发布验收交接给 Codex。请在 `worker/codex` 分支完成工作并同步 `main`，严格遵守根目录 `AGENTS.md`（不自动切换平台、不提交第三方商业资产/密钥/运行数据）。

## 一、交接时的实测上线状态

- **已上线主干基线**：`17683c3`（及本交接文档提交）
- **线上服务状态**：`ro-world.service`、`ro-register.service`、`nginx` 均为 `active`，`ragnarok-db / login / char / map` 全部 `Up`；`node tests/browser.cjs` 全通过。
- **当前已安装生效的简体中文词库（共 96,629 条）**：

| 词库类别 | 已上线条数 | 覆盖说明 |
|---|---:|---|
| `ui` | 4,135 | 客户端界面 HTML、属性提示、Renewal `msgstringtable.txt`（~100%） |
| `items` | 29,356 | 全游戏物品名称（100%） |
| `monsters` | 2,749 | 全游戏魔物名称（100%） |
| `skills` | 1,720 | 全游戏技能名称（100%） |
| `maps` | 1,198 | 全游戏地图名称（100%） |
| `quests` | 10,505 | 全游戏任务面板三字段（94.7%） |
| `npc` | 44,838 | 新手/学院/乐园团/卡普拉/向导/Renewal 主城/商店/全职业转职/公共 NPC/回忆副本/经典主城 |
| `nameplates` | 2,128 | 上述全部区域的干净中文名牌 |

- **已同步上线的功能（保留勿破坏）**：
  - 邀请码自助注册服务：`tools/register_server.py`（`ro-register.service`，回环 `127.0.0.1:3340`，配置在未入库的 `runtime/register.json`，不停服 PBKDF2-HMAC-SHA256 秒级写入 `login` 表）+ 登录页「注册账号」入口（`client/ro-zh-cn/client/login.js`）。
  - 管理页简体中文代理：`deploy/ro-admin.nginx.conf`（`38613` 端口，`sub_filter` 注入 `/var/www/ro-admin-zh/{zh-admin.js,zh-admin-strings.json}`，458 条词条，保留上游 token 鉴权）。
  - 客户端资源：`runtime/assets/` 已导入干净的 `data.grf`、`rdata.grf`、`BGM/`（185 首）、`System/`（56 项）、`AI/`（11 项）。
  - 官方标准术语表：`localization/glossary/standard-terms.json`（所有后续批次合并时必须按此统一名词）。

## 二、待办任务 1：校验、审校并合并第 8 批（全剩余 NPC 清尾包）

- **交接包位置**：`/srv/ro-project/.worktrees/agy/runtime/deepseek-batch8/`（压缩包 `deepseek-batch8.zip`，含 2,730 个分片、163,537 条、652.3 万英文字符，已自动避开第 1～7 批全部词条）。
- **分组与回填目标**：
  - `output/b8_nameplates-*.json`（56 批，3,328 条）→ 追加至 `localization/nameplates.json`（保留旧条目顺序）
  - `output/jobs-*.json`（162 批，9,688 条）、`output/other-*.json`（101 批，6,029 条）、`output/events-*.json`（56 批，3,305 条）、`output/re_custom-*.json`（45 批，2,663 条）、`output/re_quests-*.json`（894 批，53,598 条）、`output/quests_npc-*.json`（1,416 批，84,926 条）→ 建议按模块拆分为多份文件写入 `localization/npc/`（例如 `deepseek-08-misc.json`、`deepseek-08-re-quests.json`、`deepseek-08-quests.json`），`tools/build_client.py` 会按文件名自动加载。
- **强制校验与质检规则**：
  1. 校验每条非空、与 `input/` 顺序/`id`/`source` 一致，且满足 `tools/build_client.py` 控制标记正则 `r'\^[0-9a-fA-F]{6}|<INFO>.*?</INFO>|</?NAVI>|\{character_name\}|%[ds]'` 与 `TOKEN` 完全一致。
  2. 参照 `localization/glossary/standard-terms.json` 按英文原文条件批量统一专有名词（重点：`Hugel→毁葛`、`Lutie→姜饼城`、`Malangdo→绵绵岛`、`Umbala→汶巴拉`、`Veins→菲音斯`、`Kafra→卡普拉`、`Novice→初心者`、`Priest→祭司`、`Red Herb→红色药草`、`Rune-Midgart→卢恩·米德加尔特`、`Verkhasel→维尔卡塞尔`、`Guillotine Cross→十字切割者`、`Phracon→强化武器金属-级数一`、`Emveretarcon→强化武器金属-级数二`、`Bradium→魔力之石`、`Purified Bradium→精炼魔力之石`）。
  3. 质检拦截中英混杂机翻句（如中文夹杂 `of`/`the`/`with`/`and` 等英文虚词）和单字母脚本拼接碎片，不要污染正式词库，统一并入遗留清单处理。

## 三、待办任务 2：集中清零遗留项清单

- **遗留清单位置**：`/srv/ro-project/.worktrees/agy/runtime/backlog-leftovers.json`（当前共 **279 条**）：
  - 第 3 批：1 条（`re_merchants-3859` 单字母脚本拼接碎片 `s`，保持不收录即可）
  - 第 7 批名牌：199 条中英混杂名牌（如 `Summon Device`、`Main Computer`、`Backup Generator`、`Captain of the Guard`、`Chief of Staff` 等）→ 重译为自然简体中文后追加进 `localization/nameplates.json`
  - 第 7 批副本对白：79 条中英混杂机翻句（集中在 `instances-061.json` 附近）→ 重译为自然简体中文并核对控制标记后合入 `localization/npc/deepseek-07.json`
- 第 8 批中如有新增跳过/异常项，也一并归入该清单后集中重译清零。

## 四、待办任务 3：排查并启用假人中文 Mod（`client/ro-population-zh`）

- **现状**：第 4 批已产出全部 **484 条中文假人台词（384 原句 + 100 条原创扩充）**和 **6 个中文露天商店招牌**，保存在：
  - `localization/population/chat.json`
  - `localization/population/vendors.json`
  - 已生成初步 Mod 目录 `client/ro-population-zh/`（通过 `./tools/stack mod-check`）。
- **待排查问题**：先前将该 Mod 安装并启用后，重启 `ro-world.service` 时 `ragnarok-map` 启动阶段报 `[Fatal Error]: Received a crash signal` 崩溃；为保证线上稳定，已执行 `./tools/stack mod-disable ro-population-zh` 并移除了 `runtime/world/state/mods/ro-population-zh`，服务已恢复正常。
- **排查方向**：
  1. 检查 `upstream/app/third-party/population-engine/files/src/map/population_engine` 中 `population_chat.yml` / `population_vendors.yml` 的解析逻辑，确认 Mod 的 `db/` 覆盖方式、UTF-8 字节长度上限或 `ChatProfile` 引用要求。
  2. 先只单独测试 `population_vendors.yml` 或少量中文台词，定位具体触发崩溃的条目/格式后修正 `client/ro-population-zh/`，验证 `ragnarok-map` 正常启动且主城假人能正常说中文后再随版本上线。

## 五、离线验证与上线发布流程

1. 同步工作树并运行全部测试：
   ```bash
   cd '/srv/ro-project/.worktrees/codex'
   git merge --ff-only main
   python3 -m unittest discover -s tests -v
   python3 tools/build_client.py
   ```
2. 审查无误、快进合入主目录 `main` 后，确认维护窗口执行发布：
   ```bash
   cd '/srv/ro-project'
   sudo -n systemctl stop ro-world.service
   python3 tools/build_client.py --install
   sudo -n systemctl start ro-world.service
   ```
   （若安装或启动失败，立即回滚并重启 `ro-world.service`。）
3. 验收必检项：
   - `./tools/stack status`（`db/login/char/map` 全部 `Up`）
   - `systemctl is-active ro-world.service ro-register.service nginx`
   - `node tests/browser.cjs`
   - 抽查 `http://127.0.0.1:3338/Online.js` 包含新合入词条及 `http://10.0.0.10:38612/api/register/health` 返回 `200`。
   - 注意评估合并 16 万条 NPC 后 `Online.js` 压缩体积与公网加载速度（如体积过大可考虑按需懒加载或分包优化）。
