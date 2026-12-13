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
            return r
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
        if kind=='official_release':
            d1=json.loads(good.read_text())
            p=d1['submodels'][0]['parts'][0]; p['ldraw_part']='11212.dat'
            q=json.loads(json.dumps(p)); q['instance_id']='p002'; q['placement']['position']['y']=-8
            d1['submodels'][0]['parts'].append(q)
            d1['submodels'][0]['build_steps']=[['p001'],['p002']]
            path=w/'d1a.json'; path.write_text(json.dumps(d1)); out=w/'d1a.ldr'
            run('validate_model.py',path,catalog,'--report',report)
            if json.loads(report.read_text())['checks']['sequence_connectivity']!='passed':
                raise ValueError('D1A sequence validation failed')
            run('export_validated_model.py',path,catalog,out,'--format','ldr')
            if out.read_text().count('11212.dat')!=2: raise ValueError('D1A export mismatch')
            q['placement']['position']['y']=-16
            path.write_text(json.dumps(d1)); out.unlink()
            run('export_validated_model.py',path,catalog,out,'--format','ldr',expected=1)
            if out.exists(): raise ValueError('D1A disconnected export created')
        if kind=='official_release':
            for ident,x in (('11477.dat',-10),('15068.dat',0)):
                m=json.loads(good.read_text())
                p=m['submodels'][0]['parts'][0]; p['ldraw_part']='3003.dat'
                q=json.loads(json.dumps(p)); q.update(instance_id='p002',ldraw_part=ident)
                q['placement']['position'].update(x=x,y=0,z=20)
                m['submodels'][0]['parts'].append(q); m['submodels'][0]['build_steps']=[['p001'],['p002']]
                path=w/(ident+'.json'); path.write_text(json.dumps(m)); out=w/(ident+'.ldr')
                run('validate_model.py',path,catalog,'--report',report)
                if json.loads(report.read_text())['checks']['sequence_connectivity']!='passed':
                    raise ValueError('D1B1 sequence validation failed')
                run('export_validated_model.py',path,catalog,out,'--format','ldr')
                if ident not in out.read_text(): raise ValueError('D1B1 export missing')
                q['placement']['position']['y']=-8; path.write_text(json.dumps(m)); out.unlink()
                run('export_validated_model.py',path,catalog,out,'--format','ldr',expected=1)
                if out.exists(): raise ValueError('D1B1 gap export created')
        if kind=='official_release':
            for ident,x,spacer in (('11477.dat',-10,'3023.dat'),('15068.dat',0,'3023b.dat')):
                m=json.loads(good.read_text())
                p=m['submodels'][0]['parts'][0]; p['ldraw_part']='3022.dat'
                q=json.loads(json.dumps(p)); q.update(instance_id='p002',ldraw_part=spacer)
                q['placement']['position'].update(x=0,y=-8,z=10)
                s=json.loads(json.dumps(p)); s.update(instance_id='p003',ldraw_part=ident)
                s['placement']['position'].update(x=x,y=0,z=0)
                m['submodels'][0]['parts'].extend((q,s))
                m['submodels'][0]['build_steps']=[['p001'],['p002'],['p003']]
                path=w/('multilevel-'+ident+'.json'); path.write_text(json.dumps(m))
                out=w/('multilevel-'+ident+'.ldr')
                run('validate_model.py',path,catalog,'--report',report)
                d=json.loads(report.read_text())
                if (d['checks']['sequence_connectivity']!='passed' or len(d['buildability']['edges'])!=3 or
                    {p[1] for edge in d['buildability']['edges'] if any(a[-1]=='p003' for a in (edge['a'],edge['b']))
                     for p in edge['centres_ldu']}!={0,-8}):
                    raise ValueError('D1B2A two-level sequence/edge validation failed')
                run('export_validated_model.py',path,catalog,out,'--format','ldr')
                if not all(k in out.read_text() for k in ('3022.dat',spacer,ident)) or out.read_text().count('0 STEP')!=2:
                    raise ValueError('D1B2A three-part STEP export mismatch')
                q['placement']['position']['z']=-10; path.write_text(json.dumps(m)); out.unlink()
                run('export_validated_model.py',path,catalog,out,'--format','ldr',expected=1)
                if out.exists(): raise ValueError('D1B2A recess collision export created')
        active=json.loads(run('connection_profiles.py','--list').stdout)['parts']
        if len(active)!=2694 or len({p['part_id'] for p in active})!=2694 or sum(p.get('identity_evidence')=='D4E verified identity alias index' for p in active)!=113:
            raise ValueError('D4E identity index parity failed')
        active=[p for p in active if not p.get('identity_evidence')]
        if len(active)!=2581 or len({p['part_id'] for p in active})!=2581 or sum(p.get('oriented_supplier_evidence')=='D2B2 approved supplier index' for p in active)!=1869:
            raise ValueError('D2A active index parity failed')
        if sum(p.get('evidence')=='D4A verified complex receiver index' for p in active)!=11:
            raise ValueError('D4A active receiver count mismatch')
        if sum(p.get('evidence')=='D4C verified geometric receiver index' for p in active)!=5:
            raise ValueError('D4C active receiver count mismatch')
        if sum(p.get('evidence')=='D4C verified isolated receiver index' for p in active)!=4:
            raise ValueError('D4C isolated receiver count mismatch')
        if sum(p.get('evidence')=='D4D verified affine receiver index' for p in active)!=6:
            raise ValueError('D4D affine receiver count mismatch')
        if sum(p.get('evidence')=='D5D verified stepped receiver index' for p in active)!=21:
            raise ValueError('D5D stepped receiver count mismatch')
        if sum(p.get('mechanical_evidence')=='D5D approved nominal mechanical index' for p in active)!=1:
            raise ValueError('D5D active mechanical index parity failed')
        if sum(p.get('mechanical_evidence')=='D3C approved nominal mechanical index' for p in active)!=288:
            raise ValueError('D3C active mechanical index parity failed')
        if sum(p.get('evidence')=='D2A generated and replayed index' for p in active)!=678:
            raise ValueError('D2A generated receiver count mismatch')
        if kind=='official_release':
            for ident,x,y,z in (('3070b.dat',10,-8,10),('3069b.dat',0,-8,10),('11153.dat',10,-24,20)):
                m=json.loads(good.read_text())
                p=m['submodels'][0]['parts'][0];p['ldraw_part']='3022.dat'
                q=json.loads(json.dumps(p));q.update(instance_id='p002',ldraw_part=ident)
                q['placement']['position'].update(x=x,y=y,z=z)
                m['submodels'][0]['parts'].append(q);m['submodels'][0]['build_steps']=[['p001'],['p002']]
                path=w/('generated-'+ident+'.json');path.write_text(json.dumps(m))
                output=w/('generated-'+ident+'.ldr')
                run('validate_model.py',path,catalog,'--report',report)
                d=json.loads(report.read_text())
                if d['checks']['sequence_connectivity']!='passed' or len(d['buildability']['edges'])!=1:
                    raise ValueError('D2A generated receiver sequence failed '+ident)
                run('export_validated_model.py',path,catalog,output,'--format','ldr')
                if ident not in output.read_text() or output.read_text().count('0 STEP')!=1:
                    raise ValueError('D2A generated receiver STEP export failed '+ident)
                output.unlink()
                for offset in (-64,2):
                    q['placement']['position']['y']=y+offset
                    path.write_text(json.dumps(m))
                    run('export_validated_model.py',path,catalog,output,'--format','ldr',expected=1)
                    if output.exists(): raise ValueError('D2A invalid generated receiver exported '+ident)
        legacy = ROOT/'examples/studio-compatibility/03-submodels-mpd/model.json'
        blocked = w/'disconnected.mpd'
        run('validate_model.py',legacy,catalog,'--report',report,*flags,expected=1)
        if json.loads(report.read_text())['checks']['connectivity']!='failed':
            raise ValueError('Physical delivery gate not enforced')
        run('export_validated_model.py',legacy,catalog,blocked,*flags,expected=1)
        if blocked.exists():
            raise ValueError('Disconnected export created')
        positive = json.loads(legacy.read_text())
        positive['submodels'][0]['submodel_instances'][1]['placement']['position'].update(x=-50,y=-48)
        positive_path=w/'connected.json'; positive_path.write_text(json.dumps(positive))
        for fmt, model in [('ldr',good),('mpd',positive_path)]:
            out = w/f'model.{fmt}'
            run('export_validated_model.py',model,catalog,out,'--format',fmt,*flags)
            if not out.is_file() or not out.stat().st_size:
                raise ValueError('Export missing')
            handoff=w/f'handoff-{fmt}.json'
            run('renderer_handoff.py','prepare',out,'--output',handoff,'--internal-model',model,'--catalog',catalog,*flags)
            payload=json.loads(handoff.read_text())
            if payload['text'].encode('utf-8')!=out.read_bytes():
                raise ValueError('Renderer handoff byte mismatch')
        # Actual packaged schema and validator, using existing reusable MPD fixture.
        model = json.loads((ROOT/'examples/studio-compatibility/03-submodels-mpd/model.json').read_text())
        model['submodels'][0]['build_steps'] = [['sm001'], ['sm002']]
        model['submodels'][1]['build_steps'] = [['p001'], ['p002']]
        sequence = w/'sequence.json'
        sequence.write_text(json.dumps(model))
        run('validate_model.py',sequence,catalog,'--report',report,*flags,expected=1)
        proof = json.loads(report.read_text())
        if proof['checks']['build_sequence'] != 'passed' or proof['statistics']['expanded_parts'] != 4:
            raise ValueError('Build sequence validation failed')
        run('buildability_diagnostics.py',sequence,catalog,'--report',diagnostic,*flags,expected=1)
        seqdiag=json.loads(diagnostic.read_text())
        if seqdiag['checks']['sequence_connectivity']!='failed' or not any(f['code']=='BV302' and f['submodel']=='main' and f['step']==2 for f in seqdiag['findings']):
            raise ValueError('Disconnected mounting step was not detected')
        connected=json.loads(sequence.read_text())
        connected['submodels'][0]['submodel_instances'][1]['placement']['position'].update(x=-50,y=-48)
        connected_path=w/'connected-sequence.json'
        connected_path.write_text(json.dumps(connected))
        run('buildability_diagnostics.py',connected_path,catalog,'--report',diagnostic,*flags)
        seqdiag=json.loads(diagnostic.read_text())
        if seqdiag['checks']['sequence_connectivity']!='passed' or [s['physical_parts'] for s in seqdiag['sequence']['steps']]!=[1,2,2,4]:
            raise ValueError('Connected mounting sequence failed')
        partial=json.loads(connected_path.read_text())
        partial['submodels'][0]['submodel_instances'][1]['placement']['position']['x']=-40
        partial_path=w/'partial.json'; partial_path.write_text(json.dumps(partial))
        run('validate_model.py',partial_path,catalog,'--report',report,*flags,expected=1)
        pr=json.loads(report.read_text())
        if pr['buildability']['result']!='partial' or pr['checks']['connectivity']!='partial':
            raise ValueError('Partial model was not distinguished from known failure')
        repair=w/'repair.json'
        run('failure_handling.py',report,catalog,'--output',repair)
        rr=json.loads(repair.read_text())
        if rr['delivery_allowed'] or rr['status']!='repair_planned' or not any('BV092' in a['finding_codes'] for a in rr['actions']):
            raise ValueError('Physical repair plan missing')
        partial_out=w/'partial.mpd'
        run('export_validated_model.py',partial_path,catalog,partial_out,*flags,expected=1)
        if partial_out.exists(): raise ValueError('Partial model exported')
        stepped = w/'sequence.mpd'
        run('export_validated_model.py',sequence,catalog,stepped,'--format','mpd',*flags,expected=1)
        if stepped.exists(): raise ValueError('Disconnected sequence exported')
        run('export_validated_model.py',connected_path,catalog,stepped,'--format','mpd',*flags)
        original = stepped.read_bytes()
        if original.count(b'\n0 STEP\n') != 2:
            raise ValueError('Sequence export lost steps')
        handoff=w/'handoff-sequence.json'
        run('renderer_handoff.py','prepare',stepped,'--output',handoff,'--internal-model',connected_path,'--catalog',catalog,*flags)
        denied=w/'denied.json'
        run('renderer_handoff.py','prepare',stepped,'--output',denied,'--internal-model',sequence,'--catalog',catalog,*flags,expected=1)
        if denied.exists(): raise ValueError('Blocked handoff created')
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
        # DEV-015B actual helper in the installed runtime, then secure export.
        from copy import deepcopy
        group_model=json.loads(good.read_text())
        sm=group_model["submodels"][0]
        for iid,x in (("left",-20),("right",20)):
            part=deepcopy(sm["parts"][0])
            part.update(instance_id=iid,ldraw_part="3003.dat")
            part["placement"]["position"].update(x=x,y=-24,z=0)
            sm["parts"].append(part)
        sm["build_steps"]=[["p001"],["left"],["right"]]
        group_source=w/"group-source.json"
        group_source.write_text(json.dumps(group_model))
        grouped=w/"grouped.json"
        run("group_build_steps.py",group_source,catalog,"--output",grouped,*flags)
        assert json.loads(grouped.read_text())["submodels"][0]["build_steps"]==[["p001"],["left","right"]]
        group_export=w/"grouped.ldr"
        run("export_validated_model.py",grouped,catalog,group_export,"--format","ldr",*flags)
        assert group_export.read_bytes().count(b"\n0 STEP\n")==1
        for model in [ROOT/'tests/catalog/unknown-part.invalid.json',ROOT/'tests/geometry/overlap.invalid.json']:
            out = w/'blocked.ldr'
            run('export_validated_model.py',model,catalog,out,*flags,expected=1)
            if out.exists():
                raise ValueError('Invalid export was created')
        run('validate_model.py',good,w/'missing.json','--report',report,*flags,expected=1)
        if kind == 'fixture':
            run('export_validated_model.py',good,catalog,w/'fixture-blocked.ldr',expected=1)
    print(json.dumps({'result':'pass','catalog_kind':kind,'fingerprint':data['source']['fingerprint'],'connection_profile_primitives':'passed','buildability_diagnostics':'passed','sequence_connectivity':'passed','adaptive_grouping':'passed','scope':'static validation, actual file export and scope-limited standard seating primitives, not GUI or physical verification'}))
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
