from pathlib import Path
import yaml
root=Path(__file__).resolve().parents[1]
ci=yaml.load((root/'.github/workflows/ci.yml').read_text(),Loader=yaml.BaseLoader); r=yaml.load((root/'.github/workflows/release.yml').read_text(),Loader=yaml.BaseLoader)
assert set(ci['on'])=={'push','pull_request','workflow_dispatch'} and set(r['on'])=={'release','workflow_dispatch'}
assert r['on']['release']['types']==['published']
for workflow in (ci, r):
    assert workflow['env']['PYTHONDONTWRITEBYTECODE']=='1', 'Disable Python bytecode before any source imports'
for job in (ci['jobs']['validate'],r['jobs']['build']):
    commands='\n'.join(x.get('run','') for x in job['steps']); assert 'check_migration_build.py' in commands and '1_5' not in commands and 'test_custom_gpt_distribution' not in commands
release=r['jobs']['build']['steps']; commands='\n'.join(x.get('run','') for x in release)
assert release[0]['with']['ref']=='refs/tags/${{ github.event.release.tag_name || inputs.tag }}'
for marker in ('validate_lego_release_gate.py','validate_release_publication.py','--kind official_release','complete.zip','gh release upload'): assert marker in commands
assert commands.index('validate_lego_release_gate.py')<commands.index('complete.zip')<commands.index('check_migration_build.py')<commands.index('gh release upload')
assert release[-1]['if']=="github.event_name == 'release' || inputs.publish"
assert release[3]['env']['PUBLISH']=="${{ github.event_name == 'release' || inputs.publish }}"
assert '--require-official' in commands
assert commands.index('check_migration_build.py') < commands.index('--require-official') < commands.index('gh release upload')
ci_steps=ci['jobs']['validate']['steps']
ci_commands='\n'.join(x.get('run','') for x in ci_steps)
assert ci_commands.index('--kind official_release') < ci_commands.index('check_migration_build.py')
parser_step, = [x for x in ci_steps if x.get('name') == 'Verify STEP export against pinned Renderer parser']
assert parser_step['if'] == "github.event_name == 'pull_request' || github.event_name == 'workflow_dispatch'"
assert '01acd40503845fdde98a3c7422885d73a9422054/renderer/core.py' in parser_step['run']
assert 'bd5e3b7f1cb2753f5a60aef4441968e4a254ee65' in parser_step['run']
assert parser_step['run'].index('git hash-object') < parser_step['run'].index('test_renderer_step_compatibility.py')
assert ci_steps.index(parser_step) < next(i for i,x in enumerate(ci_steps) if x.get('uses','').startswith('actions/upload-artifact@'))
print('Workflow contracts: PASS')

# Regression tests for advisory Studio verification and release identity.
import json
import subprocess
import sys
import tempfile
from validate_lego_release_gate import check
with tempfile.TemporaryDirectory() as td:
    base = Path(td)
    report = base/'examples/studio-compatibility/manual-studio-results.md'
    report.parent.mkdir(parents=True)
    for version in ('1.2.0', '1.2.1-rc.1'):
        passed, reason = check(version, base)
        assert passed and 'WARNING' in reason
        for status in ('not_run', 'fail'):
            report.write_text(f'**Status:** {status}\n')
            passed, reason = check(version, base)
            assert passed and 'WARNING' in reason
        report.write_text('**Status:** pass\n')
        passed, reason = check(version, base)
        assert passed and 'WARNING' not in reason
        report.unlink()
    assert not check('invalid', base)[0]
    metadata = base/'release.json'
    for tag, draft, expected in [('v1.2.0',False,0),('v1.2.0',True,0),('wrong',False,2),('v1.2.0','false',2)]:
        metadata.write_text(json.dumps({'tagName':tag,'isDraft':draft}))
        for publish in ('true','false'):
            result = subprocess.run([sys.executable,str(root/'scripts/validate_release_publication.py'),'--tag','v1.2.0','--metadata',str(metadata),'--publish',publish],capture_output=True)
            assert result.returncode == expected, result.stderr
print('Release policy regression tests: PASS')
