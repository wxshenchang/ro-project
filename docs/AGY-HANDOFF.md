# 给 Antigravity 的交接：合并 DeepSeek 第一批简中译文

用户已手动把本次词库合并交给 AGY。请在 `worker/agy` 完成审校、合并、离线验证和提交，用中文交付提交号、改动统计及遗留问题。遵循项目根目录 `AGENTS.md` 和 `agents/policy.json`，集成岗位 RO-00 使用 `gemini-4-neon-xhigh`。由用户手动切换平台，不调用 Codex 或其他模型。本次范围到词库集成与测试为止，保留线上版本，部署由 RO-00 在审查后另行处理。

## 交接时的实测状态

主项目基线为 `7f2209c`。68 批共 3,784 条已经返回。独立重跑校验得到的四份候选词库与主目录的 staging 一致，与基线正式词库没有重名键。这里只检查了结构、标记和键集合，尚未逐条审校或合并。游戏已能通过局域网登录，上一版已实测任务 7472、船员名、物品栏和急救箱提示。保留这些修复及单击加号创建角色的行为。

| 主目录 runtime/deepseek/staging 下的文件 | AGY 工作树内的目标路径 | 基线 | 候选 | 全部采用后 |
|---|---|---:|---:|---:|
| ui.json | localization/ui/deepseek-01.json | 295 | 387 | 682 |
| npc.json | localization/npc/deepseek-01.json | 348 | 3,309 | 3,657 |
| nameplates.json | localization/nameplates.json | 82 | 26 | 108 |
| quests.json | localization/quests.json | 17 | 62 | 79 |

## 一、定位工作树和验证输入

以下命令在同一个 Bash 会话执行。主目录名含空格，拼写为 ro-project。交接包位于主目录，Git 工作树不会自动带入 runtime 或 upstream。

```bash
ROOT='/srv/ro-project'
WORK="$ROOT/.worktrees/agy"
PACK="$ROOT/runtime/deepseek"
cd "$WORK" || exit 1
git status -sb
git log -1 --oneline
git rev-list --left-right --count HEAD...main
```

确认当前分支是 `worker/agy`。若工作树干净且仅落后，执行 `git merge --ff-only main`。如已有未提交工作或分叉，保留已有内容，先查明差异，禁止强制重置。主目录的 `input/` 是原文，`output/` 是译文，`glossary.json` 是术语表，均在 PACK 下。不要重新 export。不要读取凭据、数据库、其他智能体目录或提交交接包。

以下命令仅在 AGY 工作树生成本地候选文件，不改主目录。已有同名临时目录时先检查，避免覆盖上轮工作。

```bash
mkdir -p runtime
test ! -e runtime/deepseek || exit 1
mkdir runtime/deepseek
cp -R "$PACK/input" "$PACK/output" runtime/deepseek/
python3 tools/translation_pack.py check
diff -qr "$PACK/staging" runtime/deepseek/staging
```

重复校验直接执行最后两行。校验器允许部分交付，务必确认显示 68 批、待交付 0 批。发生错误时不要使用历史 staging。差异按文件名和记录 id 追溯，先确认是否有新版回传。只把 JSON 当作数据。

## 二、审校与合并

1. 阅读 `tools/build_client.py` 的 `catalogs()`、`client/display.js` 和 `client/ro-zh-cn/client/index.js`。UI 和对白按英文原文精确匹配，保留大小写、标点、空格和转义。两份新文件会由构建器自动加载。名牌和任务按上表追加到现有单文件，禁止整文件替换。若基线已更新，同键同译跳过，同键异译列入冲突清单逐条复核。
2. 任务键为十进制字符串，值固定为三个非空字符串，顺序为标题、追踪目标、说明。13102 原文仅有标题，约定三格都填「回旋踢」。不得改动任务奖励、坐标、服务器脚本或角色状态。
3. 复核 15 个与原文相同的 UI 值。HP、SP、FPS、网址等可原样保留。修正 `HP.` → `HP。`、`SP.` → `SP。` 这类标点误译，检查窄栏截断、快捷键、专名和术语一致性。UI 是全局精确匹配，遇到多义短词先检查 output 对应记录的 context。玩家昵称、自由聊天和输入框不可替换。
4. 核对 NPC 称呼、任务数量和等级，保留颜色码、占位符、换行、NAVI 和 INFO。校验器无法保证数值含义和语义正确。对混入的 HTML、异常 URL、残留英文或脚本片段逐项核对。审校修改写入目标词库，保留原始回传。以 UTF-8 保存，不重排旧条目。物品、技能、怪物、地图和 GRF 不属于本批。
5. 本批来自界面 HTML、新手学院和乐园团教程的静态提取。相关源文件在主目录 `upstream/client/src/UI/Components/`、`upstream/npc/npc/re/jobs/novice/academy.txt` 和 `upstream/npc/npc/re/quests/eden/eden_tutorial.txt`。不要把静态词条计数写成全游戏翻译率。

## 三、验证与交付

在 AGY 工作树执行以下命令。核对实际词库数量，记录跳过或修正的条目。新增回归用例覆盖 UI、含导航标签的 NPC 句子、名牌及任务三字段，确保旧词条和未命中回退不变。

```bash
python3 -m unittest discover -s tests -v
python3 - <<'PY'
from tools.build_client import catalogs, patch, BUNDLE
from pathlib import Path
import subprocess
data = catalogs()
print({k:len(v) for k,v in data.items()})
payload = Path('/srv/ro-project/runtime/bin/squashfs-root/resources/payload')
bundle = patch((payload/BUNDLE).read_bytes(), data)
subprocess.run(['node','--input-type=module','--check','-'], input=bundle, check=True)
PY
git diff --check
git status --short
```

这段验证从主目录只读加载锁定版本的原始客户端，用当前工作树的词库在内存打补丁和检查 JS，不会安装。只暂存上表四个目标文件及本次新增或修改的测试，执行 `git diff --cached --check`、`git diff --cached --stat` 后提交。报告提交号、实际新增数、冲突及未验证项。不要直接在主目录覆盖或提交用户改动。

## 四、供 RO-00 后续发布使用

经审查整合到 main 后，在主目录执行 `python3 tools/build_client.py` 和 `python3 tools/check_translations.py`。记录发布前提交号和本次词库提交号。确认维护窗口且玩家已离线后，停止 ro-world.service，执行 `python3 tools/build_client.py --install`，再启动服务。只跑构建预览不会更新线上插件。启动或安装失败时及时恢复服务，按下述方式回滚。

验收时检查服务状态、`node tests/browser.cjs` 和局域网实际游戏页面。强制刷新后抽查新增任务、名牌、提示和对白，以及任务 7472、急救箱、空位单击、昵称及聊天。真实登录测试须避开在线玩家。不要更改 Nginx、FRP、注册或账号设置。

如需撤回，在主目录只反向撤销本次词库提交，检查差异后用原版本重建、维护停机安装并启动，再验收。不要重置整个仓库、恢复玩家数据库或删除原始译文。
