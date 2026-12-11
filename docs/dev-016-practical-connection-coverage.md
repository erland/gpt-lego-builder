# DEV-016 – Praktisk täckning av kopplingsprofiler

**Status:** föreslagen utvecklingsplan; ingen produktionsändring, ingen ny profil verifierad. Baslinje ca916a1082f3bffba76cc6e7c1615b50ad9e20de, PR #27 mergad 2026-12-11. Prioritet: faktisk modellkonstruktion före ytterligare presentationsutveckling. DEV-014E/F4:s manuella acceptans kvarstår.

## Problem och mål

Användarens faktiska försök att bygga en Porsche-liknande alternativ bil av LEGO City 60312 med Engine 1.4.1 blockerades av saknade profiler för 11477/15068 och hjul. F3 gav tio standardstudsprofiler och F4 en enda 4600/4624c01-hjulfamilj. F0 fann 3310 direkta katalogmatchningar och 19190 rått nåbara Shadow-kandidater bland 25235 LDraw-ID; detta är inte fysisk täckning. Större faktisk användbarhet kräver återanvändbara verifieringsregler och en mätbar testkorg, inte ytterligare handkodning av en del per PR eller generell godkännande av snap-data.

Källor: [BrickLink 60312-1](https://www.bricklink.com/CatalogItemInv.asp?S=60312-1), [BrickLink inventering](https://v2.bricklink.com/en-us/catalog/set/60312-1/inventory), [Brickset inventering](https://brickset.com/inventories/60312-1), [tidigare Shadow-studie](dev-014f-shadow-study.md). Offentliga sökutdrag 2026-12-11 bekräftar 11477 (2 blå + 4 vita), 15068 (1 blå), 65202 (1 svart), 11208c01 (4 hjulenheter, 11208/11209); full inventering, eventuella separata hjulfästen, LDraw-alias, dekor och färgmappning ännu inte verifierade. 94 är setets angivna antal, inte en verifierad nämnare för del-ID eller fordonsdelar. Inga upphovsrättsskyddade katalogtexter eller bilder återpubliceras.

## Steg (ett i taget)

### DEV-016A – Mätning och verifieringskorg (nästa)
- Frys en lokalt reproducerbar, källbelagd 60312-inventering (antal, färg, design-ID, LDraw-ID). Stäm av minst två källor inklusive LEGO:s egen dellista när möjligt. Separera reservdelar, minifigur/tillbehör, dekor och fysiska komponenter från sammansatta LDraw-shortcuts. Ingen dubbelräkning. Behåll ej resolveerade alias som explicit okänt.
- Återanvänd scripts/read_shadow_connectors.py, den pinnade F0/F1-källan, officiell LDraw-katalog, scripts/connection_profiles.py och befintliga CI. Mät per ID och viktat per fysisk instans: katalogupplösning, aktiv produktionsprofil, Shadow-kandidater, ej stödda kopplingstyper/partial, saknad evidens. Använd runtimeprofilernas faktiska inläsning, inte statisk gissning. Redovisa full set-inventering separat från bilens byggdelar.
- Prioritera återanvändbara familjer efter antal och betydelse; identifiera exakt hjul-/nav-/fästkedja via instruktioner och geometri. Mät även en liten bred korg av vanliga bricks, plates, tiles och slopes utanför 60312 för att upptäcka överanpassning.
- Klart när deterministisk maskinläsbar täckningsrapport med uttryckliga nämnare, källpin, reproducerbar körning, tester och faktiskt CI-resultat finns. Ingen ändring av exportgate eller runtimeprofiler i A.

### DEV-016B – Vanliga studfamiljer i batch
- Utöka återanvändbara regler för bricks/plates/tiles/slopes, börja med 11477 och 15068. Använd pinnad Shadow-resolution, verkliga LDraw-primitiver/geometrievidens och konservativa kroppsenvelopper. Studslösa ovansidor är giltiga när undersidan är verifierad; inga uppfunna anslutningar. Stöd komplexa kroppar endast där nominell kollision kan bedömas; okända kvarstår partial.
- Generera enkel versionsbunden datafil i befintliga paket, återanvänd verifieringskod; inte ny databas eller tjänst. Automatisera aktivering av profiler endast för familjer där samma geometriska evidensregler och positiva/negativa orakel verkligen håller. Avvikande profiler förblir blockerade.
- Testa korrekt anslutning, glapp, felvänd anslutning, otillåten kollision, rotation/överhäng och frånkopplad del. Bevara befintliga profiler och 28 referenser. Mät före/efter med A:s oförändrade nämnare.

### DEV-016C – Fordonsfamilj och återstående praktiska blockerare
- Verifiera den faktiska 60312-kedjan: 11208, 11209, 65202, alla eventuella hjulhållare samt korrekt shortcut-alias. Återanvänd F4, separera däck/nav och nav/axel; godkänn inte chassit som standardrektangel om urtag/hjulgeometri kräver annan modell. Bevisa tillåtna och otillåtna matchningar, axelriktning, kroppskollision samt att hjul verkligen kopplas till modellen; fri rullning/manuell provbyggnad separat.
- Hantera därefter resterande blockerare för en faktisk alternativbil (exempelvis sidostuds, hjulhus och modifierade delar) genom minsta återanvändbara verifierade kopplingstyp, utan generell LDCad-implementation. Redovisa explicit om något måste lämnas utanför.
- Klart när minst en fyrhjulig chassireferens använder just 60312-delar, passerar verifierad export, har full fysisk kopplingsgraf och negativa varianter blockeras.

### DEV-016D – Praktisk acceptans och distribution
- Bygg en Porsche-inspirerad alternativbil med profilen Erfaren, uteslutande ur 60312:s tillgängliga antal och färger. Ingen skyldighet att förbruka alla delar; däremot ingen dold ersättning med del utanför setet.
- Kontrollera inventeringsgränser (inklusive shortcuts), faktisk katalog, fysiska kopplingar, varje byggsteg, exportens BOM/STEP och byte-exakt Renderer-handoff. En korrekt delmängd räcker för Porsche-referensen men inte för påstående om full set-täckning; rapportera resterande profiler tydligt.
- Verifiera full officiell CI, fem runtimepaket + projekt-ZIP + Engine och befintliga referenser/adaptiva steg. Kontrollera faktiska ZIP, checksumma, licens/attribution, negativ export/handoff, och faktisk LDR/MPD. Studio/fysisk provbyggnation markeras separat som not_run tills utförd. Renderingsjobb/release/deploy kräver separat beslut.

## Principer och avgränsning

- Behåll blockerande export för partial/fail. Skilj giltig katalogdel från verifierad kopplingsprofil och faktisk byggbarhet. Ingen falsk garanti, inget godkännande baserat på att ett renderat utseende är korrekt.
- Återanvänd Shadow-pinnen och licens/NOTICE (CC BY-SA 4.0); härledd data distribueras med samma villkor och källreferenser. LDraws källattributioner bevaras. Ingen separat release för data, tjänst, licensmotor eller full fysiksimulering.
- Ingen förändring i LEGO Renderer. DEV-014G fortsatt deferred, utom uttryckligen avgränsade återanvändbara regler i DEV-016.
- Efter D: välj nästa representativa set baserat på uppmätt täckningsgap, inte ett mål om 100 % av alla 25235 ID. Skilj semantisk verifieringsgrad från rå katalogmatchning.
