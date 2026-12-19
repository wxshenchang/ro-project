# 第 1～8 批术语复核

以 f3fa683 为基线，在 worker/codex 工作树根目录执行以下命令。默认任务原文路径为本工作树的 runtime/world/state/assets/.translation/SystemEN/OngoingQuests.lub。使用主工作树资源时可显式指定路径。

```sh
python3 tools/audit_terms.py --quests ../../runtime/world/state/assets/.translation/SystemEN/OngoingQuests.lub
python3 -m unittest discover -s tests -v
python3 tools/build_client.py
```

本次扫描 282,400 个字段。任务标题、目标、说明分开计数，原文相同的跨文件记录分别扫描。假人聊天与上游各分类条数不一致，484 句只查已知中文异名。游戏词库的 260,442 条记录数保持不变。修改 434 条 NPC 对话、356 个名牌、153 个任务、81 个物品名、15 条 UI、8 个地图名和 2 个技能名。

## 下批合并

使用 localization/glossary/standard-terms.json 的分类标准，遇到多义词先看 ID 和上下文。Wanderer 职业为流浪舞者，怪物为浪人。Drops 作为怪物名译为土波利。伊斯鲁得·艾琳是角色名，不能用地名替换。第 9～12 批原包仍含旧词表，回收后应以新基线重新核对，保留原始 input 和 output。

runtime/terms 下生成的材料仅用于本地复核，不提交原始游戏文本。

- glossary.json 收集 34,675 个目前只有一种含汉字译法的参考名称。唯一译法也可能有误，不直接作为全局替换规则。
- speakers.json 将完全同名的名牌和方括号署名配对，依次列出名牌译文、署名译文。差异从 761 对减少到 399 对。
- conflicts.json 列出 693 个忽略大小写后对应多个译名的键，包含同名不同义的记录，与署名清单有重叠。
- variants.json 保留 20 个异名命中字段，涉及 Isrudro、Lutiero、Fruity 和 Izlude Irene 等名称。chat.json 为假人聊天异名清单。
- review.jsonl 按英文词组匹配，忽略导航坐标、颜色及变量，优先长词组。标准词候选 1,824 处，其他候选含普通词、跨行句子、英文缩写和多义词。候选数不能视作错误数。按 group 和原文定位，任务 key 的小数点后数字为从零开始的字段序号。
- summary.json 保存各来源计数。未在游戏内逐项验证，未安装或重启服务。
