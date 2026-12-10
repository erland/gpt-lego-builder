"""Small independent synthetic F1 regressions, no network or new packages."""
from pathlib import Path
from tempfile import TemporaryDirectory
import zipfile
from read_shadow_connectors import compile_candidates, parameters, grids, standard_points

def test():
    assert grids("C 2 C 2 20 20")==[(-10,0,-10),(-10,0,10),(10,0,-10),(10,0,10)]
    for bad in ("[id=a] [ID=b]","[missing]","[id=a] junk"):
        try: parameters(bad)
        except ValueError: pass
        else: raise AssertionError(bad)
    with TemporaryDirectory() as td:
        s,g=Path(td)/"s.zip",Path(td)/"g.zip"
        stud="0 !LDCAD SNAP_CYL [id=stud] [gender=M] [caps=one] [secs=R 6 4]"
        hole="0 !LDCAD SNAP_CYL [gender=F] [caps=one] [secs=R 6 20] [pos=0 24 0]"
        with zipfile.ZipFile(s,"w") as z:
            for path,data in {
                "p/stud.dat":stud,
                "parts/s/holes.dat":hole+" [grid=C 2 1 20 20]",
                "parts/a.dat":"0 !LDCAD SNAP_INCL [ref=s\\holes.dat] [pos=0 0 20] [ori=0 0 1 0 1 0 -1 0 0]",
                "parts/clear.dat":"0 !LDCAD SNAP_CLEAR [id=stud]\n"+hole,
                "parts/nested.dat":"0 !LDCAD SNAP_INCL [ref=a.dat]",
                "parts/unknown.dat":"0 !LDCAD SNAP_CYL [secs=R 6 4] [mystery=yes]",
                "parts/comment.dat":"0 //!LDCAD SNAP_CYL [secs=R 6 4]",
            }.items(): z.writestr("shadow/"+path,data+"\n")
        ref="1 16 20 0 0 0 0 1 0 1 0 -1 0 0 stud.dat\n"
        with zipfile.ZipFile(g,"w") as z:
            for path,data in {
                "p/stud.dat":"0 stud",
                "parts/a.dat":ref,
                "parts/clear.dat":ref,
                "parts/nested.dat":"0 nested",
                "parts/unknown.dat":"0 unknown",
                "parts/comment.dat":"0 comment",
                "parts/scale.dat":"1 16 0 0 0 2 0 0 0 1 0 0 0 2 stud.dat",
                "parts/cycle.dat":"1 16 0 0 0 1 0 0 0 1 0 0 0 1 cycle.dat",
            }.items(): z.writestr("ldraw/"+path,data+"\n")
        ids=("a","clear","nested","unknown","comment","scale","cycle","missing")
        data=compile_candidates(s,g,ids)
        assert data==compile_candidates(s,g,ids)
        p=data["parts"]
        assert standard_points(p["a.dat"],"M")=={(20,0,0)}
        assert standard_points(p["a.dat"],"F")=={(0,24,10),(0,24,30)}
        assert not standard_points(p["clear.dat"],"M") and standard_points(p["clear.dat"],"F")=={(0,24,0)}
        assert p["comment.dat"]["status"]=="no_data"
        for name in ("nested","unknown","scale","cycle","missing"):
            assert p[name+".dat"]["status"]=="partial" and not p[name+".dat"]["connectors"],p[name+".dat"]
    print("DEV-014F1 synthetic candidate reader: PASS")
if __name__=="__main__": test()
