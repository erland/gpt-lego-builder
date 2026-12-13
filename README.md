# LEGO Modellbyggaren

Omvandlar textbeskrivningar till katalogverifierade, statiskt validerade LDraw-modeller (.ldr/.mpd) för BrickLink Studio.

## Aktuellt läge
Källversion **1.0.0-rc.2** (historisk RC). Migration till GPT Byggaren **1.6.33** är lokalt slutgranskad; historiska kvalitetsavvikelser kvarstår. Fem distributionsmål: ChatGPT Chat, OpenAI Plugin, Claude Projects, Claude Skills och OpenCode. Custom GPT är historisk. Offlinekörning verifierad med fixture; full hostparitet, officiell katalog och manuell verifiering återstår. Se `STATUS.md` och `migration-status-1.6.33.yaml`.

## Kanoniska källor
- `canonical/core.md` och `canonical/skills/lego-model-building/behavior.md` – beteende.
- `gpt-project.yaml` – resurser, verktyg och distributionsmål.
- `catalog/catalog.json`, `schemas/` och `scripts/` – delkatalog, modeller och blockerande validatorer.
- `docs/migration-1.6.33/plan.md` – migrationsplan.

Slutexport ska alltid gå genom `scripts/export_validated_model.py`. Fixture tillåts bara i testläge. Ingen fysisk byggbarhet garanteras. Manuell Studio-verifiering rapporteras som varning vid release; den är inte en blockerande paketeringskontroll.

## Bygg och test
Installera beroenden med `pip install -r scripts/requirements.txt` och kör `python scripts/check_migration_build.py --version 1.1.0-rc.1`. Originalmotorn verifieras mot versionslåsta SHA-256; resursspeglingen förbereds automatiskt. Se `docs/ci-and-release.md` och `docs/runtime-parity-and-hygiene.md`. Lokalt fixture-bygge är inte en publicerad release.

## Runtime-Engine
Separat LEGO Engine ZIP byggs tillsammans med projekt och fem runtimepaket. Före modellarbete krävs godkänd Engine-preflight. Använd exakt matchande releaseversion och verifierad checksumma; bifoga ZIP om lokala körresurser inte är åtkomliga. Se `docs/runtime-engine-contract.md`. DEV-04 CI och faktisk ChatGPT-acceptans återstår.

## Valfri LEGO Renderer-integration (DEV-013A)
MCP v2 efter validerad lokal export: ladda upp en modell eller ny immutable version, verifiera exakt original och hämta resultat efter separat godkänd renderingskostnad. Utan Renderer fortsätter kärnflödet oförändrat. [Integrationskontrakt](docs/renderer-integration.md). DEV-013A tekniskt verifierad i PR #11 (CI 48136574850); faktisk hostacceptans återstår i DEV-013C. Ingen ny release. Nästa: DEV-013B, validerad byggsekvens och STEP-export.

## Byggsekvens (DEV-013B1)
Valfritt strukturerat build_steps per delmodell med blockerande kontroll av exakt lokal instanstäckning. Tekniskt COMPLETE i PR #12 (CI 48138966636). DEV-013B2 tekniskt COMPLETE i PR #13 (CI 48140957220): MPD/LDR STEP-export med bevarad sekvenslös export och godkänt test mot faktisk versionslåst Renderer-parser. Liveacceptans kvar i DEV-013C. Se [intern modell](docs/internal-model.md) och [integrationskontrakt](docs/renderer-integration.md).

## DEV-014 – Fysisk sammanfogning
Modellbyggaren ska kontrollera verkliga kopplingar, inte enbart delnummer, koordinater och formell STEP-täckning. [Plan och acceptanskriterier](docs/dev-014-buildability-validation.md): evidensbundna profiler, expanderad kopplingsgraf, sekvenskontroll, blockerande export/reparation och fem runtimepaket + Engine. Historisk plan; A–D är genomförda och E:s offlineacceptans verifierad. Fysisk partial blockerar verifierad export. Separata Studio-/livegrindar kvar.

DEV-014A COMPLETE offline: [kopplingsprofiler för tre standarddelar](docs/dev-014a-connection-profiles.md), CI 48590194741 PASS med faktisk officiell 2026-11-geometrievidens och fem runtimepaket + Engine. Separat ren matchningskärna, ännu inte inkopplad i exportvalideringen. Nästa DEV-014B efter merge av PR #16 och gröna senaste checks.

DEV-014B COMPLETE offline: [fysisk kopplingsgraf](docs/dev-014b-connectivity-graph.md), CI 48595060054 PASS. Separat diagnostik av standardkopplingar, komponenter och nominella kroppskollisioner över delmodellgränser; okänt/partial skiljs från fail. Fem runtimepaket + Engine verifierade. Ännu ingen blockerande exportvalidering. Nästa DEV-014C efter merge PR #17 och gröna checks.

DEV-014C COMPLETE offline: [byggsekvensens sammanfogning](docs/dev-014c-sequence-connectivity.md), CI 48599389774 PASS. Lokala STEP-slutlägen och montage kontrolleras deterministiskt; fem runtimepaket + Engine verifierade. Ännu ingen blockerande exportvalidering. Nästa DEV-014D efter merge PR #18 och gröna checks.


DEV-014E tekniskt COMPLETE offline i PR #20: official CI 48623469264 PASS, push CI 48623453626 PASS. 14/14 referenser i sju faktiska ZIP (448 CLI-anrop); oberoende lokal omkörning 448/448 PASS och 247 evidensfiler byte-identiska. Samtliga 13 runtime-moduler oförändrade från DEV-014D. Fysisk provbyggnation/Studio not_run; samlad manuell acceptans återstår. Ingen runtime-/release-/Renderer-ändring. DEV-014F/G fortsatt deferred, separat ägarbeslut. Se [DEV-014E](docs/dev-014e-reference-acceptance.md).

DEV-014D COMPLETE offline: [blockerande leveransgate](docs/dev-014d-delivery-gate.md), CI 48619555501 PASS. Fysisk partial blockerar leverans, och Renderer-handoff återvaliderar internmodellen och jämför exakta exporterade bytes. Tre verifierade standardprofiler; ingen full fysisk garanti.


DEV-014F0 förstudie COMPLETE i PR #21: official CI 48626019613 PASS, push CI 48626007698 PASS, separat källaudit 48626019699 PASS. 3 310 direkta katalogmatchningar och 19 190 rått nåbara kandidater av 25 235 officiella del-ID; inte verifierad fysisk täckning. Tre produktionsprofiler oförändrade. Historisk förstudie; tidigare F1–F6-plan ersatt av förenklad experimentplan nedan. DEV-014E fysisk/Studio not_run kvar, G deferred. Se [DEV-014F0](docs/dev-014f-shadow-study.md).


Ägarbeslut 2026-12-10: förenklad experimentell DEV-014F-plan ersätter F1–F6 med F1 (läsare/arv), F2 (studmatchning), F3 (integration/paket) och F4 (hjul/övriga kopplingar). Ingen separat datarelease, avancerad licenshantering eller förvaltning. Pinned upstream och CC BY-SA-attribution bevaras. F1 COMPLETE som avgränsat läsexperiment i PR #21: 18 ID, 313 cylinderkandidater, 12 candidate/6 partial, oberoende treprofil-orakel PASS, två byte-identiska körningar; official CI 48632438018, push 48632419090 och källaudit 48632438066 PASS. Tre produktionsprofiler oförändrade. Nästa F2 efter merge. Se [DEV-014F](docs/dev-014f-shadow-study.md).


DEV-014F2 COMPLETE (experiment): sju nya plattor, totalt tio testade standardstudsprofiler. Faktisk pinned Shadow/LDraw-evidens och 438 graph-fall PASS; 110 studs/60 undersidesrör verifierade. Official CI 48634426184, push 48634416484 och källaudit 48634426060 PASS. Befintliga tre produktionsprofiler och leveransgate oförändrade. Nästa F3: integrera och paketera enkel data/attribution, full regression. Fysisk/Studio-acceptans fortsatt not_run.


DEV-014F3 COMPLETE offline: tio ordinarie nominella standardstudsprofiler, liten JSON med sju nya plattor, originallicens och attribution. Official CI 48641895489 PASS, push 48641861511 PASS, pinned-source 48641895565 PASS. 21/21 referenser per paket (679 CLI-anrop i sju ZIP), oberoende lokal omkörning 679/679 och 359 evidensfiler byte-identiska. Två nya LDR-exporter med exakt BOM/STEP, fem negativa fall blockeras inklusive stale export/handoff. Fysisk/Studio not_run; inga ändringar i Renderer, release eller distributionsmotorpin. Nästa F4: verifierad hjul-/axel-/hållarkombination efter merge.


DEV-014F4 COMPLETE offline (avgränsad hjulpilot); förenklad F0–F4-plan slutförd tekniskt. Tio studprofiler + 4600/4624c01, exakt fyra hjulkanter i racer, 9 LDraw-instanser/13 lösa delar, sju byggsteg. Faktisk källaudit 48648029198, official CI 48648029096, push 48648018231 PASS. 28/28 referenser i sju ZIP, 917 CLI-anrop; lokal omkörning 917/917, 464 byte-identiska evidensfiler. Fysisk/Studio/rullning not_run. Nästa: fysisk provbyggnation och Studio-acceptans för racer och DEV-014E, G deferred.


DEV-015 – [Adaptiva byggsteg](docs/dev-015-adaptive-build-steps.md): ägarbeslut om Nybörjare/Standard/Erfaren (default)/Expert. DEV-015A COMPLETE offline: official CI 48731310246 och push CI 48731304309 PASS, sju faktiska ZIP verifierade, fem runtimepaket med exakt profilpolicy, 28/28 referenser per mål (917 CLI-anrop), 463 tidigare evidensfiler byteidentiska. Nästa DEV-015B efter merge PR #25 och gröna checks. DEV-015B deterministisk konservativ sammanslagning, DEV-015C faktisk modell-/PDF-acceptans planerade. Befintliga format, fysiska gates, delantal och Renderer oförändrade; tidigare fysisk/Studio-acceptans kvarstår.


DEV-015B COMPLETE offline: official CI 48733234822 och push CI 48733225795 PASS, sju faktiska ZIP med identisk helper, 28/28 tidigare referenser per paket (917 CLI-anrop), 49/49 oberoende racer-CLI-prov med identisk modell/export/handoff (7→6 steg), separat profilprov 7→4/3/2/2 steg, säker export PASS. Nästa DEV-015C efter merge PR #26 och gröna checks. Se [DEV-015](docs/dev-015-adaptive-build-steps.md). DEV-015C kvarstår; ingen release, Renderer-ändring eller Modal.


DEV-015C och DEV-015 A–C COMPLETE offline: official CI 48787170969 (validate + adaptive-pdf) och push 48787162273 PASS, sju faktiska ZIP, 140/140 profil-/modellfall (672 nya CLI-anrop), 917 tidigare CLI-prov, 463 byteidentiska referensfiler. Racer 7→6, större modeller 57→8 och 61→19 expanderade steg, sex faktiska PDF:er 108 sidor (104 unika visuellt granskade), 281 bildplaceringar inom sidor. Ägare mergar PR #27 efter gröna checks; release/liveacceptans separat. Fysisk/Studio/värdföljsamhet not_run. Se [DEV-015](docs/dev-015-adaptive-build-steps.md). Ingen release, Renderer-ändring eller Modal.

## DEV-016 – Brett stöd för LEGO-sortimentet (reviderad plan)
Ägarförtydligande 2026-12-11: stöd för de flesta LEGO-delar, 60312 endast regression. [DEV-016](docs/dev-016-practical-connection-coverage.md) planerar A katalogövergripande baseline och återanvändningsbeslut, B studfamiljer i batch, C generella mekaniska kopplingar, D produktionsintegration/gapstängning, E bred acceptans och distribution. Föreslagna produktmål: minst 80 % verifierat användbara normaliserade deltyper och minst 95 % instansviktad användbarhet i fryst representativ setkorg; 100 % katalogklassificering, inte påstådd verifiering. Mätbarhet och genomförbarhet fastställs i A; inget tyst sänkt mål. Nästa DEV-016A. Ingen produktionskod, exportgate, version, Renderer eller Modal ändras. Plan-CI återstår; tidigare manuella grindar bevaras.

Ägarbeslut 2026-12-11: GPL-3.0 är accepterat för DEV-016; pyldraw3 får väljas som beroende om tekniskt bäst. Ingen separat licensutredning eller ny godkännandegate. Behåll källnotiser/licenser och versionspin; ägaren hanterar övriga distributionsvillkor före distribution. Valet verifieras tekniskt i DEV-016A; ingen dependency införd ännu.

DEV-016A påbörjad efter merge PR #28: [katalogbaseline och jämförelse](docs/dev-016a-catalog-baseline.md). Hela officiella katalogen klassificeras konservativt, pyldraw3 1.8.0 fixerad commit provas i research-CI; tio preliminära set, omappade delar och spares särredovisas. Normaliserad fysisk nämnare, mapping, viktad verifiering, faktisk CI och återanvändningsbeslut återstår. Ingen produktionsändring. Detta var startstatus; se slutstatus nedan.

**DEV-016A COMPLETE (offline), 2026-12-11.** Slutverifierad commit `22d10ec4ec4b8f4ad821b393ebf79da461688ddc`; [research](https://github.com/erland/gpt-lego-builder/actions/runs/48850455857) och [CI](https://github.com/erland/gpt-lego-builder/actions/runs/48850455807) PASS. Fryst mätproxy, inventeringssnapshot och partitioner reproducerade; 25235 rå-ID, 9190 normaliserade single-part-kandidater, 370/11899 verifierade plain-designenheter (3,1095 %). [Mätresultat, begränsningar och teknikbeslut](docs/dev-016a-catalog-baseline.md). Välj pinnad pyldraw3 som build-time kandidatgenerator, behåll oberoende runtime-kollisions-/sekvensgrindar. 28/28 referensfall och 20/20 adaptiva fall i project-ZIP PASS, sju distributionspaket kontrollerade enligt förenklad CI. 80/95-målen kvarstår; ingen ny produktionsprofil, release eller fysisk/Studio-acceptans; full manuell matris/PDF och releaseflöde ej provkörda. Nästa DEV-016B i ny PR efter merge av #29. Avslutscommit endast dokumentation/status.

DEV-016B påbörjad efter merge av PR #29: [batchkompilator och första studfamiljen](docs/dev-016b-stud-compiler.md). B1 återanvänder pinnad pyldraw3 och hela katalogens normalisering, verifierar en strikt rektangulär familj med oberoende Shadow-/geometri-/graforakel. 11477/15068 i extraction-regression, ej produktionsgodkända. Ny ändringsstyrd CI; faktisk resultatgranskning och B2 bredare studfamiljer återstår. Ingen produktionsändring/release.

DEV-016B B1 verified offline: CI 48852631320 and compiler 48852631236 PASS; 9190 physical roots, 20 experimental rectangles (12 new), 140 graph tests. B2A in progress in PR #30: generalized bottom-face candidate evidence for tiles/curved slopes incl 11477/15068, independent Shadow/geometry and nominal lower-support positive/negative witnesses. No production activation; full catalogue replay and broader families remain. See [DEV-016B](docs/dev-016b-stud-compiler.md).

DEV-016B B2A verifierad: CI 48855724908 och compiler 48855724750 PASS; 14 av 32 del-ID, 952 nominella monteringsfall inklusive nedersta planet 11477/15068. B2B påbörjad i PR #30 med sex orienterade yttre face frames, male/receiver och konservativ oberoende ytgeometri; faktisk CI och helkatalogreplay kvarstår. Ingen produktionsaktivering. Se [DEV-016B](docs/dev-016b-stud-compiler.md).

DEV-016B B2B CI 48856620229/48856620260 PASS, men låg yield (9/85, 0 male). B2C korrigerar pyldraw3 primitive/authored-axelkonventioner med oberoende rigid stud.dat-traversering och samma geometri-/montagekontroller, breddar urval till Brick/Plate/Tile/Slope Brick/Bracket. Svagare receiver-evidens vid legacy parser-unresolved särredovisas, aldrig produktionsgodkänd. Faktisk B2C CI och helkatalogreplay återstår. Se [DEV-016B](docs/dev-016b-stud-compiler.md).

**DEV-016B COMPLETE (offline), 2026-12-11.** [Full katalogresearch](https://github.com/erland/gpt-lego-builder/actions/runs/48862591784) och [ordinarie CI](https://github.com/erland/gpt-lego-builder/actions/runs/48862591802) PASS på c91accb2. 4570 studkandidater, 2706 experimentella witness-ID (2336 oberoende, 370 svagare-only), 143 sidostud-ID, 438872 nominella monteringsfall. Fryst korg 4402/11899 strict exact-ID potential (37,0 %), inte produktionscoverage. B1/B2A replay och probe/full record equality PASS; hela oriented second sweep not_run. 9 avvisade evidensfel; målen 80/95 oförändrade och återstående gap till D/E. Ingen produktionsaktivering, fysisk acceptans eller release. Full research återställd till manuell körning; fokuserad PR-CI kvar. Nästa: DEV-016C efter merge av #30. Se [slutverifiering](docs/dev-016b-stud-compiler.md).

**DEV-016C COMPLETE (offline), 2026-12-12.** [Full katalogresearch](https://github.com/erland/gpt-lego-builder/actions/runs/48938934771) och [ordinarie CI](https://github.com/erland/gpt-lego-builder/actions/runs/48938934770) PASS på e910f7cc. 9190 roots +2 referenser, 403 mekaniska nominal-ID, 1887 nominella par, 474 conditional friction, 1807 hinge candidates (0 strict hinge pairs). B+C union 2693 raw-ID/2691 roots (29,3 %), 6596/11899 exact-ID opportunity (55,4 %), 7850/11899 inklusive svagare kandidater. Alla sex focused hashes och tidigare pair records bevarade. 2 family evidence errors fail closed. Full study åter manual-only. Ingen produktionsaktivering; elastic fit, clip retention, tyre fit, hinge collision/detents och större gap till D/E. 80/95 målen ej uppnådda eller sänkta. Nästa DEV-016D efter merge av #31. Se [slutverifiering](docs/dev-016c-mechanical-families.md).

DEV-016D påbörjad efter merge av #31: D1A aktiverar avgränsat 12 nya digest-bundna B1-rectangles i befintlig validator, expected 22 rectangles +2 fixed wheel-kit ID. Actual geometry, gate, sequence/export och fem runtime-ZIP + Engine CI kvarstår. Ingen annan B/C-kandidat aktiverad. Se [DEV-016D](docs/dev-016d-production-integration.md).

DEV-016D1R verifierad: automatgenererat kompakt scoped runtime-index valt efter faktisk 122-ID jämförelse, pyldraw3 build-time. D2A påbörjad: generera hela katalogens upright receiver evidence på alla nivåer, prova befintlig grafvalidator, kandidater ej aktiverade ännu. Ingen manuell per-del allowlist. Se [DEV-016D](docs/dev-016d-production-integration.md).

**DEV-016D2A / D2B1 / D2B2 COMPLETE (development branch), 2026-12-13.** D2B2 activates 1869 source-bound stud supplier profiles (1563 new exact IDs, 306 upgrades); 2269 active exact IDs total, previously 706. Approved archived replay: 7764 pair checks, 62 multiface cases, 710 previous receiver planes and 16 multilevel cases retained. [Ordinary CI](https://github.com/erland/gpt-lego-builder/actions/runs/49037773018) and [focused source CI](https://github.com/erland/gpt-lego-builder/actions/runs/49037772999) PASS on 1165b59; 49/49 targeted model cases, 98 actual validate/export calls across seven actual CI ZIPs. Fixed wheel scope preserved. Temporary transfer removed, full sweeps manual-only. No physical acceptance or release; DEV-016D remains in progress for remaining stud/mechanical gaps and measured coverage (80/95 targets unchanged). See [DEV-016D verification](docs/dev-016d-production-integration.md).

**DEV-016D3A/D3B COMPLETE (offline), D3C COMPLETE (development branch), 2026-12-13.** D3B final source acceptance 301 exact IDs, 1783 nominal proofs, 1329 admitted pairs, 450 simultaneous positives and 900 negatives. D3C digest-bound mechanical index 1779 exact nominal poses/288 IDs (264 new, 24 existing upgrades), verified union 2533. [Ordinary CI](https://github.com/erland/gpt-lego-builder/actions/runs/49084247619) and [focused stud source CI](https://github.com/erland/gpt-lego-builder/actions/runs/49084247649) PASS on b9c851c. All seven actual CI ZIPs pass targeted mechanical acceptance (51/51 model cases, 102 CLI calls); 1779 default graph positives, 3558 negatives, 710 prior receiver planes and 28/28 project references PASS. Shared graph/sequence/export; no new runtime dependency or temporary CI permissions. Full historical all-target matrix and physical/Studio acceptance not run; no friction/slide/retention/full-solid claim or release. DEV-016D remains in progress for remaining family/geometry/variant gaps and measured usable coverage (80/95 unchanged). See [DEV-016D verification](docs/dev-016d-production-integration.md).
