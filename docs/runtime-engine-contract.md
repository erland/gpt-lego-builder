# DEV-01 – Runtime-Engine: beslutat målkontrakt

Status: design, implementation och värdacceptans återstår. Utgår från main efter release-bytecode-korrigeringen. Referens: [IT Presentation Creator core](https://github.com/erland/gpt-it-presentation-creator/blob/main/canonical/core.md), [projektkontrakt](https://github.com/erland/gpt-it-presentation-creator/blob/main/gpt-project.yaml), [release](https://github.com/erland/gpt-it-presentation-creator/blob/main/.github/workflows/release.yml) samt LEGO:s befintliga scripts/lib/engine_package.py.

## Beslut
Återanvänd GPT Byggaren 1.6.33:s befintliga generiska Engine-paketering via engine-konfiguration; ingen parallell ZIP-byggare, ingen ny motor för konstruktion. Separat domän-Engine, inte GPT Byggarens distributionsmotor. Behåll en modulär Skill, fem peer-runtimes och befintliga blockerande domänregler. Ändra inte aktiv engine-konfiguration innan DEV-02:s entrypoint och alla resurser finns. Ingen alternativ otestad export, även med användarens godkännande: LEGO:s katalog- och valideringskrav är absoluta.

## Inventering och avsedd allowlist
| Resurs | Ansvar |
|---|---|
| scripts/interpret_requirements.py | Normaliserad kravtolkning |
| scripts/validate_model.py | Blockerande modellvalidering |
| scripts/export_validated_model.py | Säker LDR/MPD-export |
| scripts/failure_handling.py | Reparation från verifierade fynd |
| scripts/model_validation.py, scripts/geometry_validation.py | Valideringsbibliotek |
| scripts/ldraw_catalog.py, scripts/ldraw_export.py, scripts/runtime_paths.py | Katalog, serialisering, säkra resursvägar |
| scripts/requirements.txt | PyYAML >=6,<7; jsonschema >=4.23,<5; verifiera transitive dependencies i DEV-02 |
| scripts/validate_catalog.py | Kontroll av katalogens schema/statistik |
| catalog/catalog.json, catalog/source.yaml | Auktoritativ katalog och källpolicy |
| schemas/model.schema.json, schemas/catalog.schema.json, schemas/construction-plan.schema.json, schemas/interpreted-request.schema.json, schemas/failure-resolution.schema.json | Datakontrakt |
| scripts/engine_selftest.py, scripts/engine_preflight.py | Nya entrypoints (DEV-02), preflight skall kunna köras från betrodd källa före extraktion |
| schemas/examples/simple-table.valid.json, examples/studio-compatibility/03-submodels-mpd/model.json, tests/catalog/unknown-part.invalid.json, tests/geometry/overlap.invalid.json | Avgränsade funktionella testdata; välj explicit allowlist, inte hela tests/ |
 
Befintlig runtime_self_test.py är fixture-specifik och förutsätter assistant/instructions.md samt docs; återanvänd testidéer, inte entrypoint oförändrad. Konstruktionsstrategi och policytext stannar i Skill; inga utvecklingsverktyg, GPT Byggaren-bibliotek, fullständigt LDraw-arkiv eller modelloutput i Engine. Licens- och källhänvisningar för katalogdistribution ska inventeras och verifieras före release.

## Paketkontrakt
lego-modellbyggaren-engine-<version>.zip; engine-package.json enligt befintlig packager (schema_version=1, engine_id=lego-modellbyggaren, version, entrypoint, required_files, python_dependencies, files: relativ sökväg → SHA-256). Exakt samma releaseversion som installerad Skill, härledd från tagg; inte historisk VERSION, latest eller gissning. Versionslänk https://github.com/erland/gpt-lego-builder/releases/download/v<VERSION>/lego-modellbyggaren-engine-<VERSION>.zip är en mall, inte en publicerad fil. Bekräfta faktisk release/asset innan den erbjuds. SHA256SUMS.txt och DELIVERY-MANIFEST.json skall inkludera Engine; intern manifestintegritet är inte äkthetsbevis, använd betrodd release och extern digest när tillgänglig. Bevara originalvägar. Engine är sjunde ZIP (projekt + fem runtimes + Engine), inte sjätte peer-runtime.

## Preflight
Före konstruktion, revision, maskinell validering/export: testa verklig läsbar komplett lokal körresursuppsättning, version, katalog, beroenden, självtest och skrivbar separat workspace. Återanvänd endast verifierad motor i samma workspace och samma version/resursdigest. Vid otillgänglig lokal resurs: sök bifogad matchande ZIP en gång; kontrollera filtyp, storleksgränser, dubbletter, traversal, absoluta vägar, symlinks, manifest-ID/version, fullständighet och hash före körning; extrahera i isolerad katalog. Kör originalsjälvtest och verifiera resultat. Ingen automatisk hämtning/installation från internet som förutsättning. Om värd saknar Python, beroenden, tillgång till bilaga eller korrekt Engine: stoppa filuppgiften tidigt, ge konkret versionsspecifik nedladdnings- och bifogningsinstruktion vid publicerad asset, annars ange blockerare. Fråga efter version endast när den inte kan fastställas. Ren rådgivning kräver ingen preflight. Ingen återfråga i onödan.
 
Självtest: kontrollera beroenden, katalogschema och källa, kravtolkning, LDR och MPD via export_validated_model.py, avvisa okänd del, geometrifel, saknad resurs. Fixture tillåts explicit endast i CI/test; produktion kräver official_release. Ingen fysisk byggbarhets- eller GUI-garanti. Kör från separat workspace utan källprojekt eller nätverk. Katalogens fingerprint och paketversion loggas. Runtime-teststatus rapporteras separat från paketkontroll.

## Plan
- DEV-01: inventering och kontrakt (detta dokument).
- DEV-02: implementera preflight/självtest, engine-konfiguration och isolerat paketeringstest; kontrollera actual imports och beroendeversioner, kataloglicens och fixture/official; använd befintlig engine_package.py oförändrad.
- DEV-03: integrera obligatorisk preflight i canonical core före planering och projektion till alla fem runtimes; behåll direkta CLI-vägar i OpenCode, ingen native-adapterfix här. Undvik dubbelpaketering först efter verifierad fungerande direktväg.
- DEV-04: uppdatera register/verify_release_artifacts.py, manifest- och checksummetester, CI och release. Testa faktisk officiell katalog i CI/manual testläge före publicering. Behåll befintliga fem mål och release.published.
- DEV-05: faktisk ChatGPT Chat hostacceptans: saknad ZIP ger tidig konkret begäran; fel version/manipulerad ZIP blockeras; korrekt bifogad ZIP kör originalsjälvtest och skapar verklig validerad MPD från racerbil ~100 bitar, med faktiska delantal och valideringsrapport. Kontrollera återanvändning och rådgivning utan Engine. Om värden saknar kodkörning redovisa blockerare; inga fabricerade PASS. Övriga värdtester separat.

## Öppna risker
Skill-resursernas åtkomstfel är observerat i användarens körning, inte ett bevis att alla hostar saknar åtkomst. Tidigare offlinepakettester bevisar inte ChatGPT-exekvering. Python/jsonschema-tillgång, bilagematerialisering, storlek/prestanda och licensvillkor för full katalog måste verifieras. Befintliga OpenCode-adaptrar och guided-robusthetsvalidator är separata frågor. Ingen releaseversion ändras i DEV-01.

## DEV-02 – implementation
Engine-konfiguration, betrodd bootstrap, självtest och paketregression finns. Den gemensamma byggkedjan verifierar nu sjunde ZIP-paketet. Engine testas isolerat med explicit fixture-läge i CI och officiell katalog vid release. CI-resultat, kataloglicens och faktisk hostacceptans återstår; DEV-02 markeras inte godkänt före verifiering. Bootstrap måste komma från betrodd källa, inte exekveras direkt ur okontrollerad ZIP. SHA-256 internt bevisar integritet, inte äkthet. Ingen version ändrad.

## DEV-04
DEV-03 verifierad i CI 46512361161. Release-registry omfattar nu separat Engine; officiell katalog testas på PR/manuell CI och release kräver explicit production Engine-verifiering före uppladdning. DEV-04 väntar på CI. Faktisk värdacceptans och kataloglicens återstår. Ingen releaseversion ändrad.
