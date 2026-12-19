# 进图横幅与旧版中文术语校对

在 worker/codex 的 ea94a4b 基线上，按现服 SystemEN/mapInfo.lub 的地图代码核对旧版 mapInfo_sak.lub 和地图名表。新增的 266 个地图 ID 以现服英文表为准，旧版未覆盖的地图采用新译，专名译音仍可复核。

普通地图名走 getMapName，进图时 MapName.setMap 与世界地图提示走 getMapInfo。后者现在返回带中文 displayName 和 signName 的副本。localization/maps/signs.json 的 titles 为短标题，按地图代码覆盖。subtitles 以去除首尾空格的英文副标题为键。没有横幅的地图不会被强制弹窗。仅有副标题的地图保留原布局，启用了横幅但两行都空的地图使用地图名。

本次按 ID 比对物品名、技能名与怪物卡片。旧版物品候选需与现服的英文名及资源名相符，并排除混语、数值差异和本地来源冲突。卡片另用现服魔物 ID 表校对。旧版技能说明仅作术语参考，按现服 SKID 和 SkillName 补译名称。含管理及未开放技能，词库有名称不代表游戏可用。未导入旧版技能效果、物品数值、脚本、账号或资源包。第 9～12 批回收时应优先核对已有 ID，避免覆盖本次结果。

运行 python3 -m unittest discover -s tests -v 和 python3 tools/build_client.py。发布后在 Windows 10/11 检查普隆德拉、伊斯鲁得岛、姜饼城、克里图拉学院及世界地图提示，观察背景、换图淡出和文字换行。未安装的构建不会改变在线玩家的客户端。
