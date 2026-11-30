#!/usr/bin/env python3
"""Stage exact declared LEGO resources for text-first runtime packaging.

This is a resource preparation step, not a distribution builder. The original
GPT Byggaren engine packages the resulting Knowledge directory. Run after any
catalog or Skill resource update, especially the official release catalog.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import shutil
from pathlib import Path
import tempfile
import yaml


def resources(root: Path) -> list[str]:
    config = yaml.safe_load((root / 'gpt-project.yaml').read_text(encoding='utf-8'))
    skill, = config['skills']['definitions']
    refs = sorted(set(sum((skill[k] for k in ('references', 'assets', 'scripts')), [])))
    for ref in refs:
        file = root / ref
        if not file.is_file() or file.is_symlink() or not file.resolve().is_relative_to(root):
            raise ValueError(f'Missing or unsafe LEGO resource: {ref}')
    return refs


def prepare(root: Path, check: bool = False) -> dict:
    root = root.resolve()
    target = root / 'knowledge' / 'lego-runtime'
    refs = resources(root)
    hashes = {ref: hashlib.sha256((root / ref).read_bytes()).hexdigest() for ref in refs}
    manifest = {'schema_version': 1, 'source': 'gpt-project.yaml#skills.definitions', 'files': hashes}
    if check:
        actual = {p.relative_to(target).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                  for p in target.rglob('*') if p.is_file() and p.name != 'RESOURCE-MANIFEST.json'}
        if actual != hashes or json.loads((target / 'RESOURCE-MANIFEST.json').read_text(encoding='utf-8')) != manifest:
            raise ValueError('LEGO resource mirror missing/stale: run prepare_lego_runtime.py before build')
        return manifest
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.lego-resources-', dir=target.parent) as tmp:
        staged = Path(tmp) / 'lego-runtime'
        staged.mkdir()
        for ref in refs:
            output = staged / ref
            output.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(root / ref, output)
        (staged / 'RESOURCE-MANIFEST.json').write_text(json.dumps(manifest, indent=2, sort_keys=True) + '\n', encoding='utf-8')
        if target.exists():
            if target.is_symlink() or not target.is_dir():
                raise ValueError('Unsafe generated resource directory')
            shutil.rmtree(target)
        staged.rename(target)
    return prepare(root, check=True)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--project-root', type=Path, default=Path(__file__).resolve().parents[1])
    p.add_argument('--check', action='store_true')
    a = p.parse_args()
    m = prepare(a.project_root, a.check)
    print(f'LEGO resource mirror: PASS ({len(m["files"])} SHA-256 verified resources)')
