# {{GPT_NAME}} – OpenCode

Version: {{VERSION}}

1. Packa upp ZIP-filen som ett eget OpenCode-workspace och öppna roten. `AGENTS.md` innehåller instruktionen och `.opencode/skills/lego-model-building/` innehåller Skill och fullständig körresursuppsättning.
2. Installera vid behov Python-beroendena enligt Skillens `scripts/requirements.txt` i en tillåten miljö. Använd en separat skrivbar arbetskatalog för modeller.
3. Använd shell/Bash med verkliga CLI-argument, exempelvis `python3 .opencode/skills/lego-model-building/scripts/validate_model.py <model.json> .opencode/skills/lego-model-building/assets/catalog.json --report <report.json>`. Följ värdens godkännanderegler.
4. **Använd inte de automatiskt genererade `gpt_*`-verktygen:** Engine 1.6.33 saknar argumentmappning för LEGO-verktygen. Deras förekomst är inte bevis för en fungerande adapter. Den här distributionen har reducerad native-integration; direkt CLI är reservväg. Se `.opencode/runtime-contract.json` för genererat kontrakt.
5. Produktionsleverans kräver `official_release`-katalog, verklig körning och passerad statisk validering. Saknas något ska leveransen blockeras.

OpenCode-host, Bun och verktygsregistrering har inte testats i offline-byggmiljön.
