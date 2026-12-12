#!/usr/bin/env python3
"""Verify the exact successful D2A artifact, replay graph oracles and compare
focused source regeneration. Transfer is explicit, never runtime activation.
"""
import argparse,json
from pathlib import Path
from dev016a_baseline import require
from dev016a_normalize import digest
from dev016d_receiver_compiler import FORMAT,ACTIVE,checked_profile,graph
from audit_shadow_sources import CATALOG_PIN,PIN
from dev016b_stud_compiler import PYLDRAW_PIN
from dev016d_multilevel_seats import GEOMETRY_SHA

INDEX_SHA="378215525943b21ff8986e8d5251f9ed483c9a1ac2e0361d52ec10a299d37bb4"
RECORD_SHA="11770dcef8a2d0bf56f506be3978daf1cb70938b67ac6400bbef1a282eccc86b"

def read(path):
    return json.loads(path.read_text(encoding="utf-8"))

def verify(directory,focused):
    index=read(directory/"d2a-generated-receiver-index.json")
    records=read(directory/"d2a-receiver-evidence.json")
    summary=read(directory/"d2a-receiver-summary.json")
    require(digest(index)==INDEX_SHA==summary["generated_index_sha256"],"full index digest mismatch")
    require(digest(records)==RECORD_SHA==summary["evidence_sha256"],"full evidence digest mismatch")
    require(index["format"]==FORMAT and index["scope"]=="candidate_only_scoped_upright_receiver"
            and index["catalog_fingerprint"]==CATALOG_PIN and index["shadow_commit"]==PIN
            and index["pyldraw3_commit"]==PYLDRAW_PIN and index["geometry_archive_sha256"]==GEOMETRY_SHA,
            "source pin mismatch")
    profiles=index["profiles"]
    expected={k for k,v in records.items() if v["status"]=="scoped_receiver_witness"}-ACTIVE
    require(set(profiles)==expected and len(profiles)==678 and len(records)==9196,
            "full source partition mismatch")
    # Replay every archived successful plane, including reference regression
    # profiles, against the same graph with no candidate promotion.
    count=0
    for ident,row in sorted(records.items()):
        if row["status"]!="scoped_receiver_witness": continue
        p=row["profile"]
        if ident in profiles: require(p==profiles[ident],"index/evidence mismatch "+ident)
        profile=checked_profile(p["seats"],p["boxes"])
        require({w["plane"] for w in row["witnesses"]}=={v[1] for v in profile.seats}
                and len(row["witnesses"])==len({v[1] for v in profile.seats}),"incomplete plane witnesses "+ident)
        for w in row["witnesses"]:
            lower=w["lower"]; pos=tuple(w["lower_position"]); yaw=tuple(w["lower_rotation"])
            r=graph(ident,profile,lower,pos,yaw)
            require(r["result"]=="pass" and len(r["edges"])==1 and r["edges"][0]["centres_ldu"]==w["centres"],
                    "positive replay mismatch "+ident)
            gap=graph(ident,profile,lower,(pos[0],max(b[1][1] for b in profile.boxes)+32,pos[2]),yaw)
            penetration=graph(ident,profile,lower,(pos[0],pos[1]-2,pos[2]),yaw)
            duplicate=graph(ident,profile,lower,pos,yaw,True)
            checks={"seated":r["result"],"gap":gap["result"],"penetration":penetration["result"],"duplicate":duplicate["result"]}
            require(checks==w["checks"]=={"seated":"pass","gap":"fail","penetration":"fail","duplicate":"fail"}
                    and not gap["edges"] and penetration["body_overlaps"] and duplicate["body_overlaps"],
                    "negative replay mismatch "+ident)
            count+=1
    current=read(focused/"d2a-receiver-evidence.json")
    require(current and set(current)<=set(records),"focused selection outside full study")
    for ident,row in current.items():
        require(row==records[ident],"focused source replay drift "+ident)
    current_index=read(focused/"d2a-generated-receiver-index.json")
    require(current_index["profiles"]=={k:profiles[k] for k in sorted(set(current)&set(profiles))},
            "focused index subset drift")
    return index,{"index_sha256":INDEX_SHA,"evidence_sha256":RECORD_SHA,
                  "profiles":len(profiles),"replayed_plane_witnesses":count,
                  "focused_replayed_ids":len(current),"focused_index_profiles":len(current_index["profiles"]),
                  "production_profiles_added":0}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verified",type=Path,required=True)
    parser.add_argument("--focused",type=Path,required=True)
    parser.add_argument("--emit-transfer",action="store_true")
    args=parser.parse_args()
    index,report=verify(args.verified,args.focused)
    print("DEV016D2A_ACCEPTANCE "+json.dumps(report,sort_keys=True))
    if args.emit_transfer:
        raw=json.dumps(index,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False)
        require(raw.isascii() and len(raw)==171675,"unexpected canonical transfer length")
        # Transfer exact bytes, never round-trip the numbers through JS.
        chunks=[raw[i:i+3500] for i in range(0,len(raw),3500)]
        print("DEV016D2A_TRANSFER_META "+json.dumps({"bytes":len(raw),"chunks":len(chunks),"sha256":INDEX_SHA},sort_keys=True))
        for i,chunk in enumerate(chunks):
            print("DEV016D2A_TRANSFER_CHUNK "+str(i).zfill(3)+" "+chunk)
if __name__=="__main__": main()
