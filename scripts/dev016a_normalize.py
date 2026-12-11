#!/usr/bin/env python3
"""Conservative DEV-016A measurement policy, not production profile inheritance."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
import re
from pathlib import Path
import zipfile

from audit_shadow_sources import members

POLICY = "dev016a-physical-type-measurement-v1"
PATTERN = re.compile(r"^([0-9]{3,5}[a-z]?)p(?:[a-z0-9]{2,3}|[0-9]{4})\.dat$")
STANDARD_NAME = re.compile(r"^(brick|plate)\s+([0-9]+)\s*x\s*([0-9]+)$", re.I)

def digest(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()).hexdigest()

def identity_alias(text, eligible):
    lines = [line.split(None, 14) for line in text.splitlines() if line.strip()]
    geometry = [f for f in lines if f[0] in {"1","2","3","4","5"}]
    if len(geometry) != 1 or len(geometry[0]) != 15 or geometry[0][0:2] != ["1","16"]:
        return None
    f = geometry[0]
    target = f[14].lower()
    try:
        if tuple(float(x) for x in f[2:14]) != (0,0,0,1,0,0,0,1,0,0,0,1):
            return None
    except ValueError:
        return None
    return target if target in eligible else None

def plain_name(text):
    m = STANDARD_NAME.fullmatch(" ".join(text.split()))
    if not m:
        return None
    return m[1].lower(), *sorted((int(m[2]), int(m[3])))

def part_class(ident, meta, text):
    desc = meta["description"].casefold()
    qualifiers = {q.casefold() for q in meta["qualifiers"]}
    if "flexible_section" in qualifiers or re.search(r"-f[0-9]+\.dat$", ident):
        return "flexible_configuration_or_section"
    if meta["library_type"].casefold() == "shortcut":
        return "shortcut_assembly"
    if desc.lstrip("~=").startswith("|"):
        return "third_party"
    if "sticker" in desc or "sticker" == meta.get("category","").casefold():
        return "decorative_sticker"
    return "physical_part_candidate"

def normalize(geometry, catalog, parts):
    """Use only LDraw-declared identity aliases and documented patterned IDs.
    Pattern grouping is design-ID measurement, never transfer of snap approval.
    Other physical-colour variants, flexible forms and ambiguous aliases remain
    separately identified; shortcut IDs are reported but not single-piece types.
    """
    eligible = {k:v for k,v in catalog["parts"].items() if v["usable_as_model_part"]}
    assert set(eligible) == set(parts)
    records = {}
    with zipfile.ZipFile(geometry) as gz:
        g = members(gz,"ldraw/",2*1024*1024*1024)
        for ident,meta in sorted(eligible.items()):
            text = gz.read(g["parts/"+ident]).decode("utf-8-sig",errors="replace")
            category = next((x[12:].strip() for x in text.splitlines() if x.startswith("0 !CATEGORY ")), "unclassified")
            q = {x.casefold() for x in meta["qualifiers"]}
            kind = part_class(ident,{**meta,"category":category},text)
            target,reason = ident,"separate_id"
            if "alias" in q or "physical_colour" in q:
                alias = identity_alias(text,eligible)
                if alias and alias != ident:
                    target,reason = alias,"declared_identity_alias"
                else:
                    reason = "unresolved_alias_or_colour"
            elif (m := PATTERN.fullmatch(ident)) and "pattern" in meta["description"].casefold() and kind=="physical_part_candidate":
                base=m[1]+".dat"
                if base in eligible and eligible[base]["library_type"].casefold()=="part":
                    target,reason=base,"documented_pattern_base"
                else:
                    reason="unresolved_pattern_base"
            records[ident]={"target":target,"reason":reason,"class":kind,"category":category}
    for ident,row in records.items():
        seen=set()
        target=ident
        while records[target]["target"]!=target:
            if target in seen:
                target=ident
                row["reason"]="unresolved_cycle"
                break
            seen.add(target)
            target=records[target]["target"]
        row["normalized_id"]=target
        row["normalized_class"]=records[target]["class"]
    groups=defaultdict(list)
    for ident,row in records.items():
        groups[row["normalized_id"]].append(ident)
    by_class=Counter(records[k]["class"] for k in groups)
    # Strictly count only active exact profiles. Pattern/alias grouping for
    # measurement does not make a non-active raw ID usable by the validator.
    active_groups={records[k]["normalized_id"] for k,p in parts.items()
                   if p["production_profile"] and records[k]["normalized_class"]=="physical_part_candidate"}
    physical_groups={k:v for k,v in groups.items() if records[k]["class"]=="physical_part_candidate"}
    by_category=defaultdict(Counter)
    for ident,row in records.items():
        cat=row["category"]
        by_category[cat]["raw_ids"]+=1
        by_category[cat][parts[ident]["reader_status"]]+=1
        by_category[cat]["active_raw_profiles"]+=int(parts[ident]["production_profile"])
    assert sum(map(len,groups.values()))==len(parts)
    return {"policy":POLICY,"raw_ids":len(parts),"normalized_groups":len(groups),
            "normalized_physical_type_candidates":len(physical_groups),
            "active_normalized_physical_groups":len(active_groups),
            "normalized_classes":dict(by_class),"normalization_reasons":dict(Counter(x["reason"] for x in records.values())),
            "by_official_category":{k:dict(v) for k,v in by_category.items()},
            "mapping_sha256":digest(records),"records":records,
            "limitations":"Measurement groups only; conservative unresolved variants retained. Shortcuts, flexible configurations, third-party IDs and stickers reported separately. Pattern IDs grouped by documented LDraw convention and existing base, not geometry/clutch equivalence. No alias inherits production approval."}
