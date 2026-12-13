"""Trusted bootstrap: verify a release Engine ZIP before extracting or executing."""
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import subprocess
import sys
import tempfile
import zipfile

ENGINE_ID = 'lego-modellbyggaren'
ENTRY = 'scripts/engine_selftest.py'
REQUIRED = {
    'scripts/'+n for n in ('interpret_requirements.py','validate_model.py','export_validated_model.py','failure_handling.py','model_validation.py','geometry_validation.py','connection_profiles.py','mechanical_profiles.py','assembly_graph.py','buildability_diagnostics.py','sequence_connectivity.py','group_build_steps.py','ldraw_catalog.py','ldraw_export.py','runtime_paths.py','validate_catalog.py','requirements.txt','engine_selftest.py','engine_preflight.py','renderer_handoff.py')
} | {'catalog/catalog.json','catalog/source.yaml','catalog/verified-stud-profiles.json','catalog/verified-oriented-suppliers.json','catalog/verified-mechanical-seats.json','catalog/verified-complex-receivers.json','catalog/verified-geometric-receivers.json','catalog/verified-isolated-receivers.json','catalog/verified-affine-receivers.json','catalog/verified-stepped-receivers.json','catalog/verified-identity-aliases.json','catalog/SHADOW-LICENSE.txt','catalog/SHADOW-NOTICE.md','schemas/examples/simple-table.valid.json','examples/studio-compatibility/03-submodels-mpd/model.json','tests/catalog/unknown-part.invalid.json','tests/geometry/overlap.invalid.json'} | {
    'schemas/'+n+'.schema.json' for n in ('model','catalog','construction-plan','interpreted-request','failure-resolution')
}
LIMIT = 128 * 1024 * 1024

def digest(data):
    return hashlib.sha256(data).hexdigest()

def verify(archive, version, destination, expected_sha=None, allow_fixture=False):
    archive, destination = Path(archive), Path(destination)
    if destination.exists():
        raise ValueError('Destination must be new')
    if not archive.is_file() or archive.stat().st_size > LIMIT:
        raise ValueError('Missing or oversized Engine ZIP')
    if expected_sha and digest(archive.read_bytes()) != expected_sha.lower():
        raise ValueError('External SHA-256 mismatch')
    with zipfile.ZipFile(archive) as z:
        infos = z.infolist()
        names = [i.filename for i in infos]
        if len(names) != len(set(names)) or len(names) > 256 or sum(i.file_size for i in infos) > LIMIT:
            raise ValueError('Duplicate entries or archive limits exceeded')
        for i in infos:
            n = i.filename
            p = PurePosixPath(n)
            if not re.fullmatch(r'[A-Za-z0-9._/-]+', n) or p.is_absolute() or p.as_posix() != n or '..' in p.parts or i.is_dir() or stat.S_IFMT(i.external_attr >> 16) not in (0, stat.S_IFREG):
                raise ValueError('Unsafe archive entry: '+n)
        m = json.loads(z.read('engine-package.json'))
        if m.get('schema_version') != 1 or m.get('engine_id') != ENGINE_ID or m.get('version') != version or m.get('entrypoint') != ENTRY:
            raise ValueError('Engine identity/version/entrypoint mismatch')
        files = m['files']
        if set(files) != REQUIRED or set(names) != REQUIRED | {'engine-package.json'} or set(m['required_files']) != REQUIRED:
            raise ValueError('Unexpected or missing Engine resources')
        for n, sha in files.items():
            if digest(z.read(n)) != sha:
                raise ValueError('Hash mismatch: '+n)
        kind = json.loads(z.read('catalog/catalog.json'))['source']['kind']
        if kind != 'official_release' and not (allow_fixture and kind == 'fixture'):
            raise ValueError('Production requires official catalog')
        destination.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=destination.parent) as tmp:
            root = Path(tmp)/'engine'
            root.mkdir()
            for n in names:
                target = root/n
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(z.read(n))
            with tempfile.TemporaryDirectory() as work:
                args = [sys.executable,'-B',str(root/ENTRY)]
                if allow_fixture:
                    args.append('--allow-fixture')
                result = subprocess.run(args,cwd=work,env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1'),capture_output=True,text=True,timeout=600,check=True)
                report = json.loads(result.stdout)
                if report.get('result') != 'pass' or report.get('catalog_kind') != kind:
                    raise ValueError('Selftest did not confirm runtime')
            root.rename(destination)
    return {'result':'pass','version':version,'catalog_kind':kind,'engine_root':str(destination.resolve()),'archive_sha256':digest(archive.read_bytes()),'external_digest_verified':bool(expected_sha),'selftest':report}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('archive',type=Path)
    p.add_argument('--version',required=True)
    p.add_argument('--destination',type=Path,required=True)
    p.add_argument('--sha256')
    p.add_argument('--allow-fixture',action='store_true',help='CI only')
    a=p.parse_args()
    try:
        print(json.dumps(verify(a.archive,a.version,a.destination,a.sha256,a.allow_fixture)))
    except Exception as e:
        print(f'Engine preflight BLOCKED: {e}',file=sys.stderr)
        return 1
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
