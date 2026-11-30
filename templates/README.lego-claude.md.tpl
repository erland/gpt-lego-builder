# {{GPT_NAME}} – Claude Projects

Version: {{VERSION}}

1. Skapa ett Claude Project och kopiera `project/instructions.md` till Project Instructions.
2. Lägg referenserna i `project/knowledge/` i projektet. Materialisera den kompletta `project/knowledge/lego-runtime/`-strukturen i en Python-kapabel körmiljö, till exempel genom att bifoga det uppackningsbara paketet i en session som har kodkörning. En textuppladdning i Project Knowledge räcker inte som bevis på exekvering.
3. Använd den materialiserade `lego-runtime/` som körresursrot, `scripts/requirements.txt` för beroenden och en separat skrivbar arbetskatalog för modellfiler. Följ CLI-anropen i instruktionen.
4. `project/runtime-contract.json` beskriver kontraktet. Det finns inga inbyggda Claude Projects-verktygsadaptrar. Om resurserna eller kodkörning inte är tillgängliga ska modellleveransen blockeras.

Katalog med `source.kind=fixture` är enbart för utveckling och tester. Produktionsleverans kräver officiell katalog och blockerande statisk validering. Faktisk Claude Projects-installation och filbilagor är inte verifierade av offline-byggtestet.
