"""Resolve a bundled resource relative to the executing LEGO runtime.

The canonical engine flattens explicit Skill assets into assets/. Source and
text-first resource mirrors retain the original project-relative paths.
Never search the caller's workspace or silently substitute another catalog.
"""
from pathlib import Path


def resource_path(root: Path, relative: str) -> Path:
    root = root.resolve()
    rel = Path(relative)
    if rel.is_absolute() or '..' in rel.parts or rel.parts[0] not in {'catalog', 'schemas'}:
        raise ValueError(f'Unsupported runtime resource: {relative}')
    if (root / 'assets').is_dir():
        return root / 'assets' / rel.name
    return root / rel
