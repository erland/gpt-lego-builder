# LEGO Modellbyggaren

## Aktiv MCP-first-arkitektur (DEV-017E)
Byggberoendet är GPT Byggaren 1.7.1; projektets egen version och MCP-domänkontrakt är oförändrade. Se [migrationskontroll](docs/mcp-v2/builder-1.7.1-migration.md).
Modellbyggaren 2.0 är en MCP-first design- och byggledare med Construction Engine som auktoritativ konstruktionsmotor och Renderer som leveranstjänst. Se [arkitektur](docs/mcp-v2/architecture.md) och [plan](docs/mcp-v2/plan.md). Se även [cutover](docs/mcp-v2/cutover.md). Avsnitten nedan är historik för den tidigare lokala arkitekturen, inte aktiva runtimekrav.

## Syfte

Skapa en GPT som omvandlar en textuell beskrivning av ett LEGO-bygge till en verifierad LDraw-kompatibel modellfil för import i BrickLink Stud.io.

## Målbild

**Textbeskrivning → strukturerad konstruktion → verifierade delar → LDraw-export → Stud.io.**

GPT:n ska inte själv behöva producera färdiga PDF-bygginstruktioner. Stud.io används för visuell slutgranskning och Instruction Maker.

## Arkitekturprinciper

- `canonical/core.md` och `canonical/skills/lego-model-building/behavior.md` är kanoniskt beteendekontrakt.
- En strukturerad intern modell införs före LDraw-serialisering.
- LDraw-biblioteket blir primär sanningskälla för delreferenser.
- Delvalidering är blockerande: overifierade delar får aldrig användas i en färdig verifierad modell.
- Fem aktiva distributioner byggs från samma kanoniska kontrakt; Custom GPT är historisk.

## Projektprofil

`zip_first_advanced`

## Viktiga avgränsningar för version 1

Ingen full fysiksimulering, ingen prisoptimering och ingen garanti att varje giltig LDraw-del/färg-kombination har funnits kommersiellt. Dessa kan utvecklas senare.

## Intern modellrepresentation

Version 1.0 av mellanformatet finns i `schemas/model.schema.json`. Positioner uttrycks i LDraw Units (LDU), rotationer som 3×3-matris och varje del bär separat status för katalog- och placeringsvalidering. Se `docs/internal-model.md` för mapping mot LDraw type-1-rader.



## Migration
Se `docs/migration-1.6.33/plan.md` och `migration-status-1.6.33.yaml`.

## Valfri integration med LEGO Renderer
Renderer är ett separat MCP-system. Modellbyggaren äger konstruktion, statisk validering och LDraw-export; Renderer äger privat lagring/versioner och explicita renderingsjobb. Ingen hård dependency, ingen implicit byggsekvens och ingen fysisk garanti. Se docs/renderer-integration.md.

## Fysisk validering (DEV-014)
Modellbyggaren äger konstruktion, kopplingsvalidering och korrigeringsloop. Ren deterministisk Python-kärna, först begränsad till evidensbundna standardkopplingar. Renderer äger fortsatt presentation; eventuell delad validator först efter separat beslut. [DEV-014](docs/dev-014-buildability-validation.md). Ingen fullständig fysik-/hållfasthets- eller monteringsgaranti. Blockerande leveransgate implementerad och tekniskt verifierad i DEV-014D. DEV-014E:s integrerade referensmodeller och manuella kontroller återstår.


DEV-014D COMPLETE offline i PR #19: blockerande fysisk leveransgate, korrigeringsloop och byte-exakt återvaliderad handoff. Official PR-CI 48619555501 PASS, push CI 48619548979 PASS. Sju faktiska ZIP, nio modulhashar, officiell geometrievidens och 150 oberoende CLI-entrypoint-prov i fem runtimepaket + Engine PASS; sju rapporter byte-identiska mellan alla sex. Nästa DEV-014E efter merge och gröna checks. Ingen release, Renderer-ändring eller Modal. Se [DEV-014D](docs/dev-014d-delivery-gate.md).

DEV-014E tekniskt COMPLETE offline i PR #20: official CI 48623469264 PASS, push CI 48623453626 PASS. 14/14 referenser i sju faktiska ZIP (448 CLI-anrop); oberoende lokal omkörning 448/448 PASS och 247 evidensfiler byte-identiska. Samtliga 13 runtime-moduler oförändrade från DEV-014D. Fysisk provbyggnation/Studio not_run; samlad manuell acceptans återstår. Ingen runtime-/release-/Renderer-ändring. DEV-014F/G fortsatt deferred, separat ägarbeslut. Se [referensacceptans](docs/dev-014e-reference-acceptance.md) och [manuellt protokoll](examples/buildability-references/manual-acceptance.md).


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

**DEV-016D2A / D2B1 / D2B2 COMPLETE (development branch), 2026-12-13.** D2B2 activates 1869 source-bound stud supplier profiles (1563 new exact IDs, 306 upgrades); 2269 active exact IDs total, previously 706. Approved archived replay: 7764 pair checks, 62 multiface cases, 710 previous receiver planes and 16 multilevel cases retained. [Ordinary CI](https://github.com/erland/gpt-lego-builder/actions/runs/49037773018) and [focused source CI](https://github.com/erland/gpt-lego-builder/actions/runs/49037772999) PASS on 1165b59; 49/49 targeted model cases, 98 actual validate/export calls across seven actual CI ZIPs. Fixed wheel scope preserved. Temporary transfer removed, full sweeps manual-only. No physical acceptance or release; DEV-016D remains in progress for remaining stud/mechanical gaps and measured coverage (80/95 targets unchanged). See [DEV-016D verification](docs/dev-016d-production-integration.md).

**DEV-016D3A/D3B COMPLETE (offline), D3C COMPLETE (development branch), 2026-12-13.** D3B final source acceptance 301 exact IDs, 1783 nominal proofs, 1329 admitted pairs, 450 simultaneous positives and 900 negatives. D3C digest-bound mechanical index 1779 exact nominal poses/288 IDs (264 new, 24 existing upgrades), verified union 2533. [Ordinary CI](https://github.com/erland/gpt-lego-builder/actions/runs/49084247619) and [focused stud source CI](https://github.com/erland/gpt-lego-builder/actions/runs/49084247649) PASS on b9c851c. All seven actual CI ZIPs pass targeted mechanical acceptance (51/51 model cases, 102 CLI calls); 1779 default graph positives, 3558 negatives, 710 prior receiver planes and 28/28 project references PASS. Shared graph/sequence/export; no new runtime dependency or temporary CI permissions. Full historical all-target matrix and physical/Studio acceptance not run; no friction/slide/retention/full-solid claim or release. DEV-016D remains in progress for remaining family/geometry/variant gaps and measured usable coverage (80/95 unchanged). See [DEV-016D verification](docs/dev-016d-production-integration.md).

**DEV-016D4A COMPLETE; D4B COMPLETE (offline study, no new profiles), 2026-12-13.** D4A exact index replay and all seven actual ZIP packages PASS. D4B ordinary/source CI PASS on e277e16; verified archived evidence yields zero of 48 new candidates (500 gap units), 5/13 prior controls reproduced. Source reader unresolved and metadata conflict categories account for 445/500 units; next diagnose general source/metadata classes without weakening geometric or graph gates. 2544 active exact IDs and 6587/11899 inventory units of scoped support opportunity unchanged, not verified usability. No new runtime profiles, dependencies, release or physical acceptance. See [DEV-016D verification](docs/dev-016d-production-integration.md).

**DEV-016D4 COMPLETE (scoped); D5 planned (2026-12-13).** Both CI PASS on 26a6bbc. D4E exact alias replay, all 113 positive/226 negative model cases, 113 mixed duplicate checks, 226 raw-ID exports and all seven actual ZIP packages v1.1.0-ci.407 (20 targeted cases/50 CLI calls) PASS; independent archive checksums and embedded alias index parity 7/7. D4 added 26 receiver IDs and 113 identity aliases, +139 exact IDs and +832 weighted units. Recomputed 2672 active exact IDs, 2557/9190 normalized physical groups and 7032/11899 inventory units with scoped support opportunity (59.10%, not verified usability). Targets 80/95 unchanged and unmet. 67 unresolved aliases and 3040 pattern IDs remain deferred; D5 planned after PR #34 merge for remaining weighted mechanical gaps, no individual exceptions or weakened gates. DEV-016D remains in progress; representative model/physical acceptance and release outstanding. Final commit status/docs/evidence only. See [final evidence](docs/evidence/dev016d-d4e-final-results.json) and [DEV-016D verification](docs/dev-016d-production-integration.md).

**DEV-016D5A/D5B COMPLETE; D5C subsequently completed (2026-12-13).** Both CI PASS on b2e5ab2, seven actual archive checksums verified v1.1.0-ci.411. D5B pinned source study reproduces all 69 controls but admits 0/470 targets: 229 insufficient geometry evidence/679 units, 241 outside strict metadata scope/244 units. Main rejection classes cross sections (433 units), mesh topology (206), through-slab (40). No new runtime profiles or tolerance changes. 2672 active IDs and 7032/11899 scoped inventory-support units unchanged. Next bounded generic root-cause diagnostics, correct only demonstrated source representation equivalence, otherwise prioritize other rigid families. No physical acceptance or release. See [D5B final evidence](docs/evidence/dev016d-d5b-final-results.json).

**DEV-016D5C COMPLETE (bounded diagnostic study); D5C2 COMPLETE (bounded negative source study).** PR #35 merged at 5079ea5; closure CI 49115762383 and source CI 49115762393, main CI 49116653974 PASS. D5C did not prove mesh equivalence (9 unresolved IDs/206 units, 2 budget-limited/0 units). D5C2 scope: 15 IDs/149 units; actual pinned source CI 49117928766 and ordinary CI 49117928837 PASS on fc303dd. All 32 receiver observations still fail the original section gate; 0 candidates. Independently verified D5B/C/C2 canonical evidence hashes and all seven actual ZIP checksums (v1.1.0-ci.417), Engine preflight and 28/28 project references PASS. No runtime activation, per-ID exceptions or threshold changes. Retain the offline negative result; no further cross-axle study without new independent evidence. 2672 active IDs, 7032/11899 scoped inventory-support units unchanged. Next D5D round receivers (601 units), then other rigid axial males (444 units). No physical acceptance or release.

**DEV-016D5D COMPLETE (bounded source study and activation acceptance, 2026-12-13).** Final ordinary CI 49131613715 and source CI 49131613728 PASS on 5856b72. Both canonical source records and the generated R6/R4 index independently verified from artifact 16683865558; both exact source activation parity checks PASS. All seven distribution ZIPs (1.1.0-ci.443, artifact 16683657434) independently verified for sizes, SHA-256, ZIP integrity and both activated index checksums. Existing validator: 1784 mechanical positives/3568 negatives, 47 receiver positives/141 negatives/47 unsupported orientations; all 21 new R6/R4 official project models and 63 negative models pass their expected validation/export results (168 CLI calls), plus representative acceptance on all six other targets (24 CLI calls). The final fixture repair uses a common translation to preserve the exact source-relative seat and existing absolute grid gate. Activated 1 nominal pin receiver (5 poses, 5 units) and 21 stepped receivers (167 units); 2694 active exact IDs and 7204/11899 inventory support units (60.54%, not physical usability). No new coupling rule, tolerance change, per-ID exception, job or dependency. Full manual/release and physical Studio acceptance not run; no release approval. See docs/evidence/dev016d-d5d-final-results.json. **Next: pause further family-specific development and review general interface-local geometry, whole-body collision representation, relative coordinate validation and catalogue-wide reuse.**
