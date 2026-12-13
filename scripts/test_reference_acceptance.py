#!/usr/bin/env python3
"""DEV-014E: frozen model/oracle cases, actual packaged CLI, independent LDraw BOM.

Only development test data/driver. No new runtime tools or Engine resources.
Each target runs in its own Python interpreter with its own packaged imports.
"""
from __future__ import annotations
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import redirect_stdout, redirect_stderr
import hashlib
import io
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import zipfile

ROOT=Path(__file__).resolve().parents[1]
REL=Path('examples/buildability-references')
LAYOUTS={
    'project': ('.',False), 'chat': ('knowledge/lego-runtime',False),
    'claude-project': ('project/knowledge/lego-runtime',False),
    'claude-skills': ('skills/lego-model-building',True),
    'opencode': ('.opencode/skills/lego-model-building',True),
    'plugin': ('skills/lego-model-building',True), 'engine': ('.',False),
}
MODULES=('validate_model.py','model_validation.py','export_validated_model.py',
         'failure_handling.py','renderer_handoff.py','ldraw_export.py',
         'buildability_diagnostics.py','assembly_graph.py','sequence_connectivity.py','group_build_steps.py',
         'connection_profiles.py','mechanical_profiles.py','geometry_validation.py','ldraw_catalog.py','runtime_paths.py')
def digest(data): return hashlib.sha256(data).hexdigest()
def load(path): return json.loads(path.read_text(encoding='utf-8'))
def save(path,data): path.write_text(json.dumps(data,ensure_ascii=False,indent=2,sort_keys=True)+'\n',encoding='utf-8')
def require(condition,message):
    if not condition: raise AssertionError(message)

def read_ldraw(data,fmt):
    """Independent small parser for reference exports, not the production serializer."""
    lines=data.decode('utf-8').splitlines()
    records=[l for l in lines if l.startswith(('1 ','0 FILE ')) or l in {'0 STEP','0 NOFILE'}]
    defs={}
    if fmt=='ldr':
        root='main.ldr'; defs[root]=[l.split() for l in records if l.startswith('1 ')]
        require(not any(l.startswith('0 FILE') or l=='0 NOFILE' for l in records),'Unexpected MPD framing')
    else:
        root=None; current=None
        for line in records:
            if line.startswith('0 FILE '):
                require(current is None,'Nested FILE section')
                current=line[7:]
                require(current not in defs,'Duplicate FILE')
                defs[current]=[]
                if root is None: root=current
            elif line=='0 NOFILE':
                require(current is not None,'NOFILE without FILE'); current=None
            elif line.startswith('1 '):
                require(current is not None,'Type-1 outside FILE'); defs[current].append(line.split())
        require(current is None and root is not None,'Incomplete MPD framing')
    bom=Counter()
    def walk(name,inherited,trail):
        require(name not in trail and name in defs,'Invalid MPD reference')
        for tokens in defs[name]:
            require(len(tokens)==15,'Bad type-1 record')
            color=int(tokens[1]); color=inherited if color==16 else color
            for number in tokens[2:14]: float(number)
            ref=tokens[14]
            if ref.endswith('.dat'): bom[f'{color}:{ref}']+=1
            else: walk(ref,color,(*trail,name))
    walk(root,16,())
    return records,dict(bom)

def worker(runtime,refs,output,flat):
    output.mkdir(parents=True,exist_ok=False)
    catalog=runtime/('assets/catalog.json' if flat else 'catalog/catalog.json')
    schema=runtime/('assets/failure-resolution.schema.json' if flat else 'schemas/failure-resolution.schema.json')
    kind=load(catalog)['source']['kind']
    require(kind in {'official_release','fixture'},'Unexpected catalog kind')
    flags=['--allow-fixture'] if kind=='fixture' else []
    scripts=runtime/'scripts'; sys.path.insert(0,str(scripts))
    calls=0
    def run(script,*args,expected=0):
        nonlocal calls
        calls+=1
        old=sys.argv
        capture=io.StringIO()
        try:
            sys.argv=[str(scripts/script),*map(str,args)]
            with redirect_stdout(capture),redirect_stderr(capture):
                try:
                    runpy.run_path(str(scripts/script),run_name='__main__')
                    code=0
                except SystemExit as exc: code=exc.code or 0
            require(code==expected,f'{script}: expected {expected}, got {code}: {capture.getvalue()}')
        finally: sys.argv=old
    cases=load(refs/'cases.json')['cases']
    require(len(cases)==28 and len({c['id'] for c in cases})==28,'Reference inventory drift')
    results={}
    for case in cases:
        cid=case['id']; expected=case['expected']; model=refs/case['file']
        if case.get('official_only') and kind=='fixture':
            results[cid]={'status':'not_run_fixture_catalog','reason':'Official-only part is absent from the committed fixture catalog'}
            continue
        model_before=model.read_bytes()
        report=output/f'{cid}-report.json'
        good=expected['delivery']=='pass'
        exitcode=0 if good else 1
        run('validate_model.py',model,catalog,'--report',report,*flags,expected=exitcode)
        r=load(report); physical=r['buildability']
        require(r['report_version']=='1.1' and r['result']==expected['delivery'],f'{cid}: delivery')
        require(physical['profile_version']=='standard-stud-wheel-identity-aliases-v14',f'{cid}: active profile version')
        require(r['checks']['catalog']=='passed' and r['checks']['schema']=='passed',f'{cid}: static preflight')
        require(physical['result']==expected['physical'],f'{cid}: physical result {physical["result"]}')
        require(r['statistics']['expanded_parts']==expected['parts'],f'{cid}: expanded count')
        require(r['checks']['stability']=='not_checked',f'{cid}: false stability claim')
        for key in ('connectivity','assembly_geometry','sequence_connectivity'):
            require(r['checks'][key]==expected[key],f'{cid}: {key} {r["checks"][key]} != {expected[key]}')
        for key,actual in [('components',physical['statistics']['component_count']),
                           ('edges',physical['statistics']['verified_edges']),
                           ('step_components',[s['component_count'] for s in physical['sequence']['steps']])]:
            if key in expected: require(expected[key]==actual,f'{cid}: {key}: {actual}')
        if 'wheel_edges' in expected:
            require(sum(e['type']=='wheel_pin_seating' for e in physical['edges'])==expected['wheel_edges'],f'{cid}: wheel edges')
        codes={f['code'] for f in r['findings']}
        require(set(expected.get('required_codes',[]))<=codes,f'{cid}: missing diagnostic codes {codes}')
        result={'status':'pass','delivery':r['result'],'physical':physical['result'],
                'checks':r['checks'],'report_sha256':digest(report.read_bytes()),
                'model_sha256':digest(model_before),'expanded_parts':expected['parts'],
                'codes':sorted(codes)}
        target=output/f'{cid}.{expected.get("format","mpd")}'
        run('export_validated_model.py',model,catalog,target,'--format',expected.get('format','mpd'),*flags,expected=exitcode)
        if good:
            data=target.read_bytes()
            records,bom=read_ldraw(data,expected['format'])
            require(records==expected['records'],f'{cid}: literal STEP/type-1/FILE oracle mismatch')
            require(bom==expected['bom'] and sum(bom.values())==expected['parts'],f'{cid}: physical BOM mismatch')
            run('export_validated_model.py',model,catalog,target,'--format',expected['format'],*flags)
            require(target.read_bytes()==data,f'{cid}: non-deterministic export')
            handoff=output/f'{cid}-handoff.json'
            run('renderer_handoff.py','prepare',target,'--internal-model',model,'--catalog',catalog,'--output',handoff,*flags)
            proof=load(handoff)
            require(proof['text'].encode('utf-8')==data and proof['sourceSha256']==digest(data) and proof['sourceBytes']==len(data),f'{cid}: handoff mismatch')
            result.update(export_sha256=digest(data),bom=bom,step_directives=records.count('0 STEP'))
        else:
            require(not target.exists(),f'{cid}: negative export created')
            repair=output/f'{cid}-repair.json'
            run('failure_handling.py',report,catalog,'--schema',schema,'--output',repair)
            from jsonschema import Draft202012Validator
            resolution=load(repair)
            Draft202012Validator(load(schema)).validate(resolution)
            require(resolution['delivery_allowed'] is False and resolution['status']=='repair_planned',f'{cid}: repair policy')
            require(set(expected['required_codes']) <= {c for a in resolution['actions'] for c in a['finding_codes']},f'{cid}: repair missing codes')
            # A stale valid file must neither be overwritten nor handed off for a failed model.
            stale=output/'single.ldr'
            before=stale.read_bytes()
            run('export_validated_model.py',model,catalog,stale,'--format','ldr',*flags,expected=1)
            require(stale.read_bytes()==before,f'{cid}: blocked export overwrote valid output')
            denied=output/f'{cid}-denied.json'
            run('renderer_handoff.py','prepare',stale,'--internal-model',model,'--catalog',catalog,'--output',denied,*flags,expected=1)
            require(not denied.exists(),f'{cid}: blocked handoff produced payload')
            result['repair_sha256']=digest(repair.read_bytes())
        require(model.read_bytes()==model_before,f'{cid}: source mutation')
        results[cid]=result
    for case in cases:
        if case.get('repair_reference') and results[case['id']]['status']=='pass':
            repaired=results[case['repair_reference']]
            if repaired['status']=='not_run_fixture_catalog':
                require(kind=='fixture','Official repair skipped')
            else: require(repaired['delivery']=='pass','Repaired reference did not pass')
    passed=sum(v['status']=='pass' for v in results.values())
    require(passed==(28 if kind=='official_release' else 10),'Unexpected case count')
    save(output/'results.json',{'catalog_kind':kind,'catalog_fingerprint':load(catalog)['source']['fingerprint'],
         'cases':results,'passed_cases':passed,'cli_entrypoint_calls':calls})
    print(f'{runtime}: {passed}/28 references, {calls} actual CLI entrypoint calls PASS')

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--version')
    parser.add_argument('--scope',choices=('project','all'),default='all',help='CLI case matrix; archive and byte parity checks always cover all seven targets')
    parser.add_argument('--dist',type=Path,default=ROOT/'dist')
    parser.add_argument('--report-dir',type=Path,default=ROOT/'build/reference-acceptance')
    parser.add_argument('--worker',action='store_true')
    parser.add_argument('--runtime',type=Path)
    parser.add_argument('--refs',type=Path)
    parser.add_argument('--flat',action='store_true')
    args=parser.parse_args()
    if args.worker:
        worker(args.runtime,args.refs,args.report_dir,args.flat);return
    require(bool(args.version),'Version required')
    dist=args.dist.resolve(); evidence=args.report_dir.resolve()
    evidence.mkdir(parents=True,exist_ok=False)
    sums={name.strip():h for h,name in (line.split(None,1) for line in (dist/'SHA256SUMS.txt').read_text().splitlines() if line.strip())}
    expected_names={f'lego-modellbyggaren-{target}-{args.version}.zip' for target in LAYOUTS}
    require(set(sums)==expected_names,'Unexpected ZIP set')
    manifest={x['file']:x for x in load(dist/'DELIVERY-MANIFEST.json')['artifacts']}
    with tempfile.TemporaryDirectory() as td:
        w=Path(td); runtimes={}; archive_hashes={}
        for target,(layout,flat) in LAYOUTS.items():
            name=f'lego-modellbyggaren-{target}-{args.version}.zip'
            archive=dist/name
            h=digest(archive.read_bytes()); archive_hashes[target]=h
            require(h==sums[name]==manifest[name]['sha256'],f'{target}: archive hash')
            with zipfile.ZipFile(archive) as z:
                names=z.namelist()
                require(z.testzip() is None and len(names)==len(set(names)) and all(not Path(n).is_absolute() and '..' not in Path(n).parts for n in names),f'{target}: archive integrity')
                if 'MANIFEST.json' in names:
                    metadata=json.loads(z.read('MANIFEST.json'))
                    require(set(names)=={'MANIFEST.json',*(f['path'] for f in metadata['files'])},f'{target}: manifest coverage')
                    for f in metadata['files']:
                        content=z.read(f['path'])
                        require(digest(content)==f['sha256'] and len(content)==f['size'],f'{target}: internal manifest')
                if target=='engine':
                    engine=json.loads(z.read('engine-package.json'))
                    for path,sha in engine['files'].items(): require(digest(z.read(path))==sha,f'Engine resource {path}')
                z.extractall(w/target)
            runtimes[target]=(w/target/layout,flat)
        project=runtimes['project'][0]
        refs=project/REL
        require(set(p.name for p in refs.iterdir())==set(p.name for p in (ROOT/REL).iterdir()),'Project reference inventory')
        for p in refs.iterdir(): require(p.read_bytes()==(ROOT/REL/p.name).read_bytes(),f'Project reference hash {p.name}')
        module_hashes={}
        for module in MODULES:
            source=(ROOT/'scripts'/module).read_bytes()
            module_hashes[module]=digest(source)
            for target,(runtime,_) in runtimes.items(): require((runtime/'scripts'/module).read_bytes()==source,f'{target}: module parity {module}')
        profile_assets={}
        for name in ('verified-stud-profiles.json','verified-oriented-suppliers.json','verified-mechanical-seats.json','verified-complex-receivers.json','verified-geometric-receivers.json','verified-isolated-receivers.json','verified-affine-receivers.json','verified-stepped-receivers.json','verified-identity-aliases.json','SHADOW-LICENSE.txt','SHADOW-NOTICE.md'):
            source=(ROOT/'catalog'/name).read_bytes()
            profile_assets[name]=digest(source)
            for target,(runtime,flat) in runtimes.items():
                require((runtime/('assets' if flat else 'catalog')/name).read_bytes()==source,
                        f'{target}: profile/attribution parity {name}')
        catalog_hash=digest((project/'catalog/catalog.json').read_bytes())
        for target,(runtime,flat) in runtimes.items():
            require(digest((runtime/('assets/catalog.json' if flat else 'catalog/catalog.json')).read_bytes())==catalog_hash,f'{target}: catalog parity')
        def execute(target):
            runtime,flat=runtimes[target]
            dest=evidence/target
            cmd=[sys.executable,'-B',str(Path(__file__).resolve()),'--worker','--runtime',str(runtime),'--refs',str(refs),'--report-dir',str(dest)]
            if flat: cmd+=['--flat']
            p=subprocess.run(cmd,cwd=w,env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1'),capture_output=True,text=True,timeout=240)
            require(p.returncode==0,f'{target} failed:\n{p.stdout}\n{p.stderr}')
            print(f'{target}: {p.stdout.strip()}',flush=True)
            return target,load(dest/'results.json')
        with ThreadPoolExecutor(max_workers=4) as pool:
            targets=LAYOUTS if args.scope=='all' else ('project',)
            result=dict(pool.map(execute,targets))
        baseline=result['project']
        for target,actual in result.items():
            require(actual==baseline,f'{target}: reference result/byte hash parity')
        # Targeted new-family acceptance across the seven actual packages;
        # preserve the scoped full historical reference matrix.
        from test_dev016d_mechanical_runtime import check_cli
        def mechanical(target):
            runtime,flat=runtimes[target]
            return target,check_cli(runtime,flat,w/('d3c-'+target),project/'schemas/examples/simple-table.valid.json',full=target=='project')
        with ThreadPoolExecutor(max_workers=4) as pool:
            mechanical_results=dict(pool.map(mechanical,runtimes))
        print('DEV016D3C actual package CLI '+json.dumps(mechanical_results,sort_keys=True),flush=True)
        from test_dev016d_complex_runtime import check_cli as check_complex
        def complex_receiver(target):
            runtime,flat=runtimes[target]
            return target,check_complex(runtime,flat,w/('d4a-'+target),project/'schemas/examples/simple-table.valid.json',full=target=='project')
        with ThreadPoolExecutor(max_workers=4) as pool:
            complex_results=dict(pool.map(complex_receiver,runtimes))
        print('DEV016D4A actual package CLI '+json.dumps(complex_results,sort_keys=True),flush=True)
        def geometric_receiver(target):
            runtime,flat=runtimes[target]
            return target,check_complex(runtime,flat,w/('d4c-'+target),project/'schemas/examples/simple-table.valid.json',full=target=='project',stage='d4c')
        with ThreadPoolExecutor(max_workers=4) as pool:
            geometric_results=dict(pool.map(geometric_receiver,runtimes))
        print('DEV016D4C actual package CLI '+json.dumps(geometric_results,sort_keys=True),flush=True)
        def isolated_receiver(target):
            runtime,flat=runtimes[target]
            return target,check_complex(runtime,flat,w/('d4c-single-'+target),project/'schemas/examples/simple-table.valid.json',full=target=='project',stage='d4c-single')
        with ThreadPoolExecutor(max_workers=4) as pool:
            isolated_results=dict(pool.map(isolated_receiver,runtimes))
        print('DEV016D4C_SINGLE actual package CLI '+json.dumps(isolated_results,sort_keys=True),flush=True)
        def affine_receiver(target):
            runtime,flat=runtimes[target]
            return target,check_complex(runtime,flat,w/('d4d-'+target),project/'schemas/examples/simple-table.valid.json',full=target=='project',stage='d4d')
        with ThreadPoolExecutor(max_workers=4) as pool:
            affine_results=dict(pool.map(affine_receiver,runtimes))
        print('DEV016D4D actual package CLI '+json.dumps(affine_results,sort_keys=True),flush=True)
        def stepped_receiver(target):
            runtime,flat=runtimes[target]
            return target,check_complex(runtime,flat,w/('d5d-r6r4-'+target),project/'schemas/examples/simple-table.valid.json',full=target=='project',stage='d5d-r6r4')
        with ThreadPoolExecutor(max_workers=4) as pool:
            stepped_results=dict(pool.map(stepped_receiver,runtimes))
        print('DEV016D5D_R6R4 actual package CLI '+json.dumps(stepped_results,sort_keys=True),flush=True)
        from test_dev016d_identity_runtime import check_cli as check_identity
        def identity_alias(target):
            runtime,flat=runtimes[target]
            return target,check_identity(runtime,flat,w/('d4e-'+target),project/'schemas/examples/simple-table.valid.json',full=target=='project')
        with ThreadPoolExecutor(max_workers=4) as pool:
            identity_results=dict(pool.map(identity_alias,runtimes))
        print('DEV016D4E actual package CLI '+json.dumps(identity_results,sort_keys=True),flush=True)
        summary={'result':'pass','scope':'offline actual package CLI; no host, Studio or physical build',
                 'identity_alias_acceptance':identity_results,
                 'affine_receiver_acceptance':affine_results,
                 'stepped_receiver_acceptance':stepped_results,
                 'isolated_receiver_acceptance':isolated_results,
                 'geometric_receiver_acceptance':geometric_results,
                 'complex_receiver_acceptance':complex_results,
                 'mechanical_acceptance':mechanical_results,
                 'version':args.version,'catalog_kind':baseline['catalog_kind'],'catalog_fingerprint':baseline['catalog_fingerprint'],
                 'catalog_sha256':catalog_hash,'archives':archive_hashes,'module_hashes':module_hashes,'profile_assets_sha256':profile_assets,
                 'reference_sha256':{p.name:digest(p.read_bytes()) for p in sorted(refs.iterdir())},
                 'acceptance_scope':args.scope,'archive_parity_targets':list(runtimes),'targets':list(result),'cases_per_target':baseline['passed_cases'],
                 'total_cli_entrypoint_calls':sum(v['cli_entrypoint_calls'] for v in result.values()),
                 'cases':baseline['cases'],'manual_physical_build':'not_run','manual_studio':'not_run'}
        save(evidence/'summary.json',summary)
        (evidence/'manual-acceptance.md').write_bytes((refs/'manual-acceptance.md').read_bytes())
        print(f"DEV-014E/F4 PASS: {len(result)} actual ZIPs, {baseline['passed_cases']}/28 references per target, {summary['total_cli_entrypoint_calls']} CLI entrypoint calls; manual not_run")
if __name__=='__main__': main()
