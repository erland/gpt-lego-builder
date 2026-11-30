from pathlib import Path
import yaml
root=Path(__file__).resolve().parents[1]
p=yaml.safe_load((root/'gpt-project.yaml').read_text()); r=yaml.safe_load((root/'runtime-distribution-registry.yaml').read_text()); t=p['build_system']['runtime_targets']
assert set(t)==set(r['active_targets'])==set(r['targets'])=={'chat','plugin','claude_project','claude_skills','opencode'}
assert set(p['build_system']['targets'])==set(t)|{'project'} and not p['runtime']['custom_gpt']['enabled']
assert r['builder_contract']['target_version']=='1.6.33'
for k,v in t.items():
    assert p['runtime'][v['runtime_key']]['enabled'] and r['targets'][k]['status']=='active'
    assert r['targets'][k]['artifact_pattern']==v['filename_pattern'].replace('<project-id>',p['project']['id']).replace('<version>','{version}')
assert r['release']['preserve_official_ldraw_catalog_build'] and r['release']['preserve_stable_release_gate']
assert r['release']['include_engine_artifact'] is p['engine']['enabled'] is True
assert r['engine_artifact']['artifact_pattern']==p['project']['id']+'-engine-{version}.zip'
print('Runtime registry: PASS')
