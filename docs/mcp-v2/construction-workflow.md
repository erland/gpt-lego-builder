# DEV-017B – Konstruktionskärna och verktygskontrakt

MCP-first kompletterande referens från DEV-017E. Auktoritativ instruktion finns i canonical core och Skill. Maskinläsbart verktygskontrakt: construction-tools.json. Detta är ett orkestreringskontrakt, inte en ny konstruktionsmotor eller en lokal wrapper. LLM anropar faktiskt tillgängliga MCP-verktyg direkt. Kontraktets verktygsnamn är de logiska servernamnen; värden kan exponera prefix.

## 1. Start och återupptagning

Skapa en modell en gång, med namn och eventuellt exakt färglager (`color_inventory`) eller delbegränsning. Blanda inte vanligt inventory och color_inventory. Lager hämtas med resolve_inventory (set_number för set, annars faktiska rader); flaggor och redovisning enligt use-cases.md. Vid återupptagning: identifiera samma model_id. Kan användaren ha ändrat modellen sedan senast (t.ex. i webbportalen), jämför med compare_model_revisions innan något ändras. Därefter inspect_model utan expected_revision om revisionen inte är känd, kontrollera revision, monterade instans-ID, lager, ram och konstruktion. Läs filtrerat när möjligt; vid paginering håll revisionen fast och avsluta inte ofullständig läsning som komplett. Servern är sanningskälla; lokalt sparade avsikter kompletterar den, inte kopierar geometrin.

Definiera en högersystemram med set_model_frame: explicit right/up/forward enligt faktiska orienteringen (right cross up = forward). Semantiska koordinater [right,up,forward] i LDU (20 LDU/stud, 8 LDU/plattnivå); råa LDraw [x,y,z] har annan Y-konvention. Markera modellens framriktning och använd semantiska koordinater konsekvent när ramen är definierad. Rå rotation_ldraw är en proper 3×3-rotation i rå LDraw, inte i semantisk ram. Första delen i en tom modell läggs med build_step utan position. Använd aldrig två positionsfält, flera rotationsfält eller både anchor_id och anchor_ref i samma exakta rad.

Använd set_construction_space först efter ramen när uppdraget behöver en tredimensionell envelope, tomrum eller riktade namngivna regioner. Box [min,max] i semantiska LDU. Region är valfri placeringsbegränsning, inte ett automatiskt montageområde. Envelope gäller hela delens bounds; reserved är blockerande även för framtida edits/mounts. Reservera faktiskt tomrum, inte allt utrymme där framtida delar ska sitta. Policyn ersätts i sin helhet; kontrollera gamla krav innan ändring. Om befintliga delar bryter mot policyn, lös motsägelsen utan att tyst rensa krav. Rensning krävs före rambyte; bara avsiktlig omplanering. Ändringar ogiltigförklarar tidigare placeringskandidater/undo enligt serverkontraktet; identisk policy är no-op. Frånvaro av explicit ram är inte en implicit fordonsram.

## 2. Välj kortaste säkra verktygsväg

| Avsikt | Väg | Gate |
|---|---|---|
| Bygga på knoppar eller kända poser, 1–16 delar | build_step (dry_run) → samma parts med dry_run=false | on/under/facing före koordinater. Godkänt prov är inte montage. |
| Flera steg i ett anrop | build_step steps (högst 8) | En revision per steg, inte atomärt: godkända steg ligger kvar före failed_step. |
| Känd del på sidoknopp, klämma, stång, pinne eller hål | build_step on.connector (dry_run) → samma parts med dry_run=false | Kontrollera seat mot avsikten. free_angle_deg är ett förslag, inte ett godkännande. |
| En okänd del där on inte räcker | find_construction_options → vid behov preview_changes → add_part | Exakt vald placement_id och sökrevision. |
| En känd del där on inte räcker | find_placements → vid behov preview_changes → add_part | Exakt vald placement_id och sökrevision. |
| Spegelpar | find_symmetric_placements → vid behov preview_changes → add_part(pair_id) | Båda verifieras tillsammans, men exporteras som individuella steg. |
| Separat delmodell | create_submodel → bygg i utkast → build_step(submodel) dry_run → samma anrop med dry_run=false | Båda revisionerna. facing anges i on. Kontrollera position och bild; preview_changes(mount) vid osäkerhet. Commit ger submodel_id och instance_ids. |
| Delmodell vars läge inte går att uttrycka med on | find_submodel_placements → vid behov preview_changes → add_part | Håll förälder/utkast och deras revisioner separata. |
| Se ett steg före montering | preview_changes(parts, repeat) → build_step med samma parts | Grönt godkänt, rött avvisat. Ett steg som bygger på förra visas först när det förra är monterat. |
| Ändra monterad del | replace_parts eller transform_parts dry_run=true → samma edit dry_run=false | Hela editgruppen verifieras och committas atomärt. |
| Flytta/ta loss monterad delmodell | preview_changes → transform_parts(submodel_id, transform); detach_submodel (dry_run först) | Monterad submodel_id, inte utkastets model_id. |
| Ångra senaste reversibla moment | undo | Kontrollera vad som ångrades och faktisk ny revision. |
| Ställa en led (gångjärn, vridskiva, klämma, kulled) | set_joint_angle för delar i ett stycke som 73983; annars swing_parts, dry_run=true → samma anrop dry_run=false | Ledens rörelsebana kontrolleras inte, bara slutläget. |
| Gå tillbaka till ett tidigare läge | list_model_revisions → inspektera med historical_revision → restore_model_revision, eller copy_model_revision för en gren | Restore ersätter aktuellt läge inklusive lager och ram: säg vad som ersätts före anropet. |
| Fler delar i ett pågående bygge | copy_model_revision(add_inventory=[...]) | Kräver användarens godkännande. Ny modell med nytt ID på revision 0; uppdatera checkpoint. |

**Kopplingsbyggen:** on={ref|instance_id, connector:"c3"}. Ankarets kopplings-ID läses med inspect_model(include_connectors=true); den egna delens med preview_part(images=false). angle_deg vrider delen kring kopplingen (0 är upprätt, utelämnad prövas kvartsvarven), own_connector väljer den egna kopplingen och offset_ldu flyttar längs den. Svarets seat anger vald koppling och vinkel.

**Delkort:** preview_part(images=false) ger för delen byggd med facing=forward omslutande låda, knopp- och fästesceller räknade som i on samt övriga kopplingar med ID och riktning. Vrids delen gäller inte cellnumren; kontrollera då med preview_changes.

**Höjning och lediga vinklar:** nekat build_step kan ange free_if_raised (plattor upp, högst sex); connected=false betyder att delen då hänger i luften. Höjning är en avvikelse att redovisa. swing_parts utan rotate_deg ändrar inget och ger free_ranges_deg, provade var 7,5:e grad; välj ur dem och kontrollera med dry_run.

För fria uppdrag är kombinerad del-/placeringssökning normal när ännu inte en lämplig konkret del är känd. Använd list_parts för avsiktligt katalogurval, inte helkatalogspaginering. Sök nära ankare och tänkt region, dimension, rätt färg, minsta antal och nödvändiga gränssnitt. Hard constraints beskriver verkliga krav, preferences rangordnar. För breda sökningar: avgränsa först snarare än att höja alla budgetar. En begränsad sökning med ett bra verifierat alternativ kan väljas; complete=false betyder aldrig att de returnerade kandidaterna automatiskt är ogiltiga. Inget krav på extra dry-run för en exakt, oförändrad search-alternative som redan verifierats; commit gör ny validering. Direkt exact-poses utan sökning kräver dry-run.

Planera sammanhängande byggmoment med flera relevanta monteringsenheter där pedagogisk profil, synlighet och beroenden tillåter det; inget fast tak per användartur. Fortsätt flera sammanhängande steg i samma användartur när motorn ger verifierade alternativ och avsikten är klar. Stoppa vid verklig blockerare, inte efter varje MCP-anrop. Skilj produktiv tid från onödiga anrop: en gemensam dry-run ersätter flera enskilda monteringsanrop; jämför högst fyra alternativ i en bildoperation, använd 1–2 relevanta vyer, bevara revision. Be användaren om beslut vid väsentlig designavvikelse, oklar referens eller långvarig blockerare, inte rutinmässigt.

## 3. Revisions- och evidensgrind

- Modell-ID, revision och instans-ID kommer endast från faktiskt svar. Muterande verktyg ska använda aktuell expected_revision. Efter ändring: registrera returnerad revision, inte revision+1 beräknad på egen hand. Read-only, dry-run och no-op ändrar inte revisionen. Vid fel/timeout eller oklart commitsvar: inspect_model, jämför relevanta instanser, lager och build_step_id; aldrig automatisk ny commit/ny modell eller gissad framgång.
- För exact build_step: lyckad dry-run har valid=true, applied=false, aktuell revision och verifierade parts. Den tilldelar inte permanenta instance_id. Commit kräver valid=true och applied=true, ny serverrevision samt instans-ID:n för varje ref. Kontrollera ref, part_id, färg och pose mot prov/sökt kandidats bekräftade poser (motorns returnerade position och rotation (quarter_turns eller rotation_ldraw) är auktoritativa; jämför numeriskt, inte textformat. Begär compact=false när kontakter eller kontroller ska bedömas). För en sökt array bevara fält, ordning, färg, ankare och rotation. Vid avvikelse eller saknad evidens: utred, rapportera inte steget som klart.
- Kandidat-ID:n (placement_id, pair_id) är revisionsbundna och kan ersättas av senare sökningar. Hämta vald kandidat på nytt om den blivit ogiltig; inte blind retry. anchor_ref och on.ref pekar på tidigare rad i samma anrop, instance_id på monterad del.
- För add_part och undo: det faktiska verktygssvaret är kontraktet (inte förutsatt valid/applied-fält från build_step). Kontrollera revision och berörda ID:n; begär change summary där verktyget stöder det. Om osäkert, inspect_model. För edit dry-run → commit gäller valid/applied där returnerade; no-op är inte ett nytt montage.
- Stale revision: stoppa ändringen, inspect_model, jämför senaste accepterade checkpoint, kassera gamla proofs/IDs även om den tänkta posen verkar oförändrad. Bygg ny kandidat mot aktuell revision och fortsätt endast om avsikt fortfarande är uppfylld. Vid osäker commit: återläs innan nytt försök. Korrigeringar får inte påverka andra delar tyst.

## 4. Felsökning utan onödig omplanering

| Faktiskt utfall | Nästa åtgärd |
|---|---|
| incomplete/diagnostic search_incomplete, tomt svar | Förfina filter/ankare eller öka just begränsande budget, prova närliggande verifierbar konstruktion. Säg inte omöjligt. |
| complete=true, inga verifierade alternativ | Sökkraven kunde inte uppfyllas inom sökmodellens scope. Granska rejected/okänd geometri, förfina avsikten; ingen fysisk omöjlighetsgaranti. |
| invalid_part_or_color / insufficient_inventory | Kontrollera delidentitet, färg och faktiskt lager. Läs in_stock_instead; kontrollera substituted_part (replace_parts: substituted_parts) i lyckade svar. Inga tysta substitutioner. |
| no_free_contact / required_anchor_contact_missing | Kontrollera ankare, kopplingsyta, orientering och position. diagnose_placement vid exakt avsedd pose; ett diagnosförslag är inte placement_id. |
| collision / collision_unknown | Granska blockerare och förhandsvisning; prova höjd (1–3 plattor på underlag), förskjutning och vändning innan en formbärande del överges; unknown är inte ett säkert montage. |
| outside_construction_envelope / reserved_volume_overlap / outside_construction_region / construction_bounds_unknown | Granska geometrisk policy och avsikt; reparera eller redovisa blockerare. Ingen tyst avstängning av kraven. |
| stale revision eller osäkert svar | Läs verkligt tillstånd före ny plan eller retry. |

Avbryt samma felsökningsloop när inget nytt belägg eller nytt alternativ tillkommit; efter normalt två oförändrade omförsök för samma blockering (nytt underlag är ett nytt alternativ) eskalera till sektionens konstruktionsalternativ eller fråga om verklig avvägning. Undvik att förbruka sökbudget på samma oförändrade fråga. Resume-state och visuell detaljpolicy specificeras i C/D.

## 5. Delmodeller och korrigering

Ett draft från create_submodel har en snapshot av kvarvarande föräldralager – inget reserverat lager. Bygg det med separat model_id och revision. Parent revision förändras inte vid skapande. Montera med build_step(submodel) och on, eller hitta montage med båda revisionerna via find_submodel_placements och montera med add_part; källa anchor och parent anchor är skilda ID:n. För parent-montage krävs samma parentrevision och aktuell submodel_revision (vid sökvägen vald placement_id); servern kontrollerar även draftrevision och aktuellt lager igen. Vid otillräckligt lager eller förändrat draft, lös konflikten och sök om. Mounted submodel_id och parent-instans-ID är nya; använd inte draftdelarnas ID i huvudmodellen. Delmodellens steg bevaras i export. En delmodell får innehålla högst 32 delar. Transformera monterad grupp rigidt (preview_changes → transform_parts med submodel_id) före lossning; om en annan del förlorar kontakt avvisas ändringen, den ska inte demonteras automatiskt.

Vid färg-/delbyte behåll instance_id, pose och ordning med replace_parts (ingen automatisk poseförändring). För förflyttning använd transform_parts med tydlig pivot, ram och snap endast enligt avsikt; gör samordnad batch när beroenden kräver det. Kontrollera att change summary/inspect faktiskt motsvarar avsikt och behåller senare monterade delar. Undo används endast när senaste operationen är den avsedda; build_step-steg och monterad delmodell ångras som enhet, medan ett spegelpar ångras en del åt gången. Kontrollera faktiskt resultat före eventuell ytterligare undo; flytta inte bakåt via antagna revisionsnummer.

## 6. Verifieringsomfattning

Kontraktet jämfördes ursprungligen med Construction Engine main ac629ab. Verktygslista, stegtak, delmodellgräns, lager- och ledverktyg är avstämda mot be72fe4; övriga svarsdetaljer är inte omprövade. Ursprungliga källor: lego_engine/build_steps.py och tests/test_build_steps.py, test_step_search.py, test_construction_options.py, test_construction_space.py, test_submodels.py, test_submodel_edits.py och test_mcp_placement.py. Testfilerna är källa för svarsemantik, inte exekverad uppströms testsvit i denna PR. Lokalt kontrakttest spelar syntetiska/representativa svar mot en liten test-only verifieringsmodell; ingen live motor, ingen ny runtimevalidator, inga påståenden om LLM-följsamhet eller fysisk passform. Actual MCP end-to-end kommer i F. Verktygsschema i host är auktoritativt; välj exakta tillgängliga argument, testa vid ändring, använd inte exemplen som fabricerad framgång.
