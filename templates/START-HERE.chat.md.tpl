# {{GPT_NAME}} – Chat ZIP

Version: {{VERSION}}

1. Packa upp hela ZIP-filen i en miljö med läs- och skrivåtkomst och Python-körning.
2. Läs `assistant/instructions.md` som sammanställd canonical instruktion.
3. Använd `knowledge/lego-runtime/` som körresursrot. Där finns kompletta skript med Python-beroenden, katalog, scheman och konstruktionsstrategi. `assistant/skills/lego-model-building/` är dessutom en portabel Skill-resurs. Toppnivåns `scripts/` är genererade verktygskopior, inte den kompletta körresursroten.
4. Skapa modellfiler och rapporter i en separat skrivbar arbetskatalog. Använd verkliga CLI-argument enligt instruktionen och installera vid behov Python-beroenden från körresursrotens `scripts/requirements.txt`.
5. En katalog med `source.kind=fixture` får aldrig användas för produktionsleverans. Om officiell katalog eller faktisk kodkörning saknas, stoppa leveransen.

Detta är ett offline-byggt paket. Värdmiljöns faktiska åtkomst till resurser, kodkörning och filbilagor måste kontrolleras i sessionen.
