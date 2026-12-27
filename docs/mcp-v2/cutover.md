# DEV-017E – samlat MCP-first-cutover

Källversion 2.0.0-dev017e (utvecklingsversion, ingen release). Pre-cutover-baseline: 8fd8a7d3e6fc363eef3f1c29111377f62cf8ee7e (PR #41). Endast canonical/core.md och canonical/skills/lego-model-building/behavior.md är aktiva beteendekällor. A–D:s måltext är historik; detaljerade MCP-kontrakt är kompletterande referenser. Hostens faktiska verktygsschema och svar gäller före dokumentationen.

## Distribution och ansvar

Aktuell motorpin är 1.7.1; ursprungligt cutover nedan är historiskt. Se [migrationskontroll](builder-1.7.1-migration.md).

GPT Byggaren 1.7.0 installerad med originalinstalleraren från användarens bifogade verifierade Engine-paket. Åtta originalmotormoduler, lint/hygiene och fyra kontraktscheman pinnar mot originalmanifestet i engine-install.json. Ingen modifiering av installerad motor. Ingen separat LEGO Engine ZIP. Sex peer-mål + projekt-ZIP. Chat, Claude Project och OpenCode använder sammanställd core+Skill; standalone Skills/Plugins bär core+Skill. OpenCode Skill kompletterar AGENTS.md. Inga lokala domänskript, katalog eller CLI-adaptrar i runtimepaketen. Verktyg registreras via hostens befintliga MCP-anslutningar, inte via en fabricerad serverkonfiguration.

Legacykod, scheman, testdata, evidens och källnotiser/licenser finns kvar i källprojektet för historik/analys; de är inte runtime-resurser. Genererad knowledge/lego-runtime spegel exkluderas. Tidigare canonical, gamla CI/release/full/PDF-workflows och gamla versioner av migreringstester kan återläsas från ovanstående Git-baseline. Ingen automatisk fallback.

## Grindar och ersatt CI

Ny CI behåller push main, PR och manuell/reusable körning, pin, lint, hygiene, A–D kontraktprov, registry, distributions-/delivery-/hashvalidering och ZIP-inspektion av alla sex peerpaket. Tidigare LDraw-katalogbygge, egen geometrivalidering, lokala CLI- och STEP/PDF-prov testade en lokal motor som inte längre används; de är därför inte releasegrindar för MCP-first. Full Acceptance/PDF Acceptance legacy-workflows pensioneras (historik i Git); kvarvarande forskningsworkflows är endast manuella och ska inte användas som aktuell acceptans. Faktisk MCP-testning kan inte ersättas av offline-CI.

Release-flödet behåller taggidentitet, Studio-varning, bygg-, paket- och checksumgrindar. Ägarbeslut efter felad v1.5.0-release (run 50671106381): manuell MCP-/host-/Studio-/fysisk acceptans är rådgivande och kan utföras efter release. Release-event eller manuell publish=true räcker som publiceringsbeslut; samtliga automatiska tekniska grindar måste passera. Manuell build-only kan fortfarande köras. Ingen tagg flyttas av denna rättning.

## Verifiering

Kontrollera enginemanifest och faktiska ZIP, inte bara konfiguration. Alla peerpaket måste innehålla samma canonical beteende och MCP-kontrakt, ingen lokal code_execution required, ingen gammal runtimekod eller katalog, rätt Claude Plugin-manifest och inget Engine-paket. Projekt-ZIP måste bevara Shadow-licens/notis och pin. Offline-testorakel är inte faktisk MCP-körning.

Återstår DEV-017F: representativa fria/lager-/referensbyggen med rättigheter, tool-prefix, bildåtkomst, checkpoint och Renderer-hashmatch/artefakter, hostvis acceptans, större exporttransport samt bedömning av fysisk/Studio-acceptans. Ingen påstådd full hostparitet.
