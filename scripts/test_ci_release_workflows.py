from pathlib import Path
import yaml
root=Path(__file__).resolve().parents[1]
ci=yaml.load((root/'.github/workflows/ci.yml').read_text(),Loader=yaml.BaseLoader); r=yaml.load((root/'.github/workflows/release.yml').read_text(),Loader=yaml.BaseLoader)
assert set(ci['on'])=={'push','pull_request','workflow_dispatch'} and set(r['on'])=={'release','workflow_dispatch'}
assert r['on']['release']['types']==['published']
for job in (ci['jobs']['validate'],r['jobs']['build']):
    commands='\n'.join(x.get('run','') for x in job['steps']); assert 'check_migration_build.py' in commands and '1_5' not in commands and 'test_custom_gpt_distribution' not in commands
release=r['jobs']['build']['steps']; commands='\n'.join(x.get('run','') for x in release)
assert release[0]['with']['ref']=='refs/tags/${{ github.event.release.tag_name || inputs.tag }}'
for marker in ('validate_lego_release_gate.py','validate_release_publication.py','--kind official_release','complete.zip','gh release upload'): assert marker in commands
assert commands.index('validate_lego_release_gate.py')<commands.index('complete.zip')<commands.index('check_migration_build.py')<commands.index('gh release upload')
assert release[-1]['if']=="github.event_name == 'release' || inputs.publish"
assert release[3]['env']['PUBLISH']=="${{ github.event_name == 'release' || inputs.publish }}"
print('Workflow contracts: PASS')
