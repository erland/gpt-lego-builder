#!/usr/bin/env python3
"""DEV-016A research only. No candidate becomes an active production profile."""
import argparse
from collections import Counter, defaultdict
import csv
import gzip
import json
from pathlib import Path
import zipfile

from audit_shadow_sources import CATALOG_PIN, PIN, members, sha
from connection_profiles import PROFILES, WHEEL_PARTS, RECEIVER_PROFILES, Pose, place
from read_shadow_connectors import Reader, standard_points
from dev016a_normalize import normalize

BASKET = {
    "60312-1": ("City", "development"),
    "31058-1": ("Creator", "development"),
    "76908-1": ("Speed Champions", "development"),
    "42110-1": ("Technic", "development"),
    "10270-1": ("Modular Buildings", "development"),
    "10281-1": ("Botanicals", "holdout"),
    "21309-1": ("Ideas / Space", "holdout"),
    "31088-1": ("Creator", "holdout"),
    "42009-1": ("Technic", "holdout"),
    "10311-1": ("Botanicals", "holdout"),
}
SAMPLES = ("3001", "3003", "3020", "3005", "3024", "11477", "15068",
           "3069b", "4070", "99781", "2780", "3673", "32000", "3705",
           "4085c", "30374", "4600", "4624c01", "4624", "3641",
           "11208", "11209", "11208c01", "65202", "30383", "30386")

def require(ok, message):
    if not ok:
        raise ValueError(message)

def write_json(path, value):
    path.write_text(json.dumps(value, sort_keys=True, indent=2) + "\n", encoding="utf-8")

def summarize(rows, issues):
    entry = {"cylinder_candidates": len(rows),
             "standard_male_centres": len(standard_points({"connectors": rows}, "M")),
             "standard_female_centres": len(standard_points({"connectors": rows}, "F")),
             "issue_count": len(issues),
             "issue_examples": sorted(issues)[:5],
             "cylinder_shapes": sorted({section[0] for row in rows for section in row["sections"]})}
    entry["reader_status"] = "partial" if issues else "candidate" if rows else "no_data"
    return entry

def baseline(shadow, geometry, catalog):
    require(catalog["source"]["kind"] == "official_release"
            and catalog["source"]["fingerprint"] == CATALOG_PIN, "Unreviewed catalog snapshot")
    eligible = {k: v for k,v in catalog["parts"].items() if v["usable_as_model_part"]}
    require(len(eligible) == catalog["statistics"]["usable_parts"], "Catalog count mismatch")
    active = set(PROFILES) | set(WHEEL_PARTS) | set(RECEIVER_PROFILES)
    require(active <= set(eligible), "Production profile not in official catalog")
    require(all(place(i, Pose()) is not None for i in active), "Production profile placement mismatch")
    result = {}
    groups = defaultdict(Counter)
    with zipfile.ZipFile(shadow) as sz, zipfile.ZipFile(geometry) as gz:
        require(sz.comment.decode("ascii") == PIN, "Unreviewed Shadow archive")
        s = members(sz, "shadow/", 32*1024*1024)
        g = members(gz, "ldraw/", 2*1024*1024*1024)
        reader = Reader(sz, gz, s, g)
        for index, (ident, meta) in enumerate(sorted(eligible.items())):
            # Reader's original 200k reference budget was for a small pilot.
            # Reset per root; bound retained expanded geometry across roots.
            if index % 128 == 0:
                reader.cache.clear()
            reader.work = 0
            try:
                require("parts/" + ident in g, "missing geometry")
                rows, issues = reader.read("parts/" + ident)
                entry = summarize(rows, issues)
            except (ValueError, UnicodeError, KeyError) as exc:
                entry = summarize([], {f"{type(exc).__name__}: {exc}"})
                reader.cache.clear()
            entry["production_profile"] = ident in active
            entry["library_type"] = meta["library_type"]
            entry["qualifiers"] = meta["qualifiers"]
            # This is the first description token, not an official theme/category.
            entry["description_family"] = meta["description"].split()[0] if meta["description"].split() else "unknown"
            result[ident] = entry
            groups[entry["description_family"]][entry["reader_status"]] += 1
            if entry["production_profile"]:
                groups[entry["description_family"]]["active_profile"] += 1
    counts = Counter(v["reader_status"] for v in result.values())
    require(len(result) == len(eligible) == sum(counts.values()), "Missing classified ID")
    normalized = normalize(geometry, catalog, result)
    return {"scope": "raw official model IDs; cylinder candidates only, not verified usability",
            "shadow_commit": PIN, "catalog_fingerprint": CATALOG_PIN,
            "shadow_archive_sha256": sha(shadow), "geometry_archive_sha256": sha(geometry),
            "raw_model_ids": len(result), "active_profile_ids": sorted(active),
            "active_profile_count": len(active), "reader_status_counts": dict(counts),
            "description_family_counts": {k: dict(v) for k,v in groups.items()},
            "excluded_nonmodel_ids": sorted(set(catalog["parts"]) - set(eligible)),
            "normalization": normalized,
            "parts": result}

def read_rows(directory, name):
    with gzip.open(directory / (name + ".csv.gz"), "rt", encoding="utf-8-sig", newline="") as f:
        yield from csv.DictReader(f)

def inventories(directory, report):
    # Choose highest version deterministically; preserve exact selected inventory
    # IDs, separate spares and separately listed minifig/subset units. No invented
    # cross-system alias mapping or false instance-weighted verification.
    choices = {}
    for row in read_rows(directory, "inventories"):
        ident = row["set_num"]
        if ident not in BASKET:
            continue
        key = (int(row["version"]), int(row["id"]))
        if ident not in choices or key > choices[ident]:
            choices[ident] = key
    require(set(choices) == set(BASKET), "Missing selected set inventory")
    by_inventory = {str(v[1]): k for k,v in choices.items()}
    parts = report["parts"]
    sets = {k: {"theme": theme, "split": split, "inventory_id": choices[k][1],
                "inventory_version": choices[k][0], "rows": [],
                "separate_minifig_units": 0, "separate_subset_units": 0}
            for k,(theme,split) in BASKET.items()}
    for row in read_rows(directory, "inventory_parts"):
        k = by_inventory.get(row["inventory_id"])
        if k is None:
            continue
        part_num = row["part_num"]
        candidate = part_num.lower() + ".dat"
        qty = int(row["quantity"])
        require(qty > 0, "Invalid quantity")
        require(row["is_spare"] in {"True", "False", "true", "false", "0", "1", "t", "f"}, "Unknown spare flag")
        spare = row["is_spare"].lower() in {"true", "1", "t"}
        sets[k]["rows"].append({"part_num": part_num, "color_id": row["color_id"],
                                "quantity": qty, "spare": spare,
                                "exact_id_candidate": candidate if candidate in parts else None,
                                "exact_id_active_profile_candidate": bool(parts.get(candidate, {}).get("production_profile"))})
    for table,key in (("inventory_minifigs","separate_minifig_units"), ("inventory_sets","separate_subset_units")):
        for row in read_rows(directory, table):
            k = by_inventory.get(row["inventory_id"])
            if k is not None:
                sets[k][key] += int(row["quantity"])
    for k,data in sets.items():
        data["rows"].sort(key=lambda r:(r["part_num"],r["color_id"],r["spare"],r["quantity"]))
        normal = [r for r in data["rows"] if not r["spare"]]
        data["reported_nonspare_part_units"] = sum(r["quantity"] for r in normal)
        require(data["reported_nonspare_part_units"] > 0, f"Empty set inventory {k}")
        data["reported_spare_part_units"] = sum(r["quantity"] for r in data["rows"] if r["spare"])
        data["exact_id_candidate_units"] = sum(r["quantity"] for r in normal if r["exact_id_candidate"])
        data["exact_id_active_profile_candidate_units"] = sum(r["quantity"] for r in normal if r["exact_id_active_profile_candidate"])
        data["verified_usable_units"] = None
    return {"scope":"preliminary inventory rows; exact-ID candidate matching only; minifig/subset expansion, independent mappings and physical denominator pending",
            "source":"https://rebrickable.com/downloads/",
            "source_sha256": {name:sha(directory/(name+".csv.gz")) for name in
                              ("inventories","inventory_parts","inventory_minifigs","inventory_sets")},
            "sets": sets}

def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("shadow", "geometry", "catalog", "output"):
        p.add_argument("--"+name, type=Path, required=True)
    p.add_argument("--inventories", type=Path)
    a = p.parse_args()
    require(a.output.resolve() not in {a.shadow.resolve(),a.geometry.resolve(),a.catalog.resolve()}, "Output aliases input")
    report = baseline(a.shadow, a.geometry, json.loads(a.catalog.read_text()))
    a.output.mkdir(parents=True, exist_ok=True)
    write_json(a.output/"catalog-baseline.json", report)
    summary = {k:v for k,v in report.items() if k not in {"parts","excluded_nonmodel_ids","description_family_counts","normalization"}}
    summary["normalization"] = {k:v for k,v in report["normalization"].items() if k not in {"records","by_official_category"}}
    write_json(a.output/"baseline-summary.json", summary)
    print(json.dumps(summary, sort_keys=True))
    if a.inventories:
        write_json(a.output/"inventory-baseline.json", inventories(a.inventories, report))

if __name__ == "__main__":
    main()
