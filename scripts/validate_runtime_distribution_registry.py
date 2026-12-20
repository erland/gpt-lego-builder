from pathlib import Path
import yaml
from lib.project_model import canonical_runtime_targets
root = Path(__file__).resolve().parents[1]
p = yaml.safe_load((root / 'gpt-project.yaml').read_text())
r = yaml.safe_load((root / 'runtime-distribution-registry.yaml').read_text())
t = p['build_system']['runtime_targets']
assert t == canonical_runtime_targets()
assert set(t) == set(r['active_targets']) == set(r['targets'])
assert set(p['build_system']['targets']) == set(t) | {'project'}
assert p['build_system']['runtime_target_contract'] == 2
assert not p['runtime']['custom_gpt']['enabled']
assert r['builder_contract']['target_version'] == '1.7.0'
for k, v in t.items():
    assert p['runtime'][v['runtime_key']]['enabled'] and r['targets'][k]['status'] == 'active'
    assert r['targets'][k]['artifact_pattern'] == v['filename_pattern'].replace('<project-id>', p['project']['id']).replace('<version>', '{version}')
assert r['release']['preserve_stable_release_gate']
assert r['release']['include_engine_artifact'] is p['engine']['enabled'] is False
assert 'engine_artifact' not in r
assert r['release']['preserve_official_ldraw_catalog_build'] is False
print('Runtime registry: PASS')
