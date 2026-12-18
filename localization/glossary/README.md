# English → 简体中文词条

这些文件是供后续本地化接入使用的**平面源文案映射**，不修改客户端界面实现，也不随附游戏资源。

## 来源与版本

- UI 源文案参考 Flux159/roBrowserLegacy，目标上游提交 `85e03aaa7f3391e1bb94a7ea94cb64abab948521`；检查范围包括 `src/UI/Components` 中界面组件和客户端通用交互。
- NPC 对话参考 Flux159/rathena Renewal 新手相关脚本，目标上游提交 `7bc80bf89d898763ff2e976810b342eb658897ab`，主要依据 `npc/re/quests/eden/eden_tutorial.txt` 的 Tutorial Instructor 对话。
- 具体上游工作树保存在工作区 `upstream/client` 与 `upstream/npc`，此处仅记录项目及目标版本；源项目许可和版权以各自上游仓库为准。本扩展仅含翻译文本。

## 覆盖范围

- `ui/en-zh.json`：登录、账号连接、角色选择与创建、角色属性，以及物品栏、装备、队伍、设置和常用操作的核心短标签；另有部分通用反馈文案。词条为人工挑选的短语，不代表客户端所有 `DB.getMessage()` 消息或 HTML 标签已完整提取。
- `npc/en-zh.json`：新手导师的附魔委托开场、佣兵引导、任务窗口说明及初次收集材料对话；覆盖以脚本中出现的原始句子为键。该文件不是完整 Eden Group 教程，也不涵盖其他 NPC。

## 格式约定

- 键为英文原文，值为简体中文；保留源文案里的占位符、协议标签、变量和着色码（例如 `^006400...^000000`）。
- 对跨行脚本语句，按源脚本每个 `mes` 语句分别建键；客户端 UI 键按原 UI 显示文本记录。使用时应在具体调用点显式接入映射，并对未命中的字符串回退原文。
- 同义术语统一采用：Mercenary＝佣兵、Pet＝宠物、Quest Window＝任务窗口、Prontera＝普隆德拉、Zeny＝赞尼。

## 集成记录

- 新手船与学院映射来自 rAthena 的 `npc/re/jobs/novice/academy.txt`，由客户端在渲染 NPC 对话和选项前替换。未命中时返回原文，不翻译玩家自由聊天。英文数据源来自 [Flux159/rathena](https://github.com/Flux159/rathena/tree/7bc80bf89d898763ff2e976810b342eb658897ab) 及 [Flux159/roBrowserLegacy](https://github.com/Flux159/roBrowserLegacy/tree/85e03aaa7f3391e1bb94a7ea94cb64abab948521)。
- 数据 ID 与英文名称快照在 `localization/sources.json`，来自 Renewal 的 item_db、mob_db、skill_db 表。地图使用地图代码。客户端在显示名称时查表，不覆盖物品图标和属性。简中补丁按原始 Online.js 的 SHA-256 校验并生成 Brotli、gzip 与未压缩三个版本。
- 上游 rAthena、roBrowserLegacy、Ragnarok Offline 的改编部分使用 GPL-3.0。原始许可文本保存在项目 LICENSE 文件中。本文档只描述当前选取的子集。
