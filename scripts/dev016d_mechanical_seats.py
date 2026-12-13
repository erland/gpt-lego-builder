#!/usr/bin/env python3
"""D3A offline replay of strict axial mechanical seats in world coordinates.

Reuses the source-proven C3A/C3B interface witnesses. A nominal seat is
not a body collision exemption, elastic fit, retention or runtime approval.
No runtime code, source sweep or new dependency is required for replay.
"""
import argparse
import json
from itertools import permutations, product
from math import sqrt
from pathlib import Path
from zipfile import ZipFile

from connection_profiles import Pose, apply, multiply, determinant, cardinal, near
from dev016a_normalize import digest
from dev016a_baseline import require
from dev016c_wheel_family import axis_frame
from dev016c_technic_pins import witness as pin_witness
from dev016c_technic_axles import pair_witness as axle_witness

PINS = {
    "pin": ("technic-pin", "915ca20b1f4f323d5940ea8fb1b717e774a36f27f3813a14904d5963b2f56bb2", 711),
    "axle": ("technic-axle", "fd332907ad8e59de3ddd0a56c0b3cffb50db63924cdb75538c4c0e3f5f5fbafe", 657),
}
CATALOG = "sha256:dde1935ccdd429318addd47fd76dd4cdfecdd964b24e927a61cb628441403b0a"
C1 = "5ad527af26b54a6a550f9b049f2653806399ca08449b65ce6bb20c9bc4498df3"
SHADOW = "9b1131fb1991f8c0bfc072325e4e12f6271aba35"


def add(a, b):
    return tuple(x+y for x, y in zip(a, b))


def scale(v, s):
    return tuple(x*s for x in v)


def transpose(r):
    return tuple(r[j*3+i] for i in range(3) for j in range(3))


def pose_of(w, family):
    p = w["hole_pose_relative_"+family]
    return Pose(p["position"], p["rotation"])


def segment(instance, a, b):
    # Local, orientation-independent identity of a physical occupied span.
    return instance, tuple(sorted(tuple(round(x, 6) for x in p) for p in (a, b)))


def seat_keys(family, m, h, male_id, hole_id):
    length = 20 if family == "pin" else h["length"]
    if family == "pin":
        a = m["anchor"]
        b = add(a, scale(m["outward"], 20))
    else:
        # Only the centered seat is supported, not arbitrary axial slide.
        # All eligible centered engagements consume the same whole axle.
        a = add(m["center"], scale(m["outward"], -m["length"]/2))
        b = add(m["center"], scale(m["outward"], m["length"]/2))
    c = h["opening"]
    d = add(c, scale(h["insertion_axis"], length))
    return frozenset((segment(male_id, a, b), segment(hole_id, c, d)))


def nominal_seat(family, m, h, mp, hp, male_id, hole_id, occupied=()):
    """Return exact interface occupancy keys or None; never approve delivery."""
    if male_id == hole_id or cardinal(mp.rotation) is None or cardinal(hp.rotation) is None:
        return None
    if m.get("evidence_tier") is not None:
        return None
    if family == "pin":
        w = pin_witness(m, h)
    elif family == "axle":
        w = axle_witness(m, h)
    else:
        return None
    if w is None:
        return None
    expected = mp.compose(pose_of(w, family))
    if not all(near(a,b) for a,b in zip(expected.position+expected.rotation, hp.position+hp.rotation)):
        return None
    keys = seat_keys(family, m, h, male_id, hole_id)
    return None if keys.intersection(occupied) else keys


def rotations():
    for order in permutations(range(3)):
        for signs in product((-1,1), repeat=3):
            r = tuple(signs[i] if j == order[i] else 0 for i in range(3) for j in range(3))
            if determinant(r) == 1:
                yield r


def rotate_at_opening(pose, hole, turn):
    frame = tuple(v for row in axis_frame(hole["insertion_axis"]) for v in row)
    rotation = multiply(pose.rotation, multiply(transpose(frame), multiply(turn, frame)))
    position = add(pose.point(hole["opening"]), scale(apply(rotation, hole["opening"]), -1))
    return Pose(position, rotation)


def replay_pair(family, m, h, w):
    relative = pose_of(w, family)
    for r in rotations():
        mp = Pose((17,-33,41), r)
        hp = mp.compose(relative)
        keys = nominal_seat(family,m,h,mp,hp,"male","hole")
        require(keys is not None, "world-seat replay rejected")
    axis = apply(hp.rotation, h["insertion_axis"])
    lateral = axis_frame(axis)[0]
    q = sqrt(.5)
    negatives = (
        Pose(add(hp.position,scale(axis,4)), hp.rotation),
        Pose(add(hp.position,lateral), hp.rotation),
        rotate_at_opening(hp,h,(1,0,0,0,0,-1,0,1,0)),
        rotate_at_opening(hp,h,(q,0,q,0,1,0,-q,0,q)),
    )
    for wrong in negatives:
        require(nominal_seat(family,m,h,mp,wrong,"male","hole") is None,"invalid pose admitted")
    for key in keys:
        require(nominal_seat(family,m,h,mp,hp,"male","hole",(key,)) is None,"occupied interface admitted")
    require(nominal_seat(family,m,h,mp,hp,"male","male") is None,"self connection admitted")
    # The reverse opening of the same hole has the same occupancy identity.
    reverse = dict(h,opening=add(h["opening"],scale(h["insertion_axis"],20 if family=="pin" else h["length"])),insertion_axis=scale(h["insertion_axis"],-1))
    require(seat_keys(family,m,reverse,"male","hole") == keys,"reverse opening changed occupancy identity")


def replay(archive):
    result = {"scope":"offline_strict_axial_seat_replay_not_runtime", "families":{}, "production_profiles_added":0}
    with ZipFile(archive) as z:
        for family,(name,pin,count) in PINS.items():
            data = json.loads(z.read("full/"+name+"-evidence.json"))
            require(digest(data)==pin,"archive record digest drift: "+family)
            require((data["catalog_fingerprint"],data["shadow_commit"],data["c1_record_sha256"])==(CATALOG,SHADOW,C1),"source provenance drift")
            males = data["pins" if family=="pin" else "axles"]
            holes = data["holes"]
            seen = set()
            for row in data["pairs"]:
                pair = row[family],row["hole"]
                require(pair not in seen,"duplicate pair")
                seen.add(pair)
                mi,hi = ("pin_half_index","hole_end_index") if family=="pin" else ("axle_interface_index","hole_interface_index")
                m,h = males[pair[0]][row[mi]],holes[pair[1]][row[hi]]
                w = pin_witness(m,h) if family=="pin" else axle_witness(m,h)
                require(w is not None and digest(w)==digest({k:row[k] for k in w}),"witness replay drift")
                replay_pair(family,m,h,w)
            require(len(seen)==count,"pair count drift")
            conditional = data.get("conditional_friction_pairs",[])
            for row in conditional:
                m = data["friction_pins"][row["pin"]][row["pin_half_index"]]
                h = holes[row["hole"]][row["hole_end_index"]]
                require(nominal_seat("pin",m,h,Pose(),pose_of(row,"pin"),"male","hole") is None,"conditional friction admitted")
            result["families"][family] = {"source_record_sha256":pin,"male_ids":len(males),"female_ids":len(holes),"pair_witnesses":count,"proper_world_poses":24*count,"negative_pose_occupancy_self_checks":7*count,"reverse_opening_identity_checks":count,"conditional_friction_rejected":len(conditional)}
    return result


def selftest():
    # Small deterministic unit tests; full archive replay is an explicit action.
    require(len(set(rotations()))==24,"cardinal frame count")
    m = {"center":(0,0,0),"outward":(0,1,0),"length":40,"straight_length_ldu":35}
    h = {"opening":(0,-10,0),"insertion_axis":(0,1,0),"length":20,"wrong_roll_45_core_obstruction":True}
    replay_pair("axle",m,h,axle_witness(m,h))
    require(nominal_seat("axle",dict(m,straight_length_ldu=10),h,Pose(),Pose(),"m","h") is None,"short engagement admitted")
    m = {"anchor":(0,0,0),"outward":(0,1,0),"bands":{"collar":{"max_radius":8},"shaft":{"max_radius":6},"lip":{"max_radius":6.5}}}
    h = {"opening":(0,0,0),"insertion_axis":(0,1,0),"bands":{"collar":{"min_radius":8},"shaft":{"min_radius":6},"lip":{"min_radius":8}}}
    replay_pair("pin",m,h,pin_witness(m,h))
    require(nominal_seat("pin",dict(m,evidence_tier="elastic_fit_unverified"),h,Pose(),Pose(),"m","h") is None,"conditional admitted")
    a=seat_keys("pin",m,h,"m","h1")
    b=seat_keys("pin",dict(m,outward=(0,-1,0)),h,"m","h2")
    require(not a.intersection(b),"opposite pin halves share occupancy")
    print("DEV016D3A axial seat unit tests PASS")


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive",type=Path)
    parser.add_argument("--output",type=Path)
    args=parser.parse_args()
    selftest()
    if args.archive:
        summary=replay(args.archive)
        text=json.dumps(summary,sort_keys=True,indent=2)+"\n"
        if args.output: args.output.write_text(text)
        print(text,end="")
