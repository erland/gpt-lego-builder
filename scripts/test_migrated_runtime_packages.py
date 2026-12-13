#!/usr/bin/env python3
"""Exercise the five actual ZIPs with isolated workspaces; never simulate hosts."""
from __future__ import annotations
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile
import yaml
from jsonschema import Draft202012Validator

LAYOUTS = {
    'chat': ('knowledge/lego-runtime', False),
    'claude-project': ('project/knowledge/lego-runtime', False),
    'claude-skills': ('skills/lego-model-building', True),
    'opencode': ('.opencode/skills/lego-model-building', True),
    'plugin': ('skills/lego-model-building', True),
}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--project-root', type=Path, default=Path(__file__).resolve().parents[1])
    ap.add_argument('--version', required=True)
    ap.add_argument('--report', type=Path)
    a = ap.parse_args()
    root = a.project_root.resolve()
    cfg = yaml.safe_load((root/'gpt-project.yaml').read_text())
    skill, = cfg['skills']['definitions']
    checks = {}
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
    def exercise(target, layout, flat):
        archive = root/'dist'/f'lego-modellbyggaren-{target}-{a.version}.zip'
        results = {}
        def test(name, condition):
            results[name] = bool(condition)
            if not condition: raise AssertionError(name)
        with tempfile.TemporaryDirectory(prefix=f'lego-{target}-') as temp:
            base = Path(temp)
            package = base/'package'; package.mkdir()
            workspace = base/'workspace'; workspace.mkdir()
            with zipfile.ZipFile(archive) as z:
                names = z.namelist()
                test('archive_integrity', z.testzip() is None and len(names)==len(set(names)) and all(not Path(n).is_absolute() and '..' not in Path(n).parts for n in names))
                m = json.loads(z.read('MANIFEST.json'))
                test('manifest_integrity', m['version']==a.version and set(names)=={'MANIFEST.json',*(f['path'] for f in m['files'])} and all(digest(z.read(f['path']))==f['sha256'] and len(z.read(f['path']))==f['size'] for f in m['files']))
                test('no_dev_cache_or_mcp', not any(any(p in {'__pycache__','.git','tests','evals'} for p in Path(n).parts) or Path(n).name in {'.gitignore','mcp.json'} or n.endswith('.pyc') for n in names))
                # DEV-015A: actual instructions, not a reference document.
                instruction_path = {
                    'chat': 'assistant/instructions.md',
                    'claude-project': 'project/instructions.md',
                    'claude-skills': 'skills/lego-model-building/SKILL.md',
                    'opencode': '.opencode/skills/lego-model-building/SKILL.md',
                    'plugin': 'skills/lego-model-building/SKILL.md',
                }[target]
                behavior = (root/'canonical/skills/lego-model-building/behavior.md').read_text(encoding='utf-8')
                policy = behavior.split('- DEV-015A – Adaptiva byggsteg:',1)[1].split('## Arbetsflöde',1)[0].rstrip()
                test('adaptive_build_policy_parity', ('- DEV-015A – Adaptiva byggsteg:'+policy) in z.read(instruction_path).decode('utf-8'))
                z.extractall(package)
            r = package/layout
            test('declared_resource_hashes', all((r/(f'{cat}/{Path(ref).name}' if flat else ref)).is_file() and digest((r/(f'{cat}/{Path(ref).name}' if flat else ref)).read_bytes())==digest((root/ref).read_bytes()) for cat in ('references','assets','scripts') for ref in skill[cat]))
            catalog = r/('assets/catalog.json' if flat else 'catalog/catalog.json')
            schema = r/('assets' if flat else 'schemas')
            scripts = r/'scripts'
            good = root/'schemas/examples/simple-table.valid.json'
            unknown = root/'tests/catalog/unknown-part.invalid.json'
            geom = root/'tests/geometry/overlap.invalid.json'
            mpd = root/'examples/studio-compatibility/03-submodels-mpd/model.json'
            def run(script, *args, expected=0):
                p = subprocess.run([sys.executable,str(scripts/script),*map(str,args)],cwd=workspace,env=env,capture_output=True,text=True,timeout=60)
                if p.returncode != expected: raise AssertionError(f'{script}: expected {expected}; got {p.returncode}\n{p.stdout}\n{p.stderr}')
                return p
            proof=run('connection_profiles.py')
            test('connection_profile_primitives', 'Connection profile primitive smoke: PASS' in proof.stdout)
            diagnostic=workspace/'buildability.json'
            run('buildability_diagnostics.py',mpd,catalog,'--report',diagnostic,'--allow-fixture',expected=1)
            d=json.loads(diagnostic.read_text())
            test('disconnected_format_fixture',d['checks']['connectivity']=='failed' and d['statistics']['component_count']==2 and d['statistics']['expanded_parts']==4 and d['static_preflight']['result']=='pass')
            run('buildability_diagnostics.py',good,catalog,'--report',diagnostic,'--allow-fixture')
            test('single_part_diagnostic',json.loads(diagnostic.read_text())['checks']['connectivity']=='passed')
            request=workspace/'request.json'
            run('interpret_requirements.py','Bygg en liten röd traktor, 20 studs lång och max 250 delar.','--output',request)
            data=json.loads(request.read_text()); Draft202012Validator(json.loads((schema/'interpreted-request.schema.json').read_text())).validate(data)
            test('interpretation',data['max_parts']==250 and data['target_envelope_studs']['depth']==20)
            report=workspace/'report.json'
            run('validate_model.py',good,catalog,'--allow-fixture','--report',report)
            test('fixture_validation_pass',json.loads(report.read_text())['result']=='pass')
            ldr=workspace/'model.ldr'; run('export_validated_model.py',good,catalog,ldr,'--format','ldr','--allow-fixture')
            test('ldr_export',ldr.exists() and '3001.dat' in ldr.read_text())
            # D1A: new profile query and actual positive and blocked delivery.
            query=json.loads(run('connection_profiles.py','--part','11212.dat','2780.dat').stdout)
            test('d1a_scoped_query',query['parts'][0]['status']=='supported_in_scope' and query['parts'][1]['status']=='unsupported')
            if json.loads(catalog.read_text())['source']['kind']=='official_release':
                d1=json.loads(good.read_text())
                p=d1['submodels'][0]['parts'][0]
                p['ldraw_part']='11212.dat'
                q=json.loads(json.dumps(p))
                q['instance_id']='p002'; q['placement']['position']['y']=-8
                d1['submodels'][0]['parts'].append(q)
                d1['submodels'][0]['build_steps']=[['p001'],['p002']]
                d1path=workspace/'d1a.json'; d1path.write_text(json.dumps(d1))
                d1out=workspace/'d1a.ldr'
                run('validate_model.py',d1path,catalog,'--report',report)
                test('d1a_sequence_pass',json.loads(report.read_text())['checks']['sequence_connectivity']=='passed')
                run('export_validated_model.py',d1path,catalog,d1out,'--format','ldr')
                test('d1a_actual_export',d1out.read_text().count('11212.dat')==2)
                q['placement']['position']['y']=-16
                d1path.write_text(json.dumps(d1))
                d1out.unlink()
                run('export_validated_model.py',d1path,catalog,d1out,'--format','ldr',expected=1)
                test('d1a_disconnected_no_export',not d1out.exists())
            # D1B1: real slope receiver-only model and blocked gap export.
            if json.loads(catalog.read_text())['source']['kind']=='official_release':
                for ident,x in (('11477.dat',-10),('15068.dat',0)):
                    m=json.loads(good.read_text())
                    p=m['submodels'][0]['parts'][0]; p['ldraw_part']='3003.dat'
                    q=json.loads(json.dumps(p)); q.update(instance_id='p002',ldraw_part=ident)
                    q['placement']['position'].update(x=x,y=0,z=20)
                    m['submodels'][0]['parts'].append(q)
                    m['submodels'][0]['build_steps']=[['p001'],['p002']]
                    path=workspace/(ident+'.json'); path.write_text(json.dumps(m))
                    output=workspace/(ident+'.ldr')
                    run('validate_model.py',path,catalog,'--report',report)
                    d=json.loads(report.read_text())
                    test('d1b1_'+ident+'_sequence',d['checks']['sequence_connectivity']=='passed')
                    run('export_validated_model.py',path,catalog,output,'--format','ldr')
                    test('d1b1_'+ident+'_export',ident in output.read_text())
                    q['placement']['position']['y']=-8
                    path.write_text(json.dumps(m)); output.unlink()
                    run('export_validated_model.py',path,catalog,output,'--format','ldr',expected=1)
                    test('d1b1_'+ident+'_gap_block',not output.exists())
            # D1B2A: actual three-part assembly, two distinct slope seat levels.
            if json.loads(catalog.read_text())['source']['kind']=='official_release':
                for ident,x,spacer in (('11477.dat',-10,'3023.dat'),('15068.dat',0,'3023b.dat')):
                    m=json.loads(good.read_text())
                    p=m['submodels'][0]['parts'][0]; p['ldraw_part']='3022.dat'
                    q=json.loads(json.dumps(p)); q.update(instance_id='p002',ldraw_part=spacer)
                    q['placement']['position'].update(x=0,y=-8,z=10)
                    s=json.loads(json.dumps(p)); s.update(instance_id='p003',ldraw_part=ident)
                    s['placement']['position'].update(x=x,y=0,z=0)
                    m['submodels'][0]['parts'].extend((q,s))
                    m['submodels'][0]['build_steps']=[['p001'],['p002'],['p003']]
                    path=workspace/('multilevel-'+ident+'.json'); path.write_text(json.dumps(m))
                    output=workspace/('multilevel-'+ident+'.ldr')
                    run('validate_model.py',path,catalog,'--report',report)
                    d=json.loads(report.read_text())
                    test('d1b2a_'+ident+'_sequence',d['checks']['sequence_connectivity']=='passed')
                    test('d1b2a_'+ident+'_two_levels',len(d['buildability']['edges'])==3 and
                        {p[1] for edge in d['buildability']['edges'] if any(a[-1]=='p003' for a in (edge['a'],edge['b']))
                         for p in edge['centres_ldu']}=={0,-8})
                    run('export_validated_model.py',path,catalog,output,'--format','ldr')
                    test('d1b2a_'+ident+'_export',all(k in output.read_text() for k in ('3022.dat',spacer,ident)) and
                         output.read_text().count('0 STEP')==2)
                    q['placement']['position']['z']=-10
                    path.write_text(json.dumps(m)); output.unlink()
                    run('export_validated_model.py',path,catalog,output,'--format','ldr',expected=1)
                    test('d1b2a_'+ident+'_recess_collision_block',not output.exists())
            # D2A: query and actual exports from the generated index, not
            # merely byte parity of the resource or injected research profiles.
            active=json.loads(run('connection_profiles.py','--list').stdout)['parts']
            test('d4e_active_exact_ids',len(active)==2694 and len({p['part_id'] for p in active})==2694)
            test('d4e_identity_alias_count',sum(p.get('identity_evidence')=='D4E verified identity alias index' for p in active)==113)
            active=[p for p in active if not p.get('identity_evidence')]
            test('d4c_active_exact_ids',len(active)==2581 and len({p['part_id'] for p in active})==2581)
            test('d4c_active_receiver_ids',sum(p.get('evidence')=='D4C verified geometric receiver index' for p in active)==5)
            test('d4c_isolated_receiver_ids',sum(p.get('evidence')=='D4C verified isolated receiver index' for p in active)==4)
            test('d4d_affine_receiver_ids',sum(p.get('evidence')=='D4D verified affine receiver index' for p in active)==6)
            test('d4a_active_receiver_ids',sum(p.get('evidence')=='D4A verified complex receiver index' for p in active)==11)
            test('d5d_active_stepped_receiver_ids',sum(p.get('evidence')=='D5D verified stepped receiver index' for p in active)==21)
            test('d5d_active_mechanical_ids',sum(p.get('mechanical_evidence')=='D5D approved nominal mechanical index' for p in active)==1)
            test('d3c_active_mechanical_ids',sum(p.get('mechanical_evidence')=='D3C approved nominal mechanical index' for p in active)==288)
            test('d2b2_active_supplier_count',sum(p.get('oriented_supplier_evidence')=='D2B2 approved supplier index' for p in active)==1869)
            test('d2a_generated_index_count',sum(p['evidence']=='D2A generated and replayed index'
                for p in active if p.get('kind')=='standard_stud_bottom_receiver_only')==678)
            if json.loads(catalog.read_text())['source']['kind']=='official_release':
                for ident,x,y,z in (('3070b.dat',10,-8,10),('3069b.dat',0,-8,10),('11153.dat',10,-24,20)):
                    m=json.loads(good.read_text())
                    p=m['submodels'][0]['parts'][0];p['ldraw_part']='3022.dat'
                    q=json.loads(json.dumps(p));q.update(instance_id='p002',ldraw_part=ident)
                    q['placement']['position'].update(x=x,y=y,z=z)
                    m['submodels'][0]['parts'].append(q);m['submodels'][0]['build_steps']=[['p001'],['p002']]
                    path=workspace/('generated-'+ident+'.json');path.write_text(json.dumps(m))
                    output=workspace/('generated-'+ident+'.ldr')
                    run('validate_model.py',path,catalog,'--report',report)
                    d=json.loads(report.read_text())
                    test('d2a_'+ident+'_sequence',d['checks']['sequence_connectivity']=='passed' and
                        len(d['buildability']['edges'])==1)
                    run('export_validated_model.py',path,catalog,output,'--format','ldr')
                    test('d2a_'+ident+'_export',ident in output.read_text() and output.read_text().count('0 STEP')==1)
                    output.unlink()
                    for name,offset in (('gap',-64),('penetration',2)):
                        q['placement']['position']['y']=y+offset
                        path.write_text(json.dumps(m))
                        run('export_validated_model.py',path,catalog,output,'--format','ldr',expected=1)
                        test('d2a_'+ident+'_'+name+'_blocked',not output.exists())
            out=workspace/'model.mpd'
            run('validate_model.py',mpd,catalog,'--allow-fixture','--report',report,expected=1)
            test('disconnected_delivery_block',json.loads(report.read_text())['checks']['connectivity']=='failed')
            run('export_validated_model.py',mpd,catalog,out,'--format','mpd','--allow-fixture',expected=1)
            test('disconnected_no_export',not out.exists())
            positive=json.loads(mpd.read_text())
            positive['submodels'][0]['submodel_instances'][1]['placement']['position'].update(x=-50,y=-48)
            positive_path=workspace/'connected.json'; positive_path.write_text(json.dumps(positive))
            run('export_validated_model.py',positive_path,catalog,out,'--format','mpd','--allow-fixture')
            test('mpd_export',out.exists() and '0 FILE ' in out.read_text())
            sequence=json.loads(mpd.read_text())
            sequence['submodels'][0]['build_steps']=[['sm001'],['sm002']]
            sequence['submodels'][1]['build_steps']=[['p001'],['p002']]
            seq_path=workspace/'sequence.json'; seq_path.write_text(json.dumps(sequence))
            run('validate_model.py',seq_path,catalog,'--allow-fixture','--report',report,expected=1)
            sr=json.loads(report.read_text())
            test('build_sequence_valid',sr['checks']['build_sequence']=='passed' and sr['statistics']['expanded_parts']==4)
            run('buildability_diagnostics.py',seq_path,catalog,'--report',diagnostic,'--allow-fixture',expected=1)
            sd=json.loads(diagnostic.read_text())
            test('disconnected_mount_step',sd['checks']['sequence_connectivity']=='failed' and any(f['code']=='BV302' and f['submodel']=='main' and f['step']==2 for f in sd['findings']))
            connected=json.loads(seq_path.read_text())
            connected['submodels'][0]['submodel_instances'][1]['placement']['position'].update(x=-50,y=-48)
            connected_path=workspace/'connected-sequence.json'; connected_path.write_text(json.dumps(connected))
            run('buildability_diagnostics.py',connected_path,catalog,'--report',diagnostic,'--allow-fixture')
            sd=json.loads(diagnostic.read_text())
            test('connected_mount_sequence',sd['checks']['sequence_connectivity']=='passed' and [s['physical_parts'] for s in sd['sequence']['steps']]==[1,2,2,4])
            partial=json.loads(connected_path.read_text())
            partial['submodels'][0]['submodel_instances'][1]['placement']['position']['x']=-40
            partial_path=workspace/'partial.json'; partial_path.write_text(json.dumps(partial))
            run('validate_model.py',partial_path,catalog,'--allow-fixture','--report',report,expected=1)
            pr=json.loads(report.read_text())
            test('partial_delivery_block',pr['result']=='fail' and pr['buildability']['result']=='partial' and pr['checks']['connectivity']=='partial')
            blocked_partial=workspace/'partial.mpd'
            run('export_validated_model.py',partial_path,catalog,blocked_partial,'--allow-fixture',expected=1)
            test('partial_no_export',not blocked_partial.exists())
            repair=workspace/'physical-repair.json'
            run('failure_handling.py',report,catalog,'--output',repair)
            rr=json.loads(repair.read_text())
            Draft202012Validator(json.loads((schema/'failure-resolution.schema.json').read_text())).validate(rr)
            test('physical_repair_plan',not rr['delivery_allowed'] and rr['status']=='repair_planned' and any('BV092' in a['finding_codes'] for a in rr['actions']))
            seq_output=workspace/'sequence.mpd'
            run('export_validated_model.py',seq_path,catalog,seq_output,'--allow-fixture',expected=1)
            test('sequence_no_export',not seq_output.exists())
            run('export_validated_model.py',connected_path,catalog,seq_output,'--allow-fixture')
            seq_bytes=seq_output.read_bytes()
            test('build_sequence_step_export',seq_bytes.count(b'\n0 STEP\n')==2)
            run('export_validated_model.py',connected_path,catalog,seq_output,'--allow-fixture')
            test('build_sequence_deterministic',seq_output.read_bytes()==seq_bytes)
            seq_handoff=workspace/'sequence-handoff.json'
            run('renderer_handoff.py','prepare',seq_output,'--output',seq_handoff,'--internal-model',connected_path,'--catalog',catalog,'--allow-fixture')
            denied=workspace/'denied.json'
            run('renderer_handoff.py','prepare',seq_output,'--output',denied,'--internal-model',seq_path,'--catalog',catalog,'--allow-fixture',expected=1)
            test('blocked_sequence_handoff',not denied.exists())
            test('build_sequence_handoff',json.loads(seq_handoff.read_text())['text'].encode('utf-8')==seq_bytes)
            sequence['submodels'][0]['build_steps']=[['sm001'],['sm001']]
            seq_path.write_text(json.dumps(sequence))
            run('validate_model.py',seq_path,catalog,'--allow-fixture','--report',report,expected=1)
            test('build_sequence_invalid',json.loads(report.read_text())['checks']['build_sequence']=='failed')
            run('export_validated_model.py',seq_path,catalog,seq_output,'--allow-fixture',expected=1)
            test('build_sequence_no_overwrite',seq_output.read_bytes()==seq_bytes)
            # DEV-015B: actual installed helper + secure grouped export.
            from copy import deepcopy
            group_model=json.loads(good.read_text())
            sm=group_model["submodels"][0]
            for iid,x in (("left",-20),("right",20)):
                part=deepcopy(sm["parts"][0])
                part.update(instance_id=iid,ldraw_part="3003.dat")
                part["placement"]["position"].update(x=x,y=-24,z=0)
                sm["parts"].append(part)
            sm["build_steps"]=[["p001"],["left"],["right"]]
            source=workspace/"group-source.json"
            source.write_text(json.dumps(group_model))
            grouped=workspace/"grouped.json"
            run("group_build_steps.py",source,catalog,"--output",grouped,"--allow-fixture")
            test("adaptive_grouped_steps",json.loads(grouped.read_text())["submodels"][0]["build_steps"]==[["p001"],["left","right"]])
            group_export=workspace/"grouped.ldr"
            run("export_validated_model.py",grouped,catalog,group_export,"--format","ldr","--allow-fixture")
            test("adaptive_grouped_export",group_export.read_bytes().count(b"\n0 STEP\n")==1)
            # Test actual packaged helper on the actual validated export.
            handoff=workspace/'handoff.json'
            run('renderer_handoff.py','prepare',out,'--output',handoff,'--internal-model',positive_path,'--catalog',catalog,'--allow-fixture')
            payload=json.loads(handoff.read_text())
            test('renderer_handoff_exact_bytes',payload['text'].encode('utf-8')==out.read_bytes() and payload['sourceBytes']==out.stat().st_size and payload['sourceSha256']==digest(out.read_bytes()))
            # Synthetic receipt/source tests exercise client-side checks only.
            receipt={'modelId':'11111111-1111-4111-8111-111111111111','versionId':'22222222-2222-4222-8222-222222222222','versionNumber':1,'validationStatus':'valid','sourceBytes':payload['sourceBytes'],'sourceSha256':payload['sourceSha256']}
            rp=workspace/'receipt.json';sp=workspace/'source.json'
            rp.write_text(json.dumps(receipt));sp.write_text(json.dumps({**receipt,'encoding':'utf-8','text':payload['text']}))
            proof=run('renderer_handoff.py','verify',out,'--receipt',rp,'--source',sp)
            test('renderer_handoff_receipt',json.loads(proof.stdout)['result']=='pass')
            sp.write_text(json.dumps({**receipt,'encoding':'utf-8','text':payload['text']+'\n'}))
            run('renderer_handoff.py','verify',out,'--receipt',rp,'--source',sp,expected=1)
            test('renderer_handoff_mismatch_rejected',True)
            bad=workspace/'blocked.ldr'
            kind=json.loads(catalog.read_text())['source']['kind']
            if kind=='fixture':
                run('export_validated_model.py',good,catalog,bad,'--format','ldr',expected=1)
                test('production_fixture_block',not bad.exists())
            elif kind=='official_release':
                run('export_validated_model.py',good,catalog,bad,'--format','ldr')
                test('production_official_export',bad.is_file())
                bad.unlink()
            else: raise AssertionError(f'Unsupported catalog kind: {kind}')
            run('validate_model.py',unknown,catalog,'--allow-fixture','--report',report,expected=1)
            test('unknown_part_block',json.loads(report.read_text())['result']=='fail')
            run('export_validated_model.py',unknown,catalog,bad,'--allow-fixture',expected=1)
            test('unknown_part_export_block',not bad.exists())
            resolution=workspace/'resolution.json'; run('failure_handling.py',report,catalog,'--output',resolution)
            data=json.loads(resolution.read_text()); Draft202012Validator(json.loads((schema/'failure-resolution.schema.json').read_text())).validate(data)
            test('safe_failure_resolution',data['delivery_allowed'] is False)
            run('export_validated_model.py',geom,catalog,bad,'--allow-fixture',expected=1)
            test('geometry_export_block',not bad.exists())
            run('validate_model.py',good,workspace/'missing.json','--allow-fixture','--report',report,expected=1)
            test('missing_catalog_block',json.loads(report.read_text())['result']=='fail')
            (schema/'model.schema.json').rename(schema/'model.schema.json.disabled')
            run('validate_model.py',good,catalog,'--allow-fixture','--report',report,expected=1)
            test('missing_schema_block',json.loads(report.read_text())['result']=='fail')
            if target=='opencode':
                adapters=list((package/'.opencode/tools').glob('gpt_*.ts'))
                test('known_adapter_gap_detected',len(adapters)==4 and all('const cmd = ["python3", script]' in x.read_text() for x in adapters))
        return results
    def safe_exercise(item):
        target,(layout,flat)=item
        try: result={'status':'pass','checks':exercise(target,layout,flat)}
        except Exception as exc: result={'status':'fail','error':str(exc)}
        print(f"{target}: {result['status']}", file=sys.stderr, flush=True)
        return target,result
    with ThreadPoolExecutor(max_workers=5) as pool:
        checks=dict(pool.map(safe_exercise,LAYOUTS.items()))
    report={'version':a.version,'scope':'offline Python execution of actual unpacked ZIPs; no host execution','catalog_kind':json.loads((root/'catalog/catalog.json').read_text())['source']['kind'],'runtimes':checks,'opencode_native_tool_integration':'blocked_engine_argument_mapping; explicit CLI fallback tested','release_ready':False}
    if a.report: a.report.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
    print(json.dumps(report,indent=2,ensure_ascii=False))
    return int(any(v['status']!='pass' for v in checks.values()))

if __name__=='__main__': raise SystemExit(main())
