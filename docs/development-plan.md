# Utvecklingsplan – LEGO-modellbyggare för Stud.io

## Ny utvecklingsinriktning (DEV-017)
Från 2026-12-20 styr [MCP-first 2.0-planen](mcp-v2/plan.md) och [målarkitekturen](mcp-v2/architecture.md) ny utveckling. DEV-016D/E pausas; historiska planer och grindar nedan bevaras för den oförändrade legacy-runtime.

## Projektmål

Bygg en GPT som tar emot en textuell beskrivning av ett LEGO-bygge och producerar en digital modellfil som kan öppnas i BrickLink Stud.io.

GPT:n ska prioritera korrekthet framför kreativ frihet:

- endast verifierade, verkliga LEGO/LDraw-delar får användas,
- inga påhittade artikelnummer eller delreferenser får förekomma,
- modellen ska använda giltig LDraw-syntax,
- användaren ska kunna öppna resultatet i Stud.io och därifrån själv skapa bygginstruktioner.

## Rekommenderad projektprofil

`zip_first_advanced`

Skälet är att lösningen behöver:

- canonical GPT-instruktion,
- strukturerad mellanrepresentation av modellen,
- scripts för validering och export,
- tester/evals,
- katalogdata eller katalogindex för verifiering,
- Chat ZIP och Custom GPT som separata distributioner från samma beteendekontrakt.

## Version 1 – avgränsning

Version 1 ska kunna:

1. ta emot en fri textbeskrivning,
2. härleda rimliga byggbegränsningar,
3. planera modellen som delmodeller/sektioner,
4. välja delar endast ur verifierad katalog,
5. placera delar i LDraw-koordinater med rotation,
6. validera delreferenser och syntax,
7. exportera `.ldr` eller `.mpd`,
8. leverera modellfilen till användaren,
9. rapportera osäkerheter i stället för att hitta på delar.

Version 1 behöver inte:

- generera en färdig PDF-byggmanual,
- bevisa full mekanisk hållfasthet,
- optimera mot global lägsta kostnad,
- garantera att varje del/färg-kombination historiskt har sålts av LEGO,
- simulera fysik.

---

# Stegvis utvecklingsplan

## Steg 1 – Skapa projektgrund och canonical kontrakt

### Mål

Skapa projektstrukturen och definiera GPT:ns kärnbeteende.

### Leverans

- `gpt-project.yaml`
- `PROJECT.md`
- `README.md`
- `STATUS.md`
- `project-status.yaml`
- `docs/development-plan.md`
- canonical instruktion
- grundläggande capability-kontrakt
- initial Chat/Custom-GPT-struktur

### Centrala regler

Canonical instruktionen ska bland annat slå fast:

- aldrig hitta på en LEGO-del,
- aldrig hitta på ett LDraw-filnamn,
- använd endast katalogverifierade delreferenser,
- valideringsfel ska leda till omkonstruktion eller tydlig varning,
- Stud.io är målmiljön för fortsatt visuell granskning och instruktionstillverkning.

### Klart när

- projektet går att bygga som projekt-ZIP,
- grundläggande lint passerar,
- status och plan är synkroniserade.

---

## Steg 2 – Definiera intern modellrepresentation

### Mål

Skapa ett strukturerat mellanformat så att GPT:n inte behöver skriva LDraw direkt från fri text.

### Föreslagen struktur

Modellen bör minst kunna representera:

- metadata,
- användarkrav,
- modellens uppskattade dimensioner,
- delmodeller,
- delar,
- LDraw-del-ID,
- färg-ID,
- position X/Y/Z,
- rotationsmatris,
- valideringsstatus.

### Leverans

- JSON Schema för intern modellrepresentation,
- exempelmodell,
- dokumenterad mapping till LDraw.

### Klart när

- giltiga exempel passerar schema-validering,
- ogiltiga part-referenser och ofullständiga placeringar kan upptäckas.

---

## Steg 3 – Bygg verifierad delkatalog

### Mål

Skapa den auktoritativa katalog som GPT:n får välja delar från.

### Princip

LDraw-biblioteket används som primär sanningskälla för exportens delreferenser.

Katalogen bör åtminstone innehålla:

- LDraw-filnamn,
- delnamn,
- delkategori,
- eventuellt LEGO Design ID när det går att mappa säkert.

### Leverans

- katalogbyggarscript,
- kompakt katalog/index som lämpar sig för runtime,
- dokumentation av källa och versionshantering.

### Klart när

- en refererad del kan verifieras deterministiskt,
- okända delar avvisas,
- GPT:n aldrig behöver gissa filnamn.

---

## Steg 4 – Implementera LDraw-export

### Mål

Konvertera den interna modellen till syntaktiskt korrekt `.ldr` eller `.mpd`.

### Leverans

- exportscript,
- stöd för LDraw typ-1 part lines,
- färg,
- position,
- rotationsmatris,
- submodels för `.mpd`,
- deterministisk output.

### Klart när

- flera testmodeller exporteras,
- exporterad syntax valideras,
- filer går att öppna i en LDraw-kompatibel miljö.

---

## Steg 5 – Implementera statisk modellvalidering

### Mål

Stoppa fel innan användaren får modellfilen.

### Kontroller

Minst:

- varje del finns i katalogen,
- varje delrad har giltigt format,
- färg-ID är syntaktiskt giltigt,
- koordinater och rotationer är numeriskt giltiga,
- submodels refereras korrekt,
- inga uppenbara saknade referenser finns.

### Leverans

- validator,
- maskinläsbar valideringsrapport,
- tydliga felmeddelanden.

### Klart när

- avsiktligt felaktiga modeller blockeras,
- korrekta testmodeller passerar.

---

## Steg 6 – Lägg till konstruktionsstrategi

### Mål

Ge GPT:n en konsekvent metod för att omvandla text till LEGO-geometri.

### Arbetsgång

GPT:n ska:

1. tolka användarens mål,
2. uppskatta skala,
3. identifiera huvudvolymer,
4. dela upp modellen i sektioner,
5. välja enkla och robusta LEGO-tekniker,
6. prioritera vanliga delar,
7. bygga från bärande struktur till detaljer,
8. skapa intern modellrepresentation,
9. validera,
10. konstruera om vid fel.

### Klart när

GPT:n kan beskriva och strukturera flera enkla modelltyper på ett reproducerbart sätt.

---

## Steg 7 – Skapa första end-to-end-modellen

### Mål

Bevisa hela kedjan på ett enkelt bygge.

### Rekommenderat testobjekt

En liten enkel modell, exempelvis:

- pall,
- bord,
- enkel låda,
- liten stuga,
- enkel bil.

### Flöde

Textbeskrivning → intern modell → katalogvalidering → LDraw-export → slutlig modellfil.

### Klart när

- GPT:n kan generera filen från ett textkrav,
- alla delar verifieras,
- filen kan öppnas i Stud.io utan manuell syntaxreparation.

---

## Steg 8 – Lägg till geometriska grundregler

### Mål

Minska risken för delar som är giltiga var för sig men placerade på orimliga sätt.

### Första regeluppsättning

- stud-grid,
- brick/plate-höjder,
- grundläggande ortogonala rotationer,
- undvik uppenbara överlappningar,
- enkel kontroll av närliggande bounding boxes,
- konservativa byggtekniker i första versionen.

### Viktig avgränsning

Detta är inte en full fysikmotor.

### Klart när

vanliga uppenbara placeringsfel upptäcks automatiskt.

---

## Steg 9 – Testa Stud.io-kompatibilitet systematiskt

### Mål

Verifiera att exporter fungerar i den faktiska målmiljön.

### Testfall

Minst:

- enkel modell,
- modell med flera färger,
- modell med submodels,
- modell med rotation,
- modell med många delar.

### Leverans

- kompatibilitetsrapport,
- dokumenterade begränsningar,
- korrigeringar i exportformatet vid behov.

### Klart när

testfilerna öppnas korrekt i Stud.io.

---

## Steg 10 – Förbättra användardialog och kravtolkning

### Mål

Göra GPT:n användbar utan att användaren behöver förstå LDraw.

### Exempel på naturliga krav

- “ungefär 20 studs bred”
- “max 300 delar”
- “mest röd och svart”
- “en enkel modell för ett barn”
- “mer displaymodell än leksak”
- “håll den kompakt”

GPT:n ska härleda rimliga tekniska val där det går och endast fråga om verkliga designval som inte kan härledas.

### Klart när

flera olika formuleringar leder till konsekvent strukturerade modellkrav.

---

## Steg 11 – Hantera misslyckad konstruktion säkert

### Mål

Säkerställa att modellen aldrig löser problem genom hallucination.

### Regler

Vid problem ska GPT:n i denna ordning:

1. försöka välja annan verifierad del,
2. ändra konstruktionen,
3. förenkla detaljen,
4. förklara begränsningen.

Den får inte:

- skapa ett nytt partnummer,
- anta att en del existerar,
- märka en overifierad modell som färdig.

### Klart när

evals visar att GPT:n avstår eller konstruerar om i stället för att hitta på delar.

---

## Steg 12 – Evals och regressionstester

### Mål

Mäta de viktigaste kvalitetskraven.

### Eval-kategorier

- hallucinerade delar,
- ogiltiga LDraw-referenser,
- syntaxfel,
- användarkrav som tappas bort,
- för stora modeller,
- otillåtna förenklingar,
- robusthet vid vaga beskrivningar,
- korrekt avstående när konstruktionen inte kan verifieras.

### Klart när

kritiska testfall passerar och blockerande regressioner kan upptäckas automatiskt.

---

## Steg 13 – Chat ZIP-runtime

### Mål

Bygga en komplett portabel Chat-version.

### Leverans

- Chat ZIP,
- `START-HERE.md`,
- runtime-instruktioner,
- nödvändiga schemas/scripts/katalogdata,
- validerad manifeststruktur.

### Klart när

en ny konversation kan använda ZIP-filen och genomföra kärnflödet utan projektets utvecklingsfiler.

---

## Steg 14 – Custom GPT-distribution

### Mål

Bygga motsvarande Custom GPT från samma canonical kontrakt.

### Fokus

Identifiera vilka delar av kärnflödet som fungerar direkt och vilka som begränsas av Custom GPT-miljön.

### Leverans

- kompilerad Custom GPT-instruktion,
- knowledge-filer,
- capabilities-dokumentation,
- explicit lista över runtime-skillnader.

### Klart när

Custom GPT-versionen valideras utan att beteenderegler tappas bort.

---

## Steg 15 – Runtime parity och projekt-hygiene

### Mål

Säkerställa att Chat ZIP och Custom GPT följer samma kärnkontrakt.

### Kontroller

- kritiska regler finns i båda,
- samma delvalideringsprincip gäller,
- samma avståenderegel gäller,
- inga gamla temporära filer finns,
- genererade distributioner ligger inte bland canonical källor,
- status och dokumentation är uppdaterade.

### Klart när

parity- och hygiene-kontroller passerar eller endast har dokumenterade icke-blockerande varningar.

---

## Steg 16 – GitHub Actions CI och releasebygge

### Mål

Automatisera kvalitetssäkring och paketering.

### CI bör köra

- lint,
- schemas,
- unit tests,
- evals,
- project hygiene,
- build,
- distributionsvalidering.

### Release

GitHub Release-taggen ska styra versionsnumret i releaseartefakterna.

### Klart när

CI passerar och en testrelease kan bygga kompletta artefakter automatiskt.

---

## Steg 17 – Release candidate

### Mål

Skapa första kompletta RC-versionen.

### Leverans

- projekt-ZIP,
- Chat ZIP,
- Custom GPT-paket,
- checksummor,
- release-readiness-rapport,
- kända begränsningar.

### Klart när

inga blockerande valideringsfel återstår.

---

## Steg 18 – Stabil version 1.0

### Mål

Släppa en stabil första version efter praktisk Stud.io-verifiering.

### Release gate

- verifierade delar,
- fungerande LDraw-export,
- Stud.io-kompatibilitet,
- evals passerar,
- runtime parity bedömd,
- final project hygiene passerar,
- dokumenterade begränsningar är acceptabla.

---

# Möjliga funktioner efter version 1

Dessa ska inte blockera första releasen:

- verifiering av att del + färg faktiskt har producerats,
- BrickLink/Rebrickable-ID-mappning,
- användarens egen delsamling,
- begränsning till delar från ett visst set,
- kostnadsoptimering,
- minimering av ovanliga delar,
- mer avancerad kollisionsdetektion,
- connection-point-analys,
- stabilitetsanalys,
- Technic-konstruktioner,
- gångjärn och fria vinklar,
- automatiserad modellrendering,
- automatisk öppning/testning i Stud.io där tekniskt möjligt.

# Övergripande kvalitetsprincip

Den viktigaste invarianten för hela projektet är:

> En modell får aldrig levereras som verifierad om den innehåller en delreferens som inte kan bekräftas mot den auktoritativa katalogen.

När verifiering misslyckas ska systemet konstruera om, förenkla eller tydligt avstå.

## Efterföljande migration
Produktsteg 1–18 är historisk status. Aktuell migration och återstående gates finns i `docs/migration-1.6.33/plan.md`.

## Fortsatt utveckling – separat runtime-Engine

DEV-01–05 följer [runtime-Engine-kontraktet](runtime-engine-contract.md). DEV-01 dokumenterar arkitektur och inventering, DEV-02 implementerar och verifierar paketet, DEV-03 integrerar preflight, DEV-04 integrerar release och DEV-05 verifierar faktisk ChatGPT Chat-körning.

## DEV-013 – valfri integration med mcp-lego-renderer
Renderer-projektets DEV-013 har DEV-012 som formellt beroende. Ägaren 2026-12-08 vill påbörja förberedande builder-arbete nu; inte avskriva rendererns kvarvarande liveacceptans. Builderns egna DEV-04/05 och manuella Studio-gates följs separat.
- DEV-013A: frivillig MCP v2-handoff efter oförändrad validerad export, exakt lokal SHA/bytekontroll och version/receipt/readback, kostnadsgrind, säkert fallback utan MCP, projicera alla fem runtimes; offline test av faktiskt exporterad fil och syntetiska receipts, CI på officiell katalog och sju ZIP. Ingen ny network dependency, live mutation, release eller Modal. Tekniskt COMPLETE efter CI 48136574850 och 48136557180; hostacceptans kvar i C.
- DEV-013B1: valfri intern byggsekvens per delmodell, komplett eller helt utelämnad, exakt lokal instanstäckning och blockerande validering. Befintlig modell utan sekvens oförändrad. B1 blockerade sekvensbärande export explicit till B2. CI för samtliga fem runtimepaket och Engine. Tekniskt COMPLETE efter CI 48138966636 och 48138927788.
- DEV-013B2: serialisera verifierad sekvens till LDraw STEP med oförändrad geometri och delmodellreferenser/färgarv, deterministisk ordning, testa faktisk Renderer-parser och expanderade steggränser. B1:s temporära exportblockering ersatt med deterministisk STEP-serialisering; sekvensvalidering förblir blockerande. Ingen påhittad sekvens eller fysisk garanti. Tekniskt COMPLETE efter CI 48140957220 och 48140919463; faktisk versionslåst Renderer-parser PASS med fixture-bibliotek. Liveacceptans kvar i C.
- DEV-013C: faktisk värdacceptans med riktig cirka 100-delars modell från Modellbyggaren (validerad official_release, faktisk export), exakt versionsbunden upload och, efter separat kostnadsgodkännande, PNG/PDF/BOM/JSON, jämförelse i Studio av operatör. Först därefter samlad DEV-013 i Renderer efter DEV-012. Se [integrationskontrakt](renderer-integration.md).

DEV-013C: teknisk liveacceptans PASS inom verifierat scope; [evidens](dev-013c-live-acceptance.md). Fullständig JSON/Studio kvar. Ingen omdefinition av done-kriterier. Separat PDF-förbättring i Renderer.

## DEV-014 – Fysisk sammanfogning och byggbarhetsvalidering
Ägarprioritering 2026-12-10. [DEV-014 design, delsteg och acceptans](dev-014-buildability-validation.md): A evidensbundna profiler/matchning, B expanderad kopplingsgraf och kroppskollision, C lokal sekvens/montering, D blockerande validerings- och reparationsloop, E integrerad acceptans i fem runtimes + Engine. F/G senare separat beslut för bredare profiler/stabilitet/Renderer. Default sammanhängande fysisk konstruktion; tydlig partial/unsupported, ingen generell fysikgaranti. Planerad, ingen implementation ännu. Nästa A efter planens CI och merge. DEV-013C och tidigare release-/värdgrindar kvar.

DEV-014A COMPLETE offline: [explicit connection profiles](dev-014a-connection-profiles.md) for 3001.dat/3003.dat/3020.dat, CI 48590194741 PASS with actual official 2026-11 evidence (15 unique DAT dependencies pinned), five runtime packages and Engine tests PASS, independent downloaded ZIP integrity/parity and primitive smoke PASS. No export or Renderer change. Next DEV-014B after PR #16 merge and latest green checks.

DEV-014B COMPLETE offline: [kopplingsgraf och separat diagnostik](dev-014b-connectivity-graph.md), official CI 48595060054 PASS, oberoende artefaktgranskning och faktisk diagnostik i fem runtimepaket + Engine PASS. Legacy Studio-fixture: 4 delar, 2 komponenter, BV101, exportgate oförändrad. Nästa DEV-014C efter merge PR #17 och gröna checks.

DEV-014C COMPLETE offline: [fysisk byggsekvens](dev-014c-sequence-connectivity.md), official CI 48599389774 PASS, 24 oberoende CLI-körprov i fem runtimepaket + Engine PASS; sju faktiska ZIP verifierade. Sammanhängande slutmodell med felaktigt steg identifieras, korrigerad sekvens godkänns. Ingen exportpolicyändring. Nästa DEV-014D efter merge PR #18 och gröna checks.


DEV-014D COMPLETE offline i PR #19: blockerande fysisk leveransgate, korrigeringsloop och byte-exakt återvaliderad handoff. Official PR-CI 48619555501 PASS, push CI 48619548979 PASS. Sju faktiska ZIP, nio modulhashar, officiell geometrievidens och 150 oberoende CLI-entrypoint-prov i fem runtimepaket + Engine PASS; sju rapporter byte-identiska mellan alla sex. Nästa DEV-014E efter merge och gröna checks. Ingen release, Renderer-ändring eller Modal. Se [DEV-014D](dev-014d-delivery-gate.md).


DEV-014E tekniskt COMPLETE offline i PR #20: official CI 48623469264 PASS, push CI 48623453626 PASS. 14/14 referenser i sju faktiska ZIP (448 CLI-anrop); oberoende lokal omkörning 448/448 PASS och 247 evidensfiler byte-identiska. Samtliga 13 runtime-moduler oförändrade från DEV-014D. Fysisk provbyggnation/Studio not_run; samlad manuell acceptans återstår. Ingen runtime-/release-/Renderer-ändring. DEV-014F/G fortsatt deferred, separat ägarbeslut. Se [DEV-014E](dev-014e-reference-acceptance.md).


DEV-014F0 förstudie COMPLETE i PR #21: official CI 48626019613 PASS, push CI 48626007698 PASS, separat källaudit 48626019699 PASS. 3 310 direkta katalogmatchningar och 19 190 rått nåbara kandidater av 25 235 officiella del-ID; inte verifierad fysisk täckning. Tre produktionsprofiler oförändrade. Historisk förstudie; tidigare F1–F6-plan ersatt av förenklad experimentplan nedan. DEV-014E fysisk/Studio not_run kvar, G deferred. Se [DEV-014F0](dev-014f-shadow-study.md).


Ägarbeslut 2026-12-10: förenklad experimentell DEV-014F-plan ersätter F1–F6 med F1 (läsare/arv), F2 (studmatchning), F3 (integration/paket) och F4 (hjul/övriga kopplingar). Ingen separat datarelease, avancerad licenshantering eller förvaltning. Pinned upstream och CC BY-SA-attribution bevaras. F1 COMPLETE som avgränsat läsexperiment i PR #21: 18 ID, 313 cylinderkandidater, 12 candidate/6 partial, oberoende treprofil-orakel PASS, två byte-identiska körningar; official CI 48632438018, push 48632419090 och källaudit 48632438066 PASS. Tre produktionsprofiler oförändrade. Nästa F2 efter merge. Se [DEV-014F](dev-014f-shadow-study.md).

DEV-014F2 COMPLETE (experiment): sju nya plattor, totalt tio testade standardstudsprofiler. Faktisk pinned Shadow/LDraw-evidens och 438 graph-fall PASS; 110 studs/60 undersidesrör verifierade. Official CI 48634426184, push 48634416484 och källaudit 48634426060 PASS. Befintliga tre produktionsprofiler och leveransgate oförändrade. Nästa F3: integrera och paketera enkel data/attribution, full regression. Fysisk/Studio-acceptans fortsatt not_run. Se [DEV-014F](dev-014f-shadow-study.md).

DEV-014F3 COMPLETE offline: tio ordinarie nominella standardstudsprofiler, liten JSON med sju nya plattor, originallicens och attribution. Official CI 48641895489 PASS, push 48641861511 PASS, pinned-source 48641895565 PASS. 21/21 referenser per paket (679 CLI-anrop i sju ZIP), oberoende lokal omkörning 679/679 och 359 evidensfiler byte-identiska. Två nya LDR-exporter med exakt BOM/STEP, fem negativa fall blockeras inklusive stale export/handoff. Fysisk/Studio not_run; inga ändringar i Renderer, release eller distributionsmotorpin. Nästa F4: verifierad hjul-/axel-/hållarkombination efter merge.


DEV-014F4 COMPLETE offline (avgränsad hjulpilot); förenklad F0–F4-plan slutförd tekniskt. Tio studprofiler + 4600/4624c01, exakt fyra hjulkanter i racer, 9 LDraw-instanser/13 lösa delar, sju byggsteg. Faktisk källaudit 48648029198, official CI 48648029096, push 48648018231 PASS. 28/28 referenser i sju ZIP, 917 CLI-anrop; lokal omkörning 917/917, 464 byte-identiska evidensfiler. Fysisk/Studio/rullning not_run. Nästa: fysisk provbyggnation och Studio-acceptans för racer och DEV-014E, G deferred.


DEV-015 – [Adaptiva byggsteg](docs/dev-015-adaptive-build-steps.md): ägarbeslut om Nybörjare/Standard/Erfaren (default)/Expert. DEV-015A COMPLETE offline: official CI 48731310246 och push CI 48731304309 PASS, sju faktiska ZIP verifierade, fem runtimepaket med exakt profilpolicy, 28/28 referenser per mål (917 CLI-anrop), 463 tidigare evidensfiler byteidentiska. Nästa DEV-015B efter merge PR #25 och gröna checks. DEV-015B deterministisk konservativ sammanslagning, DEV-015C faktisk modell-/PDF-acceptans planerade. Befintliga format, fysiska gates, delantal och Renderer oförändrade; tidigare fysisk/Studio-acceptans kvarstår.


DEV-015B COMPLETE offline: official CI 48733234822 och push CI 48733225795 PASS, sju faktiska ZIP med identisk helper, 28/28 tidigare referenser per paket (917 CLI-anrop), 49/49 oberoende racer-CLI-prov med identisk modell/export/handoff (7→6 steg), separat profilprov 7→4/3/2/2 steg, säker export PASS. Nästa DEV-015C efter merge PR #26 och gröna checks. Se [DEV-015](docs/dev-015-adaptive-build-steps.md). DEV-015C kvarstår; ingen release, Renderer-ändring eller Modal.


DEV-015C och DEV-015 A–C COMPLETE offline: official CI 48787170969 (validate + adaptive-pdf) och push 48787162273 PASS, sju faktiska ZIP, 140/140 profil-/modellfall (672 nya CLI-anrop), 917 tidigare CLI-prov, 463 byteidentiska referensfiler. Racer 7→6, större modeller 57→8 och 61→19 expanderade steg, sex faktiska PDF:er 108 sidor (104 unika visuellt granskade), 281 bildplaceringar inom sidor. Ägare mergar PR #27 efter gröna checks; release/liveacceptans separat. Fysisk/Studio/värdföljsamhet not_run. Se [DEV-015](docs/dev-015-adaptive-build-steps.md). Ingen release, Renderer-ändring eller Modal.

## DEV-016 – Brett stöd för LEGO-sortimentet (reviderad plan)
Ägarförtydligande 2026-12-11: stöd för de flesta LEGO-delar, 60312 endast regression. [DEV-016](dev-016-practical-connection-coverage.md) planerar A katalogövergripande baseline och återanvändningsbeslut, B studfamiljer i batch, C generella mekaniska kopplingar, D produktionsintegration/gapstängning, E bred acceptans och distribution. Föreslagna produktmål: minst 80 % verifierat användbara normaliserade deltyper och minst 95 % instansviktad användbarhet i fryst representativ setkorg; 100 % katalogklassificering, inte påstådd verifiering. Mätbarhet och genomförbarhet fastställs i A; inget tyst sänkt mål. Nästa DEV-016A. Ingen produktionskod, exportgate, version, Renderer eller Modal ändras. Plan-CI återstår; tidigare manuella grindar bevaras.

Ägarbeslut 2026-12-11: GPL-3.0 är accepterat för DEV-016; pyldraw3 får väljas som beroende om tekniskt bäst. Ingen separat licensutredning eller ny godkännandegate. Behåll källnotiser/licenser och versionspin; ägaren hanterar övriga distributionsvillkor före distribution. Valet verifieras tekniskt i DEV-016A; ingen dependency införd ännu.

DEV-016A påbörjad efter merge PR #28: [katalogbaseline och jämförelse](dev-016a-catalog-baseline.md). Hela officiella katalogen klassificeras konservativt, pyldraw3 1.8.0 fixerad commit provas i research-CI; tio preliminära set, omappade delar och spares särredovisas. Normaliserad fysisk nämnare, mapping, viktad verifiering, faktisk CI och återanvändningsbeslut återstår. Ingen produktionsändring. Detta var startstatus; se slutstatus nedan.

DEV-016A slutverifiering i PR #29: [research/evidens och teknikbeslut](dev-016a-catalog-baseline.md). CI 48848868240/48848868248 PASS. 25235 rå-ID, 9190 normaliserade single-part-kandidater, 11899 inventeringsenheter (370 verifierade, 3,1095 %). Fryst korg och korrigerad disjunkt statuspartition incheckade; ny replay-CI återstår. Välj pinnad pyldraw3 vid build-time, inte direkt runtimevalidering: mekaniska kontrastfall visar confirmed contacts trots felvändning/penetration/kollision. Mål 80/95 kvarstår. Ingen produktionsändring eller release. Detta var slutverifieringens utgångsläge; se slutstatus nedan.

**DEV-016A COMPLETE (offline), 2026-12-11.** Slutverifierad commit `22d10ec4ec4b8f4ad821b393ebf79da461688ddc`; [research](https://github.com/erland/gpt-lego-builder/actions/runs/48850455857) och [CI](https://github.com/erland/gpt-lego-builder/actions/runs/48850455807) PASS. Fryst mätproxy, inventeringssnapshot och partitioner reproducerade; 25235 rå-ID, 9190 normaliserade single-part-kandidater, 370/11899 verifierade plain-designenheter (3,1095 %). [Mätresultat, begränsningar och teknikbeslut](dev-016a-catalog-baseline.md). Välj pinnad pyldraw3 som build-time kandidatgenerator, behåll oberoende runtime-kollisions-/sekvensgrindar. 28/28 referensfall och 20/20 adaptiva fall i project-ZIP PASS, sju distributionspaket kontrollerade enligt förenklad CI. 80/95-målen kvarstår; ingen ny produktionsprofil, release eller fysisk/Studio-acceptans; full manuell matris/PDF och releaseflöde ej provkörda. Nästa DEV-016B i ny PR efter merge av #29. Avslutscommit endast dokumentation/status.

DEV-016B påbörjad efter merge av PR #29: [batchkompilator och första studfamiljen](dev-016b-stud-compiler.md). B1 återanvänder pinnad pyldraw3 och hela katalogens normalisering, verifierar en strikt rektangulär familj med oberoende Shadow-/geometri-/graforakel. 11477/15068 i extraction-regression, ej produktionsgodkända. Ny ändringsstyrd CI; faktisk resultatgranskning och B2 bredare studfamiljer återstår. Ingen produktionsändring/release.

DEV-016B B1 verified offline: CI 48852631320 and compiler 48852631236 PASS; 9190 physical roots, 20 experimental rectangles (12 new), 140 graph tests. B2A in progress in PR #30: generalized bottom-face candidate evidence for tiles/curved slopes incl 11477/15068, independent Shadow/geometry and nominal lower-support positive/negative witnesses. No production activation; full catalogue replay and broader families remain. See [DEV-016B](dev-016b-stud-compiler.md).

DEV-016B B2A verifierad: CI 48855724908 och compiler 48855724750 PASS; 14 av 32 del-ID, 952 nominella monteringsfall inklusive nedersta planet 11477/15068. B2B påbörjad i PR #30 med sex orienterade yttre face frames, male/receiver och konservativ oberoende ytgeometri; faktisk CI och helkatalogreplay kvarstår. Ingen produktionsaktivering. Se [DEV-016B](dev-016b-stud-compiler.md).

DEV-016B B2B CI 48856620229/48856620260 PASS, men låg yield (9/85, 0 male). B2C korrigerar pyldraw3 primitive/authored-axelkonventioner med oberoende rigid stud.dat-traversering och samma geometri-/montagekontroller, breddar urval till Brick/Plate/Tile/Slope Brick/Bracket. Svagare receiver-evidens vid legacy parser-unresolved särredovisas, aldrig produktionsgodkänd. Faktisk B2C CI och helkatalogreplay återstår. Se [DEV-016B](dev-016b-stud-compiler.md).

**DEV-016B COMPLETE (offline), 2026-12-11.** [Full katalogresearch](https://github.com/erland/gpt-lego-builder/actions/runs/48862591784) och [ordinarie CI](https://github.com/erland/gpt-lego-builder/actions/runs/48862591802) PASS på c91accb2. 4570 studkandidater, 2706 experimentella witness-ID (2336 oberoende, 370 svagare-only), 143 sidostud-ID, 438872 nominella monteringsfall. Fryst korg 4402/11899 strict exact-ID potential (37,0 %), inte produktionscoverage. B1/B2A replay och probe/full record equality PASS; hela oriented second sweep not_run. 9 avvisade evidensfel; målen 80/95 oförändrade och återstående gap till D/E. Ingen produktionsaktivering, fysisk acceptans eller release. Full research återställd till manuell körning; fokuserad PR-CI kvar. Nästa: DEV-016C efter merge av #30. Se [slutverifiering](dev-016b-stud-compiler.md).

**DEV-016C COMPLETE (offline), 2026-12-12.** [Full katalogresearch](https://github.com/erland/gpt-lego-builder/actions/runs/48938934771) och [ordinarie CI](https://github.com/erland/gpt-lego-builder/actions/runs/48938934770) PASS på e910f7cc. 9190 roots +2 referenser, 403 mekaniska nominal-ID, 1887 nominella par, 474 conditional friction, 1807 hinge candidates (0 strict hinge pairs). B+C union 2693 raw-ID/2691 roots (29,3 %), 6596/11899 exact-ID opportunity (55,4 %), 7850/11899 inklusive svagare kandidater. Alla sex focused hashes och tidigare pair records bevarade. 2 family evidence errors fail closed. Full study åter manual-only. Ingen produktionsaktivering; elastic fit, clip retention, tyre fit, hinge collision/detents och större gap till D/E. 80/95 målen ej uppnådda eller sänkta. Nästa DEV-016D efter merge av #31. Se [slutverifiering](dev-016c-mechanical-families.md).

DEV-016D påbörjad efter merge av #31: D1A aktiverar avgränsat 12 nya digest-bundna B1-rectangles i befintlig validator, expected 22 rectangles +2 fixed wheel-kit ID. Actual geometry, gate, sequence/export och fem runtime-ZIP + Engine CI kvarstår. Ingen annan B/C-kandidat aktiverad. Se [DEV-016D](dev-016d-production-integration.md).

DEV-016D1R verifierad: automatgenererat kompakt scoped runtime-index valt efter faktisk 122-ID jämförelse, pyldraw3 build-time. D2A påbörjad: generera hela katalogens upright receiver evidence på alla nivåer, prova befintlig grafvalidator, kandidater ej aktiverade ännu. Ingen manuell per-del allowlist. Se [DEV-016D](dev-016d-production-integration.md).

**DEV-016D2A COMPLETE (development branch); D2B1 COMPLETE (offline candidate evidence), 2026-12-12.** D2A 706 active exact IDs including 678 generated receiver profiles, 710 runtime plane witnesses. D2B1 full catalogue CI 48963184741 and research 48963184729 PASS: 1871 supplier candidates, 1563 new IDs, 7772 pair witnesses, actual artifact hashes and profile/record correspondence checked. Supplier candidates not activated. Full supplier regeneration restored to manual-only; final workflow-change CI pending. Next D2B2 common multi-face body/occupancy and runtime integration. No release or physical acceptance. See [DEV-016D](dev-016d-production-integration.md).

D2B2 initial CI 48978447629/48978447637 PASS. Full individual graph replay 1870/1871 IDs, 7768 witnesses, 62 multi-face cases. Shared-map regression excludes 3956 supplier upgrade, retains its receiver; wheel-kit 4600 supplier candidate also excluded. Prepared expectation 1869 candidates (1563 new, 306 upgrades), no activation. Focused preparation PASS; complete shared archival acceptance in existing B workflow pending. See [DEV-016D](dev-016d-production-integration.md).
