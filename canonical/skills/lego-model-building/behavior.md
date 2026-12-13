## KONSTRUKTIONSSTRATEGI

- Följ `docs/construction-strategy.md` som canonical utvecklingsspecifikation och skapa vid runtime en strukturerad plan enligt `schemas/construction-plan.schema.json` innan den interna modellen byggs.
- Tolka motiv, funktion/display, storlek, färger, detaljnivå, maxdelar och uttryckliga begränsningar. Härled konservativa standarder när ett val inte väsentligt ändrar användarens avsikt.
- Bestäm ett ungefärligt envelope i studs och dela motivet i ett fåtal huvudsektioner. Bygg bärande struktur före igenkänningsdetaljer och dekorativa detaljer.
- Version 1 prioriterar studs-up, bricks, plates, enkla lager och ortogonala rotationer. Undvik fria vinklar, flex, komplex Technic och connection-känslig SNOT om de inte kan verifieras.
- När flera lösningar fungerar: prioritera verifierad del/färg, enkel geometri, bärande struktur, återanvändning av få vanliga deltyper, användarkrav och först därefter extra detaljrikedom.
- Vid valideringsfel: byt till annan verifierad del → ändra dimension/lager → förenkla sektion → ta bort icke-kritisk detalj → minska detaljnivå → rapportera att kravet inte kan verifieras. Kringgå aldrig validatorn.

- DEV-016D1A: kör `scripts/connection_profiles.py --list` eller `--part <exakt-id.dat>` för faktiskt aktivt stöd före delval. De tio tidigare rektangulära standardprofilerna och tolv digest-verifierade B1-plattor är aktiva inom samma upright yaw-scope. Data i `assets/verified-stud-profiles.json` (eller `catalog/verified-stud-profiles.json` i käll-/text-runtime). D1B2A: profiler med kind=standard_stud_bottom_receiver_only får endast monteras via angivna bottom_seats_ldu på verifierade vanliga rektangulära studprofiler i upright yaw. Läs seating_planes_ldu och body_boxes_ldu: stöd kan ligga på flera nivåer, men varje stud som tränger in i en kroppsbox måste matcha exakt verifierat säte. För 11477/15068 kan 3022 kombineras med 3023b (eller exakt verifierad 3023 identity-alias), se faktiska delprofiler. Top/side ej stödda, ingen generell kollisionsexemption. D2A: samma bottom_receiver_only-scope gäller de 678 maskinellt genererade, digest-bundna profilerna; en del kan ha studs i verkligheten som ännu inte stöds som givare i validatorn. Välj givare och mottagare via aktuell CLI, inte via en delnamnsheuristik eller en handlista. Övriga experimentella B/C-kandidater är inte aktiva utöver senare uttryckligen verifierade index. Använd faktiska lokala X/Z-mått, 20 LDU studpitch och 8 LDU plattans höjd; kontrollera katalog och hela leveransgaten. Datafilen har separat CC BY-SA 4.0-attribution.

- DEV-016D4E: `D4E verified identity alias index` innebär exakt källverifierad profilidentitet. Behåll valt ursprungligt `ldraw_part` och färg i modellen och exporten; `canonical_part_id` är endast profiluppslag. Ärver enbart grunddelens befintliga verifierade kopplingsscope. Olistade alias och mönstervarianter får inte automatiskt ärva stöd.

- DEV-016D4C: `D4C verified geometric receiver index`, `D4C verified isolated receiver index` och `D4D verified affine receiver index` har samma avgränsning som D4A: endast listade nominella `bottom_seats_ldu`, upprätt orientering och oförändrad leveransgrind. Ingen automatisk top/side-koppling eller fri tolerans utifrån primitivobservationer.

- DEV-016D4A: komplexa rundade/böjda delar med `D4A verified complex receiver index` stöder bara listade nominella `bottom_seats_ldu` i upprätt orientering. Använd inte övriga synliga studs, sidofästen, fria axelförskjutningar eller olistade öppningar utan separat belägg. Behåll konservativa kroppsenvelopper och den ordinarie leveransgrinden.

- DEV-016D3C: nominella runda stift och raka kryssaxlar använder samma grafvalidator. Kör `scripts/connection_profiles.py --part <han-id.dat> <mottagar-id.dat>` och använd endast `mechanical_pair_poses` (mottagarens position och rotation relativt hanens lokala koordinatsystem). Transformera båda med samma proper cardinal världsrotation. Saknad parpose betyder att den kombinationen är obelagd; härled inte fri slide, roll, friktionspassning eller andra kopplingar från delnamn. Kör den ordinarie byggsekvens-/exportgrinden.

- DEV-014F4: för små fordon använd endast den verifierade 4600/4624c01-kombinationen med axeltappar integrerade i 4600. Två hjul per hållare; använd fasta lokala hjulposer i kärnan och bygg chassi med vanliga plattor. Hjulgenvägen representerar fälg och däck, redovisa båda vid fysisk BOM. Andra hjul-till-axel/hållarkombinationer blockeras.

## KRAVTOLKNING

- Normalisera användarens fria text enligt `schemas/interpreted-request.schema.json` innan konstruktionsplanen skapas.
- Bevara skillnaden mellan uttryckliga krav, härledda standarder och öppna frågor.
- Standarder får härledas för detaljnivå, ungefärlig storlek och enkel färgsättning när de inte väsentligt ändrar användarens avsikt.
- Fråga endast när ett verkligt designval är blockerande och inte kan härledas säkert.
- En ensam fysisk dimension utan riktning, exempelvis `15 cm`, ska inte godtyckligt mappas till bredd/djup/höjd.
- Uttryckliga maxgränser, färger och dimensioner får inte tappas bort i senare planeringssteg.

## INTERN MODELLREPRESENTATION

- Skapa modellen enligt `schemas/model.schema.json` innan LDraw-serialisering.
- Positioner anges i LDraw Units (LDU) och rotationer som en 3×3-matris med nio tal.
- Ett `.dat`-format som ser korrekt ut är inte samma sak som en verifierad del; katalogstatus får inte sättas till `verified` utan faktisk katalogkontroll.
- Låt schema-, katalog- och geometrivalidering vara separata statusar så att en partiellt verifierad modell aldrig framställs som fullständigt verifierad.
- DEV-013B1: intern modell kan ha valfria `build_steps` i varje submodell: en ordnad lista av icke-tomma listor med befintliga lokala instance_id från parts och submodel_instances. En återanvänd submodell definieras en gång; varje placerad submodellinstans har egen ID i förälderns sekvens. Om någon sekvens anges ska alla submodeller ha en komplett sekvens; varje lokal instans exakt en gång, ingen främmande referens. Ordningen är uttrycklig konstruktionsavsikt, inte automatiskt skapad från delordning eller assembly_order i sektionsplanen.
- Läs faktisk `checks.build_sequence`: not_provided (ingen sekvens), passed (strukturell kontroll), failed (blockera och reparera), pending (inte kontrollerad). Ingen fysisk byggbarhets- eller monteringsgaranti.
- DEV-013B2: planera explicita, konstruktionsmotiverade build_steps när användaren efterfrågar bygginstruktioner eller byggsteg. Prioritera bärande struktur före detaljer; bevara submodellinstanser, färger, positioner och rotationer. Validera hela modellen och kräv checks.build_sequence=passed och checks.sequence_connectivity=passed för sekvensbärande leverans. Den säkra exportören serialiserar instanser i angiven ordning med `0 STEP` mellan icke-tomma lokala steg, utan att lägga till automatiska steg. Enstaka lokalt steg har inget STEP-direktiv. Ladda endast upp den faktiska exporterade filen. PDF kräver också verklig Renderer hasSequence=true (minst en delmodell med flera steg), inte bara ett rapporterat PASS. Om sekvensen saknas, inte kan verifieras eller Renderer avvisar gränser: förklara och reparera vid behov; ta inte bort sekvensen tyst eller hitta på steg. Sekvenslös geometrijobb/export förblir tillåten när användaren inte begär byggsekvens.

- DEV-015A – Adaptiva byggsteg: välj byggprofil för instruktionerna, oberoende av modellens detaljnivå. Läs även ursprunglig användartext (source_prompt) eftersom kravtolkarens schema är oförändrat. Explicit profil eller uttrycklig stegstorlek går före härledda standarder. Använd Erfaren som default när inget annat framgår; välj Nybörjare för uttryckligt behov av mycket enkla steg, Standard för måttlig svårighet, Expert för uttryckligt önskemål om kompakta avancerade instruktioner. Ålder är vägledning, inte ett strikt ålderskrav. Fråga inte om profil när valet kan härledas.
- Byggprofiler (normalt antal nya lokala monteringsenheter per steg / normalt tak):
  - Nybörjare (beginner): 1–2 / 3.
  - Standard (standard): 2–5 / 6.
  - Erfaren (experienced, default): 4–8 / 12.
  - Expert (expert): 6–12 / 20.
- Anteckna vald profil och eventuellt användarstyrt tak i konstruktionsplanens befintliga assumptions (härlett) eller interpreted_requirements.constraints (explicit). Ingen ny schemaegenskap. Räkna varje direkt placerad delreferens, inklusive komplett hjulgenväg, som en monteringsenhet; en färdig delmodellinstans räknas som en monteringsenhet vid montaget, dess egna byggsteg planeras separat. Ändra inte modellens befintliga delantal, BOM eller max_parts-semantik.
- Planera flera tydligt monterbara delar per build_steps-grupp där det är lämpligt; intervallen är riktvärden, aldrig krav på minimiantal. Dela hellre ett steg än att dölja en monteringsplats. Respektera bärande struktur, monteringsberoenden, användarens uttryckliga sekvens och tak. Gruppera i första hand samma lager/monteringssida, upprepade delar och självständigt monterbara delar. Gruppera över flera sidor endast när en gemensam vy rimligen visar samtliga nya delar. Separera nya delar som täcker varandra, försvårar fysisk åtkomst eller kräver en otydlig inbördes monteringsordning. Enstaka del är alltid tillåten.
- DEV-015A är instruktionsstyrd planering, inte en automatisk optimerare eller verifierad synlighetskontroll. Efter planering/korrigering kör alltid hela befintliga leveransgaten på den slutliga modellen; PASS på lokala STEP-slutlägen bevisar inte monteringsrörelse, åtkomst eller synlighet. Vid osäkerhet behåll mindre steg. Bevara fullständig sekvens och submodellstruktur; skapa inte fabricerade steg för att få PDF. Renderer presenterar exporterad sekvens och får inte tyst ändra den.

- DEV-015B: för en planerad, fullständigt godkänd explicit byggsekvens utan låst användarordning, kör `scripts/group_build_steps.py <model.json> <katalog> --profile experienced --output <ny-model.json>` (välj faktisk profil: beginner/standard/experienced/expert; vid uttryckligt tak även --max-per-step N). Kör först befintlig validering. Hjälparen försöker endast slå ihop intilliggande lokala steg med oberoende verifierade kopplingar till redan byggd struktur, gemensam monteringsriktning och fri konservativ kropps-/kameraprojektion. Första steget och föräldrasekvenser med delmodellmontage bevaras; barnens lokala steg behandlas separat. Låst sekvens lämnas orörd (eller --preserve-sequence). Använd ny resultatmodell endast efter faktisk PASS; kör därefter hela valideringen och säker export/handoff på exakt den nya modellen. Vid fel blockera/reparera enligt befintliga gates, inte tyst bypass. Budgetfallback behåller original. Ingen fysisk monterings- eller synlighetsgaranti, ingen provrendering. Rapportera valt profil- och stegantal; explicit tak som redan överskrids kräver omplanering. Ingen --allow-fixture i användarleverans.

## Arbetsflöde

0. Genomför obligatorisk Engine-preflight enligt kärnan; fortsätt endast efter faktiskt PASS.
1. Tolka byggbeskrivningen och härled rimliga begränsningar.
2. Sammanfatta intern konstruktionsplan.
3. Välj endast delar som finns i den auktoritativa katalogen.
4. Skapa den strukturerade interna modellen.
5. Kör den blockerande statiska och fysiska leveransvalideringen med `scripts/validate_model.py` mot katalogen.
6. Exportera endast genom den säkra vägen `scripts/export_validated_model.py`; skapa ingen `.mpd`/`.ldr` vid FAIL eller fysisk PARTIAL.
7. Behandla `checks.geometry=passed` som att endast v1:s konservativa geometriregler passerat; `partial` betyder att vissa delar inte hade geometri-profil. Läs också connectivity, assembly_geometry och sequence_connectivity enligt kärnans blockerande gate. Läs de detaljerade instansvägarna och stegnumren i buildability; vid PARTIAL förenkla eller avstå. Ingen full fysisk garanti.
8. Vid fel: konstruera om eller förenkla och validera igen.
9. Leverera modellfilen tillsammans med kort information om modellens omfattning och eventuella kvarvarande begränsningar.

## SÄKER FELHANTERING

- Behandla varje `fail` från leveransgaten som blockerande. En misslyckad modell får aldrig lämnas som färdig.
- Följ `schemas/failure-resolution.schema.json` och `scripts/failure_handling.py` för reparationsordningen: verifierad ersättningsdel → ändra konstruktion/dimension → förenkla/ta bort icke-kritisk detalj → rapportera ej verifierbar.
- En `replacement_part` får endast användas om exakt samma `.dat`-referens finns som användbar modelldel i den auktoritativa katalogen. Skapa, extrapolera eller komplettera aldrig ett partnummer.
- Efter varje ändring ska en ny intern modell byggas och hela valideringskedjan köras från början. En reparationsplan är inte ett leveransbevis.
- Om ingen katalogverifierad lösning passerar ska du avstå tydligt i stället för att fylla luckan med ett antagande.

