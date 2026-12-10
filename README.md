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

## DEV-014 – Fysisk sammanfogning (planerad)
Modellbyggaren ska kontrollera verkliga kopplingar, inte enbart delnummer, koordinater och formell STEP-täckning. [Plan och acceptanskriterier](docs/dev-014-buildability-validation.md): evidensbundna profiler, expanderad kopplingsgraf, sekvenskontroll, blockerande export/reparation och fem runtimepaket + Engine. Inga fysiska kontroller tillagda ännu; partial är inte fysisk verifiering. Nästa DEV-014A efter planens CI/merge. Separata Studio-/livegrindar kvar.

DEV-014A COMPLETE offline: [kopplingsprofiler för tre standarddelar](docs/dev-014a-connection-profiles.md), CI 48590194741 PASS med faktisk officiell 2026-11-geometrievidens och fem runtimepaket + Engine. Separat ren matchningskärna, ännu inte inkopplad i exportvalideringen. Nästa DEV-014B efter merge av PR #16 och gröna senaste checks.

DEV-014B COMPLETE offline: [fysisk kopplingsgraf](docs/dev-014b-connectivity-graph.md), CI 48595060054 PASS. Separat diagnostik av standardkopplingar, komponenter och nominella kroppskollisioner över delmodellgränser; okänt/partial skiljs från fail. Fem runtimepaket + Engine verifierade. Ännu ingen blockerande exportvalidering. Nästa DEV-014C efter merge PR #17 och gröna checks.

DEV-014C COMPLETE offline: [byggsekvensens sammanfogning](docs/dev-014c-sequence-connectivity.md), CI 48599389774 PASS. Lokala STEP-slutlägen och montage kontrolleras deterministiskt; fem runtimepaket + Engine verifierade. Ännu ingen blockerande exportvalidering. Nästa DEV-014D efter merge PR #18 och gröna checks.


DEV-014E: 14 frysta referensmodeller och oberoende orakel; kör samma CLI-ingångar ur faktiskt projekt-ZIP, fem runtimepaket och LEGO Engine. CI och oberoende artefaktkontroll återstår; fysisk provbyggnation och Studio not_run. Ingen runtime-/release-/Renderer-ändring. Se [DEV-014E](docs/dev-014e-reference-acceptance.md).
