# Runtimeparitet och filhygien
Fem aktiva paket: ChatGPT Chat, OpenAI Plugin, Claude Projects, Claude Skills, OpenCode. MIG-04 visade offlinekörning från samtliga paket med fixture. Hosttest och språkmodellstest återstår. OpenCode native-adaptrar saknar CLI-argumentmappning och har motstridig genererad instruktion; direkt CLI är verifierad reservväg, inte full paritet. Plugin kräver kompatibel Pythonmiljö, resursåtkomst och fail-closed export.

`knowledge/lego-runtime/` är en genererad SHA-256-spegling; ignoreras i Git och förbereds före bygge, ingår avsiktligt i levererade ZIP. Äldre 1.5-kontrakt och tester behålls för spårbarhet, inte aktiva gates. Se `docs/migration-1.6.33/mig-05-verification.md`.
