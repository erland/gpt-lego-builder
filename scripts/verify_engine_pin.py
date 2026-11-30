import hashlib,json
from pathlib import Path
root=Path(__file__).resolve().parents[1]
m=json.loads((root/'docs/migration-1.6.33/mig-03-engine-install.json').read_text())
assert m['engine_version']=='1.6.33'
for name,expected in m['installed_files'].items():
    assert hashlib.sha256((root/name).read_bytes()).hexdigest()==expected, name
print('Engine 1.6.33: PASS (10 pinned original files)')
