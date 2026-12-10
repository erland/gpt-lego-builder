#!/usr/bin/env python3
"""DEV-014F research-only inventory. Reachability is NOT interpreted snapping."""
import argparse
from collections import Counter, defaultdict, deque
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import zipfile

PIN = "9b1131fb1991f8c0bfc072325e4e12f6271aba35"
TREE = "b498373d9258a0a723e5ac549171b09208da5bb2"
CATALOG_PIN = "sha256:dde1935ccdd429318addd47fd76dd4cdfecdd964b24e927a61cb628441403b0a"
SNAP = re.compile(r"^\s*0\s+!LDCAD\s+(SNAP_[A-Z0-9_]+)\b(.*)$", re.I)
REF = re.compile(r"\[\s*ref\s*=\s*([^\]]+)\]", re.I)
DECL = {"SNAP_CYL", "SNAP_CLP", "SNAP_FGR", "SNAP_GEN", "SNAP_SPH"}
SAMPLES = ("3001","3003","3020","3004","3005","3010","3009","3622","3021","3022",
           "3023","3024","3069b","3068b","3070b","3795","3031","3032","3034","3035",
           "3710","4070","87087","11211","3700","2780","3673","3705","6541","3648",
           "56902","4624","3641","30027b","92912","6249","6014b","122c01")

def require(ok, message):
    if not ok:
        raise ValueError(message)

def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def members(z, prefix, limit):
    """Never extract. Limit indexed members and uncompressed bytes."""
    result = {}
    total = 0
    for info in z.infolist():
        if info.is_dir():
            continue
        raw = info.filename
        path = PurePosixPath(raw)
        require(not path.is_absolute() and ".." not in path.parts and "\\" not in raw and ":" not in raw,
                "Unsafe archive path")
        require(not ((info.external_attr >> 16) & 0o170000 == 0o120000), "Symlink")
        name = raw.lower()
        if not name.startswith(prefix):
            continue
        name = name[len(prefix):]
        if not name.endswith(".dat") or not name.startswith(("parts/","p/")):
            continue
        require(name not in result, "Duplicate normalized DAT path")
        require(info.file_size <= 16 * 1024 * 1024, "DAT size budget")
        total += info.file_size
        require(total <= limit and len(result) < 100000, "Archive work budget")
        result[name] = info
    return result

def resolve(ref, src, known):
    ref = ref.strip().replace("\\","/").lower()
    p = PurePosixPath(ref)
    if not ref or p.is_absolute() or ".." in p.parts or ":" in ref:
        return None, "unsafe"
    candidates = {f"{PurePosixPath(src).parent}/{ref}", f"parts/{ref}", f"p/{ref}"}
    if ref.startswith(("parts/","p/")):
        candidates.add(ref)
    hit = sorted(candidates & known)
    return (hit[0], None) if len(hit)==1 else (None, "ambiguous" if hit else "missing")

def audit(shadow, geometry, catalog):
    c = json.loads(catalog.read_text(encoding="utf-8"))
    require(c["source"]["kind"] == "official_release" and c["source"]["fingerprint"] == CATALOG_PIN,
            "Study requires the same official catalogue snapshot as DEV-014E")
    model_parts = set(c["parts"])
    commands = Counter()
    files_by_command = defaultdict(set)
    keys_by_command = defaultdict(Counter)
    issues = Counter()
    reverse_geom = defaultdict(set)
    reverse_incl = defaultdict(set)
    direct_decl = set()
    any_snap = set()
    include_files = set()
    with zipfile.ZipFile(shadow) as sz, zipfile.ZipFile(geometry) as gz:
        s = members(sz, "shadow/", 32*1024*1024)
        g = members(gz, "ldraw/", 2*1024*1024*1024)
        sk, gk = set(s), set(g)
        require(len(s) == 4285, "Pinned shadow DAT count mismatch")
        require(all("parts/"+name in gk for name in model_parts), "Catalog/geometry mismatch")
        for path, info in sorted(s.items()):
            for line in sz.read(info).decode("utf-8-sig").splitlines():
                m = SNAP.match(line)
                if not m:
                    continue
                cmd, args = m.group(1).upper(), m.group(2)
                commands[cmd] += 1
                files_by_command[cmd].add(path)
                any_snap.add(path)
                for key in re.findall(r"\[\s*([A-Za-z0-9_]+)\s*=", args):
                    keys_by_command[cmd][key.lower()] += 1
                if cmd in DECL:
                    direct_decl.add(path)
                if cmd == "SNAP_INCL":
                    include_files.add(path)
                    r = REF.search(args)
                    dest, error = resolve(r.group(1),path,sk) if r else (None,"no_ref")
                    if error:
                        issues["shadow_include_"+error] += 1
                    else:
                        reverse_incl[dest].add(path)
        # Type-1 geometry reachability only. No transforms, CLEAR, nonrecursive
        # INCL semantics, mirror/scale, actual connector compatibility or collision.
        for path, info in sorted(g.items()):
            for line in gz.read(info).decode("utf-8-sig",errors="replace").splitlines():
                fields=line.strip().split(None,14)
                if not fields or fields[0]!="1":
                    continue
                if len(fields)!=15:
                    issues["geometry_bad_type1"]+=1
                    continue
                dest,error=resolve(fields[14],path,gk)
                if error:
                    issues["geometry_ref_"+error]+=1
                else:
                    reverse_geom[dest].add(path)
        # Upper-layer candidate reach, NOT coverage. INCL followed transitively
        # only to identify data worth reviewing; actual INCL is nonrecursive.
        def reach(seeds, *graphs):
            seen=set(seeds)
            queue=deque(sorted(seen))
            while queue:
                current=queue.popleft()
                for graph in graphs:
                    for ancestor in graph.get(current,()):
                        if ancestor not in seen:
                            seen.add(ancestor)
                            queue.append(ancestor)
            return seen
        geometry_candidates=reach(direct_decl & gk, reverse_geom)
        mixed_candidates=reach(direct_decl, reverse_geom, reverse_incl)
        official_paths={"parts/"+n for n in model_parts}
        top={p for p in sk if p.startswith("parts/") and p.count("/")==1}
        direct=top & official_paths
        count=lambda values:len(values & official_paths)
        sample={}
        for ident in SAMPLES:
            p=f"parts/{ident}.dat"
            sample[ident+".dat"]={
                "in_catalog": p in official_paths,
                "direct_shadow": p in sk,
                "direct_declaration": p in direct_decl,
                "direct_include": p in include_files,
                "geometry_declaration_reachable": p in geometry_candidates,
                "raw_mixed_declaration_reachable": p in mixed_candidates,
                "verified_delivery_profile": ident in {"3001","3003","3020"},
            }
        return {
            "scope":"research-only syntactic reachability; no resolved connector coverage or physical validation",
            "shadow_commit":PIN,"shadow_tree":TREE,"shadow_archive_sha256":sha(shadow),
            "geometry_archive_sha256":sha(geometry),"catalog_fingerprint":CATALOG_PIN,
            "catalog_parts":len(model_parts),
            "shadow_dat_files":len(sk),"shadow_top_level_parts":len(top),
            "shadow_subparts":sum(p.startswith("parts/s/") for p in sk),
            "shadow_primitives":sum(p.startswith("p/") for p in sk),
            "official_geometry_dat_files":len(gk),
            "direct_shadow_catalog_matches":len(direct),
            "direct_shadow_non_catalog":len(top-direct),
            "direct_declaration_catalog_matches":count(direct_decl),
            "direct_any_snap_catalog_matches":count(any_snap),
            "direct_include_catalog_matches":count(include_files),
            "geometry_reachable_declaration_candidates":count(geometry_candidates),
            "mixed_reachable_declaration_candidates":count(mixed_candidates),
            "mixed_candidates_without_direct_shadow":count(mixed_candidates-top),
            "verified_delivery_profiles":3,
            "command_lines":dict(sorted(commands.items())),
            "files_by_command":{k:len(v) for k,v in sorted(files_by_command.items())},
            "parameter_occurrences":{k:dict(sorted(v.items())) for k,v in sorted(keys_by_command.items())},
            "reference_issues":dict(sorted(issues.items())),
            "samples":sample,
        }

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--shadow",type=Path,required=True)
    p.add_argument("--geometry",type=Path,required=True)
    p.add_argument("--catalog",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    require(a.output.resolve() not in {x.resolve() for x in (a.shadow,a.geometry,a.catalog)}, "Output aliases input")
    result=audit(a.shadow,a.geometry,a.catalog)
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(result,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    print(json.dumps({k:v for k,v in result.items() if k not in {"samples","parameter_occurrences"}},indent=2))
if __name__=="__main__":
    main()
