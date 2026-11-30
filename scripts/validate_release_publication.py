import argparse,json,yaml
from pathlib import Path
p=argparse.ArgumentParser(); p.add_argument('--tag',required=True); p.add_argument('--metadata',type=Path,required=True); p.add_argument('--publish',choices=['true','false'],required=True); a=p.parse_args()
r=json.loads(a.metadata.read_text()); assert r['tagName']==a.tag, 'Release tag mismatch'
if a.publish=='true':
    assert r['isDraft'] is True, 'Publication requires draft release'
    state=yaml.safe_load((Path(__file__).resolve().parents[1]/'migration-status-1.6.33.yaml').read_text())
    assert state['state']['release_ready'] is True, 'Migration final approval missing'
print('Release publication gate: PASS')
