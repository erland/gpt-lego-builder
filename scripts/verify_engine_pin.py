import hashlib,json
from pathlib import Path
root=Path(__file__).resolve().parents[1]
m=json.loads((root/'docs/mcp-v2/engine-install.json').read_text())
assert m['engine_version']=='1.7.0'
for name,expected in m['installed_files'].items():
    assert hashlib.sha256((root/name).read_bytes()).hexdigest()==expected, name
print('Engine 1.7.0: PASS (14 pinned original files)')
