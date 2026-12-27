# Underhållsmigrering – GPT Byggaren 1.7.0 → 1.7.1

Datum 2026-12-27. Källbas: main 087cec0aa701aa4e8e33ad9bd70b962222d3f619. Samtliga 411 källfilers Git-blobhashar jämfördes med GitHub-trädet innan migrering i separat kopia. Version 2.0.0-dev017e bevaras; release-taggen styr artefaktversionen.

## Migrationschecklista

- Inventering: befintlig MCP-first canonical core och en Skill, sex mål, explicit resursisolering och två MCP-tjänster. Gamla Python-filer är historiska/test-/buildresurser, inte Plugin-runtime.
- Projektmodell: befintligt sexmålsregister och schema kontrollerat; inga nya mål, inga ändrade instruktioner eller MCP-kontrakt. Ingen separat Engine ZIP för LEGO.
- Byggmotor: installerad GPT Byggaren 1.7.1 originalmotor; detektorn rapporterade direct, originalsjälvtest (materialisering, SHA-256, installerare, smoke build) PASS. Originalinstalleraren ersatte åtta filer (två innehållsmässigt ändrade). Övriga sex pinnade lint-/hygiene-/schemafiler bevarade; pin över totalt 14 filer uppdaterad. Inget påstående om hämtat release-arkiv.
- Distributioner: sex runtime-ZIP och projekt-ZIP, canonical lint, leveransvalidering och projektets befintliga MCP-only-regression lokalt PASS. 1.7.1 genererar start-skill endast för fler än en skill; LEGO behåller sin enda lego-model-building-skill.
- Dokumentation/filhygien: uppdaterade README, PROJECT, STATUS, plan, arkitektur, pin, registry och CI/releasebeskrivning. Tre felaktiga relativa DEV-015-länkar rättade. Historiska validators och studiekod bevaras för spårbarhet; inga aktiva äldre skript borttagna.
- Extra modellrobusthetskontroll: canonical `validate_model_robustness.py` ger MODEL-ROBUSTNESS-001 (workflow.mode must be explicit_state_machine) både före och efter migreringen. Detta är en redan dokumenterad historisk anmärkning och ingår inte i nuvarande MCP-first CI. Lösning kräver separat bedömning av guided-profilen; ingen uppdiktad state machine införs i denna motoruppgradering.
- Slutverifiering: PR-CI väntar; faktisk host/MCP- och fysisk acceptans inte körd. Befintlig manuell acceptanspolicy och DEV-017F kvarstår. Ingen release gjord.

Nästa steg: invänta grön PR-CI, granska och merga; därpå publicera önskad release och gör DEV-017F enligt befintlig plan.
