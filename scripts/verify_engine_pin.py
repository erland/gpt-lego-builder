import hashlib,json
from pathlib import Path
root=Path(__file__).resolve().parents[1]
m=json.loads((root/'docs/mcp-v2/engine-install.json').read_text())
assert m['engine_version']=='1.7.1'
for name,expected in m['installed_files'].items():
    assert hashlib.sha256((root/name).read_bytes()).hexdigest()==expected, name
print(f"Engine {m['engine_version']}: PASS ({len(m['installed_files'])} pinned original files)")
