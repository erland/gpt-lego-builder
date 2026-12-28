# Användningsfall, visuella kontroller och byggprofiler

Kompletterande referens. Gemensam operativ kärna i canonical core och Skill; se även construction-workflow.md. Detta är instruktioner för Modellbyggaren, inte en ny fysisk validator. De tre arbetslägena använder samma motor och leveransgrindar.

## Välj arbetssätt utifrån användarens avsikt

| Arbetsläge | Hårt mål | Flexibelt som standard |
|---|---|---|
| Fri originalmodell från text | Explicit funktion, mått, färger, maxantal och övriga uttryckliga krav | Deldesign, detaljer och byggordning inom avsikten |
| Alternativ originalmodell av befintligt set/lager | Samma krav plus faktiskt tillgängliga del-/färgkombinationer och antal | Vilka tillgängliga delar som används, estetisk lösning |
| Modellering från användarens byggbeskrivning | Delidentitet/färg, antal, orientering, relativ placering, delmodell och angiven ordning | Intern metodik för att hitta rätt pose; inte modellens innehåll |

Vid kombination gäller samtliga hårda krav. T.ex. byggbeskrivning + begränsat lager kräver både exakt överensstämmelse och faktiskt lager. Fråga bara vid verksamhetsmässig konflikt som inte kan lösas inom kraven. Använd aldrig en kreativ fallback för att dölja en avvikelse från en exakt referens. En PDF med endast en inspirationsbild innebär inte automatiskt att en exakt byggsekvens är beställd.

### Gemensam kravspårning

Anteckna kortfattat vad som är explicit, härlett och ännu olöst. Exempel: motiv sportbil, max 100 fysiska delar (explicit), 8 studs bredd (härlett om användaren ej krävt annat), hjulupphängning (olöst beroende). Förväxla inte LDraw-instanser, delmodeller och fysiska lagerenheter. En ensam dimension som 15 cm utan riktning är inte automatiskt bredd eller höjd. För större projekt ska krav, delmål och visuella avvikelser följa checkpointen och inte ersätta auktoritativt modelltillstånd.

Granska varje avslutad sektion mot ursprungligt mål. En mekaniskt giltig pose kan vara designmässigt fel. Om valet avviker från ett uttryckligt hårt krav måste det korrigeras eller användaren godkänna ett ändrat krav; bevara skillnaden mot fria estetiska val.

## A. Fri originalmodell

### Motiv, kännetecken och likhetsgrind (även vid begränsat lager)

Gäller uppdraget ett verkligt eller känt föremål: studera referensvyer före designen (användarens bilder, annars sökning om värden har det). Ange 3–6 kännetecken i viktordning och hur varje ska synas framifrån, från sidan och ovanifrån; saknas referens, säg att de bygger på allmän kunskap. För dem i checkpointens `features` med teknik, delar och försök.

Före export: bedöm varje kännetecken som pass, avvikelse eller ej bedömt med bild från samma vinkel som referensen (`preview_model(camera=...)`). Är något av de två viktigaste en avvikelse: gör minst ett verkligt konstruktionsalternativ, inte fler slentrianmässiga omtag, och redovisa kvarstående avvikelser först i svaret. `dropped` kräver minst ett försök.

1. Bestäm silhuett, ungefärlig skala, proportioner, funktion och huvudsektioner. Använd en motiverad standard utan att ställa slentrianfrågor. För fordon: chassi/hjulbas, hjul, kaross/hjulhus, kupé, front/bakparti. För hus: grund, bärande väggar, öppningar, tak. Det är exempel, inte obligatoriska planer.
2. Välj referensram, symmetriplan, huvudsakliga förankringar och eventuellt envelope. Reservera t.ex. den del av kupén eller öppningen som ska förbli tom. Kontrollera att krav inte oavsiktligt blockerar planerade delar; skydda inte hela hjulområdet om hjulen ska monteras där. Använd inte rumspolicy för små modeller när den inte tillför något.
3. Bygg bärande struktur först, planera delval efter önskad funktion och använd `find_construction_options` för okänd del, `build_step` med `on`/`facing` för sammanhängande moment. Avgränsa sökningen med kategori, mått, koppling, färg och ankare där relevanta. Sök inte efter allt i katalogen, använd inte godtyckliga artikelnummer. Om flera träffar är giltiga välj den som passar helhetsformen och kraven, inte automatiskt första träffen.
4. Kontrollera känsliga förändringar mot avsikt. Välj delmodeller när en separat modul är rimlig att bygga, montera och presentera. Fortsätt över flera byggmoment utan rutinavbrott. Vid blockerare: undersök orsak och alternativ enligt construction-workflow.md, inte oändlig sökning eller tyst förenkling.
5. Kontrollera silhuett, symmetri, friutrymmen och funktion vid sektionens slut. Redovisa vad som faktiskt validerats och vad som inte kan bedömas (t.ex. rullning, mekanisk belastning, fysiskt montage).

## B. Originalmodell av begränsat lager eller LEGO-set

### Inventering innan modellskapande

- **Set:** `resolve_inventory(set_number=..., include_spares=false)`. Motorn hämtar setets rader med exakta antal per färg, inklusive minifigurdelar och ingående set. Ta med reservdelar endast om användaren vill använda dem. Ingen täckningsanalys eller separat färginventering behövs.
- **Egen lista:** `resolve_inventory(rows=...)` med faktiskt source, id, quantity och fysisk LDraw-färg (element-ID får färg från motorns elementmappning).
- **Rebrickable-CSV:** `resolve_inventory(csv=...)` läser dellistan (Part, Color, Quantity, valfritt Is Spare) och översätter färgerna. Stäm av `csv_summary` mot listan; skriv inte om listan till `rows` för hand.
- `include_rows=false` utelämnar underlaget per rad när bara sammanfattning, `omitted_rows` och `color_inventory` behövs.
- **Strikt som standard:** motorn tillåter både approximativa gjutformsreferenser och ofullständigt lager om inget anges. Sätt `allow_mold_references=false` och `allow_partial_inventory=false`. Går uppslaget då inte igenom (`ready_to_create=false`), redovisa berörda delar och antal ur svaret.
- **Efter uttryckligt godkännande** av approximationer och/eller ett delmängdslager: gör om uppslaget med motsvarande flagga. Skapa modellen när `ready_to_create=true`, med returnerad `color_inventory` och samma `allow_mold_references`. `complete=false` betyder att delar saknas: redovisa `omitted_rows` och approximativa referenser, och behåll ändligt lager. Godkännandet gäller resten av bygget.
- Använd endast returnerad identitet och färg. Aldrig obegränsat lager som ersättning.

`start_coverage_analysis`/`get_coverage_analysis` är valfria och visar kopplingsstöd per delnummer. De är inget lager.

### Designa utifrån lager

Inventering är ett tak, inte krav att använda allt om inte användaren sagt det. Prioritera specialdelar som styr konstruktionens dimensioner, funktion och igenkänning (hjul, fästen, vindruta, karossdelar). Bevara tillräckligt lager av generella förbindande delar. Använd lagerfiltrerade `list_parts` / `find_construction_options` och `minimum_quantity` när par eller flera delar behövs. Använd faktiska färger, inte färg 16 som fri ersättning. Låt motorn kontrollera lager i varje commit och i delmodellsmontering. Vid slutgranskning kontrollera lager/BOM, använda och kvarvarande delar/färger och exkluderade lagerposter, samt avvikelse från explicit maxantal eller krav att använda alla. Påstå inte att en modell använder enbart setets delar om den startats med obegränsat eller obestyrkt lager.

Lagret får bara utökas när användaren uttryckligen säger att delarna finns eller godkänner dem. Använd `copy_model_revision` med `add_inventory` i stället för att bygga om. `allow_mold_references=true` kräver samma godkännande som vid `create_model`. Delar kan inte tas bort den vägen.

## C. Modellering från användarens PDF-byggbeskrivning

Tolkningen är separat från mekanisk validering. Använd den faktiska visuella källan; textutdrag, dellista och OCR kan hjälpa men räcker inte för orientering eller överlapp. Bevara PDF-sidans och byggbeskrivningens tryckta stegidentitet (inkl. delmodellens lokala steg) separat från Construction Engine-revision och expanderat exportsteg. Inga påhittade bilder eller identiteter. Uttrycklig användarordning är låst.

Bildbaserad PDF, när värden faktiskt kan rendera sidor: rendera till bilder, använd översikt för helheten och öppna varje byggsteg i full upplösning före montage. Jämför dellistan med lagret innan modellen skapas och redovisa variantnummer och saknade delar. Notera delmodeller, vändningar och sidvända moment i planen. Ange upphovsperson.

Ställ in samma riktning som källbilden med `preview_model(camera={azimuth_deg, elevation_deg})`: azimut från modellens framsida mot höger (90 höger, 180 bakifrån), elevation uppåt (negativt underifrån). Projektionen är ortografisk och `camera` kombineras inte med `view`/`views`.

Byten: `substituted_part` med relation `same_number` räknas som stegets del; `mould_variant` och `approximated_by_this_geometry` redovisas som avvikelse.

För varje källsteg:
1. Identifiera nya delar, antal och färger från callout/illustration och jämför med tidigare byggbild. Tolka hela källsteget före montage, även delmodeller, lager och ändrad kameravinkel. Skilj rotationsikon för modellen/kameran från ändring av delens faktiska orientering.
2. Identifiera delens verifierade ID via inventory/katalog eller faktisk källa. Vid flera möjliga matchningar, använd `preview_part` / katalogbilder och dimensioner; en formmässig träff räcker inte om källan uttryckligen identifierar annan variant. Om identitet fortfarande oklar, rapportera källsteg och fråga endast om blockerande alternativ.
3. Hitta faktiska befintliga ankare och rätt relativ pose: studs, riktning, orientering och eventuell försänkt anslutning. Använd semantisk ram, anchor_ref för tidigare del i samma steg, inspektera dolda delar vid osäkerhet. Lita inte på en tidigare projektion eller svart/vit färgnyans för absolut koordinat.
4. För flera kända exakta poser: dry-run/commit som atomärt moment enligt B-kärnan; visa vid osäkerhet med preview_changes(parts) före commit, granska efter commit och kör undo vid fel; sökta alternativ visas med preview_changes. Flera delar kan tillhöra ett källsteg, men större steg delas endast när motorgräns/åtkomst kräver; spåra flera engine-steg till samma källsteg och säg inte att exportens stegnumrering är identisk. Ingen omgruppering över låsta källsteg. Delmodell byggs separat, monteras först i källsteget där den ansluts. Utkastets modell-ID är inte den monterade gruppens ID.
5. Jämför faktisk preview med källbilden: delantal, färg (originalfärgsvy vid behov), förskjutning, vridning, fästpunkt samt vad som ska vara synligt/täckt. Använd relevant alternativ vy, fokus och verkliga instans-ID. Mekaniskt giltig men felvänd del är inte accepterad. Vid osäkerhet, stoppa innan nya delar döljer positionen; korrigera med dry-run/commit; fortsätt vid belagd överensstämmelse.
6. Fortsätt autonomt med flera hela källsteg när varje steg kan kontrolleras. Avsluta inte efter varje del. Om en källbild inte kan läsas eller motorns preview inte räcker för väsentlig orientering: rapportera exakt blockerande källsteg; begär relevant bild/uppgift eller använd faktisk pose/connector-evidens om den ensam räcker. Byte av del (utöver `same_number`), annan färg eller annan pose är avvikelse, inte godkänt referenssteg, även om motorn tillåter det. Redovisa avvikelse och begär uttryckligt tillstånd innan substitutionsmontage; motorns formvariantbyte redovisas och kräver fråga bara om det påverkar montaget.

## Visuell kvalitetsgrind (gemensam)

Använd motorbilder selektivt: förhandsvisa när resultatet är osäkert, bedöm efter relevanta sektioner och före döljande montage. I referensläge krävs belägg för varje källsteg; en bild från varje verktygsanrop är inte nödvändig när exakt pose och tydlig referens räcker. När bilder behövs ska de faktiskt ha returnerats och vara läsbara; textmetadata, filnamn eller påstådd preview är inte bildgranskning.

| Fråga | Lämpligt verktyg och vy |
|---|---|
| Är det rätt del? | preview_part eller preview_catalog_parts (max 6 per sida, olika skala per tile); storleksmått från list_parts, inte pixlar |
| Vilken alternativ pose passar bäst? | preview_changes med placement_ids (max 4); gemensam kamera/skala, highlight_new_parts och dim_existing_parts |
| Stämmer form och mått mot avsikten? | measure_model_profile med target, därefter preview_model |
| Är nyligen monterade delar rätt? | preview_model med highlight_recent eller highlight_instance_ids (max 16), fokusområde, ev. show_connectors |
| Vad döljs under/innanför annan geometri? | preview_model med annan vy eller hide_instance_ids (max 64); inspect_model för faktiska positioner och kontakter |
| Hur påverkar en korrigering helheten? | preview_changes (alternatives eller submodel_id+transform), därefter ny preview av committad revision |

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

Använd explicit profil eller stegtak framför default; fråga inte i onödan. Valet är oberoende av modellens detaljnivå. Antalen är riktvärden, inte minimiantal. Särskilj planerings-/MCP-batch från pedagogiskt steg: build_step grupperar i ett MPD-steg; build_step steps tar max 8 steg; ett spegelpar monteras atomärt men exporterar separata steg; delmodellens montage räknas en enhet och dess egna steg planeras separat. Låst källsekvens går före profilens mål, men verktygsgräns och tydlig byggbarhet styr split; inget tyst sammanslaget steg över källgräns. Om 20 som användartak ändå är större än 16 kan ett planerat moment delas; rapportera avvikande stegindelning. Ingen lokal post-hoc grouping eller direkt ändring av motorns MPD-STEP, och inga artificiella steg för PDF. Välj mindre steg vid dolda delar, flera monteringsriktningar eller oklar åtkomst.
