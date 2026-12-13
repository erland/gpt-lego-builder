#!/usr/bin/env python3
"""D4A exact source-witness acceptance in the ordinary graph and real ZIP CLIs."""
import copy,json,os,subprocess,sys
from math import ceil
from pathlib import Path
from connection_profiles import COMPLEX_RECEIVERS, SCOPED_STUD_IDS, Pose, part_support, place_runtime
from assembly_graph import PhysicalPart, analyze
from mechanical_profiles import runtime_context
from geometry_validation import GRID_XZ_LDU, PLATE_HEIGHT_LDU

ROOT=Path(__file__).resolve().parents[1]

def cases(stage="d4a"):
    report=json.loads((ROOT/f'docs/evidence/dev016d-{stage}-family-results.json').read_text())
    return [(ident,w) for ident,row in sorted(report['candidate_profiles'].items()) for w in row['witnesses']]

def witness_frame(position):
    """Translate the entire fixture onto the existing basic-part grid.

    Source witnesses fix the receiver at zero for geometry research.
    The delivery validator also requires the basic supplier's absolute
    position to be grid aligned. Preserve the relative seat exactly;
    do not change production grid rules or round either part independently.
    """
    steps=(GRID_XZ_LDU,PLATE_HEIGHT_LDU,GRID_XZ_LDU)
    offset=tuple(round(v/s)*s-v for v,s in zip(position,steps))
    lower=tuple(v+d for v,d in zip(position,offset))
    assert tuple(v-d for v,d in zip(lower,offset))==tuple(position)
    return lower,offset


def selftest():
    assert len(SCOPED_STUD_IDS|runtime_context().boxes.keys())==2581 and len(COMPLEX_RECEIVERS)==47
    assert not set(COMPLEX_RECEIVERS)&runtime_context().boxes.keys()
    assert witness_frame((10,18,10))==((10,16,10),(0,-2,0))
    assert witness_frame((10,24,10))==((10,24,10),(0,0,0))
    count=0
    for ident,w in cases("d4a")+cases("d4c")+cases("d4c-single")+cases("d4d")+cases("d5d-r6r4"):
        p=COMPLEX_RECEIVERS[ident];pos=w['lower_position'];yaw=w['lower_rotation']
        a=PhysicalPart(('a',),w['lower'],Pose(pos,yaw));b=PhysicalPart(('b',),ident,Pose())
        r=analyze([a,b]);assert r['result']=='pass' and r['edges'][0]['centres_ldu']==w['centres'],ident
        lower,offset=witness_frame(pos)
        translated_a=PhysicalPart(('a',),w['lower'],Pose(lower,yaw))
        translated_b=PhysicalPart(('b',),ident,Pose(offset))
        translated=analyze([translated_a,translated_b])
        assert translated['result']=='pass' and len(translated['edges'])==1,ident
        assert translated['edges'][0]['centres_ldu']==[
            [v+d for v,d in zip(centre,offset)] for centre in w['centres']],ident
        gap=PhysicalPart(('a',),a.part_id,Pose((pos[0],max(x[1][1] for x in p.boxes)+32,pos[2]),yaw))
        pen=PhysicalPart(('a',),a.part_id,Pose((pos[0],pos[1]-2,pos[2]),yaw))
        assert analyze([gap,b])['result']!='pass' and not analyze([gap,b])['edges'],ident
        assert analyze([pen,b])['body_overlaps'],ident
        assert analyze([a,b,PhysicalPart(('c',),ident,Pose())])['body_overlaps'],ident
        assert part_support(ident)['evidence'] in ('D4A verified complex receiver index','D4C verified geometric receiver index','D4C verified isolated receiver index','D4D verified affine receiver index','D5D verified stepped receiver index')
        assert place_runtime(ident,Pose(rotation=(1,0,0,0,0,-1,0,1,0)),True) is None
        count+=1
    assert count==47
    print('DEV016D4A/C/D default graph PASS: 47 positives, 141 negatives, 47 unsupported orientation checks')

def check_cli(runtime,flat,workspace,template,full=False,stage="d4a"):
    catalog=runtime/('assets/catalog.json' if flat else 'catalog/catalog.json')
    if json.loads(catalog.read_text())['source']['kind']!='official_release':
        return {'scope':'fixture_not_run','positive':0,'negative':0,'cli_calls':0}
    selected=cases(stage)
    if not full: selected=selected[:1]
    workspace.mkdir(parents=True,exist_ok=True)
    results={'scope':'actual_complex_receiver_runtime_cli','positive':0,'negative':0,'cli_calls':0}
    def run(script,*args,expected=0):
        p=subprocess.run([sys.executable,'-B',str(runtime/'scripts'/script),*map(str,args)],cwd=workspace,
                         env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1'),capture_output=True,text=True,timeout=60)
        assert p.returncode==expected,(script,p.returncode,p.stdout,p.stderr)
        results['cli_calls']+=1
    base=json.loads(template.read_text())
    for i,(ident,w) in enumerate(selected):
        m=copy.deepcopy(base);m['dimensions']={'unit':'LDU','min':dict.fromkeys('xyz',-400),'max':dict.fromkeys('xyz',400)}
        sm=m['submodels'][0];p=copy.deepcopy(sm['parts'][0]);q=copy.deepcopy(p)
        lower,offset=witness_frame(w['lower_position'])
        p.update(ldraw_part=w['lower'],instance_id='p001');p['placement']={'position':dict(zip('xyz',lower)),'rotation':w['lower_rotation']}
        q.update(ldraw_part=ident,instance_id='p002');q['placement']={'position':dict(zip('xyz',offset)),'rotation':[1,0,0,0,1,0,0,0,1]}
        sm['parts']=[p,q];sm['build_steps']=[['p001'],['p002']]
        f=workspace/f'd4a-{i}.json';report=workspace/f'd4a-{i}-report.json';out=workspace/f'd4a-{i}.ldr'
        f.write_text(json.dumps(m));run('validate_model.py',f,catalog,'--report',report)
        d=json.loads(report.read_text());assert d['checks']['sequence_connectivity']=='passed' and len(d['buildability']['edges'])==1,(ident,d)
        run('export_validated_model.py',f,catalog,out,'--format','ldr')
        assert out.read_text().count('0 STEP')==1 and ident in out.read_text() and w['lower'] in out.read_text()
        out.unlink();results['positive']+=1
        for variant in (('gap','penetration','duplicate') if full else ('duplicate',)):
            bad=copy.deepcopy(m);s=bad['submodels'][0]
            if variant=='gap':
                upper=max(b[1][1] for b in COMPLEX_RECEIVERS[ident].boxes)+offset[1]
                s['parts'][0]['placement']['position']['y']=ceil((upper+32)/PLATE_HEIGHT_LDU)*PLATE_HEIGHT_LDU
            elif variant=='penetration':s['parts'][0]['placement']['position']['y']-=2
            else:
                duplicate=copy.deepcopy(q);duplicate['instance_id']='p003';s['parts'].append(duplicate);s['build_steps'].append(['p003'])
            f.write_text(json.dumps(bad));run('validate_model.py',f,catalog,'--report',report,expected=1)
            assert json.loads(report.read_text())['result']!='pass'
            run('export_validated_model.py',f,catalog,out,'--format','ldr',expected=1)
            assert not out.exists();results['negative']+=1
    return results

if __name__=='__main__': selftest()
