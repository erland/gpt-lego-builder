# DEV-014F0 – förstudie av LDCad Shadow Library

**Beslutsläge:** förstudie och utvecklingsplan; ingen runtimeimplementation eller ändrad exportgate. Ägaren 2026-12-10 godkänner att F påbörjas med förstudie. Baslinje `0e3410c77b01ab6df12dd400f1e08f9f28213106`, PR #20 mergad, main CI [48624634301](https://github.com/erland/gpt-lego-builder/actions/runs/48624634301) PASS. DEV-014E:s manuella fysisk/Studio-acceptans kvarstår parallellt. F0 COMPLETE som förstudie efter källaudit och grön CI; inte ett godkännande av bred byggbarhet eller dataredistribution. Ägarbeslut 2026-12-10: förenklad experimentplan F1–F4. F1 påbörjas i befintlig ännu ej mergad PR #21. G fortsatt deferred.

## Samlad rekommendation

Fokusera på faktisk byggbarhet. Hämta Shadow Library från fixerad Git-commit, läs den tillsammans med officiella LDraw-delar och generera en enkel JSON-katalog med kopplingskandidater. Återanvänd befintlig Python-kod, CI och distributionspaket. Ingen separat datarelease, licensmotor, förvaltningsprocess, ny databas eller tjänst. De tre verifierade profilerna är kvar som orakel och produktionsgrind tills nya profiler faktiskt verifierats.

## Primärkällor och pin

Granskade 2026-12-10:
- [Shadow-repository, fixerad revision](https://github.com/RolandMelkert/LDCadShadowLibrary/tree/9b1131fb1991f8c0bfc072325e4e12f6271aba35), commit `9b1131fb1991f8c0bfc072325e4e12f6271aba35`, 2026-09-10 19:58:44 UTC, Git tree `b498373d9258a0a723e5ac549171b09208da5bb2`. [README](https://github.com/RolandMelkert/LDCadShadowLibrary/blob/9b1131fb1991f8c0bfc072325e4e12f6271aba35/README.md), [LICENSE](https://github.com/RolandMelkert/LDCadShadowLibrary/blob/9b1131fb1991f8c0bfc072325e4e12f6271aba35/LICENSE.md), [CONTRIBUTING](https://github.com/RolandMelkert/LDCadShadowLibrary/blob/9b1131fb1991f8c0bfc072325e4e12f6271aba35/CONTRIBUTING.md).
- [LDCad shadow library](https://www.melkert.net/LDCad/tech/shadowLib), [LDCad meta reference](https://www.melkert.net/LDCad/tech/meta), [CC BY-SA 4.0 legal code](https://creativecommons.org/licenses/by-sa/4.0/legalcode.en), särskilt §3 och §4 (även databasskydd).
- [LDraw legal information](https://library.ldraw.org/documentation/licenses-and-legal/legal-information), [parts policy](https://library.ldraw.org/documentation/policies-and-procedures/parts-library-policies-and-faq), [contributor agreement](https://ldraw.org/ldraw-org-contributor-agreement). Separata licenser per del; dagens CC BY 4.0/CC0, historisk CC BY 2.0 förekommer. Befintlig officiell katalog: DEV-014E, 25235 modell-delar, fingerprint `sha256:dde1935ccdd429318addd47fd76dd4cdfecdd964b24e927a61cb628441403b0a`, LDraw 2026-11 evidens.
- [Upstream forum – etablering](https://forums.ldraw.org/showthread.php?mode=threaded&pid=47273&tid=26604) och [rapporterade snap-fel](https://forums.ldraw.org/printthread.php?page=3&tid=23807) visar att data underhålls men att fel och avsiktligt ofullständiga definitioner förekommer.

## Enkel käll- och licenshantering

Shadow Library är CC BY-SA 4.0. Hämta fixerad commit, behåll licenstext, attribution inklusive angivna upphovspersoner/källor, ändringsinformation och ShareAlike för distribuerad härledd data. LDraws källattributioner/licenser bevaras separat. Ingen ny licensmotor, källkodsarkivering, separat dataartefakt eller omfattande proveniensmodell. En JSON med commit, LDraw-fingerprint, källfil/linje och licensuppgift räcker tekniskt; vid F3 inkluderar vi datafilen och nödvändig licens/attribution i befintliga paket om distributionens villkor medger det. Ingen ändring av egen kodlicens antas. Inga nya formella beslutsgates utöver att villkoren respekteras. I F1/F2 är data endast temporär i CI; aggregerad mätstatistik publiceras som evidens. Ingen LDCad-applikationskod eller proprietär Studio-data tas in.

## Faktiskt inventerad källstruktur

GitHub recursive tree på fixerad tree SHA rapporterade truncated=false, 4291 blobbar, totalt 1745885 byte. Av 4285 DAT: 3349 direkta parts/*.dat, 849 parts/s/*, 87 p/*, inga andra DAT. 3349/25235 ≈ 13,27% är endast en övre gräns för direkt filnamnsöverlapp, **inte** täckning. Officiell/inofficiell blandning, omnumreringar, dekorvarianter och arv gör råkvoten missvisande. Faktisk täckning efter semantisk resolution, verifierad matchning och kroppskollision är en senare F2–F4-mätning. Produktionsgrinden har fortfarande exakt tre godkända profiler.

Handgranskade faktiska filer (ingen rådata återpubliceras):
| Del | Observerat | Konsekvens |
|---|---|---|
| 3001 | Ingen direkt shadowfil; `parts/s/3001s01.dat` beskriver undersidans grid; LDraw-evidens A visar underdelsreferens | Måste ärva från geometri-DAG, inte bara direkt fil |
| 3003/3004 | Direkt SNAP_INCL till respektive underdelsfil; 3003-underfil har både standardstuds och annan snap | Include, typval och eventuell dubblering mot geometriarv måste lösas |
| 3020 | Direkt kvinnlig cylindrisk snap med grid; standardstuds på undersidan | LDraw-primitiver behövs även för andra sidan |
| p/stud.dat | Manlig cylindrisk snap; nominell snapradie skiljer från kroppens geometri | Kopplingsabstraktion, inte solid kollision |
| p/stud4.dat | Snap-raden kommenterad med notering om oönskad matchning | Kommentar är inte aktiv meta; okänt får inte uppgraderas |
| 4070 | Olika cylindriska orienteringar och sektionsformer | SNOT kräver separat geometri och matchningsregel |
| 2780 | Include av 3673 | Technic-friktion är inte bevisad av gemensam snap |
| 4624 | Cylindrisk axelkontakt samt gruppbaserat däckfäste | Hjulnav/däck behöver två olika kopplingstyper |

Reproducerbar forskningsaudit: `scripts/audit_shadow_sources.py`, separat [workflow](../.github/workflows/shadow-study.yml) med endast studiefils-path-filter/manuell start. Verifierar upstream commit/tree med Git (ingen upstream-kod körs), officiell katalogfingerprint mot DEV-014E och räknar direkt överlapp, rå nåbarhet via LDraw type-1 och SNAP_INCL, metatyper och parameternamn. Varken rådata eller normaliserade kopplingsposter publiceras; bara aggregerat JSON och utvalda ID-statusar. Reachability är överskattande/underläsande forskningsindikator: inga transformationer, CLEAR/ID-ordning, nonrecursive include, skalning/spegling eller semantisk matchning; saknade/tvetydiga referenser redovisas. Ingen ändring av ordinarie CI/release-workflow eller dependency. Audit med ändrat officiellt snapshot stoppar i stället för att jämföra olika versioner; uppdatering kräver separat pin-/evidensbeslut. Faktiskt resultat nedan; källarkiv från denna forskningskörning lagras inte i distributionspaket.

## Kopplingssemantik och huvudsakliga fallgropar

| Meta | Tolkning i F | Produktionsstöd |
|---|---|---|
| SNAP_CYL | M/F, sektioner längs lokal -Y; rund/fyrkant/axel, flexsektioner, caps, center, slide, group, lokal pose och X/Z-grid | Endast uttryckligen verifierad studs/undersida först; senare begränsade pin/axelklasser |
| SNAP_INCL | Lokal include med pose, grid, scale, ID; dokumentationen anger icke-rekursiv include | Implementera faktisk precedens via handorakel och jämförelse med LDCad, aldrig obegränsat rekursivt |
| SNAP_CLEAR | Rensar ärvda snaps helt eller via ID i ordning | Måste respekteras före användning; okänd ordning ger partial |
| SNAP_CLP | Klipp mot manlig cylinder, längd/radie/pose | Senare särskild bar/clip-matchning |
| SNAP_FGR | Växelvis fingrar, sekvens av bredder och grupp | Senare gångjärn, inte godkänt av allmän cylindermatchning |
| SNAP_GEN / äldre SNAP_SPH | Grupp, gender, bounding, match/placement och rotationsfrihet beroende på faktisk dokumentation/data | Inventera okända/nyare parametrar; ingen generell match initialt |

LDraw-filer kan referera till p/, p/48/, p/8/, parts/s/ och andra delar/shortcuts med transform. Shadow läses som namngiven patch; LDraw och Shadow har separata namespaces, officiell/unofficial prioritet måste vara definierad. Snap-grid har valfritt centrerad X/Z-axel i lokal orientering; inte världsraster. Geometriarv kan använda speglade/skaldeformerade matriser som inte är godkända fysiska modellrotationer: separera affine source transform från proper modell-pose; stöd bara korrekt granskade skala/mirror-policyer. Deduplicering får inte ta bort olika kopplingsalternativ; ID/CLEAR scope, originalfil/linje, geometry reference path och source transform ska finnas kvar. SNAP_GEN dokumentation kan ligga efter data; okända attribut/typer ska inte ignoreras i ett annars PASS.

Kropps-/mesh-kollision, fysisk gripkraft, rotationslåsning, toleranser, insertion path och hållfasthet är egna problem. Matchning av punkt/radie/axel räcker inte: korrekt axialt säte, overlap/insertion depth, caps, komplementära sektioner, group/klass, orientering och kompatibilitet, eventuell glidning och rotationsfrihet måste beaktas. Kopplingsgeometri är inte collision mesh. SNOT, clips, hjul och Technic kan ha legitima kroppsenvelopper som överlappar; grova AABB får varken acceptera allt eller ge falsk FAIL. Vid osäker collision eller anslutning förblir leverans blockerad som PARTIAL, kända kollisioner fortfarande FAIL.

## Förenklad utvecklingsplan (ersätter tidigare F1–F6)

LDraw + fixerad Shadow-källa → enkel JSON med kopplingskandidater → befintlig validator/export/Renderer-handoff. En Python-läsare, en JSON, befintliga byggtester. Uppdatera commit manuellt när det behövs. Ingen separat runtime-tjänst.

| Steg | Leverans och acceptans |
|---|---|
| F1 | Läs Shadow CYL, lokal grid/pose, geometriarv, enkel icke-rekursiv INCL och CLEAR. Kandidat-JSON för vanliga klossar/plattor. Faktisk källkörning, 3001/3003/3020-centra jämförs med befintliga oberoende orakel. Okända/skalade/speglade fall blir partial; inga nya leveransprofiler. |
| F2 | Verifiera standardstuds-matchning och kroppskollision för en liten användbar grupp vanliga brick/plate-ID. Återanvänd befintliga geometri-/grafprimitiver. Positiva och negativa kopplingar, förskjutning, yaw, luftglapp, kroppskollision. Utöka bara verifierat scope; osäkra delar är partial. |
| F3 | Integrera godkända profiler i befintlig validator och STEP/export/handoff, paketera enkel JSON och licensinformation med de fem befintliga runtimepaketen + Engine. Full regression av DEV-014E, nya modeller, faktisk paketparitet, ingen svagare gate. Bevara pin 1.6.33. |
| F4 | Prioritera en verklig hjul-/axel-/hållarkombination för små fordon; därefter Technic, SNOT och clips när orakel stödjer det. Ett användbart fall i taget, ingen generell fysikmotor. |

F1 körs i befintlig PR #21 eftersom den ännu inte är mergad. F2–F4 i avgränsade PR. F0:s källaudit och uppmätta råa täckning bevaras som historisk evidens. Ingen separat F5/F6, release eller Renderer-förändring. Manuell fysisk byggnation/Studio kvarstår separat; inga falska fysiska garantier.

### F1 implementation

`scripts/read_shadow_connectors.py` läser arkiven med den befintliga auditens säkra indexering, återanvänder `Pose` och transformerar cylindriska kandidater genom geometry type-1 och icke-rekursiv SNAP_INCL. Lokal grid och CLEAR stöds; okända metas, parametervärden och skalade/speglade ärvda kopplingar flaggas partial. Exakt dedup, enkel begränsning av grid/djup/arbetet; inte en full LDCad-implementation. Tre tidigare handgranskade delars stud-/sätescentra är ett separat orakel. Liten pilot på 18 vanliga ID; de är inte godkända byggprofiler. JSON är en utvecklingsartefakt i temporär CI, inte en leveransresurs. Ingen runtime-modul eller fysisk exportgate ändras. Syntetiska tests körs i ordinarie CI; pinned-source workflow kör läsaren två gånger och jämför byte. Licensdata behöver inte genereras eller återpubliceras förrän F3.

## Faktiskt audit-resultat (F0)

Verifierad implementation `1bd2ba354a4c1e15b6b4704a1732cb4cb0fa6a2a`. [Ordinarie official PR-CI 48626019613](https://github.com/erland/gpt-lego-builder/actions/runs/48626019613) PASS; [push 48626007698](https://github.com/erland/gpt-lego-builder/actions/runs/48626007698) PASS. [Separat källaudit 48626019699](https://github.com/erland/gpt-lego-builder/actions/runs/48626019699) PASS, job 149436815482. [Evidensartefakt 16445297693](https://github.com/erland/gpt-lego-builder/actions/runs/48626019699/artifacts/16445297693), nedladdad och CRC/SHA-256 verifierad: `5582ff4310dc38183f376b470f0e567a153137cfd4aa05806b5eb9a24be6639a`; inre shadow-study.json SHA-256 `25986856c0c65b7da93225561442af6ccde90b298d11dd87455f2aad4617887b`. Upstream git archive SHA-256 `f79c6861871ca3b204177c40aafc8bc591190eaff4f1660a9fd4b247f4f6979d`, officiellt geometry archive SHA-256 `5aa29ab0e89f8956922eb3ccee8bdc98b99c1b51f2766ca3419315b9ad210241`. Dessa hashvärden dokumenterar de faktiskt observerade arkiven; F1 ska fastställa reproducerbar arkiv-/blobpin och hantering av upstream versionbyte. 37 515 geometry DAT, 25 235 katalogmodell-ID. Datakompilatorn finns ännu inte.

| Mått | Antal | Andel av officiella katalogen |
|---|---:|---:|
| Direkt shadowfil matchar katalog-ID | 3 310 | 13,12% |
| Direkt aktiv deklaration (CYL/CLP/FGR/GEN/SPH) | 2 965 | 11,75% |
| Rå nåbar deklaration via LDraw-referenser | 19 088 | 75,64% |
| Rå nåbar deklaration via LDraw och Shadow-INCL | 19 190 | 76,05% |
| Därav utan direkt shadowfil | 15 896 | 62,99% |
| Verifierade leveransprofiler, fortfarande | 3 | 0,01% |

39 direkta Shadow-filer saknar katalogmatchning. 9 tvetydiga LDraw-referensförekomster lämnades oresolveerade i forskningsauditen. Rå reach är inte en matematisk övre/nedre garanti för faktisk täckning: kan inkludera bortklarerade/inkompatibla/skalade/ogiltiga snaps, och kan missa data genom ej resolveerad semantik. Den räknar minst en nåbar deklaration, inte ett komplett kopplingspar, inte en komplett partprofil eller kroppskollision. F1–F2 undersöker resolverade kandidater för pilotdelar. F2–F3 verifierar faktisk leveranskapacitet.

| Aktiv metatyp | Deklarationsrader | Filer |
|---|---:|---:|
| SNAP_CYL | 6 734 | 3 590 |
| SNAP_INCL | 506 | 390 |
| SNAP_CLEAR | 332 | 331 |
| SNAP_FGR | 335 | 262 |
| SNAP_GEN | 328 | 254 |
| SNAP_CLP | 160 | 113 |

Rå syntaxinventering ger också 3 366 CYL-gridförekomster, 1 553 CYL-slide, 58 CYL-mirror, 22 CYL-scale, 118 CLEAR-id, 134 GEN-match, 121 GEN-placement, två INCL-slide (inte i granskad äldre include-tabell), en CLP-gender och fyra CLP-group. Okänd semantik i F1 flaggas partial i stället för att gissas. Ingen aktiv SNAP_SPH i denna revision. Detaljer per typ/parameter och 38 handvalda del-ID finns i audit-JSON.

Korgobservation: 3001, 3005, 3010, 3009, 3622, 3023, 3068b/3069b saknar direkt shadowfil men är rått nåbara, liksom 30027b, 56902 och 6249; 92912 och 6014b är kataloggiltiga men saknar rå nåbar deklaration i denna audit. 4624 och 3641 är direkt rådeklarerade. Det är kandidater till framtida hjul-/däckstudie, inte verifierade hjulpar. Dessa siffror motiverar fokus på arv och standardstuds före generell matchmotor. Ingen runtimeändring i F0.

**Nästa steg:** F2 efter merge av PR #21. F1 COMPLETE för den avgränsade dataläsaren, inte fysisk validering. Manuell DEV-014E-acceptans fortsatt öppen.


## F1 – verifierat experiment

Implementation `9b03ebf9f0c9444ad4e2352e228e3f22d29e55ca`. [Official CI](https://github.com/erland/gpt-lego-builder/actions/runs/48632438018), [push](https://github.com/erland/gpt-lego-builder/actions/runs/48632419090), [pinned-source test](https://github.com/erland/gpt-lego-builder/actions/runs/48632438066): PASS. Faktiskt piloturval: 18 del-ID, 313 cylinderkandidater, 12 candidate utan rapporterat läsproblem (inte liktydigt med fullständiga kopplingar), sex partial. Tio av tolv candidate har standardcentra på båda sidor, inklusive de tre tidigare verifierade delarna; 3005/3024 saknar standardiserade undersidescentra i detta urval och kräver särskild matchning senare. 3010 är partial trots centra på båda sidor. 3001/3003/3020 matchar exakt oberoende orakel (8/4/8 stud- respektive sätescentra). Syntetiska test för grid, transform, CLEAR, nonrecursive INCL, malformed/unknown, kommentarer, scale, cykel och saknad geometri PASS. Två faktiska genereringar byte-identiska; JSON SHA-256 `14a9b2975d72ab721ad08e2ba30d300ce9a8d885a505369995187b0dcba9f823`. [Aggregerad evidensartefakt](https://github.com/erland/gpt-lego-builder/actions/runs/48632438066/artifacts/16450575330) hämtad CRC och SHA256 PASS (`1910f22e9edf0a021ec6e9599dfc78feea90708025e9afd4cd8e540a024f4ccc`). Full CI med befintliga fem runtimepaket och Engine grön; ingen ny data i paketen. Nästa F2: börja med sju ytterligare pilot-ID med både standardstud-/sätescentra utan rapporterade läsproblem; verifiera kroppsdimensioner och matchning separat innan eventuell aktivering F3. Ingen licensplattform, ny tjänst eller produktionsändring.

## F2 – standardstudspilot (COMPLETE, experiment)

PR #21 mergad, baslinje `9f4b1f64f7116081137ad60ec049ca965e8d5a57`, main CI 48633710382 PASS. Sju nya vanliga plattor med kompletta standardcentra (3021, 3022, 3795, 3031, 3032, 3034, 3035). En liten experimentell profiluppsättning, återanvänder befintliga Profile/Pose/place/match_pair och assembly_graph.analyze genom explicit profilargument; inga ändringar i produktionsstandardens tre profiler, pipeline, export eller paketering av kopplingsdata. Verifierar både CYL-centra och actual official LDraw kroppsenvelopper, rim, studtoppar, protrusion och undersidesrör genom befintlig A-geometriläsare; tube-oraklet utökas till X/Z-grid, med oförändrad evidens för A:s tre delar. F2 kontrollerar nominell kroppskollision, inte mesh eller clutch. 438 graph-fall: varje ordnat par bland tio profiler (standard, yaw 90°, luftglapp, kroppskollision), överhäng, halvstuds, kantkontakt, sideways, okänd del, brygga och litet chassi. Syntetisk CI och faktisk pinned-source test. Inga nya runtimeprofiler eller dataartefakter före F3. F3 efter merge av PR #22. Manuellt fysisk/Studio fortfarande not_run.

DEV-014F2 COMPLETE (experiment): sju nya plattor, totalt tio testade standardstudsprofiler. Faktisk pinned Shadow/LDraw-evidens och 438 graph-fall PASS; 110 studs/60 undersidesrör verifierade. Official CI 48634426184, push 48634416484 och källaudit 48634426060 PASS. Befintliga tre produktionsprofiler och leveransgate oförändrade. Nästa F3: integrera och paketera enkel data/attribution, full regression. Fysisk/Studio-acceptans fortsatt not_run.

Verifierad implementation `6725eae26744d2ba6cbfe0450cc77905830b8922`. [Official CI](https://github.com/erland/gpt-lego-builder/actions/runs/48634426184), [push](https://github.com/erland/gpt-lego-builder/actions/runs/48634416484), [pinned-source test](https://github.com/erland/gpt-lego-builder/actions/runs/48634426060): PASS. Faktisk källaudit rapporterar 10 experimentella profiler, 438 matchnings-/graf- och kollisionsfall. Sju nya plattor har exakta Shadow-standardcentra på båda sidor, matchande verkliga mesh-bounds, rim, 110 studpositioner och 60 undersidesrör; röroraklet är samma som DEV-014A med en extra Z-loop. Källdelarnas verkliga arkivhuvuden redovisas; ingen separat tracker-update-granskning påstås. Nedladdad [evidensartefakt](https://github.com/erland/gpt-lego-builder/actions/runs/48634426060/artifacts/16449228412): ZIP CRC och SHA256 PASS (`3cffbcbf1fdffdaeb8524b281e7b8e5a83a413ac5ad4858b52c374b80f8a2ccf`), pilot-JSON SHA256 `f5b47559831a71e6d8cbe4c54dfc1e091beadeb6f9367778b54407f9f0ba26e3`; separat lokal kontroll av alla 60 rörpositioner PASS. Befintliga 8 evals, A-geometripin, distributionsmotor 1.6.33, releaseintegritet, fem runtimes + projekt/Engine, 14 referensfall i sju paket (448 CLI-anrop) och pinned Renderer-parser passerade i full CI. Inga nya profiler i den ordinarie leveransgaten. F3 ska integrera de verifierade sju, bevara partial för andra, inkludera enkel datafil med källa/licens/attribution i befintliga paket, och verifiera faktisk export och runtimeparitet; ingen separat tjänst eller licensplattform. F4 hjul därefter.

## F3 – integrerad standardstuds (implementation, verifiering återstår)

PR #22 mergad, baslinje a1049168154ec0b6276f0d0e35bbe6130b2ab2e6, main CI 48640753710 PASS. Använd tio profiler som ordinarie default, `basic-stud-seating-v2`: befintliga tre + sju plattor i `catalog/verified-stud-profiles.json` med originalets CC BY-SA 4.0-licens och NOTICE. Ingen komplett upstreamkopia, licensmotor eller ny runtime-tjänst. Datafil och två licens-/attributionsfiler ingår i samma explicit deklarerade assets och Engine-manifest; flat Skills läser assets/. Katalogfingerprint måste överensstämma med den granskade officiella källan vid användning av nya profiler. Legacy A-geometrievidens och treprofil-orakel bevaras separat för regression. Verifierad lokal X/Z-geometri används också i äldre AABB-kontrollen i stället för katalogbeskrivningens ordningsantagande. Kvarvarande okända/unsupported kopplingar blockerar fortfarande export. F2:s faktiska källaudit jämför den paketerade JSON:ens mått mot återgenererade kandidater och officiella rim-/stud-/tube-orakel. 14 befintliga referenser bevaras; sju nya official-only fall (2 positiva faktiska LDR och 5 negativa export/handoff, reparationsplan, STEP och BOM). Faktiska sju ZIP-paket verifierar också data-/licensbyteparitet. Fysisk/Studio not_run; release, Renderer, distributionsmotorpin oförändrade.
