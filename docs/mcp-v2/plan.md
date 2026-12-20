# DEV-017 – Utvecklingsplan för MCP-first 2.0

Auktoritativ ny utvecklingsinriktning efter ägarbeslut 2026-12-20. Äldre utvecklingsplaner är historik; DEV-016D/E pausas, inte markerade som slutförda. En avgränsad PR per steg, ingen release automatiskt.

| Steg | Leverans | Godkännandekriterier |
|---|---|---|
| DEV-017A | Målarkitektur, kandidat till kanonisk instruktion, status och plan | Ansvars- och sanningskällor uttryckliga, inga nya aktiva runtimekrav, legacy oförändrad, aktuell MCP-verktygsyta kontrollerad, dokumentlänkar och status konsistenta |
| DEV-017B | MCP-konstruktionskärna och verktygskontrakt | Exakta/mixade atomära steg, ram och volymer, diagnos, symmetri, korrigering, submodeller; mock-/kontraktfall för lyckat steg, stale revision, avvisat dry-run och ofullständig sökning; inga påhittade resultat |
| DEV-017C | Tre användningsfall, visuella gates, byggprofiler | Kravspårning, lager/färg och PDF-steg, previewval, delmodeller; negativa fall för fel orientering, tyst substitution, osäkert del-ID; effektiv sammanhängande körning |
| DEV-017D | State- och Renderer-handoffkontrakt | Revisionskontroll, portabel checkpoint och verifierad transportstrategi, immutable version, hashmatch, jobbidempotens, saknad bild/Renderer, för stor payload; ingen tyst fallback |
| DEV-017E | Samlat cutover, GPT Byggaren 1.7.0, sex distributioner och hygiene | En aktiv canonical-källa, external_tools capability och MCP-kontrakt; inga obligatoriska lokala LEGO-skript/Engine ZIP; installera oförändrad canonical distributionsmotor, bygg/lint/validera sex mål + projekt-ZIP, bevara historik/licenser, ersätt enbart verifierat överflödiga CI-grindar |
| DEV-017F | Praktisk acceptans och releasebedömning | Verkliga prov i tillgängliga hosts, separat hostparitet, original fri MOC, lagerbegränsad MOC, referensbaserad PDF-modellering, återupptagning och Renderer-artifact; Studio/fysisk acceptans separat, inga ogrundade garantier |

Mät antal verktygsanrop/monterad del, delar/tur, korrigeringar från användaren, korrekt bevarade krav, fullföljda moment och visuell kvalitet. Jämför när möjligt mot tidigare dokumenterad körning; etablera baseline i F utan att retroaktivt uppfinna mätvärden. Följ faktiska kostnader och begränsningar; inga Modal-jobb för A. Hostar utan faktisk MCP-autentisering/bild-/filkapabilitet rapporteras reducerade eller blockerade, inte godkända genom ZIP-bygg.

DEV-017A leverabler: [arkitektur](architecture.md), [kandidatinstruktion](target-behavior.md), detta dokument och projektstatus. DEV-017A mergad i PR #38. DEV-017B: [arbetsflöde](construction-workflow.md), [verktygskontrakt](construction-tools.json), uppdaterad kandidat samt 8 offline-kontraktprov. DEV-017B mergad i PR #39. DEV-017C: [användningsfall, visuella gates och byggprofiler](use-cases.md), uppdaterad kandidat och 8 offline-kontraktprov. Setanalysens färgkvantitetsgap är dokumenterat; separat verifierad färginventering krävs. DEV-017C mergad i PR #40. DEV-017D: [checkpoint och Renderer-handoff](state-and-renderer.md), schemaspecifikation och offlineprov. Nästa steg DEV-017E efter granskad merge. Se projektstatus för faktisk verifieringsomfattning.
