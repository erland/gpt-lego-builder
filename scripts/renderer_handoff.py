#!/usr/bin/env python3
"""Local byte-exact handoff for a previously validated export. No MCP/network calls."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import sys
import uuid
import tempfile
from model_validation import load_and_validate
from ldraw_export import export_model

MAX_BYTES = 65536  # exact MCP source readback limit; not the server upload limit

def original(path: Path):
    if path.suffix.lower() not in {'.mpd', '.ldr'} or not path.is_file():
        raise ValueError('Expected an existing MPD/LDR export')
    with path.open('rb') as f:
        data = f.read(MAX_BYTES + 1)
    if not 0 < len(data) <= MAX_BYTES:
        raise ValueError('Verified text handoff supports 1–65536 bytes')
    return data, data.decode('utf-8', errors='strict')

def metadata(data):
    return {'sourceBytes': len(data), 'sourceSha256': hashlib.sha256(data).hexdigest()}

def canonical_uuid(value):
    if not isinstance(value, str) or str(uuid.UUID(value)) != value:
        raise ValueError('Invalid UUID in handoff')
    return value

def prepare(path):
    data, text = original(path)
    return {'text': text, **metadata(data)}

def prepare_validated(path, internal_model, catalog, *, allow_fixture=False):
    """Revalidate current input and require exact deterministic export bytes."""
    model, report = load_and_validate(internal_model, catalog, Path(__file__).resolve().parents[1],
                                      allow_fixture=allow_fixture)
    if report["result"] != "pass":
        raise ValueError("Physical delivery gate did not pass")
    payload = prepare(path)
    with tempfile.TemporaryDirectory() as td:
        expected = Path(td) / path.name
        export_model(model, expected, path.suffix.lower()[1:])
        if expected.read_bytes() != payload["text"].encode("utf-8"):
            raise ValueError("Handoff is not the current validated export")
    return payload

def verify(path, receipt, source, model_id=None):
    data, _ = original(path)
    model = canonical_uuid(receipt.get('modelId'))
    version = canonical_uuid(receipt.get('versionId'))
    number = receipt.get('versionNumber')
    if model == version or type(number) is not int or number < 1:
        raise ValueError('Invalid model/version identity')
    if model_id is None:
        if number != 1:
            raise ValueError('Create must return version 1')
    elif model != canonical_uuid(model_id) or number < 2:
        raise ValueError('Append must return a new version of selected model')
    if receipt.get('validationStatus') != 'valid':
        raise ValueError('Renderer validation did not pass')
    expected = metadata(data)
    for record in (receipt, source):
        if type(record.get('sourceBytes')) is not int or any(record.get(k) != v for k,v in expected.items()):
            raise ValueError('Original byte count or SHA-256 mismatch')
    if type(source.get('versionNumber')) is not int or any(source.get(k) != receipt.get(k) for k in ('modelId','versionId','versionNumber')):
        raise ValueError('Source readback identity mismatch')
    if source.get('encoding') != 'utf-8' or not isinstance(source.get('text'),str) or source['text'].encode('utf-8') != data:
        raise ValueError('Source readback differs from local export')
    return {'result':'pass','modelId':model,'versionId':version,'versionNumber':number,**expected}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command',required=True)
    p = sub.add_parser('prepare')
    p.add_argument('model',type=Path)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--internal-model',type=Path,required=True)
    p.add_argument('--catalog',type=Path,required=True)
    p.add_argument('--allow-fixture',action='store_true',help='Tests only')
    v = sub.add_parser('verify')
    v.add_argument('model',type=Path)
    v.add_argument('--receipt',type=Path,required=True)
    v.add_argument('--source',type=Path,required=True)
    v.add_argument('--model-id')
    args=parser.parse_args()
    try:
        if args.command=='prepare':
            payload=prepare_validated(args.model,args.internal_model,args.catalog,allow_fixture=args.allow_fixture)
            # Exclusive create, never overwrite model, input or existing files.
            with args.output.open('x',encoding='utf-8',newline='\n') as f:
                json.dump(payload,f,ensure_ascii=True)
                f.write('\n')
            print('Renderer handoff prepared locally; no upload')
        else:
            receipt=json.loads(args.receipt.read_text(encoding='utf-8'))
            source=json.loads(args.source.read_text(encoding='utf-8'))
            print(json.dumps(verify(args.model,receipt,source,args.model_id)))
    except (OSError,ValueError,TypeError,AttributeError):
        print('Renderer handoff BLOCKED: invalid file, identity, validation or byte proof',file=sys.stderr)
        return 1
    return 0

if __name__=='__main__':
    raise SystemExit(main())
