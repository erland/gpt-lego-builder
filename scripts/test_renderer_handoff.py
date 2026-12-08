#!/usr/bin/env python3
"""Offline handoff regression. Receipts are synthetic, not live MCP evidence."""
import hashlib
import tempfile
from pathlib import Path
from renderer_handoff import prepare, verify, MAX_BYTES

MID='11111111-1111-4111-8111-111111111111'
VID='22222222-2222-4222-8222-222222222222'
OTHER='33333333-3333-4333-8333-333333333333'
def blocked(fn):
    try: fn()
    except ValueError: return
    raise AssertionError('Expected refusal')

with tempfile.TemporaryDirectory() as d:
    p=Path(d)/'model.mpd'
    data=b'\xef\xbb\xbf0 FILE main.ldr\r\n0 test\r\n1 4 0 0 0 1 0 0 0 1 0 0 0 1 3001.dat\r\n0 NOFILE\r\n'
    p.write_bytes(data)
    payload=prepare(p)
    assert payload['text'].encode('utf-8')==data
    assert payload['sourceSha256']==hashlib.sha256(data).hexdigest()
    receipt={'modelId':MID,'versionId':VID,'versionNumber':1,'validationStatus':'valid','sourceBytes':len(data),'sourceSha256':payload['sourceSha256']}
    source={**receipt,'encoding':'utf-8','text':payload['text']}
    assert verify(p,receipt,source)['result']=='pass'
    r2={**receipt,'versionNumber':2}
    assert verify(p,r2,{**source,'versionNumber':2},MID)['versionNumber']==2
    for changes in ({'sourceBytes':1},{'sourceSha256':'0'*64},{'versionId':MID},{'versionId':'bad'},{'validationStatus':'invalid'},{'versionNumber':2},{'versionNumber':True}):
        blocked(lambda:verify(p,{**receipt,**changes},source))
    blocked(lambda:verify(p,r2,{**source,'versionNumber':2},OTHER))
    blocked(lambda:verify(p,receipt,{**source,'versionId':OTHER}))
    blocked(lambda:verify(p,receipt,{**source,'text':source['text'].replace('\r\n','\n')}))
    blocked(lambda:verify(p,receipt,{**source,'encoding':'base64'}))
    p.write_bytes(b'x'*(MAX_BYTES+1));blocked(lambda:prepare(p))
    p.write_bytes(b'\xff');blocked(lambda:prepare(p))
    p.write_bytes(b'');blocked(lambda:prepare(p))
print('Renderer handoff: PASS (exact bytes, create/append, negative receipt/source/size/encoding tests; offline only)')
