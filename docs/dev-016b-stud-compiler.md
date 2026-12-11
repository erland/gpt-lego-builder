# DEV-016B – Generell kompilering av studbaserade LEGO-delar

Status: DEV-016B1 påbörjad från main 5a8d30c425360cac1993527216f97afee2be057c (PR #29 mergad). Ingen produktionsaktivering.

## Avgränsning och verifiering

Återanvänd pinnad pyldraw3 1.8.0 (b68587999163fa24d92a82cbcc9430ae004201f6) vid byggtid enligt A, med officiell LDraw- och Shadow-pin. Batchkompilatorn klassificerar varje rått modell-ID, extraherar metadata för fysiska normaliserade rot-ID och 11477/15068, särredovisar aliases/patterns utan att ärva godkännande, shortcuts/flex/dekor/third-party. Behåll features och typ/roll/position/axel/proveniens som kandidater; oklara metadata och geometri uttryckligen partial/error. Index endast experimentellt.

För första verifierade familjen krävs enkel rektangulär brick/plate, faktisk nominell box, pyldraw3-studprimitiver och authored stud/receptacle, oberoende exakt Shadow-cylindergrid, officiella geometrifiler/rim/tubes/protrusion verifierade med tidigare check(), sju positiva/negativa grafprov per profil (inklusive yaw, halvstud, glapp, penetration, sidkontakt, unsupported orientation). Inga part-ID-allowlists för denna familj. Kandidater utanför scope (tiles/slopes/SNOT/round/modified) blir inte godkända på grundval av namn, box eller kontaktmetadata ensamt. 11477/15068 måste extraheras, men får inte räknas som verifierade förrän separat geometriregel finns. Wheel/Technic etc C.

Ny ändringsstyrd workflow DEV-016B stud compiler återanvänder källa/pin och hämtar faktisk data; ingen full PDF/acceptansmatris. Snabba syntetiska B1-regressioner i ordinarie CI, inga pyldraw3/NumPy runtime dependencies. Rapportera hela råpartitionen, experimentella verifierade ID, per kategori, rejected reasons, fryst korgs exact-ID kandidatpotential (inte verifierad mapping), indexhash/byte, tid/RSS. Inga nya profiler i produktion. För full B krävs faktisk CI, granskning av täckning och resultat, deterministisk repeat av index, generella verifierade regler för fler studfamiljer (särskilt slope/tiles/SNOT), och positiva/negativa representanter. Ingen målsänkning, ingen release/Renderer/Modal. 

Källor: LDraw official library; LDCad Shadow Library (CC BY-SA 4.0, pinned 9b1131fb1991f8c0bfc072325e4e12f6271aba35); pyldraw3 GPL-3.0-or-later, owner approval A. Generated research evidence only, retain upstream attribution; no copied full mesh or runtime activation. 
