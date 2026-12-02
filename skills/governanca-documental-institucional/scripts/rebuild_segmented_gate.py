#!/usr/bin/env python3
"""Gera ou confere os recursos textuais segmentados do bootstrap oficial."""
import argparse
import base64
import hashlib
import json
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / 'references/runtime'
INDEX = FOLDER / 'fragments.json'
MANIFEST = ROOT / 'manifest.json'
SIZE = 3072

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def expected():
    raw = (ROOT / 'scripts/portable_gate.py').read_bytes()
    packed = zlib.compress(raw, level=9)
    files = {}
    parts = []
    for i, start in enumerate(range(0, len(packed), SIZE), 1):
        name = f'fragment_{i:02d}.md'
        chunk = packed[start:start + SIZE]
        files[name] = base64.b64encode(chunk)
        parts.append({'file': name, 'size': len(chunk), 'sha256': sha(chunk)})
    index = {'schema': 'gd-segments-2.0', 'encoding': 'base64+zlib', 'size': len(raw),
             'packed_size': len(packed), 'packed_sha256': sha(packed),
             'sha256': sha(raw), 'parts': parts}
    files[INDEX.name] = json.dumps(index, separators=(',', ':'), ensure_ascii=True).encode('ascii')
    meta = {'index_path': 'references/runtime/fragments.json',
            'index_sha256': sha(files[INDEX.name]), 'count': len(parts),
            'chunk_bytes_max': SIZE, 'bootstrap_sha256': sha(raw),
            'encoding': 'base64+zlib', 'packed_size': len(packed),
            'encoded_chars': sum(len(files[p['file']]) for p in parts),
            'scope': 'transporte alternativo; nao fornece runtime'}
    return files, meta

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument('--write', action='store_true')
    g.add_argument('--check', action='store_true')
    args = ap.parse_args()
    files, meta = expected()
    manifest = json.loads(MANIFEST.read_text(encoding='utf-8'))
    if meta['bootstrap_sha256'] != manifest['runtime_bootstrap']['sha256']:
        ap.exit(1, 'Bootstrap divergente do manifesto; regenere/verifique o bootstrap primeiro.\n')
    if args.write:
        FOLDER.mkdir(parents=True, exist_ok=True)
        for path in FOLDER.glob('fragment_*.md'):
            if path.name not in files:
                path.unlink()
        for name, raw in files.items():
            (FOLDER / name).write_bytes(raw)
        manifest['runtime_segments'] = meta
        MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    else:
        if manifest.get('runtime_segments') != meta:
            ap.exit(1, 'Metadados de segmentação divergentes.\n')
        if not FOLDER.is_dir() or {p.name for p in FOLDER.iterdir()} != set(files):
            ap.exit(1, 'Inventário de fragmentos divergente.\n')
        for name, raw in files.items():
            if (FOLDER / name).read_bytes() != raw:
                ap.exit(1, f'Recurso divergente: {name}\n')
    print(f"OK: {meta['count']} fragmentos; bootstrap {meta['bootstrap_sha256']}")
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
