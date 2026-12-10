#!/usr/bin/env python3
"""CI-only interoperability against the actual immutable Renderer parser; no network or compute here."""
import argparse
from collections import Counter
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from ldraw_export import export_model

ROOT = Path(__file__).resolve().parents[1]
PIN = 'bd5e3b7f1cb2753f5a60aef4441968e4a254ee65'

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('core', type=Path)
    args = p.parse_args()
    source = args.core.read_bytes()
    assert hashlib.sha1(f'blob {len(source)}\0'.encode() + source).hexdigest() == PIN
    spec = importlib.util.spec_from_file_location('pinned_renderer_core', args.core)
    renderer = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = renderer
    spec.loader.exec_module(renderer)
    lib = renderer.Library.load(ROOT/'tests/fixtures/ldraw')
    legacy = json.loads((ROOT/'examples/studio-compatibility/03-submodels-mpd/model.json').read_text())
    model = copy.deepcopy(legacy)
    # Connected stack for validated parser integration; original format oracle preserved.
    model['submodels'][0]['submodel_instances'][1]['placement']['position'].update(x=-50,y=-48)
    # Two uses of one child definition, different inherited colors, reversed root order.
    for i, color in zip(model['submodels'][0]['submodel_instances'], (4,1)):
        i['color'] = color
    for part in model['submodels'][1]['parts']:
        part['color'] = 16
    model['submodels'][0]['build_steps'] = [['sm002'],['sm001']]
    model['submodels'][1]['build_steps'] = [['p001'],['p002']]
    unsequenced = copy.deepcopy(model)
    for sm in unsequenced['submodels']:
        del sm['build_steps']
    with tempfile.TemporaryDirectory() as td:
        w = Path(td)
        def output(m, fmt='mpd', validated=True):
            target = w/f'export.{fmt}'
            if validated:
                src = w/'model.json'; src.write_text(json.dumps(m))
                subprocess.run([sys.executable,'-B',str(ROOT/'scripts/export_validated_model.py'),str(src),str(ROOT/'catalog/catalog.json'),str(target),'--format',fmt,'--allow-fixture'], check=True)
            else:
                export_model(m,target,fmt)
            return target.read_bytes()
        data = output(model)
        v = renderer.preflight(data,lib)
        old = renderer.preflight(output(unsequenced),lib)
        assert data == output(model) and v.source_sha256 == hashlib.sha256(data).hexdigest()
        assert v.has_sequence and not old.has_sequence
        assert len(v.parts) == 4 and len(v.events) == 6
        assert Counter(v.parts) == Counter(old.parts)
        assert dict(v.bom) == {(1,'3003.dat'):2,(4,'3003.dat'):2}
        assert [(e.model,e.instance,e.number) for e in v.events] == [
            ('module.ldr',(1,),1),('module.ldr',(1,),2),('main.ldr',(),1),
            ('module.ldr',(2,),1),('module.ldr',(2,),2),('main.ldr',(),2)]
        assert [len(e.cumulative) for e in v.events] == [1,2,2,1,2,4]
        assert [e.added[0].color for e in v.events] == [1,1,1,4,4,4]
        assert Counter(v.events[-1].cumulative) == Counter(v.parts)
        assert len(v.require_sequence()) == 6
        single = json.loads((ROOT/'schemas/examples/simple-table.valid.json').read_text())
        single['submodels'][0]['build_steps'] = [['p001']]
        only = renderer.preflight(output(single,'ldr'),lib)
        assert len(only.events) == 1 and not only.has_sequence
        try:
            only.require_sequence()
        except renderer.ModelError as e:
            assert e.code == 'BUILD_SEQUENCE_REQUIRED'
        else:
            raise AssertionError('Single step incorrectly accepted for PDF')
        # Real two-step LDR preserves the explicit order.
        part = copy.deepcopy(single['submodels'][0]['parts'][0])
        part['instance_id'] = 'p002'; part['placement']['position']['y'] = -24
        single['submodels'][0]['parts'].append(part)
        single['submodels'][0]['build_steps'] = [['p001'],['p002']]
        ldr = renderer.preflight(output(single,'ldr'),lib)
        assert ldr.has_sequence and len(ldr.events) == 2 and len(ldr.parts) == 2
        # Renderer counts expanded events per placed child, not STEP lines.
        # Deliberately test the pure serializer here: renderer resource limits
        # are an integration boundary, not a local geometry export restriction.
        boundary = copy.deepcopy(model)
        child = boundary['submodels'][1]
        prototype = child['parts'][0]
        child['parts'] = []
        child['build_steps'] = []
        for i in range(99):
            part = copy.deepcopy(prototype); part['instance_id'] = f'lim{i}'
            part['placement']['position']['y'] = -24*i
            child['parts'].append(part); child['build_steps'].append([part['instance_id']])
        at = renderer.preflight(output(boundary,validated=False),lib)
        assert len(at.events) == 200 and len(at.parts) == 198
        extra = copy.deepcopy(prototype); extra['instance_id']='extra'
        extra['placement']['position']['x']=200
        boundary['submodels'][0]['parts'].append(extra)
        boundary['submodels'][0]['build_steps'].append(['extra'])
        try:
            renderer.preflight(output(boundary,validated=False),lib)
        except renderer.ModelError as e:
            assert e.code == 'RESOURCE_LIMIT'
        else:
            raise AssertionError('201 expanded steps incorrectly accepted')
    print('Renderer pinned parser compatibility: PASS (MPD reused submodels, inherited colors, event order/snapshots/BOM, LDR 1/2 steps, expanded 200/201 boundary; fixture library, no live rendering)')
if __name__ == '__main__':
    main()
