"""Independent literal oracles for the DEV-014A pure primitives."""
from connection_profiles import *

def main():
    a=place("3001.dat",Pose())
    assert a.body_min==(-40,0,-20) and a.body_max==(40,24,20)
    assert a.top==((-30,0,-10),(-30,0,10),(-10,0,-10),(-10,0,10),
                   (10,0,-10),(10,0,10),(30,0,-10),(30,0,10))
    assert a.underside==tuple((x,24,z) for x,_,z in a.top)
    b=place("3001.dat",Pose((100,-24,200),YAWS[1]))
    assert b.body_min==(80,-24,160) and b.body_max==(120,0,240)
    assert b.top==((90,-24,170),(90,-24,190),(90,-24,210),(90,-24,230),
                   (110,-24,170),(110,-24,190),(110,-24,210),(110,-24,230))
    assert place("3003.dat",Pose()).body_max==(20,24,20)
    assert place("3020.dat",Pose()).body_max==(40,8,20)
    for yaw in YAWS:
        assert len(place("3001.dat",Pose(rotation=yaw)).top)==8
    child=Pose((20,-24,0),YAWS[1])
    parent=Pose((100,8,50),YAWS[1])
    composed=parent.compose(child)
    assert composed.position==(100,-16,30) and composed.rotation==YAWS[2]
    assert composed.point((10,0,20))==(90,-16,10)
    def pair(part,pos,rotation=IDENTITY):
        return match_pair(a,place(part,Pose(pos,rotation)))
    hit=pair("3003.dat",(20,-24,0))
    assert hit==Match("matched",((10,0,-10),(10,0,10),(30,0,-10),(30,0,10)),0)
    assert match_pair(place("3003.dat",Pose((20,-24,0))),a)==Match("matched",hit.centres,1)
    assert len(pair("3020.dat",(0,-8,0)).centres)==8
    assert len(pair("3001.dat",(0,-24,0),YAWS[1]).centres)==4
    assert len(pair("3003.dat",(40,-24,0)).centres)==2  # one stud column overhang
    for pos in ((0,-32,0),(0,0,0),(60,0,0),(60,-24,0),(0,-23,0),(0,24,100),(0,-24.00001,0)):
        assert pair("3003.dat",pos).status=="no_standard_match",pos
    assert pair("3003.dat",(20,-24-0.0000005,0)).status=="matched"
    assert pair("3003.dat",(10,-24,0)).status=="unsupported"
    assert pair("3003.dat",(20,-24,10)).status=="unsupported"
    assert pair("3004.dat",(0,-24,0)).status=="unsupported"  # not inferred by name
    assert pair("3003p01.dat",(0,-24,0)).status=="unsupported"
    assert pair("3003.dat",(0,-24,0),(1,0,0,0,0,-1,0,1,0)).status=="unsupported"
    for p,r in (((float("nan"),0,0),IDENTITY),((0,0,0),(2,0,0,0,1,0,0,0,1)),
                ((0,0,0),(-1,0,0,0,1,0,0,0,1)),((True,0,0),IDENTITY)):
        try: Pose(p,r)
        except ValueError: pass
        else: raise AssertionError("Invalid pose accepted")
    smoke_check()
    print("DEV-014A: PASS (literal axes, yaw, composition, seat height, overhang, tolerance, unknowns)")

if __name__=="__main__":
    main()
