#!/usr/bin/env python3
"""D4E: identity parity, original IDs in graph/validation and both exports."""
import copy,json,os,subprocess,sys
from dataclasses import replace
from itertools import permutations,product
from pathlib import Path
from tempfile import TemporaryDirectory
from connection_profiles import (IDENTITY, IDENTITY_ALIASES, SCOPED_STUD_IDS,
    Pose, part_support, place_runtime, verified_aliases)
from assembly_graph import PhysicalPart, analyze
from mechanical_profiles import runtime_context, pose_of, pair_poses
from geometry_validation import validate_geometry
from model_validation import validate_model, load_schema
from ldraw_catalog import load_catalog
from ldraw_export import export_model

ROOT=Path(__file__).resolve().parents[1]


def rotations():
    out=[]
    for perm in permutations(range(3)):
        for signs in product((-1,1),repeat=3):
            r=tuple(signs[i] if j==perm[i] else 0 for i in range(3) for j in range(3))
            try: Pose(rotation=r)
            except ValueError: continue
            out.append(r)
    return [IDENTITY]+[r for r in sorted(out) if r!=IDENTITY]


def node(path,part,pose=Pose()):
    return PhysicalPart((path,),part,pose)


def model_for(nodes,base):
    m=copy.deepcopy(base);sm=m['submodels'][0];p=sm['parts'][0];rows=[]
    for i,r in enumerate(nodes):
        q=copy.deepcopy(p);q.update(instance_id=f'p{i+1:03}',ldraw_part=r.part_id)
        q['placement']={'position':dict(zip('xyz',r.pose.position)),'rotation':list(r.pose.rotation)};rows.append(q)
    sm['parts']=rows;sm['build_steps']=[[q['instance_id']] for q in rows]
    m['dimensions']={'unit':'LDU','min':dict.fromkeys('xyz',-400),'max':dict.fromkeys('xyz',400)}
    return m


def witness(root,base,catalog=None):
    def valid(nodes):
        return analyze(nodes)['result']=='pass' and (catalog is None or validate_geometry(model_for(nodes,base),catalog)[1]!='failed')
    for (mid,hid),rows in runtime_context().pairs.items():
        if root in (mid,hid):
            family,_,_,row=rows[0];nodes=[node('a',mid),node('b',hid,pose_of(row,family))]
            if valid(nodes): return nodes
    for r in rotations():
        a=node('a',root,Pose(rotation=r));p=place_runtime(root,a.pose,True)
        if p is None: continue
        for seat in p.underside if p.seat_axis==(0,-1,0) else ():
            nodes=[a,node('b','3024.dat',Pose(seat))]
            if valid(nodes): return nodes
        for s in p.oriented_studs or ():
            if s.outward!=(0,-1,0): continue
            nodes=[a,node('b','3070b.dat',Pose((s.anchor[0],s.anchor[1]-8,s.anchor[2])))]
            if valid(nodes): return nodes
    from test_dev016d_complex_runtime import cases
    for ident,w in sum([cases(s) for s in ('d4a','d4c','d4c-single','d4d')],[]):
        if ident==root:
            nodes=[node('a',root),node('b',w['lower'],Pose(w['lower_position'],w['lower_rotation']))]
            if valid(nodes): return nodes
    raise AssertionError('No verified root witness: '+root)


def alias_nodes(nodes,alias,root):
    return [replace(n,part_id=alias) if n.part_id==root else n for n in nodes]


def negatives(nodes):
    a,b=nodes
    return ([a,replace(b,pose=Pose((b.pose.position[0]+1000,*b.pose.position[1:]),b.pose.rotation))],
            [a,b,replace(a,path=('c',))])


def exported_ids(path):
    return [line.split(None,14)[14] for line in path.read_text().splitlines() if line.startswith('1 ')]


def selftest():
    aliases=verified_aliases();assert len(aliases)==113 and len(set(aliases.values()))==82
    assert len(SCOPED_STUD_IDS|runtime_context().boxes.keys()|aliases.keys())==2673
    cat=load_catalog(ROOT/'catalog/catalog.json');official=cat['source']['kind']=='official_release'
    base=json.loads((ROOT/'schemas/examples/simple-table.valid.json').read_text());schema=load_schema(ROOT)
    roots={root:witness(root,base,cat if official else None) for root in sorted(set(aliases.values()))}
    evidence=json.loads((ROOT/'docs/evidence/dev016d-d4e-family-results.json').read_text())
    assert all(part_support(k)['status']=='unsupported' for k in evidence['rejected_ids'])
    with TemporaryDirectory() as td:
        for alias,root in aliases.items():
            expected=part_support(root);actual=part_support(alias)
            assert actual['part_id']==alias and actual['canonical_part_id']==root and actual['identity_evidence']=='D4E verified identity alias index'
            assert all(actual[k]==v for k,v in expected.items() if k not in ('part_id','canonical_part_id','catalog_fingerprint'))
            canonical=roots[root];variants=[canonical,*negatives(canonical)]
            for i,nodes in enumerate(variants):
                orig=analyze(nodes);other=analyze(alias_nodes(nodes,alias,root))
                assert orig['result']=='pass' if i==0 else orig['result']!='pass'
                for n in other['nodes']:
                    if n['part_id']==alias: n['part_id']=root
                assert other==orig,(alias,i)
            original=next(n for n in canonical if n.part_id==root)
            mixed=[original,replace(original,path=('other',),part_id=alias)]
            assert analyze(mixed)['body_overlaps'],alias
            # Original model and diagnostics preserve exact raw article IDs.
            nodes=alias_nodes(canonical,alias,root);m=model_for(nodes,base);before=copy.deepcopy(m)
            if official:
                r=validate_model(m,schema,cat);assert r['result']=='pass' and r['checks']['sequence_connectivity']=='passed',(alias,r['findings'])
                assert alias in [n['part_id'] for n in r['buildability']['nodes']]
                for bad in negatives(nodes): assert validate_model(model_for(bad,base),schema,cat)['result']=='fail'
            for fmt in ('ldr','mpd'):
                out=Path(td)/('model.'+fmt);export_model(m,out,fmt)
                assert exported_ids(out)==[n.part_id for n in nodes],alias
            assert m==before
            # A requested mechanical alias pose is expressed using the
            # requested exact IDs, not silently replacing the article number.
            for (mid,hid),rows in runtime_context().pairs.items():
                if root in (mid,hid):
                    pair=pair_poses([alias,hid if root==mid else mid]);assert pair
                    assert any(alias in (p['male'],p['receiver']) for p in pair)
                    break
    print('DEV016D4E all aliases PASS: 113 positive graph, 226 negative parity, 113 mixed-root duplicate checks, 226 raw-ID exports; official model validation '+('113 positive/226 negative PASS' if official else 'not run (fixture)'))


def check_cli(runtime,flat,workspace,template,full=False):
    catalog=runtime/('assets/catalog.json' if flat else 'catalog/catalog.json')
    cat=load_catalog(catalog)
    if cat['source']['kind']!='official_release':
        return {'scope':'fixture_not_run','positive':0,'negative':0,'cli_calls':0}
    base=json.loads(template.read_text());workspace.mkdir(parents=True,exist_ok=True)
    selected={}
    for alias,root in IDENTITY_ALIASES.items():
        kind=part_support(root)['kind'];selected.setdefault(kind,(alias,root))
    # Four scoped profile families in project; same mechanical case in each
    # other package exercises both profile lookup and mechanical pairing.
    cases=list(selected.values()) if full else [selected['nominal_mechanical_seat']]
    result={'scope':'actual_identity_alias_runtime_cli','positive':0,'negative':0,'cli_calls':0}
    def run(script,*args,expected=0):
        p=subprocess.run([sys.executable,'-B',str(runtime/'scripts'/script),*map(str,args)],cwd=workspace,
                         env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1'),capture_output=True,text=True,timeout=60)
        assert p.returncode==expected,(script,p.returncode,p.stdout,p.stderr)
        result['cli_calls']+=1
    for i,(alias,root) in enumerate(cases):
        nodes=alias_nodes(witness(root,base,cat),alias,root);m=model_for(nodes,base)
        f=workspace/f'd4e-{i}.json';report=workspace/f'd4e-{i}-report.json';f.write_text(json.dumps(m))
        run('validate_model.py',f,catalog,'--report',report)
        d=json.loads(report.read_text());assert d['checks']['sequence_connectivity']=='passed' and alias in [n['part_id'] for n in d['buildability']['nodes']]
        for fmt in ('ldr','mpd'):
            out=workspace/f'd4e-{i}.{fmt}';run('export_validated_model.py',f,catalog,out,'--format',fmt)
            assert exported_ids(out)==[n.part_id for n in nodes] and out.read_text().count('0 STEP')==1
            out.unlink()
        result['positive']+=1
        f.write_text(json.dumps(model_for(negatives(nodes)[1],base)))
        run('validate_model.py',f,catalog,'--report',report,expected=1)
        assert json.loads(report.read_text())['result']!='pass'
        run('export_validated_model.py',f,catalog,out,'--format','mpd',expected=1)
        assert not out.exists();result['negative']+=1
    return result


if __name__=='__main__': selftest()
