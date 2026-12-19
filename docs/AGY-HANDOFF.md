# 反重力交接 · 第 1～8 批简体中文复核

2026-12-19，用户手动交接。请在 worker/agy 完成全量复核、修正、离线回归和本地提交。先读 AGENTS.md。第 9～12 批仍单独处理，不改其交接包或回传文件。保留线上服务、账号、存档、网络配置和假人配置，发布由 RO-00 负责。

## 同步工作树

主目录为 `/srv/ro-project`。工作树上次检查为 f569d42，早于第八批。请先检查本地改动，工作树干净时执行快进，遇到分叉或未提交改动保留现场，勿强制覆盖。

```bash
cd '/srv/ro-project/.worktrees/agy'
git status -sb
git branch --show-current
git merge --ff-only main
git merge-base --is-ancestor 5f99a61 HEAD
```

线上代码为 5f99a61。f3fa683 已合入第 8 批及假人中文扩展，ea94a4b 修正 1,049 条并加入校对工具，5f99a61 新增或修正 1,379 条、接入进图横幅和世界地图中文提示。后续交接提交仅更新本文。参考 docs/terminology-audit.md、docs/map-signs.md、docs/batch8-release.md，统计以本次复扫为准。

## 本次范围与顺序

先读 localization/glossary/standard-terms.json 和 review-variants.json。主目录共享复核结果位于 `/srv/ro-project/runtime/terms-5f99a61/`，可直接读取，也可在自己工作树重新生成。不要读取其他工作树私有运行目录。

1. speakers.json 里有 399 对同英文名的名牌和对话署名。结合任务、说话人和脚本上下文核对 localization/nameplates.json、localization/npc/*.json 与 localization/quests.json。优先解决同一 NPC 在名牌、对话、任务导航里的不同译名。
2. conflicts.json 有 701 个多译名键，variants.json 有 23 个中文异名命中字段。按地图、角色、怪物、职业和物品 ID 分开判断。Wanderer 的职业为流浪舞者，怪物为浪人。伊斯鲁得·艾琳是人名。Drops 作魔物名时才译土波利。区分死灵和黑暗之王、僵尸和妖道、鬼女和腐尸。避免跨语境全局替换。
3. review.jsonl 有 2,021 处标准词候选、1,927 处多义词候选、20,029 处其他参考候选。报告共扫描 282,887 个字段，任务三字段分别计数。各清单重叠且含误报。逐类复核，按重复模式分组，记录已确认、保留原因和待查项。glossary.json 只供参考。任务 key 点后 0、1、2 分别对应标题、目标、说明。
4. 核对 localization/sources.json 与 items、skills、monsters、maps 下的 zh-CN.json，连同 maps/signs.json、ui、admin、population 一起复查。检查残留英文、混杂机翻、漏句、数字单位、导航、脚本拼接和空白边界。假人 484 句和 6 条招牌要保持源词库与 client/ro-population-zh 同步，chat.json 审计零命中仅代表已知异名筛查。单字母脚本碎片 s、K、R 继续跳过。
5. 用户提供的 /tmp/roro 只作本地只读参考。旧版 System/mapInfo_sak.lub、itemInfo_true.lub、itemInfo_EN.lua 和 ndata.grf 的技能、地图表需核对现服 ID、英文名和上下文。不要运行旧程序、复制资源包、覆盖现服属性数值或提交运行数据。旧表有混合机翻、错位和过时说明。保留控制码顺序、数字、换行、占位符、INFO 内容和原文键。

## 回归与交付

```bash
python3 tools/audit_terms.py --quests '../../runtime/world/state/assets/.translation/SystemEN/OngoingQuests.lub' --output runtime/terms-recheck
python3 -m unittest discover -s tests -v
python3 tools/build_client.py
git diff --check
```

构建需要本工作树的原版固定版本 payload 和工具。若缺少，记录未验证项，不要在生产目录安装。对照 summary.json 和实际差异，补充回归测试，提交到 worker/agy。用中文交付提交号、各类改动数量、复核前后统计、未决清单与原因。不要停服或执行 --install。

## 本次发布验收记录

北京时间 10:51 游戏恢复 Ready。发布前完整备份及旧客户端位于主目录 runtime/pre-5f99a61.cCi2wqzc/，仅供 RO-00 回滚。29 项单测、构建、Chrome 离线测试、两个测试账号登录通过。局域网游戏与注册入口、注册健康检查、管理代理均返回 200。线上客户端与新构建逐字节一致，gzip 解压通过，Brotli 本地文件通过，局域网仅请求 br 时返回未压缩内容。四个游戏容器正常，地图服确认载入中文聊天覆盖和 6 个招牌。未做 Windows 10/11 实机进城、外网 FRP 端到端及假人聊天目视复核。保留现有注册服务、38613 管理代理、Nginx 和 FRP 设置。
