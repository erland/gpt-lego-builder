# DEV-014E – manuell fysisk och Studio-acceptans

**Status: not_run**. Automatisk kontroll är separat från fysisk provbyggnation och faktisk Studio-import. Använd de sex positiva LDraw-filerna i CI:s `dev-014e-reference-evidence`-artefakt från official_release-körningen. Negativa JSON-modeller är testdata och får inte byggas/exporteras som verifierade modeller.

| Referens | Delar (design-ID) | Manuell byggordning | Fysisk | Studio |
|---|---|---|---|---|
| single | 1×3001 | En ensam kloss | not_run | not_run |
| tower | 3×3001 | Röd nederst, blå i mitten, gul överst | not_run | not_run |
| offset | 3001 + 3003 | Blå 2×2 på högra halvan av röd 2×4 | not_run | not_run |
| yaw-cross | 2×3001 | Röd nederst, blå centrerad 90° vriden ovanpå | not_run | not_run |
| plate-bridge | 2×3003 + 3020 | Röd 2×2, gul 2×4-platta över halva klossen, blå 2×2 under ledig halva | not_run | not_run |
| reused-module | 4×3003 | Bygg två tvåklossmoduler, röd och blå; montera blå ovanpå röd | not_run | not_run |

## Operatörsprotokoll

1. Anteckna CI-run, artefaktens SHA-256, referensfilens SHA-256 och Studio-version.
2. Öppna varje positiv LDR/MPD i BrickLink Studio; jämför fysisk BOM inklusive färgarv, orientering och relativa placeringar med cases.json. Kontrollera byggstegen i Instruction Maker när sekvens finns. Notera varningar, eventuella kollisioner och avvikelser; ingen sekvens på single.
3. Bygg varje positiv modell med verkliga delar enligt tabellen, utan extra stöd eller odeklarerade delar. Kontrollera att delarna faktiskt fäster vid avsedda kopplingar och att varje angivet steg kan utföras. Enstaka del är trivial kontroll. Om annan färg används, anteckna det; exakt färg/BOM verifieras separat i Studio.
4. Rapportera per modell och per kontroll pass/fail/not_run, datum, operatör, faktiskt använda delar och eventuella avvikelser. Bifoga foto/skärmbild om möjligt. Vid fail: skapa ett nytt regressionstest och korrigera innan fysisk acceptans påstås.

Ingen av dessa kontroller utförd av CI. Inga påståenden om generell hållfasthet, clutch, monteringsåtkomst eller full kollisionsfrihet.

## DEV-014F3 – pilotplattor (not_run)

- pilot-plate-stack: provbygg sju plattor i ordningen i JSON/LDR, inklusive 90° vridning av 3034 och 10 LDU x-förskjutning av 3021. Bekräfta faktisk koppling vid varje lager.
- pilot-chassis: provbygg vänster 2×6, 4×4-brygga, höger 2×6 under bryggan. Kontrollera korrekt nominell passning och separat stabilitet; inga hjul i modellen.
- Öppna de faktiska LDR-filerna i Studio och verifiera placering, BOM och STEP. Negativa referenser ska nekas export, inte framställas som byggbara.
- Status: fysisk byggnation not_run; Studio not_run.

## DEV-014F4 – racer (not_run)

- pilot-racer: 9 LDraw-instanser, 13 separata fysiska bitar (4 rim 4624 + 4 tyre 3641, 2 holder 4600, 3034, 3022, 3003). Tappen ingår i hållaren. Kontrollera båda hjul per hållare, orientering, fri rotation, markfrigång och hållfasthet. Kontrollera Studio, sju byggsteg, BOM. Ingen fysisk/Studio-acceptans utförd.
