# DEV-017 – LEGO Modellbyggaren 2.0: MCP-first

Beslut 2026-12-20. Aktiverad canonical-arkitektur i DEV-017E, ännu inte hostverifierad eller releasad.
Ersätter utvecklingsinriktningen i DEV-016D/E (vidare lokal profiltäckning pausas; historisk evidens behålls).
Bas: main 7ebbdc85efabcb016806de5a11c2e472d73447e5.

## Ansvar och systemgräns

| Ansvar | Ägare |
|---|---|
| Kravtolkning, motiv, proportioner, sektioner, estetiskt urval och byggpedagogik | Modellbyggaren |
| Delidentitet, lager, kopplings- och kollisionskontroll, placering, byggsteg, delmodeller, revision och MPD/BOM | Construction Engine |
| Kvalitetsrendering, PDF, presentation, versionsbundna jobb och artefakter | Renderer |

Modellbyggaren dirigerar båda MCP-tjänsterna, utan direkt tjänst-till-tjänstberoende. Construction Engine är auktoritativ för fysisk modell och lager; Renderer är auktoritativ för sitt immutabla källoriginal och jobbresultat, inte för konstruktion. Ingen dubblerad lokal fysisk modell eller validator. En korrekt motorplacerad del kan ändå vara estetiskt eller avsiktsmässigt fel. Bevara både mekanisk och visuell kontroll. Källverifierad geometri är inte fysisk provbyggnation, full kollisionsmodell, monteringsrörelse, hållfasthet eller kommersiell färgverifiering.

## Aktivt kontrakt (offline verifierat, hostacceptans återstår)

- En kanonisk Skill med gemensam kärna och tre arbetssätt: fri textbaserad MOC, MOC med begränsat set-/färglager och rekonstruktion från användarens byggbeskrivning. Ingen modellversionsspecifik instruktion.
- Stateful robusthetsprofil. Modellarbete kräver nåbar Construction Engine via MCP. Renderer är villkorligt obligatorisk för rendering/PDF, inte för MPD. Rådgivning utan byggande fungerar utan tjänst.
- Ingen obligatorisk lokal Python, shell, filsystem eller projektspecifik Engine ZIP. Valfri filhantering får inte bli en gate för MCP-konstruktion. Om MCP saknas eller avvisas, rapportera konkret blockerare; simulera inte och använd inte den gamla motorn som tyst reservväg.
- Delkatalog, profiler, geometri, internmodell, statisk leveransgate, export och lokala handoff-skript i nuvarande kontrakt är legacy. Bevaras som historik i källprojektet, inte som runtime-resurser; historisk evidens och källnotiser/licenser ska finnas kvar. Ingen ny familjespecifik lokal utveckling.
- GPT Byggaren 1.7.0 är byggberoende, inte LEGO runtime. Sex peer-mål: Chat, Plugin, Claude Projects, Claude Skills, Claude Plugin, OpenCode. Ingen Custom GPT-distribution. Hostens MCP/autentisering/bildhantering och filöverföring kräver verklig acceptans, inte bara paketering.

## Tillstånd, identiteter och överföring

Spara en liten portabel checkpoint med krav (explicit/härlett), vald byggprofil, sektioner, slutförda/återstående moment, olösta problem, Construction Engine model_id/revision, eventuella draft-ID/revisioner, Renderer modelId/versionId, överförd konstruktionsrevision och källhash samt pågående jobId/idempotencyKey när relevant. Inte en kopia av delarnas poser eller lager. Återläs inspect_model före fortsatt montage; vid avvikelse utred ändringen, ogiltigförklara gamla kandidater, räkna inte upp revisionen på fri hand.

Construction Engine saknar idag ett belagt verktyg för att lagra komplett semantisk designplan. DEV-017D definierar [portabel checkpoint och verifierad handoff](state-and-renderer.md) med offlineprov; faktiskt beständig hostlagring eller explicit användaröverföring måste provas i F före påstående om återupptagning över sessioner; visa alltid model_id/revision och kort planstatus. Ingen dold state, hemlighet eller signerad nedladdningslänk i checkpoint. Chatthistorik ensam räcker inte för långlivade byggen.

Exportera samma accepterade revision genom export_model. Överför exakt MPD; verifiera Renderer-källhash, identifierad version och byteantal där tillgängligt. Granska verkligt återläst original eller jämför tillförlitliga serverhashar; vid oklar hash/byteidentitet eller stora filer som inte ryms i MCP får överföringen inte påstås verifierad och inget nytt jobb beställas. Filsystemfri väg är mål, inte redan verifierad för stora modeller. Renderer-validering av format gör inte byggbarhetskontroll överflödig. Behåll källrevision och immutabla versioner separat.

## Kända gap och risker

- Setanalys och explicit inventory-resolve finns, men create_model tar inte setnummer direkt. DEV-017C identifierade att setanalysen aggregerar antal per delnummer utan färgkvantiteter; en separat verifierad färglagerkälla krävs (eller framtida MCP-stöd för färgad setinventering). Täckningspaginering räcker inte för exakt setlager. Bevara färg-ID och antal, utan spares om inte uttryckligen valda. Blockera falsk fullständig täckning; approximativa mould-varianter kräver uttryckligt tillåten approximation.
- Sökbudget/complete=false är inte bevis på fysisk omöjlighet. Diagnostisera först; ändra inte användarens krav för att få ett PASS.
- Konstruktionsvolym är konservativ AABB; reservera enbart verkligt tomma områden, inte geometri som senare ska monteras där.
- Ingen generell omgruppering av exporterade STEP-rader utanför motorns verifierade sekvens; välj pedagogiska steg före commit. Renderer-gränser måste kontrolleras; ändra inte byggordningen för att kringgå dem.
- Hostparitet, långa MPD-payloads, faktisk bildåtkomst, persistent state och fysisk Studio-/provbyggnadsacceptans är inte verifierade genom detta beslut.

## Migreringsgräns

DEV-017A–D fastställde kandidat och kontrakt. DEV-017E byter aktiv canonical-källa, resurser, build/CI och dokumentation till MCP-first. Pre-cutover-baseline: 8fd8a7d3e6fc363eef3f1c29111377f62cf8ee7e (PR #41). Ingen automatisk driftfallback. Publicering kräver passerade tekniska releasegrindar. Ägarbeslut: praktiska manuella tester i F får genomföras efter release och rapporteras som ej verifierade tills de utförts.
