# Status

Historisk källversion 1.0.0-rc.2. Lokal RC-byggidentitet **1.1.0-rc.1**. MIG-01–05 genomförda; MIG-06 lokalt slutgranskad men historiskt releasegodkännande inte uppnått (`release_ready: false`). Den historiska statusen blockerar inte längre paketering. Automatiska bygg- och domänkontroller är fortsatt blockerande.

11 domänkontroller, 8 evals, 76 offlinepaketkontroller med fixture och kanoniskt bygge/validering PASS. Model robustness FAIL MODEL-ROBUSTNESS-001. OpenCode native-adaptergap kvarstår. Hosttest, officiell katalog, GitHub Actions och manuell Studio GUI (releasevarning) återstår. Se `docs/migration-1.6.33/mig-06-verification.md`.

## Runtime-Engine DEV-01
Arkitektur och resursinventering dokumenterade i `docs/runtime-engine-contract.md`. Implementation, faktisk hostacceptans och paketering återstår. Nästa: DEV-02. Ingen ändring av aktiv runtime eller releaseversion.

## DEV-02 – implementation
Engine-konfiguration, betrodd bootstrap, självtest och paketregression finns. Den gemensamma byggkedjan verifierar nu sjunde ZIP-paketet. Engine testas isolerat med explicit fixture-läge i CI och officiell katalog vid release. CI-resultat, kataloglicens och faktisk hostacceptans återstår; DEV-02 markeras inte godkänt före verifiering. Bootstrap måste komma från betrodd källa, inte exekveras direkt ur okontrollerad ZIP. SHA-256 internt bevisar integritet, inte äkthet. Ingen version ändrad.

## DEV-03
DEV-02 CI PASS (46511069349). Obligatorisk tidig Engine-preflight och versionsbunden handoff införda i canonical core. Bootstrap deklareras som Skill-resurs. Projektionstest för fem distributionsmål ingår i CI; resultat och faktisk värdacceptans återstår. Nästa efter godkänd CI: DEV-04.

## DEV-04
DEV-03 verifierad i CI 46512361161. Release-registry omfattar nu separat Engine; officiell katalog testas på PR/manuell CI och release kräver explicit production Engine-verifiering före uppladdning. DEV-04 väntar på CI. Faktisk värdacceptans och kataloglicens återstår. Ingen releaseversion ändrad.

## DEV-013A – valfri Renderer-integration
Ägaren prioriterar förberedande builder-arbete. Runtime-Engine DEV-04: main CI 46512993694 PASS; publicerad v1.2.3 med Engine och fem runtimes observerad, hostacceptans fortfarande ej verifierad. Historiska MIG-06/Studio/OpenCode-varningar ej avskrivna. Ny canonical MCP v2-handoff, lokal byte/receipt-check och offlineprov i alla fem paket. Tekniskt COMPLETE i PR #11 på implementation 2ac2da696c79d2f5326ffdb23fd21a259bda5c5d (PR-CI 48136574850, branch-CI 48136557180), inte liveverifierad. DEV-013B byggsekvens/STEP, DEV-013C end-to-end/Studio återstår; se docs/renderer-integration.md.

## DEV-013B1 – intern byggsekvens
PR #11 mergad; main CI 48137884485 PASS. Ägaren godkände B1 i Modellbyggaren före B2. Optional build_steps, lokal instanstäckning, rapport och blockerande semantisk validering implementerade; temporär exportgrind tills B2. Tekniskt COMPLETE i PR #12 på verifierat implementationsträd 5159ed9b1c522411f3c1eca042f731dadbce6c38 (PR-CI 48138966636, branch-CI 48138927788). DEV-013A-evidens bevarad. Ingen release, Renderer-ändring eller Modal. Nästa efter verifierad B1: DEV-013B2.

## DEV-013B2 – STEP-export
PR #12 mergad; main CI 48140078144 PASS. Deterministisk STEP-export implementerad i Modellbyggaren, med bevarad legacy-export och blockerande validering. Verklig versionslåst Renderer-parser testas i full PR-CI; inga runtime-beroenden till Renderer. Tekniskt COMPLETE i PR #13 på verifierat implementationsträd 91c0d1e6c0a69b9c3b159b00af9c5634fbeda501 (PR-CI 48140957220, branch-CI 48140919463). Versionslåst faktisk Renderer-parser PASS med fixture-bibliotek. Ej liveverifierad. Nästa: DEV-013C. Ingen release, Renderer-ändring eller Modal.

## DEV-013C – teknisk liveacceptans
v1.3.0 installerad och faktisk Engine-export/Renderer MCP-kedja verifierad: 100 delar, 47 expanderade steg, två completed jobb och nedladdad 50-sidig A4-PDF med exakt hash, steg och BOM PASS. Se docs/dev-013c-live-acceptance.md. Full JSON och Studio kvar, därför inte komplett DEV-013C. Ingen ny release; PDF-presentation planeras separat i Renderer.

## DEV-014 – Buildability validation (plan)
Main d8eaeca839636e938ac47d4353ef0764c41d60a0 / CI 48235630481 PASS. Ägaren prioriterar faktisk sammanfogning. Nulägesinventering bekräftar att två separata torn i Studio-formatfixturen passerar befintlig statisk gate. [Design och steg A–G](docs/dev-014-buildability-validation.md) upprättade. Första leverans A–E; F/G uppskjutna. Ingen produktionskod eller exportpolicy ändrad. Nästa DEV-014A – evidensbundna kopplingsprofiler och matchning. GPT Byggaren 1.6.34 självtest PASS; projektets 1.6.33-pin bevarad. Plan-PR:s CI återstår. DEV-013C JSON/Studio och övriga tidigare release-/värdgrindar kvar.

## DEV-014A
Plan PR #15 mergad; main CI 48587756185 PASS. Tre explicita kopplingsprofiler och deterministiska transform-/matchningsprimitiver implementerade. Full CI och officiell geometrievidens krävs innan COMPLETE. Ingen produktionsvaliderings-/exportpolicyändring, ingen release eller Renderer-ändring.

DEV-014A COMPLETE i PR #16, verifierad implementation 0585a38e892679c49089a8f79b2d3f4cfc32e722, official PR-CI 48590194741 PASS. Faktisk officiell 2026-11-geometri för tre profiler och 15 pinnade DAT-hashar, samtliga fem runtimes och Engine-preflight/negativa tester PASS. Faktiska sju hämtade ZIP CRC/checksumma/profilparitet PASS; oberoende lokala primitivprov PASS; extra lokal full Engine-preflight timeout, motsvarande full CI PASS. Befintliga GP504/host/Studio-grindar kvar. Nästa DEV-014B efter merge PR #16 och gröna checks. Ingen release eller Renderer-ändring.

## DEV-014B
PR #16 mergad, main CI 48593102386 PASS. Ren expanderad kopplingsgraf och separat diagnostik implementerade; tre profiler, fasta budgeter, scope-bundna fel och partial. Faktiska gamla Studio-fixturen ingår som negativ fysisk regression. Full official CI, fem runtimepaket och Engine-verifiering återstår. Ingen exportpolicy-/Renderer-/releaseändring.

DEV-014B COMPLETE i PR #17, verifierad implementation 6466723aff627ff638a68d5d3f38f0a21da02b5a, official CI 48595060054 PASS. Sju faktiska paket CRC/hash/paritet PASS, lokal graph-regression och faktisk diagnostik i fem runtimes + Engine PASS. Legacy Studio-fixture FAIL BV101, fyra delar/två komponenter, befintlig statisk validering PASS. Gles 10000-delars regression 4999 kandidatpar. Ingen exportgate, Renderer eller release ändrad. Nästa C efter merge och gröna checks.

## DEV-014C
PR #17 mergad, main CI 48598354989 PASS. Lokala byggstegsdiagnostik och atomiska montage implementerade, separata gemensamma arbetsbudgeter. Inga exportpolicy-/Renderer-/releaseändringar. Official CI och faktiska distributionspaket återstår.

DEV-014C COMPLETE i PR #18, verifierad implementation 25fb0af19641f0d4c306c973cf1973fb34a916fa, official CI 48599389774 PASS. Sju faktiska paket CRC/hash/paritet PASS, lokal sekvensregression och 24 CLI-körprov i fem runtimes + Engine PASS. Sammanhängande slutmodell kan få BV302 vid felaktigt mellanliggande steg, korrigerad sekvens PASS. Ingen exportgate, Renderer eller release ändrad. Nästa D efter merge och gröna checks.

## DEV-014D – COMPLETE (offline)
DEV-014D COMPLETE offline i PR #19: blockerande fysisk leveransgate, korrigeringsloop och byte-exakt återvaliderad handoff. Official PR-CI 48619555501 PASS, push CI 48619548979 PASS. Sju faktiska ZIP, nio modulhashar, officiell geometrievidens och 150 oberoende CLI-entrypoint-prov i fem runtimepaket + Engine PASS; sju rapporter byte-identiska mellan alla sex. Nästa DEV-014E efter merge och gröna checks. Ingen release, Renderer-ändring eller Modal. Se docs/dev-014d-delivery-gate.md.


DEV-014E tekniskt COMPLETE offline i PR #20: official CI 48623469264 PASS, push CI 48623453626 PASS. 14/14 referenser i sju faktiska ZIP (448 CLI-anrop); oberoende lokal omkörning 448/448 PASS och 247 evidensfiler byte-identiska. Samtliga 13 runtime-moduler oförändrade från DEV-014D. Fysisk provbyggnation/Studio not_run; samlad manuell acceptans återstår. Ingen runtime-/release-/Renderer-ändring. DEV-014F/G fortsatt deferred, separat ägarbeslut. Se [DEV-014E](docs/dev-014e-reference-acceptance.md).


DEV-014F0 förstudie COMPLETE i PR #21: official CI 48626019613 PASS, push CI 48626007698 PASS, separat källaudit 48626019699 PASS. 3 310 direkta katalogmatchningar och 19 190 rått nåbara kandidater av 25 235 officiella del-ID; inte verifierad fysisk täckning. Tre produktionsprofiler oförändrade. Historisk förstudie; tidigare F1–F6-plan ersatt av förenklad experimentplan nedan. DEV-014E fysisk/Studio not_run kvar, G deferred. Se [DEV-014F0](docs/dev-014f-shadow-study.md).


Ägarbeslut 2026-12-10: förenklad experimentell DEV-014F-plan ersätter F1–F6 med F1 (läsare/arv), F2 (studmatchning), F3 (integration/paket) och F4 (hjul/övriga kopplingar). Ingen separat datarelease, avancerad licenshantering eller förvaltning. Pinned upstream och CC BY-SA-attribution bevaras. F1 COMPLETE som avgränsat läsexperiment i PR #21: 18 ID, 313 cylinderkandidater, 12 candidate/6 partial, oberoende treprofil-orakel PASS, två byte-identiska körningar; official CI 48632438018, push 48632419090 och källaudit 48632438066 PASS. Tre produktionsprofiler oförändrade. Nästa F2 efter merge. Se [DEV-014F](docs/dev-014f-shadow-study.md).

DEV-014F2 COMPLETE (experiment): sju nya plattor, totalt tio testade standardstudsprofiler. Faktisk pinned Shadow/LDraw-evidens och 438 graph-fall PASS; 110 studs/60 undersidesrör verifierade. Official CI 48634426184, push 48634416484 och källaudit 48634426060 PASS. Befintliga tre produktionsprofiler och leveransgate oförändrade. Nästa F3: integrera och paketera enkel data/attribution, full regression. Fysisk/Studio-acceptans fortsatt not_run. Se [DEV-014F](docs/dev-014f-shadow-study.md).

DEV-014F3 COMPLETE offline: tio ordinarie nominella standardstudsprofiler, liten JSON med sju nya plattor, originallicens och attribution. Official CI 48641895489 PASS, push 48641861511 PASS, pinned-source 48641895565 PASS. 21/21 referenser per paket (679 CLI-anrop i sju ZIP), oberoende lokal omkörning 679/679 och 359 evidensfiler byte-identiska. Två nya LDR-exporter med exakt BOM/STEP, fem negativa fall blockeras inklusive stale export/handoff. Fysisk/Studio not_run; inga ändringar i Renderer, release eller distributionsmotorpin. Nästa F4: verifierad hjul-/axel-/hållarkombination efter merge.

DEV-014F4 COMPLETE offline (avgränsad hjulpilot); förenklad F0–F4-plan slutförd tekniskt. Tio studprofiler + 4600/4624c01, exakt fyra hjulkanter i racer, 9 LDraw-instanser/13 lösa delar, sju byggsteg. Faktisk källaudit 48648029198, official CI 48648029096, push 48648018231 PASS. 28/28 referenser i sju ZIP, 917 CLI-anrop; lokal omkörning 917/917, 464 byte-identiska evidensfiler. Fysisk/Studio/rullning not_run. Nästa: fysisk provbyggnation och Studio-acceptans för racer och DEV-014E, G deferred.


DEV-015 – [Adaptiva byggsteg](docs/dev-015-adaptive-build-steps.md): ägarbeslut om Nybörjare/Standard/Erfaren (default)/Expert. DEV-015A COMPLETE offline: official CI 48731310246 och push CI 48731304309 PASS, sju faktiska ZIP verifierade, fem runtimepaket med exakt profilpolicy, 28/28 referenser per mål (917 CLI-anrop), 463 tidigare evidensfiler byteidentiska. Nästa DEV-015B efter merge PR #25 och gröna checks. DEV-015B deterministisk konservativ sammanslagning, DEV-015C faktisk modell-/PDF-acceptans planerade. Befintliga format, fysiska gates, delantal och Renderer oförändrade; tidigare fysisk/Studio-acceptans kvarstår.


DEV-015B COMPLETE offline: official CI 48733234822 och push CI 48733225795 PASS, sju faktiska ZIP med identisk helper, 28/28 tidigare referenser per paket (917 CLI-anrop), 49/49 oberoende racer-CLI-prov med identisk modell/export/handoff (7→6 steg), separat profilprov 7→4/3/2/2 steg, säker export PASS. Nästa DEV-015C efter merge PR #26 och gröna checks. Se [DEV-015](docs/dev-015-adaptive-build-steps.md). DEV-015C kvarstår; ingen release, Renderer-ändring eller Modal.


DEV-015C och DEV-015 A–C COMPLETE offline: official CI 48787170969 (validate + adaptive-pdf) och push 48787162273 PASS, sju faktiska ZIP, 140/140 profil-/modellfall (672 nya CLI-anrop), 917 tidigare CLI-prov, 463 byteidentiska referensfiler. Racer 7→6, större modeller 57→8 och 61→19 expanderade steg, sex faktiska PDF:er 108 sidor (104 unika visuellt granskade), 281 bildplaceringar inom sidor. Ägare mergar PR #27 efter gröna checks; release/liveacceptans separat. Fysisk/Studio/värdföljsamhet not_run. Se [DEV-015](docs/dev-015-adaptive-build-steps.md). Ingen release, Renderer-ändring eller Modal.

## DEV-016 – Brett stöd för LEGO-sortimentet (reviderad plan)
Ägarförtydligande 2026-12-11: stöd för de flesta LEGO-delar, 60312 endast regression. [DEV-016](docs/dev-016-practical-connection-coverage.md) planerar A katalogövergripande baseline och återanvändningsbeslut, B studfamiljer i batch, C generella mekaniska kopplingar, D produktionsintegration/gapstängning, E bred acceptans och distribution. Föreslagna produktmål: minst 80 % verifierat användbara normaliserade deltyper och minst 95 % instansviktad användbarhet i fryst representativ setkorg; 100 % katalogklassificering, inte påstådd verifiering. Mätbarhet och genomförbarhet fastställs i A; inget tyst sänkt mål. Nästa DEV-016A. Ingen produktionskod, exportgate, version, Renderer eller Modal ändras. Plan-CI återstår; tidigare manuella grindar bevaras.

Ägarbeslut 2026-12-11: GPL-3.0 är accepterat för DEV-016; pyldraw3 får väljas som beroende om tekniskt bäst. Ingen separat licensutredning eller ny godkännandegate. Behåll källnotiser/licenser och versionspin; ägaren hanterar övriga distributionsvillkor före distribution. Valet verifieras tekniskt i DEV-016A; ingen dependency införd ännu.

DEV-016A påbörjad efter merge PR #28: [katalogbaseline och jämförelse](docs/dev-016a-catalog-baseline.md). Hela officiella katalogen klassificeras konservativt, pyldraw3 1.8.0 fixerad commit provas i research-CI; tio preliminära set, omappade delar och spares särredovisas. Normaliserad fysisk nämnare, mapping, viktad verifiering, faktisk CI och återanvändningsbeslut återstår. Ingen produktionsändring. Detta var startstatus; se slutstatus nedan.

CI-förenkling i PR #29 på ägarens begäran: ordinarie CI vid PR/main-push/manuell start, concurrency, bibehållen automatisk modell-/export-/paketregression; PDF Acceptance separat manuell med samma CI och pinnade Renderer-kontroller. Research endast vid relevanta källändringar eller manuell start. Release oförändrad. CI-verifiering återstår; manuell PDF-körning not_run. DEV-016A fortsatt in_progress.

Ytterligare CI-förenkling i PR #29: project-ZIP kör hela DEV-014E/F4- och DEV-015C-modellmatrisen automatiskt; all sju arkiv kontrolleras inklusive kod/dataparitet och separata plattformstester. Full Acceptance manuellt samt full matrix före releasepublicering, äldre Shadow-studie manuell (enhetstester kvarstår), DEV-016A oförändrad. Verifiering på ny commit återstår. Inga produktionsändringar; DEV-016A in_progress.

DEV-016A slutverifiering i PR #29: [research/evidens och teknikbeslut](docs/dev-016a-catalog-baseline.md). CI 48848868240/48848868248 PASS. 25235 rå-ID, 9190 normaliserade single-part-kandidater, 11899 inventeringsenheter (370 verifierade, 3,1095 %). Fryst korg och korrigerad disjunkt statuspartition incheckade; ny replay-CI återstår. Välj pinnad pyldraw3 vid build-time, inte direkt runtimevalidering: mekaniska kontrastfall visar confirmed contacts trots felvändning/penetration/kollision. Mål 80/95 kvarstår. Ingen produktionsändring eller release. Detta var slutverifieringens utgångsläge; se slutstatus nedan.

**DEV-016A COMPLETE (offline), 2026-12-11.** Slutverifierad commit `22d10ec4ec4b8f4ad821b393ebf79da461688ddc`; [research](https://github.com/erland/gpt-lego-builder/actions/runs/48850455857) och [CI](https://github.com/erland/gpt-lego-builder/actions/runs/48850455807) PASS. Fryst mätproxy, inventeringssnapshot och partitioner reproducerade; 25235 rå-ID, 9190 normaliserade single-part-kandidater, 370/11899 verifierade plain-designenheter (3,1095 %). [Mätresultat, begränsningar och teknikbeslut](docs/dev-016a-catalog-baseline.md). Välj pinnad pyldraw3 som build-time kandidatgenerator, behåll oberoende runtime-kollisions-/sekvensgrindar. 28/28 referensfall och 20/20 adaptiva fall i project-ZIP PASS, sju distributionspaket kontrollerade enligt förenklad CI. 80/95-målen kvarstår; ingen ny produktionsprofil, release eller fysisk/Studio-acceptans; full manuell matris/PDF och releaseflöde ej provkörda. Nästa DEV-016B i ny PR efter merge av #29. Avslutscommit endast dokumentation/status.

DEV-016B påbörjad efter merge av PR #29: [batchkompilator och första studfamiljen](docs/dev-016b-stud-compiler.md). B1 återanvänder pinnad pyldraw3 och hela katalogens normalisering, verifierar en strikt rektangulär familj med oberoende Shadow-/geometri-/graforakel. 11477/15068 i extraction-regression, ej produktionsgodkända. Ny ändringsstyrd CI; faktisk resultatgranskning och B2 bredare studfamiljer återstår. Ingen produktionsändring/release.

DEV-016B B1 verified offline: CI 48852631320 and compiler 48852631236 PASS; 9190 physical roots, 20 experimental rectangles (12 new), 140 graph tests. B2A in progress in PR #30: generalized bottom-face candidate evidence for tiles/curved slopes incl 11477/15068, independent Shadow/geometry and nominal lower-support positive/negative witnesses. No production activation; full catalogue replay and broader families remain. See [DEV-016B](docs/dev-016b-stud-compiler.md).

DEV-016B B2A verifierad: CI 48855724908 och compiler 48855724750 PASS; 14 av 32 del-ID, 952 nominella monteringsfall inklusive nedersta planet 11477/15068. B2B påbörjad i PR #30 med sex orienterade yttre face frames, male/receiver och konservativ oberoende ytgeometri; faktisk CI och helkatalogreplay kvarstår. Ingen produktionsaktivering. Se [DEV-016B](docs/dev-016b-stud-compiler.md).

DEV-016B B2B CI 48856620229/48856620260 PASS, men låg yield (9/85, 0 male). B2C korrigerar pyldraw3 primitive/authored-axelkonventioner med oberoende rigid stud.dat-traversering och samma geometri-/montagekontroller, breddar urval till Brick/Plate/Tile/Slope Brick/Bracket. Svagare receiver-evidens vid legacy parser-unresolved särredovisas, aldrig produktionsgodkänd. Faktisk B2C CI och helkatalogreplay återstår. Se [DEV-016B](docs/dev-016b-stud-compiler.md).

**DEV-016B COMPLETE (offline), 2026-12-11.** [Full katalogresearch](https://github.com/erland/gpt-lego-builder/actions/runs/48862591784) och [ordinarie CI](https://github.com/erland/gpt-lego-builder/actions/runs/48862591802) PASS på c91accb2. 4570 studkandidater, 2706 experimentella witness-ID (2336 oberoende, 370 svagare-only), 143 sidostud-ID, 438872 nominella monteringsfall. Fryst korg 4402/11899 strict exact-ID potential (37,0 %), inte produktionscoverage. B1/B2A replay och probe/full record equality PASS; hela oriented second sweep not_run. 9 avvisade evidensfel; målen 80/95 oförändrade och återstående gap till D/E. Ingen produktionsaktivering, fysisk acceptans eller release. Full research återställd till manuell körning; fokuserad PR-CI kvar. Nästa: DEV-016C efter merge av #30. Se [slutverifiering](docs/dev-016b-stud-compiler.md).

**DEV-016C COMPLETE (offline), 2026-12-12.** [Full katalogresearch](https://github.com/erland/gpt-lego-builder/actions/runs/48938934771) och [ordinarie CI](https://github.com/erland/gpt-lego-builder/actions/runs/48938934770) PASS på e910f7cc. 9190 roots +2 referenser, 403 mekaniska nominal-ID, 1887 nominella par, 474 conditional friction, 1807 hinge candidates (0 strict hinge pairs). B+C union 2693 raw-ID/2691 roots (29,3 %), 6596/11899 exact-ID opportunity (55,4 %), 7850/11899 inklusive svagare kandidater. Alla sex focused hashes och tidigare pair records bevarade. 2 family evidence errors fail closed. Full study åter manual-only. Ingen produktionsaktivering; elastic fit, clip retention, tyre fit, hinge collision/detents och större gap till D/E. 80/95 målen ej uppnådda eller sänkta. Nästa DEV-016D efter merge av #31. Se [slutverifiering](docs/dev-016c-mechanical-families.md).

DEV-016D påbörjad efter merge av #31: D1A aktiverar avgränsat 12 nya digest-bundna B1-rectangles i befintlig validator, expected 22 rectangles +2 fixed wheel-kit ID. Actual geometry, gate, sequence/export och fem runtime-ZIP + Engine CI kvarstår. Ingen annan B/C-kandidat aktiverad. Se [DEV-016D](docs/dev-016d-production-integration.md).

DEV-016D1R verifierad: automatgenererat kompakt scoped runtime-index valt efter faktisk 122-ID jämförelse, pyldraw3 build-time. D2A påbörjad: generera hela katalogens upright receiver evidence på alla nivåer, prova befintlig grafvalidator, kandidater ej aktiverade ännu. Ingen manuell per-del allowlist. Se [DEV-016D](docs/dev-016d-production-integration.md).
