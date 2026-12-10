"""Literal F4 wheel/holder regressions using the same actual graph as delivery."""
from connection_profiles import Pose,YAWS,place,match_pair,HOLDER,WHEEL
from assembly_graph import PhysicalPart,analyze

def main():
    I,L,R=YAWS[0],YAWS[1],YAWS[3]
    holder=(HOLDER,(0,0,0),I)
    left=(WHEEL,(-30,5,0),L); right=(WHEEL,(30,5,0),R)
    def check(nodes,result,edges,components,code=None):
        p=[PhysicalPart((str(i),),kind,Pose(pos,rot)) for i,(kind,pos,rot) in enumerate(nodes)]
        g=analyze(p)
        assert g==analyze(p)
        assert (g["result"],len(g["edges"]),g["statistics"]["component_count"])==(result,edges,components),g
        if code: assert code in {f["code"] for f in g["findings"]},g
        return g
    for yaw in YAWS:
        parent=Pose((80,-16,40),yaw)
        p=[(kind,parent.compose(Pose(pos,rot))) for kind,pos,rot in (holder,left,right)]
        g=check([(kind,pose.position,pose.rotation) for kind,pose in p],"pass",2,1)
        assert all(e["type"]=="wheel_pin_seating" for e in g["edges"])
        assert {tuple(e["centres_ldu"][0]) for e in g["edges"]}=={parent.point((-22,5,0)),parent.point((22,5,0))}
    check([holder,(WHEEL,(50,5,0),R)],"fail",0,2,"BV101")
    check([holder,(WHEEL,(30,5,0),L)],"fail",0,2,"BV201")
    check([holder,(WHEEL,(30,6,0),R)],"fail",0,2,"BV201")
    check([holder,right,right],"fail",2,1,"BV201")
    check([holder,(WHEEL,(18,5,0),R)],"fail",0,2,"BV201")
    check([holder,("3003.dat",(40,0,0),I)],"fail",0,2,"BV201")
    check([holder,("4624.dat",(30,5,0),R)],"partial",0,2,"BV091")
    check([holder,(WHEEL,(30,5,0),(1,0,0,0,0,-1,0,1,0))],"partial",0,2,"BV091")
    print("DEV-014F4: 12 wheel-pin/clearance cases PASS")
if __name__=="__main__": main()
