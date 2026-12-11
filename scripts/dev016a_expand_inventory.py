#!/usr/bin/env python3
"""DEV-016A frozen basket: independent plain brick/plate name+dimension mapping."""
from collections import Counter, defaultdict
from pathlib import Path
import argparse
import json

from dev016a_baseline import BASKET, read_rows, write_json, require
from dev016a_normalize import digest, plain_name
from audit_shadow_sources import sha
from connection_profiles import PROFILES

TABLES=("inventories","inventory_parts","inventory_minifigs","inventory_sets","parts","sets")

def expand(directory, baseline, catalog):
    choices={}
    for row in read_rows(directory,"inventories"):
        ident=row["set_num"]
        value=(int(row["version"]),int(row["id"]))
        if ident not in choices or value>choices[ident]:
            choices[ident]=value
    require(set(BASKET)<=set(choices),"Missing basket owner")
    edges=defaultdict(list)
    for table,field in (("inventory_minifigs","fig_num"),("inventory_sets","set_num")):
        for row in read_rows(directory,table):
            n=int(row["quantity"])
            require(n>0,"Invalid child quantity")
            edges[int(row["inventory_id"])].append((row[field],n,table))
    needed=set()
    def tree(owner,trail=()):
        require(owner not in trail and len(trail)<32,"Inventory cycle/depth")
        if owner not in choices:
            return {"owner":owner,"unresolved":True,"children":[]}
        version,inventory=choices[owner]
        needed.add(inventory)
        return {"owner":owner,"inventory_id":inventory,"version":version,"children":[
            {"quantity":n,"table":table,"inventory":tree(child,(*trail,owner))}
            for child,n,table in sorted(edges[inventory])]}
    trees={k:tree(k) for k in BASKET}
    rows=defaultdict(list)
    for row in read_rows(directory,"inventory_parts"):
        inventory=int(row["inventory_id"])
        if inventory not in needed:
            continue
        qty=int(row["quantity"])
        spare=row["is_spare"].lower()
        require(qty>0 and spare in {"true","false","0","1","t","f"},"Invalid inventory row")
        rows[inventory].append((row["part_num"],row["color_id"],qty,spare in {"true","1","t"}))
    names={}
    wanted={r[0] for rs in rows.values() for r in rs}
    for row in read_rows(directory,"parts"):
        if row["part_num"] in wanted:
            names[row["part_num"]]=row["name"]
    set_counts={r["set_num"]:int(r["num_parts"]) for r in read_rows(directory,"sets") if r["set_num"] in BASKET}
    active=set(baseline["active_profile_ids"])
    records=baseline["parts"]
    # Independent source name AND same numeric design ID AND verified nominal
    # dimensions. Deliberately only unpatterned plain bricks/plates, never
    # transfer a profile from a patterned/alias part or guessed wheel assembly.
    verified={}
    for number,name in names.items():
        ident=number.lower()+".dat"
        if not number.isdigit() or ident not in PROFILES or ident not in active:
            continue
        expected=plain_name(catalog["parts"][ident]["description"])
        observed=plain_name(name)
        profile=PROFILES[ident]
        dims=tuple(sorted((profile.x_half//10,profile.z_half//10)))
        if expected and expected==observed and observed[1:]==dims and (
                (observed[0]=="brick" and profile.height==24) or (observed[0]=="plate" and profile.height==8)):
            verified[number]={"ldraw":ident,"rebrickable_name":name,
                              "ldraw_description":catalog["parts"][ident]["description"],"dimensions_studs":dims,
                              "evidence":"same numeric design ID and independently agreeing plain type/dimensions"}
    sets={}
    snapshot={}
    for owner,(theme,split) in BASKET.items():
        totals=Counter()
        unresolved=Counter()
        def visit(node,mult=1):
            if node.get("unresolved"):
                unresolved[node["owner"]]+=mult
                return
            for number,color,qty,spare in rows[node["inventory_id"]]:
                totals[(number,color,spare)]+=qty*mult
            for child in node["children"]:
                visit(child["inventory"],mult*child["quantity"])
        visit(trees[owner])
        expanded_rows=[[n,c,q,s] for (n,c,s),q in sorted(totals.items())]
        regular=[(n,c,q) for n,c,q,s in expanded_rows if not s]
        require(bool(regular),"Empty basket inventory")
        counts=Counter()
        for number,color,qty in regular:
            ident=number.lower()+".dat"
            counts["reported_nonspare_units"]+=qty
            if ident in records:
                counts["exact_id_mapped_units"]+=qty
                counts["exact_id_"+records[ident]["reader_status"]+"_units"]+=qty
                counts["exact_id_active_candidate_units"]+=qty*int(ident in active)
            else:
                counts["unmapped_exact_id_units"]+=qty
            if number in verified:
                counts["verified_plain_design_units"]+=qty
            else:
                counts["not_yet_verified_units"]+=qty
        require(counts["exact_id_mapped_units"] == sum(counts["exact_id_"+kind+"_units"] for kind in ("candidate","partial","no_data")), "Mapped status partition mismatch")
        require(counts["reported_nonspare_units"] == counts["exact_id_mapped_units"] + counts["unmapped_exact_id_units"], "Inventory denominator mismatch")
        counts["spare_units"]=sum(q for n,c,q,s in expanded_rows if s)
        counts["unresolved_container_units"]=sum(unresolved.values())
        denominator=counts["reported_nonspare_units"]+counts["unresolved_container_units"]
        sets[owner]={"theme":theme,"split":split,"inventory_id":trees[owner]["inventory_id"],
                     "inventory_version":trees[owner]["version"],"source_set_reported_num_parts":set_counts.get(owner),
                     "counts":dict(counts),"unresolved_containers":dict(unresolved),
                     "verified_plain_design_unit_percent":round(100*counts["verified_plain_design_units"]/denominator,4)}
        snapshot[owner]={"theme":theme,"split":split,"inventory_tree":trees[owner],
                         "expanded_rows":expanded_rows,"unresolved_containers":dict(unresolved)}
    overall=Counter()
    for s in sets.values(): overall.update(s["counts"])
    denominator=overall["reported_nonspare_units"]+overall["unresolved_container_units"]
    return {"source":"Data: Rebrickable (https://rebrickable.com/downloads/), LDraw official library",
            "policy":"expanded selected inventory units, spares excluded from denominator, unknown mappings and unresolved containers retained; assembly rows may be multi-piece, not a physical piece count",
            "source_sha256":{n:sha(directory/(n+".csv.gz")) for n in TABLES},
            "snapshot_sha256":digest(snapshot),"verified_mapping_sha256":digest(verified),
            "verified_plain_mappings":verified,"sets":sets,"total_counts":dict(overall),
            "verified_plain_design_unit_percent":round(100*overall["verified_plain_design_units"]/denominator,4),
            "snapshot":snapshot}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("inventories","baseline","catalog","output"):
        p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args()
    report=expand(a.inventories,json.loads(a.baseline.read_text()),json.loads(a.catalog.read_text()))
    write_json(a.output/"expanded-inventory-baseline.json",report)
    snapshot=report["snapshot"]
    # Compact reproducible subset; selected sets only, not the upstream dumps.
    write_json(a.output/"inventory-snapshot.json",{"source":report["source"],"sha256":report["snapshot_sha256"],"sets":snapshot})
    summary={k:v for k,v in report.items() if k!="snapshot"}
    print("DEV016A_INVENTORY_SUMMARY "+json.dumps(summary,sort_keys=True,separators=(",",":")))
    # Chunk rows so log-based review can recover the exact frozen subset.
    for owner,value in sorted(snapshot.items()):
        metadata={k:v for k,v in value.items() if k!="expanded_rows"}
        print("DEV016A_SNAPSHOT_META "+json.dumps([owner,metadata],sort_keys=True,separators=(",",":")))
        for i in range(0,len(value["expanded_rows"]),50):
            print("DEV016A_SNAPSHOT_ROWS "+json.dumps([owner,i,value["expanded_rows"][i:i+50]],separators=(",",":")))

if __name__=="__main__":
    main()
