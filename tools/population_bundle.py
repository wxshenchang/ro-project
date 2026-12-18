"""Generate the v1.8.8 local Docker bundle with a conditional chat table overlay.

Mod YAML is mounted under db/import. Only the stock vendor DB imports it.
Keep all layers, the MariaDB image and the original AppImage untouched.
"""
import argparse
import hashlib
import io
import json
from pathlib import Path
import tarfile
import tempfile

SOURCE_SHA = 'd36c37a3c4ed33bb5f5c88084d8acb2331bdf564b09f588fc0d985665563f143'
TAG = 'ragnarokmac/rathena:20221005'
ENTRY = ['sh', '-ec', '''case "$1" in
  /rathena/map-server*)
    if [ -s db/import/population_chat.yml ]; then
      cp db/import/population_chat.yml db/population_chat.yml
      echo "RO: installed population chat overlay"
    fi ;;
esac
exec "$@"''', 'population-overlay']


def encode(data):
    return json.dumps(data, separators=(',', ':')).encode()


def replace_blob(files, descriptor, value):
    body = encode(value)
    digest = hashlib.sha256(body).hexdigest()
    del files['blobs/sha256/' + descriptor['digest'].split(':')[1]]
    descriptor.update(digest='sha256:' + digest, size=len(body))
    path = 'blobs/sha256/' + digest
    files[path] = body
    return path


def build(source, dest):
    if source.resolve() == dest.resolve():
        raise ValueError('请保留原始发行包')
    with source.open('rb') as f:
        if hashlib.file_digest(f, 'sha256').hexdigest() != SOURCE_SHA:
            raise ValueError('上游镜像包已变化，需重新核对入口和挂载路径')
    with tarfile.open(source) as tar:
        files = {m.name: tar.extractfile(m).read() for m in tar if m.isfile()}
    index = json.loads(files['index.json'])
    manifest = json.loads(files['manifest.json'])
    image, = [x for x in manifest if TAG in x['RepoTags']]
    ref, = [x for x in index['manifests'] if x['annotations']['io.containerd.image.name']=='docker.io/'+TAG]
    meta = json.loads(files['blobs/sha256/'+ref['digest'][7:]])
    config = json.loads(files[image['Config']])
    config['config']['Entrypoint'] = ENTRY
    image['Config'] = replace_blob(files, meta['config'], config)
    replace_blob(files, ref, meta)
    files['index.json'] = encode(index)
    files['manifest.json'] = encode(manifest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        output = Path(tmp)/'images.tar.gz'
        with tarfile.open(output,'w:gz',compresslevel=2) as tar:
            for key, body in files.items():
                info = tarfile.TarInfo(key)
                info.size = len(body)
                tar.addfile(info,io.BytesIO(body))
        output.replace(dest)
    print('rAthena', image['Config'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('source', type=Path)
    parser.add_argument('dest', type=Path)
    args = parser.parse_args()
    build(args.source, args.dest)
