"""Exercise the actual LEGO runtime from an isolated model workspace."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--allow-fixture', action='store_true')
    a = p.parse_args()
    catalog = ROOT/'catalog/catalog.json'
    data = json.loads(catalog.read_text(encoding='utf-8'))
    kind = data['source']['kind']
    if kind != 'official_release' and not (kind == 'fixture' and a.allow_fixture):
        raise ValueError('Production requires official_release catalog')
    flags = ['--allow-fixture'] if kind == 'fixture' else []
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
    with tempfile.TemporaryDirectory() as td:
        w = Path(td)
        def run(script, *args, expected=0):
            r = subprocess.run([sys.executable, '-B', str(ROOT/'scripts'/script), *map(str,args)], cwd=w, env=env, capture_output=True, text=True, timeout=120)
            if r.returncode != expected:
                raise RuntimeError(f'{script}: expected {expected}, got {r.returncode}: {r.stdout} {r.stderr}')
        run('validate_catalog.py', catalog)
        run('connection_profiles.py')
        diagnostic=w/'buildability.json'
        run('buildability_diagnostics.py',ROOT/'examples/studio-compatibility/03-submodels-mpd/model.json',catalog,'--report',diagnostic,*flags,expected=1)
        d=json.loads(diagnostic.read_text())
        if d['checks']['connectivity']!='failed' or d['statistics']['component_count']!=2 or d['statistics']['expanded_parts']!=4 or d['static_preflight']['result']!='pass':
            raise ValueError('Buildability diagnostic failed')
        run('buildability_diagnostics.py',ROOT/'schemas/examples/simple-table.valid.json',catalog,'--report',diagnostic,*flags)
        if json.loads(diagnostic.read_text())['checks']['connectivity']!='passed':
            raise ValueError('Single-part diagnostic failed')
        request = w/'request.json'
        run('interpret_requirements.py', 'Bygg en röd traktor, 20 studs lång och max 100 delar.', '--catalog', catalog, '--output', request)
        from jsonschema import Draft202012Validator
        Draft202012Validator(json.loads((ROOT/'schemas/interpreted-request.schema.json').read_text())).validate(json.loads(request.read_text()))
        if json.loads(request.read_text())['max_parts'] != 100:
            raise ValueError('Requirement interpretation failed')
        good = ROOT/'schemas/examples/simple-table.valid.json'
        report = w/'report.json'
        run('validate_model.py',good,catalog,'--report',report,*flags)
        if json.loads(report.read_text())['result'] != 'pass':
            raise ValueError('Model validation failed')
        for fmt, model in [('ldr',good),('mpd',ROOT/'examples/studio-compatibility/03-submodels-mpd/model.json')]:
            out = w/f'model.{fmt}'
            run('export_validated_model.py',model,catalog,out,'--format',fmt,*flags)
            if not out.is_file() or not out.stat().st_size:
                raise ValueError('Export missing')
            handoff=w/f'handoff-{fmt}.json'
            run('renderer_handoff.py','prepare',out,'--output',handoff)
            payload=json.loads(handoff.read_text())
            if payload['text'].encode('utf-8')!=out.read_bytes():
                raise ValueError('Renderer handoff byte mismatch')
        # Actual packaged schema and validator, using existing reusable MPD fixture.
        model = json.loads((ROOT/'examples/studio-compatibility/03-submodels-mpd/model.json').read_text())
        model['submodels'][0]['build_steps'] = [['sm001'], ['sm002']]
        model['submodels'][1]['build_steps'] = [['p001'], ['p002']]
        sequence = w/'sequence.json'
        sequence.write_text(json.dumps(model))
        run('validate_model.py',sequence,catalog,'--report',report,*flags)
        proof = json.loads(report.read_text())
        if proof['checks']['build_sequence'] != 'passed' or proof['statistics']['expanded_parts'] != 4:
            raise ValueError('Build sequence validation failed')
        stepped = w/'sequence.mpd'
        run('export_validated_model.py',sequence,catalog,stepped,'--format','mpd',*flags)
        original = stepped.read_bytes()
        if original.count(b'\n0 STEP\n') != 2:
            raise ValueError('Sequence export lost steps')
        handoff=w/'handoff-sequence.json'
        run('renderer_handoff.py','prepare',stepped,'--output',handoff)
        if json.loads(handoff.read_text())['text'].encode('utf-8') != original:
            raise ValueError('Sequence handoff byte mismatch')
        model['submodels'][0]['build_steps'] = [['sm001'], ['sm001']]
        sequence.write_text(json.dumps(model))
        run('validate_model.py',sequence,catalog,'--report',report,*flags,expected=1)
        if json.loads(report.read_text())['checks']['build_sequence'] != 'failed':
            raise ValueError('Invalid build sequence accepted')
        run('export_validated_model.py',sequence,catalog,stepped,'--format','mpd',*flags,expected=1)
        if stepped.read_bytes() != original:
            raise ValueError('Invalid sequence overwrote valid output')
        for model in [ROOT/'tests/catalog/unknown-part.invalid.json',ROOT/'tests/geometry/overlap.invalid.json']:
            out = w/'blocked.ldr'
            run('export_validated_model.py',model,catalog,out,*flags,expected=1)
            if out.exists():
                raise ValueError('Invalid export was created')
        run('validate_model.py',good,w/'missing.json','--report',report,*flags,expected=1)
        if kind == 'fixture':
            run('export_validated_model.py',good,catalog,w/'fixture-blocked.ldr',expected=1)
    print(json.dumps({'result':'pass','catalog_kind':kind,'fingerprint':data['source']['fingerprint'],'connection_profile_primitives':'passed','buildability_diagnostics':'passed','scope':'static validation, actual file export and scope-limited standard seating primitives, not GUI or physical verification'}))
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
