"""Prepare an offline Linux profile for Ragnarok Offline v1.8.8."""
import argparse
import json
import os
from pathlib import Path
import tempfile

LIMIT = 1024 * 1024
PROFILE = Path(__file__).resolve().parents[1] / "population" / "low.json"


def unique_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("JSON 中存在重复键")
    return result


def read_config(path):
    if path.is_symlink():
        raise ValueError(f"拒绝配置文件软链接 {path}")
    if not path.exists():
        return {}, None
    if not path.is_file() or path.stat().st_size > LIMIT:
        raise ValueError(f"配置文件无效或超过 1 MiB {path}")
    raw = path.read_bytes()
    data = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object)
    if not isinstance(data, dict):
        raise ValueError(f"配置必须是 JSON 对象 {path}")
    return data, raw


def asset_paths(folder):
    folder = folder.resolve(strict=True)
    paths = {}
    for key, name in (("data_grf", "data.grf"), ("rdata_grf", "rdata.grf"),
                      ("official_grf", "official_data.grf"), ("bgm_dir", "bgm")):
        matches = [p for p in folder.iterdir() if p.name.lower() == name]
        if len(matches) > 1:
            raise ValueError(f"同名资源大小写冲突 {name}")
        if not matches and key != "data_grf":
            paths[key] = ""
            continue
        path = matches[0] if matches else folder / name
        valid = path.is_dir() if key == "bgm_dir" else path.is_file() and path.stat().st_size
        if not valid or not os.access(path, os.R_OK):
            raise ValueError(f"资源缺失、为空或不可读 {path}")
        paths[key] = str(path)
    return paths


def write_atomic(path, body):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        try:
            tmp.write(body)
            tmp.flush()
            os.fsync(tmp.fileno())
            os.replace(tmp.name, path)
        finally:
            Path(tmp.name).unlink(missing_ok=True)


def configure(root, assets, apply=False):
    root = root.resolve()
    state = root / "state"
    if state.is_symlink() or (state.exists() and not state.is_dir()):
        raise ValueError("state 必须是普通目录")
    if os.path.lexists(state / "prerenewal"):
        raise ValueError("检测到 state/prerenewal，请先在上游应用切换到 Renewal")
    client = dict(asset_paths(assets), mode="host", lan=False, vm_ram_mib=4096,
                  fallback_grf="", hosting_scope="local")
    settings = dict(json.loads(PROFILE.read_text(encoding="utf-8")),
                    hosting_scope="local", open_registration=False, prerenewal=False,
                    auto_update=False, install_update_on_quit=False,
                    discord_presence=False, discord_announce_world=False)
    changes = []
    for path, patch in ((state / "settings.json", settings), (root / "client.json", client)):
        data, original = read_config(path)
        if path.parent == state and "population_engine_" in str(data.get("custom_battle_conf", "")).lower():
            raise ValueError("请先核对高级配置中的 population_engine_ 覆盖项")
        keys = [k for k, v in patch.items() if type(data.get(k)) != type(v) or data[k] != v]
        data.update(patch)
        body = (json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode()
        if len(body) > LIMIT:
            raise ValueError(f"生成配置超过 1 MiB {path}")
        if keys:
            changes.append((path, original, body))
            print(path, "更新字段", ", ".join(keys))
    if not changes:
        print("配置已一致")
        return
    if not apply:
        print("仅预览，未写入。应用退出后追加 --apply 生效。")
        return
    root.mkdir(parents=True, exist_ok=True, mode=0o700)
    state.mkdir(parents=True, exist_ok=True, mode=0o700)
    existing = [(path, raw) for path, raw, _ in changes if raw is not None]
    if existing:
        backup = Path(tempfile.mkdtemp(prefix="ro-backup-", dir=state))
        for path, raw in existing:
            write_atomic(backup / path.name, raw)
        print("原配置备份目录", backup)
    for path, original, body in changes:
        if read_config(path)[1] != original:
            raise ValueError(f"配置已被其他进程修改，请停机后复核 {path}")
        write_atomic(path, body)
    print("配置已写入，未启动服务。")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, required=True, help="RAGNAROK_OFFLINE_HOME")
    parser.add_argument("--assets-dir", type=Path, required=True, help="包含 data.grf 的客户端目录")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--apply", action="store_true", help="停机后备份并写入")
    mode.add_argument("--dry-run", action="store_true", help="仅预览（默认）")
    args = parser.parse_args()
    try:
        configure(args.data_dir, args.assets_dir, args.apply)
    except (OSError, ValueError, RecursionError) as error:
        parser.error(str(error))
