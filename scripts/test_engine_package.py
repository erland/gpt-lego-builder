import argparse
import hashlib
import json
from pathlib import Path
import tempfile
import zipfile
from engine_preflight import verify

p=argparse.ArgumentParser()
p.add_argument('--version',required=True)
p.add_argument('--require-official',action='store_true')
a=p.parse_args()
root=Path(__file__).resolve().parents[1]
archive=root/'dist'/f'lego-modellbyggaren-engine-{a.version}.zip'
kind=json.loads((root/'catalog/catalog.json').read_text())['source']['kind']
fixture=kind=='fixture'
if a.require_official and kind!='official_release':
    raise SystemExit('Production Engine requires official_release catalog')
with tempfile.TemporaryDirectory() as td:
    w=Path(td)
    result=verify(archive,a.version,w/'valid',hashlib.sha256(archive.read_bytes()).hexdigest(),fixture)
    assert result['result']=='pass' and result['catalog_kind']==kind
    assert result['selftest']['connection_profile_primitives']=='passed'
    assert result['selftest']['buildability_diagnostics']=='passed'
    assert result['selftest']['sequence_connectivity']=='passed'
    assert result['selftest']['adaptive_grouping']=='passed'
    assert result['selftest']['fingerprint']==json.loads((root/'catalog/catalog.json').read_text())['source']['fingerprint']
    def reject(path,version,allow=fixture,sha=None):
        target=w/'rejected'
        try:
            verify(path,version,target,sha,allow)
        except (ValueError, KeyError, zipfile.BadZipFile):
            assert not target.exists()
        else:
            raise AssertionError('Invalid archive accepted')
    reject(archive,'0.0.0-wrong')
    reject(archive,a.version,sha='0'*64)
    reject(w/'missing.zip',a.version)
    if fixture:
        reject(archive,a.version,False)
    with zipfile.ZipFile(archive) as src:
        for mode in ('tamper','traversal','missing','duplicate','handoff_missing','handoff_tamper','profile_missing','profile_tamper','data_missing','data_tamper','license_missing','graph_missing','graph_tamper','diagnostic_missing','diagnostic_tamper','sequence_missing','sequence_tamper','group_missing','group_tamper','unexpected_resource'):
            bad=w/f'{mode}.zip'
            with zipfile.ZipFile(bad,'w') as dst:
                for n in src.namelist():
                    if (mode=='group_missing' and n=='scripts/group_build_steps.py') or (mode=='data_missing' and n=='catalog/verified-stud-profiles.json') or (mode=='license_missing' and n=='catalog/SHADOW-LICENSE.txt') or (mode=='missing' and n=='scripts/validate_model.py') or (mode=='handoff_missing' and n=='scripts/renderer_handoff.py') or (mode=='profile_missing' and n=='scripts/connection_profiles.py') or (mode=='graph_missing' and n=='scripts/assembly_graph.py') or (mode=='diagnostic_missing' and n=='scripts/buildability_diagnostics.py') or (mode=='sequence_missing' and n=='scripts/sequence_connectivity.py'):
                        continue
                    data=src.read(n)
                    if (mode=='group_tamper' and n=='scripts/group_build_steps.py') or (mode=='data_tamper' and n=='catalog/verified-stud-profiles.json') or (mode=='tamper' and n=='scripts/validate_model.py') or (mode=='handoff_tamper' and n=='scripts/renderer_handoff.py') or (mode=='profile_tamper' and n=='scripts/connection_profiles.py') or (mode=='graph_tamper' and n=='scripts/assembly_graph.py') or (mode=='diagnostic_tamper' and n=='scripts/buildability_diagnostics.py') or (mode=='sequence_tamper' and n=='scripts/sequence_connectivity.py'):
                        data+=b'\n# modified'
                    if mode=='unexpected_resource' and n=='engine-package.json':
                        manifest=json.loads(data)
                        manifest['files']['scripts/unexpected.py']=hashlib.sha256(b'bad').hexdigest()
                        manifest['required_files'].append('scripts/unexpected.py')
                        data=json.dumps(manifest).encode('utf-8')
                    dst.writestr(n,data)
                if mode=='unexpected_resource':
                    dst.writestr('scripts/unexpected.py',b'bad')
                if mode=='traversal':
                    dst.writestr('../escape',b'bad')
                if mode=='duplicate':
                    dst.writestr('scripts/validate_model.py',b'bad')
            reject(bad,a.version)
print('Engine package and negative preflight tests: PASS')
