# 第八批词库与假人中文扩展

第八批来自 2,730 个回传文件。以原始英文键合并六个 NPC 模块共 160,209 条，另有 3,326 个名牌。单字母 K 和 R 不收录，旧批的 s 也不收录。保留解谜所需的灰色英文、暗号、拉丁文祷词及上游不完整的颜色码。优先使用 standard-terms.json 与已有怪物表的译名。不要对多义词、对话残句或玩家名字做全局替换。

## 服务器适配

- Mod 的 db 目录挂载在容器 /rathena/db/import。原厂 population_vendors.yml 已经导入同名覆盖表，覆盖表若保留原厂 Footer 就会自引用。历史崩溃栈中 YamlDatabase::load 和 parseImports 递归交替。覆盖文件只保留 Header 和 Body。
- PopulationChatDatabase 只加载 db/population_chat.yml，原厂文件没有导入入口。tools/population_bundle.py 只接受锁定的 Linux v1.8.8 发行包，更新 rAthena 镜像启动参数和索引，保留原来的文件层与 MariaDB 镜像。每次启动新的地图容器时，如存在非空 Mod 聊天表，将它复制到容器内的默认位置，再执行原始地图服命令。禁用 Mod 并重建容器后，使用原厂聊天表。不要在多个 Mod 中同时提供这张表。
- 原始 484 条台词分 20 类，4 组 ChatProfile。引擎的 CHAT_SIZE_MAX 为 256 字节，替换道具、职业、地图等占位符后也要留有余量。测试依赖 PyYAML。更新游戏整合包需重新核对镜像、挂载路径及上游导入方式。

## 维护时操作

在主目录准备候选镜像，先运行单元测试与客户端构建。使用隔离的空数据库和测试容器验证 map-server --run-once，禁止绑定生产数据目录。

```bash
python3 tools/population_bundle.py runtime/bin/squashfs-root/resources/payload/dist/images.tar.gz runtime/build/population-images.tar.gz
./tools/stack mod-check "$PWD/client/ro-population-zh"
```

维护前确认备份成功、角色在线数和游戏连接数为零，保存 runtime/world/runtime/dist/images.tar.gz、Online.js 的三种编码、state/mods 和当前提交号。停服后安装下列文件。若已有同名 Mod，先备份移走，避免嵌套复制。

```bash
python3 tools/build_client.py --install
install -m 644 runtime/build/population-images.tar.gz runtime/world/runtime/dist/images.tar.gz
cp -R client/ro-population-zh runtime/world/state/mods/
./tools/stack mod-enable ro-population-zh
```

启动服务后检查四个容器、注册和管理入口、游戏资源、地图服最新日志中的 installed population chat overlay 与六条导入招牌，以及浏览器中的中文聊天。若发布失败，停服恢复发布前保存的镜像包、客户端和 mods，重新启动，核对四个容器及登录。不要覆盖玩家存档。重装运行时后需重新应用上述镜像适配。
