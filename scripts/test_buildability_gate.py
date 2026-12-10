"""DEV-014D: actual delivery CLI, repair and revalidation; no runtime bypass."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from ldraw_catalog import build_catalog
from model_validation import load_schema, validate_model, validate_static_model
from failure_handling import resolve_failure, validate_resolution
from ldraw_export import export_model

ROOT=Path(__file__).resolve().parents[1]
def main():
    cat=build_catalog(ROOT/'tests/fixtures/ldraw','fixture','https://example.invalid/fixture','fixture')
    schema=load_schema(ROOT)
    legacy=json.loads((ROOT/'examples/studio-compatibility/03-submodels-mpd/model.json').read_text())
    assert validate_static_model(legacy,schema,cat,allow_fixture=True)['result']=='pass'
    bad=copy.deepcopy(legacy)
    bad['submodels'][0]['build_steps']=[['sm001'],['sm002']]
    bad['submodels'][1]['build_steps']=[['p001'],['p002']]
    fixed=copy.deepcopy(bad)
    fixed['submodels'][0]['submodel_instances'][1]['placement']['position'].update(x=-50,y=-48)
    partial=copy.deepcopy(fixed)
    partial['submodels'][0]['submodel_instances'][1]['placement']['position']['x']=-40
    single=json.loads((ROOT/'schemas/examples/simple-table.valid.json').read_text())
    bridge=copy.deepcopy(single)
    bridge['requirements']['max_parts']=3
    template=bridge['submodels'][0]['parts'][0]
    parts=[]
    for ident,kind,x,y in [('left','3003.dat',-20,0),('right','3003.dat',20,0),('bridge','3001.dat',0,-24)]:
        item=copy.deepcopy(template); item.update(instance_id=ident,ldraw_part=kind)
        item['placement']['position'].update(x=x,y=y); parts.append(item)
    bridge['submodels'][0]['parts']=parts
    bridge['submodels'][0]['build_steps']=[['left'],['right'],['bridge']]
    bridge_fixed=copy.deepcopy(bridge)
    bridge_fixed['submodels'][0]['build_steps']=[['left'],['bridge','right']]
    colliding=copy.deepcopy(fixed)
    colliding['submodels'][0]['submodel_instances'][1]['placement']['position']['y']=-24
    for model, result, physical, code in [(legacy,'fail','fail','BV101'),(bad,'fail','fail','BV302'),
        (fixed,'pass','pass',None),(partial,'fail','partial','BV092'),(bridge,'fail','fail','BV302'),
        (bridge_fixed,'pass','pass',None),(colliding,'fail','fail','BV201'),(single,'pass','pass',None)]:
        before=copy.deepcopy(model)
        report=validate_model(model,schema,cat,allow_fixture=True)
        assert report['result']==result and report['buildability']['result']==physical,report
        assert report==validate_model(model,schema,cat,allow_fixture=True) and model==before
        if code:
            assert code in {f['code'] for f in report['findings']},report
            resolution=resolve_failure(report,cat)
            validate_resolution(resolution,json.loads((ROOT/'schemas/failure-resolution.schema.json').read_text()))
            assert not resolution['delivery_allowed'] and resolution['status']=='repair_planned'
    with tempfile.TemporaryDirectory() as td:
        w=Path(td); cp=w/'catalog.json'; cp.write_text(json.dumps(cat))
        mp=w/'model.json'; output=w/'model.mpd'; report=w/'report.json'; handoff=w/'handoff.json'
        def run(script,*args,expected=0):
            p=subprocess.run([sys.executable,'-B',str(ROOT/'scripts'/script),*map(str,args)],capture_output=True,text=True)
            assert p.returncode==expected,(p.stdout,p.stderr)
        for model in (legacy,bad,partial,bridge,colliding):
            mp.write_text(json.dumps(model))
            run('validate_model.py',mp,cp,'--report',report,'--allow-fixture',expected=1)
            run('export_validated_model.py',mp,cp,output,'--allow-fixture',expected=1)
            assert not output.exists()
            export_model(model,output,'mpd')  # deliberate non-delivery format path
            run('renderer_handoff.py','prepare',output,'--output',handoff,'--internal-model',mp,'--catalog',cp,'--allow-fixture',expected=1)
            assert not handoff.exists()
            output.unlink()
        mp.write_text(json.dumps(fixed))
        run('export_validated_model.py',mp,cp,output,'--allow-fixture')
        original=output.read_bytes()
        run('renderer_handoff.py','prepare',output,'--output',handoff,'--internal-model',mp,'--catalog',cp,'--allow-fixture')
        assert json.loads(handoff.read_text())['text'].encode()==original
        handoff.unlink()
        output.write_bytes(original+b'0 changed\n')
        run('renderer_handoff.py','prepare',output,'--output',handoff,'--internal-model',mp,'--catalog',cp,'--allow-fixture',expected=1)
        assert not handoff.exists()
        output.write_bytes(original)
        mp.write_text(json.dumps(bad))
        run('export_validated_model.py',mp,cp,output,'--allow-fixture',expected=1)
        assert output.read_bytes()==original
        run('renderer_handoff.py','prepare',output,'--output',handoff,'--internal-model',mp,'--catalog',cp,'--allow-fixture',expected=1)
        assert not handoff.exists()
    print('DEV-014D delivery gate: PASS')
if __name__=='__main__': main()
