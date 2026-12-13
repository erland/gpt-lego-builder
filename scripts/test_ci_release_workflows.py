from pathlib import Path
import yaml
root=Path(__file__).resolve().parents[1]
ci=yaml.load((root/'.github/workflows/ci.yml').read_text(),Loader=yaml.BaseLoader); r=yaml.load((root/'.github/workflows/release.yml').read_text(),Loader=yaml.BaseLoader)
assert set(ci['on'])=={'push','pull_request','workflow_dispatch','workflow_call'} and set(r['on'])=={'release','workflow_dispatch'}
assert r['on']['release']['types']==['published']
# PRs run once; only main gets post-merge push CI. PDF generation is manual.
assert ci['on']['push']['branches']==['main']
assert set(ci['jobs'])=={'validate'}
pdf=yaml.load((root/'.github/workflows/pdf-acceptance.yml').read_text(),Loader=yaml.BaseLoader)
assert set(pdf['on'])=={'workflow_dispatch'}
assert pdf['jobs']['model-evidence']['uses']=='./.github/workflows/ci.yml'
assert pdf['jobs']['adaptive-pdf']['needs']=='model-evidence'
assert 'if' not in pdf['jobs']['adaptive-pdf']
pdf_steps=pdf['jobs']['adaptive-pdf']['steps']
assert any(x.get('uses','').startswith('actions/download-artifact@') and x.get('with',{}).get('name')=='dev-015c-model-evidence' for x in pdf_steps)
pdf_commands='\n'.join(x.get('run','') for x in pdf_steps)
for marker in ('deploy/build-renderer.sh','renderer.cli pdf','instructions.pdf','b75f99e5a8bbf4690c573063dabc6aabe0dd5d37','source_sha256'):
    assert marker in pdf_commands
for workflow in (ci,):
    assert workflow['concurrency']['cancel-in-progress']=='true'
    assert 'github.event.pull_request.number || github.ref' in workflow['concurrency']['group']
full=yaml.load((root/'.github/workflows/full-acceptance.yml').read_text(),Loader=yaml.BaseLoader)
assert set(full['on'])=={'workflow_dispatch'}
assert full['jobs']['acceptance']['uses']=='./.github/workflows/ci.yml'
assert full['jobs']['acceptance']['with']['full_acceptance']=='true'
assert ci['on']['workflow_call']['inputs']['full_acceptance']=={'type':'boolean','default':'false'}
assert ci['env']['ACCEPTANCE_SCOPE']=="${{ inputs.full_acceptance && 'all' || 'project' }}"
assert 'with' not in pdf['jobs']['model-evidence'], 'PDF uses project-scope model evidence'
for filename in ('dev016a-baseline.yml','shadow-study.yml'):
    research_path=root/'.github/workflows'/filename
    # DEV-016A research workflow exists in this project; both studies remain
    # scoped to relevant files, not documentation-only changes.
    research=yaml.load(research_path.read_text(),Loader=yaml.BaseLoader)
    assert set(research['on'])=={'workflow_dispatch'}, 'Historical source studies are manual after acceptance'
    assert research['concurrency']['cancel-in-progress']=='true'
    assert 'github.event.pull_request.number || github.ref' in research['concurrency']['group']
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
assert 'test_adaptive_step_acceptance.py' in ci_commands
assert '--acceptance-scope "$ACCEPTANCE_SCOPE"' in ci_commands and '--scope "$ACCEPTANCE_SCOPE"' in ci_commands
assert 'test_migrated_runtime_packages.py' in (root/'scripts/check_migration_build.py').read_text()
assert 'test_engine_package.py' in (root/'scripts/check_migration_build.py').read_text()
assert 'test_engine_handoff.py' in (root/'scripts/check_migration_build.py').read_text()
assert '--acceptance-scope all' in commands and 'test_adaptive_step_acceptance.py --version "$VERSION" --scope all' in commands
assert commands.index('test_adaptive_step_acceptance.py')<commands.index('gh release upload')
assert 'deploy/build-renderer.sh' not in ci_commands and 'renderer.cli pdf' not in ci_commands
assert any(x.get('uses','').startswith('actions/upload-artifact@') and x.get('with',{}).get('name')=='dev-015c-model-evidence' for x in ci_steps)
parser_step, = [x for x in ci_steps if x.get('name') == 'Verify STEP export against pinned Renderer parser']
assert parser_step['if'] == "github.event_name == 'pull_request' || github.event_name == 'workflow_dispatch'"
assert '01acd40503845fdde98a3c7422885d73a9422054/renderer/core.py' in parser_step['run']
assert 'bd5e3b7f1cb2753f5a60aef4441968e4a254ee65' in parser_step['run']
assert parser_step['run'].index('git hash-object') < parser_step['run'].index('test_renderer_step_compatibility.py')
assert ci_steps.index(parser_step) < next(i for i,x in enumerate(ci_steps) if x.get('uses','').startswith('actions/upload-artifact@'))
# Parse the actual research shell scripts before expensive source downloads.
# Actions substitutions are evaluated by the runner, so replace them with a
# harmless scalar for bash syntax checking. No workflow commands are executed.
import re
import subprocess
study=yaml.load((root/'.github/workflows/dev016b-stud-compiler.yml').read_text(),Loader=yaml.BaseLoader)
assert set(study['on'])=={'pull_request','workflow_dispatch'}
assert 'scripts/connection_profiles.py' in study['on']['pull_request']['paths']
assert 'catalog/verified-stud-profiles.json' in study['on']['pull_request']['paths']
study_runs=[step['run'] for step in study['jobs']['research']['steps'] if 'run' in step]
for run in study_runs:
    shell=re.sub(r'\$\{\{.*?\}\}', 'true', run, flags=re.DOTALL)
    check_syntax=subprocess.run(['bash','-n'],input=shell,text=True,capture_output=True)
    assert check_syntax.returncode==0, check_syntax.stderr
compile_step, = [run for run in study_runs if 'scripts/dev016b_oriented_seats.py' in run]
probe_lines=[line for line in compile_step.splitlines() if '--probe' in line]
assert compile_step.index('scripts/dev016b_bottom_seats.py --catalog') < compile_step.index('scripts/dev016d_multilevel_seats.py --research')
assert "github.event_name == 'workflow_dispatch' && inputs.full_catalog" in compile_step, 'Historical oriented replay explicitly opt-in'
assert compile_step.index('scripts/dev016d_multilevel_seats.py --research') < compile_step.index('scripts/dev016d_receiver_compiler.py --catalog') < compile_step.index('scripts/dev016d_catalog_contract.py --catalog') < compile_step.index(probe_lines[0])
assert compile_step.count('scripts/dev016d_receiver_compiler.py --catalog')==1
assert 'receiver_scope+=(--full)' in compile_step
assert "github.event_name == 'workflow_dispatch' && inputs.full_receivers" in compile_step, 'Full D2A regeneration manual after successful catalog acceptance'
assert 'github.event_name == \'pull_request\' || inputs.full_receivers' not in compile_step
assert 'scripts/dev016d_receiver_compiler.py' in study['on']['pull_request']['paths']
assert 'scripts/dev016d_stud_supplier_compiler.py' in study['on']['pull_request']['paths']
assert "github.event_name == 'workflow_dispatch' && inputs.full_suppliers" in compile_step
assert "${{ github.event_name == 'workflow_dispatch' && inputs.full_suppliers }}" in compile_step, 'Full D2B1 regeneration manual after catalog acceptance'
assert "github.event.pull_request.number == 32" not in compile_step
assert "supplier_scope+=(--full)" in compile_step
assert 'docs/evidence/dev016d-d2b1-full-results.json' in compile_step
assert 'Full supplier evidence drift' in compile_step
assert compile_step.count('scripts/dev016d_stud_supplier_compiler.py --catalog')==1
assert compile_step.index('scripts/dev016d_stud_supplier_compiler.py --catalog') < compile_step.index('scripts/dev016d_prepare_supplier_activation.py --research')
assert compile_step.index('scripts/dev016d_receiver_acceptance.py --focused') < compile_step.index('scripts/dev016d_stud_supplier_compiler.py --catalog')
# BaseLoader deliberately preserves YAML scalar values as strings (also
# used to avoid YAML 1.1 coercion of the workflow's 'on' key).
for name in ('full_catalog','full_suppliers','full_receivers','complex_receivers','rigid_axles','round_receivers'):
    entry=study['on']['workflow_dispatch']['inputs'][name]
    assert entry['type']=='boolean' and entry['default']=='false', 'Full source studies must be opt-in: '+name
assert compile_step.index('scripts/dev016d_receiver_compiler.py --catalog') < compile_step.index('scripts/dev016d_receiver_acceptance.py --focused')
assert study['permissions']=={'contents':'read'}
assert set(study['jobs'])=={'research'}, 'Temporary index transfer job removed'
assert 'catalog/verified-oriented-suppliers.json' in study['on']['pull_request']['paths']
assert not any('actions/download-artifact' in step.get('uses','') for job in study['jobs'].values() for step in job['steps'])
assert 'scripts/dev016d_complex_receivers.py' in study['on']['pull_request']['paths']
d4a,=[step for step in study['jobs']['research']['steps'] if step.get('name')=='Verify D4A round and curved receiver candidates']
assert d4a['if']=="(github.event_name == 'pull_request' && github.head_ref == 'dev-016d4-complex-geometry') || (github.event_name == 'workflow_dispatch' && inputs.complex_receivers)"
assert d4a['run'].count('scripts/dev016d_complex_receivers.py --catalog')==1
assert 'scripts/dev016d_geometry_mouths.py' in study['on']['pull_request']['paths']
assert d4a['run'].count('scripts/dev016d_geometry_mouths.py --catalog')==1
assert d4a['run'].index('scripts/dev016d_complex_receivers.py --catalog') < d4a['run'].index('scripts/dev016d_geometry_mouths.py --catalog')
assert 'scripts/dev016d_metadata_diagnostics.py' in study['on']['pull_request']['paths']
assert d4a['run'].count('scripts/dev016d_metadata_diagnostics.py --catalog')==1
assert d4a['run'].index('scripts/dev016d_geometry_mouths.py --catalog') < d4a['run'].index('scripts/dev016d_metadata_diagnostics.py --catalog')
assert 'scripts/dev016d_affine_connectors.py' in study['on']['pull_request']['paths']
assert d4a['run'].count('scripts/dev016d_affine_connectors.py --catalog')==1
assert d4a['run'].index('scripts/dev016d_metadata_diagnostics.py --catalog') < d4a['run'].index('scripts/dev016d_affine_connectors.py --catalog')
assert 'scripts/dev016d_variant_identity.py' in study['on']['pull_request']['paths']
assert d4a['run'].count('scripts/dev016d_variant_identity.py --catalog')==1
assert d4a['run'].index('scripts/dev016d_affine_connectors.py --catalog') < d4a['run'].index('scripts/dev016d_variant_identity.py --catalog')
assert 'scripts/dev016d_rigid_axle_study.py' in study['on']['pull_request']['paths']
assert 'docs/evidence/dev016d-d5b-source-scope.json' in study['on']['pull_request']['paths']
d5b,=[step for step in study['jobs']['research']['steps'] if step.get('name')=='Verify D5B rigid axle and keyed receiver candidates']
assert d5b['if']=="(github.event_name == 'pull_request' && (github.head_ref == 'dev-016d5-weighted-mechanical-gaps' || github.head_ref == 'dev-016d5c2-section-ray-equivalence')) || (github.event_name == 'workflow_dispatch' && inputs.rigid_axles)"
assert d5b['run'].count('scripts/dev016d_rigid_axle_study.py --catalog')==1
assert "(github.head_ref == 'dev-016d5-weighted-mechanical-gaps' || github.head_ref == 'dev-016d5c2-section-ray-equivalence')" in compile_step and 'exit 0' in compile_step
assert 'scripts/dev016d_round_receiver_study.py' in study['on']['pull_request']['paths']
assert 'docs/evidence/dev016d-d5d-source-scope.json' in study['on']['pull_request']['paths']
d5d,=[step for step in study['jobs']['research']['steps'] if step.get('name')=='Verify D5D round mechanical receiver candidates']
assert d5d['if']=="(github.event_name == 'pull_request' && github.head_ref == 'dev-016d5d-round-receivers') || (github.event_name == 'workflow_dispatch' && inputs.round_receivers)"
assert d5d['run'].count('scripts/dev016d_round_receiver_study.py --catalog')==1
assert "github.head_ref == 'dev-016d5d-round-receivers'" in compile_step and '(inputs.rigid_axles || inputs.round_receivers)' in compile_step
assert 'scripts/dev016d_catalog_contract.py' in study['on']['pull_request']['paths']
assert len(probe_lines)==1 and 'python -B scripts/dev016b_oriented_seats.py ' in probe_lines[0] and probe_lines[0].strip().endswith('--probe')
assert "github.event_name == 'workflow_dispatch' && inputs.full_catalog" in compile_step, 'Full study is manual after B acceptance'
assert compile_step.index(probe_lines[0]) < compile_step.index('scripts/dev016b_stud_compiler.py')
assert compile_step.index('scripts/dev016b_stud_compiler.py') < compile_step.index('--mode baseline') < compile_step.index('--catalog-candidates') < compile_step.index('--mode aggregate')
assert sum('python -B scripts/dev016b_oriented_seats.py ' in line for line in compile_step.splitlines())==2, 'One probe and one full historical sweep, no unrelated manual fallback'
# Mechanical study shell syntax, manual trigger and independent test ordering.
mechanical=yaml.load((root/'.github/workflows/dev016c-mechanical-compiler.yml').read_text(),Loader=yaml.BaseLoader)
assert set(mechanical['on'])=={'workflow_dispatch'}, 'Historical mechanical study is manual after acceptance'
mechanical_runs=[step['run'] for step in mechanical['jobs']['research']['steps'] if 'run' in step]
for run in mechanical_runs:
    check_syntax=subprocess.run(['bash','-n'],input=re.sub(r'\$\{\{.*?\}\}', 'true', run, flags=re.DOTALL),text=True,capture_output=True)
    assert check_syntax.returncode==0, check_syntax.stderr
mechanical_commands='\n'.join(mechanical_runs)
assert mechanical_commands.index('test_dev016c_wheel_family.py') < mechanical_commands.index('scripts/dev016c_wheel_family.py')
assert mechanical_commands.count('python -B scripts/dev016c_wheel_family.py --catalog')==1
assert mechanical_commands.index('scripts/dev016c_wheel_family.py --catalog') < mechanical_commands.index('scripts/dev016c_centered_wheels.py --catalog') < mechanical_commands.index('scripts/dev016c_technic_pins.py --catalog') < mechanical_commands.index('scripts/dev016c_technic_axles.py --catalog') < mechanical_commands.index('scripts/dev016c_bar_clips.py --catalog') < mechanical_commands.index('scripts/dev016c_hinges.py --catalog')
assert mechanical_commands.index('scripts/dev016c_hinges.py --catalog') < mechanical_commands.index('scripts/dev016c_verify_replay.py --focused')
assert mechanical_commands.count('extra+=(--full-catalog)')==1
assert "github.event_name == 'workflow_dispatch' && inputs.full_catalog" in mechanical_commands, 'Full C study manual after acceptance'
assert 'for scope in "${scopes[@]}"; do' in mechanical_commands
assert 'dev016b_oriented_seats.py --catalog' not in mechanical_commands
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
