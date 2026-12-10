# DEV-014F0 – förstudie av LDCad Shadow Library

**Beslutsläge:** förstudie och utvecklingsplan; ingen runtimeimplementation eller ändrad exportgate. Ägaren 2026-12-10 godkänner att F påbörjas med förstudie. Baslinje `0e3410c77b01ab6df12dd400f1e08f9f28213106`, PR #20 mergad, main CI [48624634301](https://github.com/erland/gpt-lego-builder/actions/runs/48624634301) PASS. DEV-014E:s manuella fysisk/Studio-acceptans kvarstår parallellt. F0 COMPLETE som förstudie efter källaudit och grön CI; inte ett godkännande av bred byggbarhet eller dataredistribution. F1–F6 ett avgränsat steg per PR. G fortsatt deferred.

## Samlad rekommendation

Använd Shadow Library som versionslåst datakälla, inte som en fysikmotor eller en ny LDCad-runtime. Bygg en separat normaliserad connector-datamängd från LDraw-geometri och Shadow-data med egen licens/manifest; behåll befintlig Python-valideringskedja. Behåll de tre handgranskade profilerna som regressionsorakel. Börja med standardstuds och rektangulär nominell kroppskollision, sedan särskilt prövade SNOT/Technic/clip-familjer. Gör inte ett generiskt "snap = fysisk PASS". LDraw är auktoritet för del-ID/geometri, Shadow för kandidater till kopplingar och våra regler för leveransbeslut. Renderer äger fortsatt presentation.

## Primärkällor och pin

Granskade 2026-12-10:
- [Shadow-repository, fixerad revision](https://github.com/RolandMelkert/LDCadShadowLibrary/tree/9b1131fb1991f8c0bfc072325e4e12f6271aba35), commit `9b1131fb1991f8c0bfc072325e4e12f6271aba35`, 2026-09-10 19:58:44 UTC, Git tree `b498373d9258a0a723e5ac549171b09208da5bb2`. [README](https://github.com/RolandMelkert/LDCadShadowLibrary/blob/9b1131fb1991f8c0bfc072325e4e12f6271aba35/README.md), [LICENSE](https://github.com/RolandMelkert/LDCadShadowLibrary/blob/9b1131fb1991f8c0bfc072325e4e12f6271aba35/LICENSE.md), [CONTRIBUTING](https://github.com/RolandMelkert/LDCadShadowLibrary/blob/9b1131fb1991f8c0bfc072325e4e12f6271aba35/CONTRIBUTING.md).
- [LDCad shadow library](https://www.melkert.net/LDCad/tech/shadowLib), [LDCad meta reference](https://www.melkert.net/LDCad/tech/meta), [CC BY-SA 4.0 legal code](https://creativecommons.org/licenses/by-sa/4.0/legalcode.en), särskilt §3 och §4 (även databasskydd).
- [LDraw legal information](https://library.ldraw.org/documentation/licenses-and-legal/legal-information), [parts policy](https://library.ldraw.org/documentation/policies-and-procedures/parts-library-policies-and-faq), [contributor agreement](https://ldraw.org/ldraw-org-contributor-agreement). Separata licenser per del; dagens CC BY 4.0/CC0, historisk CC BY 2.0 förekommer. Befintlig officiell katalog: DEV-014E, 25235 modell-delar, fingerprint `sha256:dde1935ccdd429318addd47fd76dd4cdfecdd964b24e927a61cb628441403b0a`, LDraw 2026-11 evidens.
- [Upstream forum – etablering](https://forums.ldraw.org/showthread.php?mode=threaded&pid=47273&tid=26604) och [rapporterade snap-fel](https://forums.ldraw.org/printthread.php?page=3&tid=23807) visar att data underhålls men att fel och avsiktligt ofullständiga definitioner förekommer.

## Licens och distributionsbeslut

Shadow Library: CC BY-SA 4.0, användning och bearbetning tillåten även kommersiellt. Vid delning bevara attribution, käll-URI, licenslänk, förbehåll och ändringsinformation; härledd skyddad datamängd under samma/kompatibel licens. Databasrättigheter kan omfattas; normaliserad JSON är inte en licensmässig nollställning. LDraw-geometrikällor behåller sina egna attributioner. Ingen LDCad-applikationskod eller Studio-proprietär data ska hämtas in. Ingen slutsats om att hela programkoden måste eller aldrig måste licensieras om: bedöm faktisk derivation/aggregation och plattforms-/EULA-villkor före distribution; detta är teknisk licensanalys, inte juridiskt besked.

Alternativ:
1. **Rekommenderat:** separat dataartefakt (rådata ej nödvändiga i runtime) med CC BY-SA 4.0, source lock, licens/NOTICE, upphovs-/historikspår, ändringslogg, hash och formatversion. Samma verifierade datamängd kan senare inkluderas som avgränsad resurs i Engine och fem runtimes efter licens- och storleksgrind. Ingen extra runtime-nätåtkomst, cache eller ny tjänst. Automatisk distribution och ordinarie leveransaktivering först vid separat godkännande i F5.
2. Separat användarhämtad dataset-ZIP från fixerad revision om villkoren för paketering inte är förenliga; sämre UX och fler obligatoriska beroenden, men reservväg.
3. Fortsatt handskrivna profiler: enkel juridik och hög evidenskvalitet men dålig skalbarhet; behåll för orakel/explicita undantag, inte som huvudstrategi.
4. Generell mesh-/fysiksimulering eller körning av LDCad/Studio: kostnad/komplexitet, plattformsberoende och licensrisk; inte F0–F5.

F1–F4 får undersöka råmaterial på fixerad källrevision och testdata i CI utan att publicera själva biblioteket eller bearbetade dataset i projekt-ZIP, release eller runtime. Licensgodkännande är explicit grind; inga råfiler eller utdrag i denna PR. F1 ska fastställa lagrings-/paketeringskontrakt inklusive metadata per källa och kontroll av vilka data som är härledda. Projektets baslinje innehåller ingen identifierad LICENSE/NOTICE/COPYRIGHT-fil i Git-trädet; därför ska F1 också klargöra egen kodlicens och plattformsvillkor, utan att förutsätta att egen kod har en viss öppen licens. Inga restriktioner eller DRM på CC-materialet. Om osäkerhet kvarstår: ingen redistribution.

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

## Målarkitektur

```text
LDraw official snapshot + pinned Shadow snapshot
               | (build-time offline compiler; source lock)
               v
   versioned connector dataset + provenance + license
               | read-only lookup / explicit support classification
               v
  placed connectors + bounded candidate match + collision policy
               |
   existing expanded assembly graph + STEP graph + failure handling
               |
  unchanged fail-closed validated export / byte-bound Renderer handoff
```

En gemensam datakatalog med lookup för konstruktion (delval och föreslagna kompatibla kopplingar) och validering. LLM får inte beräkna/snappa om verifierade positioner på eget antagande; deterministic helper kan senare ge placeringsförslag i separat operation, aldrig tyst förändra input. Ingen ny MCP, extra LLM, databas, fristående tjänst eller nätverksanrop i runtime. Kompilatorn är utvecklings-/buildverktyg, inte publikt runtime-tool. Data med versions-/fingerprint mismatch, saknad manifest/fil eller okänd typ stänger berörd verifiering. Befintliga profiler kvar som fallback enbart i sitt explicit verifierade scope, inte bypass för andra delar.

Föreslaget record (inte kontrakt ännu): part_id, source refs (path, line, SHA256, upstream commit, geometry fingerprint, ancestry + applied clear), canonical local frame, connector type + class + gender/group + sections/radius/length/caps/placement/slide, confidence/support state, body-collision capability/limits, validated-pair policy, normalized-data version, license attribution. Distinkta statusar: no_data / raw_candidate / resolved / match_supported / collision_supported / delivery_verified; per del **och** per kopplingsklass/part-par, inte bara en boolean. Rapporter binder dataset hash och matchningsregel, behåller instansvägar, STEP-resultat och separata BV/MV/GE-koder. Budgetar för source ZIP, filstorlek, depth, visits, referenser, grid-celler, normaliserade connectors, par, spatial buckets och sekvensarbetet; inga tysta truncationer.

## Utvecklingsplan – ett steg per PR

| Steg | Leverans | Acceptansgrind |
|---|---|---|
| F0 (denna PR) | Källstudie, licensalternativ, inventering, mätbar audit, plan | Pinned tree, faktiskt audit-resultat och grön befintlig CI. Ingen produktionsändring |
| F1 | Source lock, licens-/NOTICE-/datasetkontrakt, säker lokal ingest och syntaktisk parser | Arkiv-/blobhashar, officiell geometri-/katalogpin, path safety, budget, alla observerade meta-/parametertyper kategoriserade, kommentarer ignoreras, okänd/malformed ger explicit unsupported, syntetiska negativa tests; ingen redistribution |
| F2 | Resolver och deterministisk compiler: geometriarv, SNAP_INCL/CLEAR, grid, transforms, dedup och proveniens | Oberoende 3001/3003/3020-orakel inklusive signed Y, include+geometriarv och clear-ID/ordning, skalning/spegling, cycle/missing/ambiguous; jämför med faktiskt LDCad-observation där möjligt, dokumentera avvikelser. Full coverage funnel, ingen ny leverans-PASS |
| F3 | Pilot standardstuds: normaliserad data, konservativ matchning och nominell kroppskollision för 15–25 vanliga brick/plate-ID, delvalshjälp | Minst 15 godkända ID totalt (inkl. tre tidigare) om faktisk evidens stöder dem; annars dokumenterat blockerad expansion, inga godtyckliga ID. Handorakel för storlek/axel, brick/plate-säte, glapp, offset, side contact, felrotation, oprofilerad del, korrekt steg/montering och reparationsloop. Diagnostik jämför gamla tre profiler; allt unsupported fortsatt partial |
| F4 | Integrera utökad studs-only validator i befintlig pipeline i isolerat utvecklings-/acceptansläge; ingen aktivering i ordinarie leverans före F5 | Ingen regression i samtliga 14 DEV-014E-fall, inklusive tidigare unsupported-fall som endast omklassas med ny evidens och separat orakel. Behåll en fryst treprofil-baslinje. Faktiska godkända och nekade exporter, reparation/ny validering, STEP/BOM och handoff; bounded 10k-part sparse test och tät-budget partial; same source hash/fingerprint. Ingen skiss/override |
| F5 | Licensbeslut, datadistribution, integrerad offlineacceptans och först därefter aktivering i ordinarie leverans; operatörsprov | Separat licensbeslut före redistribution, notice/attribution, dataset-/manifesthash, strikt Engine allowlist, five runtimes + project + Engine på official snapshot, positiva/negativa paket-CLI, saknad/tamper/version mismatch fail closed, oberoende ZIP-test, ny manual fysisk/Studio-checklista. Inga ändringar på distributionsmotor 1.6.33, version eller release utan ägarbeslut |
| F6 (senare separat beslut) | En kopplingsfamilj i taget: SNOT, pin/axel/hål, clips/bars, hjul/däck, hinge/ball | Särskilda matchnings- och collision-orakel, tillåtna frihetsgrader, partial/unsupported för övrigt. Praktisk provbyggnation före påstående om faktisk fysisk acceptans. Inte generell fysik; G fortsatt separat |

Prioritera vanliga bricks/plates för att snabbt öka användbarheten. För hjulförsedda fordon (användarens tidigare racerbil) krävs minst verifierad hjul-/axel-/hållarkombination; ett direkt snap-ID för ett hjul räcker inte. En första hjulvertikal slice efter F5 kan väljas framför bred Technic-täckning, med verkliga delar och separat test.

Mät varje steg: (1) officiella katalog-ID, (2) direkt patch-ID, (3) rå reachable declarations, (4) fullt resolverade utan blockerande okänd semantik, (5) match_supported per klass, (6) geometry_supported, (7) faktiskt godkända leveransprofiler + positiva/negativa par och modeller. Komplettera med representativ vanliga-delar-korg (explicit ID och källa; inte påstådd marknadsandel), felorsaker, max arbetstid/minne och datasetstorlek. Inga procentlöften innan oraklen passerat. Hög rå nåbarhet utan collision-stöd är inte byggbarhet.

## Stopplinjer och kvarstående arbete

Ingen produktionskopplingsdata, ny profil, ny release, Renderer-ändring, Modal-kostnad eller versionsuppgradering i F0. Shadow är en assisterande källa med egna fel/versionsdrift; ingen full fysisk garanti. Tidigare GP504/OpenCode-/host-/Studio-/fysisk acceptansgrindar kvarstår. Efter F0-merge med grön CI: F1, med explicit licensgranskning och read-only ingest. DEV-014E-manualen kan slutföras oberoende.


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

39 direkta Shadow-filer saknar katalogmatchning. 9 tvetydiga LDraw-referensförekomster lämnades oresolveerade i forskningsauditen. Rå reach är inte en matematisk övre/nedre garanti för faktisk täckning: kan inkludera bortklarerade/inkompatibla/skalade/ogiltiga snaps, och kan missa data genom ej resolveerad semantik. Den räknar minst en nåbar deklaration, inte ett komplett kopplingspar, inte en komplett partprofil eller kroppskollision. F2 måste mäta verklig resolverad täckning. F3–F5 måste mäta verifierad leveranskapacitet.

| Aktiv metatyp | Deklarationsrader | Filer |
|---|---:|---:|
| SNAP_CYL | 6 734 | 3 590 |
| SNAP_INCL | 506 | 390 |
| SNAP_CLEAR | 332 | 331 |
| SNAP_FGR | 335 | 262 |
| SNAP_GEN | 328 | 254 |
| SNAP_CLP | 160 | 113 |

Rå syntaxinventering ger också 3 366 CYL-gridförekomster, 1 553 CYL-slide, 58 CYL-mirror, 22 CYL-scale, 118 CLEAR-id, 134 GEN-match, 121 GEN-placement, två INCL-slide (inte i granskad äldre include-tabell), en CLP-gender och fyra CLP-group. Parsern i F1 ska inventera, klassificera och testa sådana avvikelser i stället för att gissa. Ingen aktiv SNAP_SPH i denna revision. Detaljer per typ/parameter och 38 handvalda del-ID finns i audit-JSON.

Korgobservation: 3001, 3005, 3010, 3009, 3622, 3023, 3068b/3069b saknar direkt shadowfil men är rått nåbara, liksom 30027b, 56902 och 6249; 92912 och 6014b är kataloggiltiga men saknar rå nåbar deklaration i denna audit. 4624 och 3641 är direkt rådeklarerade. Det är kandidater till framtida hjul-/däckstudie, inte verifierade hjulpar. Dessa siffror motiverar fokus på arv och standardstuds före generell matchmotor. Ingen runtimeändring i F0.

**Nästa steg:** F1 efter merge av PR #21 och slutligt gröna checks. Separat licensbeslut, säker source lock/ingest och syntaktisk parser; varken redistribution, produktions-PASS för nya delar eller ändrad exportpolicy. Manuell DEV-014E-acceptans fortsatt öppen.
