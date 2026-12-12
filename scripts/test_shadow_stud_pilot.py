"""Exercise reused matcher offline without downloaded data."""
from copy import deepcopy
from connection_profiles import PROFILES,LEGACY_PROFILES,BASE_PROFILES,Profile,Pose,place
from shadow_stud_pilot import PILOT_DIMENSIONS,candidate_profiles,exercise
from audit_shadow_sources import PIN,CATALOG_PIN

def main():
    data={"shadow_commit":PIN,"catalog_fingerprint":CATALOG_PIN,"parts":{}}
    for ident,(x,z,h) in PILOT_DIMENSIONS.items():
        p=Profile(ident,x,z,h,"synthetic test","")
        rows=[]
        for gender,points in (("M",p.top_centres),("F",p.seating_centres)):
            rows.extend({"gender":gender,"sections":[["R",6,4]],"caps":"one","center":False,
                         "slide":False,"group":"","rotation":[1,0,0,0,1,0,0,0,1],"position":list(pt)}
                        for pt in points)
        data["parts"][ident]={"status":"candidate","issues":[],"connectors":rows}
    profiles=candidate_profiles(data)
    assert len(profiles)==10 and len(BASE_PROFILES)==3 and len(LEGACY_PROFILES)==10 and len(PROFILES)==24
    assert exercise(profiles)==438
    for change in ("missing","partial","bad_length","wrong_source"):
        bad=deepcopy(data)
        p=bad["parts"]["3021.dat"]
        if change=="missing": p["connectors"].pop()
        elif change=="partial": p["status"]="partial"
        elif change=="bad_length": p["connectors"][0]["sections"][0][2]=2
        else: bad["shadow_commit"]="wrong"
        try: candidate_profiles(bad)
        except ValueError: pass
        else: raise AssertionError(change)
    assert place("3021.dat",Pose(),profiles=BASE_PROFILES) is None
    assert place("3021.dat",Pose()) is not None
    print("DEV-014F2 synthetic match/collision regressions: PASS")
if __name__=="__main__": main()
