# MIG-04 – fem distributionsmål

## Genomförd offline-leverans

Originalmotor 1.6.33; samtliga tio installerade originalfiler/mallar SHA-256-identiska med MIG-03. Projektunika mallar har tillkommit i stället för att skriva över originalmallarna. Byggidentitet `1.1.0-dev.mig04` är en lokal utvecklingsbeteckning, inte en GitHub-release; källprojektets VERSION är fortsatt `1.0.0-rc.2`.

- Originalmotorns första försök stoppade på saknad plugin-description. Projektmetadata kompletterad. Fem runtime-ZIP och projekt-ZIP byggda med originalmotorn. `validate_distributions.py` och originalmotorns `validate_generated_delivery.py` PASS.
- 20 explicita resurser i Skill: 3 references, 7 assets, 10 scripts (9 Python-filer och requirements.txt). Fyra deklarerade CLI-verktyg, fem Python-hjälpmoduler. `runtime_paths.py` hanterar flat `assets/` och ursprungliga schemas/catalog-vägar; tre befintliga skript anpassade enbart i resursåtkomst. Katalog- och modellvalideringsregler är bevarade. Full ursprunglig instruktion bevarad; ett nytt runtimeavsnitt tillagt och monteringsmanifest uppdaterat.
- `prepare_lego_runtime.py` materialiserar exakta SHA-256-kopior från explicita Skill-resurser i `knowledge/lego-runtime/`, för textbaserade distributioner som annars saknar kompletta resurser. Detta är en genererad spegling, inte en ny kanonisk källa eller distributionsmotor. Kör alltid förberedelsen och `--check` efter kataloguppdatering och före build; tillagt i båda befintliga workflows. Genererad spegling ingår i projekt-ZIP; filhygien/Git-ignorering hanteras i MIG-05. Duplicerad information i Chat/OpenCode är avsiktlig följd av originalmotorns delade Knowledge-paketering.
- Samtliga fem faktiska uppackade ZIP-filer genomgick 15 gemensamma kontroller (75/75) med Python och separata arbetskataloger. Arkivmanifest och SHA-256, resursinnehåll, kravtolkning, statisk validering, LDR, MPD, produktionsblockering vid fixture, okänd del, geometrifel, saknad katalog och schema samt säker felhantering. Extra OpenCode-kontroll identifierade adapterbristen. Se mig-04-runtime-tests.json för detaljer och hash per testat arkiv. Testet använder utvecklingsfixture, inte en officiell katalog; releaseanpassad testsvit återstår i MIG-05. Inga host- eller funktionella språkmodelltester har körts. Fem berörda domänregressionssviter och 8/8 evalfall PASS.
- Originalmotorns äldre portabla Skill-validator körd mot härledd JSON-granskningsvy (mig-04-portable-contract.json); review_ready, inte hostverifiering. Kanonisk källa är gpt-project.yaml och dess resurslista, inte granskningsvyn.

## Återstående brister

Originalmotorns OpenCode-generering har fasta specialfall för CLI-mappning. För alla fyra LEGO-verktyg genereras `const cmd = ["python3", script]` utan obligatoriska argument. Top-level-skript saknar dessutom kompletta beroenden. Canonical avsnitt och projektspecifik README hänvisar uttryckligen till den kompletta Skillens fyra direkta CLI-anrop, som har testats offline. Motorn lägger samtidigt till en generisk, motstridig regel i AGENTS.md om att endast använda genererade verktyg. Native-integration är därför blockerad; reducerad kompatibilitet med dokumenterad direkt CLI-reservväg. Upstream-fix eller uttryckligen accepterad reducerad runtime med konsekventa instruktioner krävs före full paritetsgodkännande. Ingen ändring av originalmotorn, ingen simulerad hosttest.

Alla värdtester (Chat, Plugin-installation, Claude Projects, Claude Skills, OpenCode/Bun, filbilagor) är not_run. Katalogen är fixture, full officiell katalog hämtas inte i MIG-04. Manuell Studio-verifiering not_run. Model robustness-validator från MIG-03 gav FAIL med Builder-specifikt workflowkrav, återstår att bedöma. GP504 kvarstår. Gamla 1.5-kontrakt, registry och CI/releasetester är ännu inte konverterade; full CI/release-hygien i MIG-05. Inga remote-ändringar.

## Reproducerbart lokalt bygge

```
python scripts/prepare_lego_runtime.py
python scripts/prepare_lego_runtime.py --check
python scripts/build_distributions.py --project-root . --version 1.1.0-dev.mig04
python scripts/validate_distributions.py --project-root .
python scripts/test_migrated_runtime_packages.py --version 1.1.0-dev.mig04
```

Testkommandot ovan avser fixture-paket. Kör inte en ny release med denna version. Projektets fem kanoniska distributionsmål är källan för byggandet; äldre runtime-distribution-registry.yaml och tester är historiska 1.5-kontrakt fram till MIG-05.
