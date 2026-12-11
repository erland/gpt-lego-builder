# DEV-016C – Generella mekaniska kopplingsfamiljer

Status: C1 in_progress från mergad main 6e2a5ddfbd49ad832604f557eb421b742d282280 (PR #30). DEV-016B komplett som experimentell offline-kompilator; 2336 oberoende stud-witness ID, 4402/11899 exact-ID potential, inte verifierad produktionstäckning. 80/95-målen oförändrade.

## C1 – Hjulstift och mekanisk kandidatbild

Fryst 60312 inventering: 4 × 11208 rim, 4 × 11209 tyre, 1 × 65202 chassis. LDraw 11208 Shadow beskriver centered/slide R4 11 R5 3 R4 11, medan F4 4624 har one-ended R4 10 R5 2. Inte utbytbara med en enkel cylindermatch. Ingen cross-library mapping, tyre compatibility eller chassits pin-typ antas.

Återanvänd verifierad F4-geometri (verify_wheel_kit_sources.py) och pinnad pyldraw3. Skanna alla normaliserade fysiska rot-ID för direkt rigid wpin2.dat, inte en ID-lista. Välj dessutom wheel/rim/tyre/chassis-beskrivningar, exact-ID roots från hela frysta korgen och verkliga referenser. Extrahera pin/hole/axle/hole/bar/clip/hinge/rim/tyre-metadata, partial/error separat; ingen kompatibilitet från metadata ensamt. Katalogövergripande mekanisk extraktion för samtliga roots kvarstår, nuvarande census är fokuserad.

För C1:s avgränsade familj krävs actual source primitive wpin2 (proper ortogonal pose), authored standard R4/11 + flexibel R4.25/1, one cap, ej centered/slide/occupied, exakt position och normaliserad axel; faktisk F4 source proof. Separat oberoende body-mesh utan just den identifierade pin-referensen (read-only virtual archive view, original hash bevarad), kropp bakom sätesplanet. Rim måste ha exakt one-ended R4/10 + R5/2 authored och oberoende expanderade triangelytor: yttre envelope, öppning i främsta planet, nominella shaft/lip-clearance-snitt inklusive F4:s radietoleranser. Positivt seat och negativa gap, lateral offset, wrong axis, penetration och occupied. Endast avgränsade nominala rim/holder-witnesses; inte full solid collision, press-fit, friktion, hjulrullning, tyre-assembly eller sekvens. F4 4600/4624 ska reproducera ett oberoende witness; inget nytt del-ID godkänns i runtime. Skalad/speglad/nested wpin2, wpin, andra stift, centered bores och sammansatta fälg/däck förblir olösta. Rapporterar exakt ID-kandidatpotential per set, inte ny verified coverage.

Snabba syntetiska tester i ordinarie CI; ny ändringsstyrd research-workflow med källpinnar, faktiska F4 proof, katalogscan och fokuserad mekanisk census. Ingen upprepning av 47-minuters B-research. Faktisk CI, witness-granskning och reproducerbarhetskontroll krävs. 

## Nästa inom C

C2 – genomgående/centrerade hjulborrningar och hjulfästen (11208/11209/65202 som regression), fälg/däck och faktisk inventory-mapping när belagd. C3 – Technic pin/hole och cross-axle/hole; C4 – bar/clip, hinges och återstående frekventa mekaniska familjer utifrån uppmätt korg; avsluta C med bred kandidatgenomgång, positiva/negativa orakel, hash/replay och gapbedömning. Anpassa antal delsteg till faktisk evidens. D integrerar endast scoped verifierade kopplingar och kroppar, E faktisk export/holdout. Ingen release, Renderer/Modal, fysisk/Studio eller ändrad exportgate.

Källor: officiell LDraw, Shadow CC BY-SA 4.0 (9b1131fb1991f8c0bfc072325e4e12f6271aba35), pyldraw3 GPL-3.0-or-later (b68587999163fa24d92a82cbcc9430ae004201f6), godkänt teknikval A. Ingen ny runtime dependency.
