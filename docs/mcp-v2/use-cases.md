# DEV-017C – Användningsfall, visuella kontroller och byggprofiler

Kandidat för MCP-first 2.0; aktiveras först vid DEV-017E. Gemensam operativ kärna i [kandidatinstruktionen](target-behavior.md) och [konstruktionsflödet](construction-workflow.md). Detta är instruktioner för Modellbyggaren, inte en ny fysisk validator. De tre arbetslägena använder samma motor och leveransgrindar.

## Välj arbetssätt utifrån användarens avsikt

| Arbetsläge | Hårt mål | Flexibelt som standard |
|---|---|---|
| Fri originalmodell från text | Explicit funktion, mått, färger, maxantal och övriga uttryckliga krav | Deldesign, detaljer och byggordning inom avsikten |
| Alternativ originalmodell av befintligt set/lager | Samma krav plus faktiskt tillgängliga del-/färgkombinationer och antal | Vilka tillgängliga delar som används, estetisk lösning |
| Modellering från användarens byggbeskrivning | Delidentitet/färg, antal, orientering, relativ placering, delmodell och angiven ordning | Intern metodik för att hitta rätt pose; inte modellens innehåll |

Vid kombination gäller samtliga hårda krav. T.ex. byggbeskrivning + begränsat lager kräver både exakt överensstämmelse och faktiskt lager. Fråga bara vid verksamhetsmässig konflikt som inte kan lösas inom kraven. Använd aldrig en kreativ fallback för att dölja en avvikelse från en exakt referens. En PDF med endast en inspirationsbild innebär inte automatiskt att en exakt byggsekvens är beställd.

### Gemensam kravspårning

Anteckna kortfattat vad som är explicit, härlett och ännu olöst. Exempel: motiv sportbil, max 100 fysiska delar (explicit), 8 studs bredd (härlett om användaren ej krävt annat), hjulupphängning (olöst beroende). Förväxla inte LDraw-instanser, delmodeller och fysiska lagerenheter. En ensam dimension som 15 cm utan riktning är inte automatiskt bredd eller höjd. För större projekt ska krav, delmål och visuella avvikelser följa checkpointen (DEV-017D) och inte ersätta auktoritativt modelltillstånd.

Granska varje avslutad sektion mot ursprungligt mål. En mekaniskt giltig pose kan vara designmässigt fel. Om valet avviker från ett uttryckligt hårt krav måste det korrigeras eller användaren godkänna ett ändrat krav; bevara skillnaden mot fria estetiska val.

## A. Fri originalmodell

1. Bestäm silhuett, ungefärlig skala, proportioner, funktion och huvudsektioner. Använd en motiverad standard utan att ställa slentrianfrågor. För fordon: chassi/hjulbas, hjul, kaross/hjulhus, kupé, front/bakparti. För hus: grund, bärande väggar, öppningar, tak. Det är exempel, inte obligatoriska planer.
2. Välj referensram, symmetriplan, huvudsakliga förankringar och eventuellt envelope. Reservera t.ex. den del av kupén eller öppningen som ska förbli tom. Kontrollera att krav inte oavsiktligt blockerar planerade delar; skydda inte hela hjulområdet om hjulen ska monteras där. Använd inte rumspolicy för små modeller när den inte tillför något.
3. Bygg bärande struktur först, planera delval efter önskad funktion och använd `find_construction_options` för okänd del, `find_build_steps` för samordnade alternativ. Avgränsa sökningen med kategori, mått, koppling, färg och ankare där relevanta. Sök inte efter allt i katalogen, använd inte godtyckliga artikelnummer. Om flera träffar är giltiga välj den som passar helhetsformen och kraven, inte automatiskt första träffen.
4. Kontrollera känsliga förändringar mot avsikt. Välj delmodeller när en separat modul är rimlig att bygga, montera och presentera. Fortsätt över flera byggmoment utan rutinavbrott. Vid blockerare: undersök orsak och alternativ enligt DEV-017B, inte oändlig sökning eller tyst förenkling.
5. Kontrollera silhuett, symmetri, friutrymmen och funktion vid sektionens slut. Redovisa vad som faktiskt validerats och vad som inte kan bedömas (t.ex. rullning, mekanisk belastning, fysiskt montage).

## B. Originalmodell av begränsat lager eller LEGO-set

### Exakt inventering innan modellskapande

För explicit lager: använd `resolve_inventory(rows=...)`, med korrekt source, id, quantity och fysisk LDraw-färg (element-ID får färg från verifierad elementmappning). Om samma ursprungliga id/färg förekommer flera gånger, summera endast när samma fysiska lagerpost är belagd; bevara originalrader för spårbarhet. Blanda inte lagerformat eller låt färgobundet inventory ersätta ett färgkrav.

För setnummer finns ett konkret upstream-gap: vid granskad commit aggregerar lego_engine/set_inventory.py färgade CSV-rader till `rows` per Rebrickable part_num med quantity, utan färgkvantitet. Coverage MCP kan returnera color=null. Design-ID:n per färg i metadata återställer inte antal per färg. Inte heller fullständigt coverage-JSON/CSV är i sig en färginventering. En separat verifierad färgbunden setinventering (t.ex. faktisk Rebrickable-inventering med källbelagd LDraw-färgmappning, LEGO:s elementlista med verifierade kvantiteter/färger eller användarens färg-/dellista) måste därför finnas innan exakt modellskapande. Om sådan inventering redan finns, hoppa över täckningsjobbet om det inte tillför nytta. Saknas den, stoppa det exakta setbygget och ange konkret vilket underlag som behövs. Ett framtida MCP-verktyg för att hämta/resolve:a färgade setrader ur motorns befintliga CSV skulle undanröja gapet; det är ett separat utvecklingsförslag, inte ett verktyg som får anropas nu.

För täckning och kontroll av setidentitet:
1. `start_coverage_analysis(scope="set", set_number=..., include_spares=false)` som standard. Använd verklig analysis_id, poll `get_coverage_analysis` tills state=complete; busy/not_found/error innebär blockerad analys, inte tomt lager. Kontrollera setidentitet, snapshot och flaggor i set_inventory, inklusive excluded_spare_quantity, include_minifig_parts och catalog_skipped_rows. Om användaren vill använda reservdelar inkludera dem explicit. Coverage är inte bevis på att hela setet kan monteras.
2. Läs `get_coverage_analysis(analysis_id=..., view="parts", support="all", offset=0, limit=50)` utan kategori/statusfilter. Följ exakt next_offset tills null, med samma analysis_id och total_rows. Kontrollera sammanlagt antal ursprungsrader = total_rows och summan av quantity mot summary.quantity (analysens inventeringsscope). Inget antagande att katalogens num_parts alltid är samma räkningssätt. Gap-preview och filtrerade kategorisummor är inte komplett inventering.
3. Bevara source, id, color och quantity från varje ursprunglig rad. Använd inte kategorin eller canonical part_id som ersättning för fysisk identitet. Kontrollera eventuellt scope-/databortfall och orepresenterade minifig-delar om relevanta. catalog_skipped_rows är en snapshotuppgift, inte i sig bevis på att just detta set saknar rader. Coverage kan sakna färg både på grund av aggregering och bytebegränsad fallback. Matcha mot den separata verifierade färginventeringen, inklusive reservdels-/minifigscope; jämför summerat antal per ursprungligt del-ID när räkningssätten överensstämmer. Hitta inte på färg. Samma färgradsdata krävs även för okända/unsupported delar. Redovisa om inventeringsscope är mindre än önskat lager.
4. Mata verifierade färginventeringsrader (endast source/id/color/quantity, fysisk LDraw-färg eller giltigt element-ID) till resolve_inventory. Skicka inte coverage-rader utan färg som färglager. Vid många rader dela endast i hanterbara batcher enligt aktuella verktygsgränser; verifiera sammanlagd unik canonical fysisk del-/färgrad, summering av belagda identiska lagerposter och inga dubbletter efter resolver. Kontrollera att alla batcher är fullständiga och summerar till vald inventering. Förväxla inte support_status med resolve-status. Använd bara resolverresultatets faktiska color_inventory, inte härledda färgkoder eller visuellt liknande delar.
5. Vid fullständig resolve (complete=true): skapa modell med color_inventory. Om någon rad är okänd, tvetydig, objektivt saknas eller ej stödd, redovisa del och antal. För ett exakt, fullständigt setlager blockeras modellskapande tills problemen lösts eller användaren uttryckligen godkänner ett begränsat användbart delmängdslager med redovisade exklusioner. Då gör ny fullständig resolve av den avsedda delmängden, ingen falsk fullständig coverage. För approximativ gjutformsreferens krävs uttrycklig tillåtelse, `allow_mold_references=true` och den flagga/identitet som resolver returnerar; fysisk originaldel/lager hålls åtskilt från renderingsgeometrin. Inget tyst användande av approximativa identiteter och ingen default-unlimited fallback.

### Designa utifrån lager

Inventering är ett tak, inte krav att använda allt om inte användaren sagt det. Prioritera specialdelar som styr konstruktionens dimensioner, funktion och igenkänning (hjul, fästen, vindruta, karossdelar). Bevara tillräckligt lager av generella förbindande delar. Använd lagerfiltrerade `list_parts` / `find_construction_options` och `minimum_quantity` när par eller flera delar behövs. Använd faktiska färger, inte färg 16 som fri ersättning. Låt motorn kontrollera lager i varje commit och i delmodellsmontering. Vid slutgranskning kontrollera lager/BOM, använda och kvarvarande delar/färger och exkluderade lagerposter, samt avvikelse från explicit maxantal eller krav att använda alla. Påstå inte att en modell använder enbart setets delar om den startats med obegränsat eller obestyrkt lager.

## C. Modellering från användarens PDF-byggbeskrivning

Tolkningen är separat från mekanisk validering. Använd den faktiska visuella källan; textutdrag, dellista och OCR kan hjälpa men räcker inte för orientering eller överlapp. Bevara PDF-sidans och byggbeskrivningens tryckta stegidentitet (inkl. delmodellens lokala steg) separat från Construction Engine-revision och expanderat exportsteg. Inga påhittade bilder eller identiteter. Uttrycklig användarordning är låst.

För varje källsteg:
1. Identifiera nya delar, antal och färger från callout/illustration och jämför med tidigare byggbild. Tolka hela källsteget före montage, även delmodeller, lager och ändrad kameravinkel. Skilj rotationsikon för modellen/kameran från ändring av delens faktiska orientering.
2. Identifiera delens verifierade ID via inventory/katalog eller faktisk källa. Vid flera möjliga matchningar, använd `preview_part` / katalogbilder och dimensioner; en formmässig träff räcker inte om källan uttryckligen identifierar annan variant. Om identitet fortfarande oklar, rapportera källsteg och fråga endast om blockerande alternativ.
3. Hitta faktiska befintliga ankare och rätt relativ pose: studs, riktning, orientering och eventuell försänkt anslutning. Använd semantisk ram, anchor_ref för tidigare del i samma steg, inspektera dolda delar vid osäkerhet. Lita inte på en tidigare projektion eller svart/vit färgnyans för absolut koordinat.
4. För flera kända exakta poser: dry-run/commit som atomärt moment enligt B-kärnan; för sökta alternativ: preview_build_steps och välj det som matchar källbilden. Flera delar kan tillhöra ett källsteg, men större steg delas endast när motorgräns/åtkomst kräver; spåra flera engine-steg till samma källsteg och säg inte att exportens stegnumrering är identisk. Ingen omgruppering över låsta källsteg. Delmodell byggs separat, monteras först i källsteget där den ansluts. Utkastets modell-ID är inte den monterade gruppens ID.
5. Jämför faktisk preview med källbilden: delantal, färg (originalfärgsvy vid behov), förskjutning, vridning, fästpunkt samt vad som ska vara synligt/täckt. Använd relevant alternativ vy, fokus och verkliga instans-ID. Mekaniskt giltig men felvänd del är inte accepterad. Vid osäkerhet, stoppa innan nya delar döljer positionen; korrigera med dry-run/commit; fortsätt vid belagd överensstämmelse.
6. Fortsätt autonomt med flera hela källsteg när varje steg kan kontrolleras. Avsluta inte efter varje del. Om en källbild inte kan läsas eller motorns preview inte räcker för väsentlig orientering: rapportera exakt blockerande källsteg; begär relevant bild/uppgift eller använd faktisk pose/connector-evidens om den ensam räcker. Byte av del, annan färg eller annan pose är avvikelse, inte godkänt referenssteg, även om motorn tillåter det. Redovisa avvikelse och begär uttryckligt tillstånd innan substitutionsmontage.

## Visuell kvalitetsgrind (gemensam)

Använd motorbilder selektivt: förhandsvisa när resultatet är osäkert, bedöm efter relevanta sektioner och före döljande montage. I referensläge krävs belägg för varje källsteg; en bild från varje verktygsanrop är inte nödvändig när exakt pose och tydlig referens räcker. När bilder behövs ska de faktiskt ha returnerats och vara läsbara; textmetadata, filnamn eller påstådd preview är inte bildgranskning.

| Fråga | Lämpligt verktyg och vy |
|---|---|
| Är det rätt del? | preview_part eller preview_catalog_parts (max 6 per sida, olika skala per tile); storleksmått från list_parts, inte pixlar |
| Vilken alternativ pose passar bäst? | preview_placements (max 4 alternativ); gemensam kamera/skala, highlight_new_parts och dim_existing_parts |
| Hur ser kombinerat steg ut? | preview_build_steps (max 4 alternativ, max 2 vyer) |
| Är nyligen monterade delar rätt? | preview_model med highlight_recent eller highlight_instance_ids (max 16), fokusområde, ev. show_connectors |
| Vad döljs under/innanför annan geometri? | preview_model med annan vy eller hide_instance_ids (max 64); inspect_model för faktiska positioner och kontakter |
| Hur påverkar en korrigering helheten? | preview_transforms / preview_submodel_transform, därefter ny preview av committad revision |

Välj semantiska front/back/right/left/above/below först när ram definierats; annars råa axis-/isometriska vyer. En markerad/avtonad bild kan inte ensam verifiera ursprunglig färg. Använd originalfärger eller faktisk color-metadata. Välj en eller två vyer som visar det kritiska området, inte rutinmässigt samtliga vyer. Håll modellrevision och kandidatalternativ fast; preview är inte reservation eller montage.

Skilj status per bedömt krav:
- **Pass:** faktisk motorcommit och relevant faktisk evidens för avsikten. Bild krävs när det finns en avgörande visuell osäkerhet som inte kan lösas med poser/metadata.
- **Avvikelse:** bevis för fel färg, del, orientation, offset, sektion eller ordning. Reparera och granska igen; blockera acceptans av exakt referens.
- **Ej bedömbart:** bild saknas, vinkel döljer eller identitet/pose saknar belägg. Försök en riktad kontroll, redovisa osäkerhet. I fria uppdrag kan oberoende välbelagda delar fortsätta utan att hävda full visuell acceptans; stoppa före döljande montage eller exakt referenssteg om osäkerheten är väsentlig.

Construction Engine-preview är normalt förstahandsval under byggandet (inga Modal-jobb); Renderer först vid behov av högkvalitetsbild eller slutleverans. Ingen visuell bild garanterar fysisk byggbarhet.

## Byggprofiler och sekvens

| Profil | Normalt antal nya lokala monteringsenheter per steg | Normalt tak |
|---|---:|---:|
| Nybörjare | 1–2 | 3 |
| Standard | 2–5 | 6 |
| Erfaren (default) | 4–8 | 12 |
| Expert | 6–12 | 20, men ett exakt engine-steg har max 16 |

Använd explicit profil eller stegtak framför default; fråga inte i onödan. Valet är oberoende av modellens detaljnivå. Antalen är riktvärden, inte minimiantal. Särskilj planerings-/MCP-batch från pedagogiskt steg: build_step grupperar i ett MPD-steg; find_build_steps söker max 8; add_placement_pair monterar två atomärt men exporterar separata steg; delmodellens montage räknas en enhet och dess egna steg planeras separat. Låst källsekvens går före profilens mål, men verktygsgräns och tydlig byggbarhet styr split; inget tyst sammanslaget steg över källgräns. Om 20 som användartak ändå är större än 16 kan ett planerat moment delas; rapportera avvikande stegindelning. Ingen lokal post-hoc grouping eller direkt ändring av motorns MPD-STEP, och inga artificiella steg för PDF. Välj mindre steg vid dolda delar, flera monteringsriktningar eller oklar åtkomst.

## Verifieringsomfattning

Fält och begränsningar jämförda med MCP-schema och Construction Engine main ac629ab4af1bf901506fa152f567b4eee9ff985b, särskilt lego_engine/set_inventory.py, lego_engine/coverage_mcp.py, tests/test_coverage_mcp.py, tests/test_mcp_catalog.py, tests/test_mcp_placement.py. Upstream-testkod är referens för kontrakt, inte live-exekverad här. Syntetiska scenario-/kontraktprov i scripts/test_dev017c_use_cases.py verifierar krav-, lager-, preview- och stegpolicy som testorakel, inte faktisk LLM-följsamhet. DEV-017F ska verifiera verkliga byggen och bilder.
