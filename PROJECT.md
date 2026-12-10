# LEGO Modellbyggaren

## Syfte

Skapa en GPT som omvandlar en textuell beskrivning av ett LEGO-bygge till en verifierad LDraw-kompatibel modellfil för import i BrickLink Stud.io.

## Målbild

**Textbeskrivning → strukturerad konstruktion → verifierade delar → LDraw-export → Stud.io.**

GPT:n ska inte själv behöva producera färdiga PDF-bygginstruktioner. Stud.io används för visuell slutgranskning och Instruction Maker.

## Arkitekturprinciper

- `canonical/core.md` och `canonical/skills/lego-model-building/behavior.md` är kanoniskt beteendekontrakt.
- En strukturerad intern modell införs före LDraw-serialisering.
- LDraw-biblioteket blir primär sanningskälla för delreferenser.
- Delvalidering är blockerande: overifierade delar får aldrig användas i en färdig verifierad modell.
- Fem aktiva distributioner byggs från samma kanoniska kontrakt; Custom GPT är historisk.

## Projektprofil

`zip_first_advanced`

## Viktiga avgränsningar för version 1

Ingen full fysiksimulering, ingen prisoptimering och ingen garanti att varje giltig LDraw-del/färg-kombination har funnits kommersiellt. Dessa kan utvecklas senare.

## Intern modellrepresentation

Version 1.0 av mellanformatet finns i `schemas/model.schema.json`. Positioner uttrycks i LDraw Units (LDU), rotationer som 3×3-matris och varje del bär separat status för katalog- och placeringsvalidering. Se `docs/internal-model.md` för mapping mot LDraw type-1-rader.



## Migration
Se `docs/migration-1.6.33/plan.md` och `migration-status-1.6.33.yaml`.

## Valfri integration med LEGO Renderer
Renderer är ett separat MCP-system. Modellbyggaren äger konstruktion, statisk validering och LDraw-export; Renderer äger privat lagring/versioner och explicita renderingsjobb. Ingen hård dependency, ingen implicit byggsekvens och ingen fysisk garanti. Se docs/renderer-integration.md.

## Planerad fysisk validering (DEV-014)
Modellbyggaren äger konstruktion, kopplingsvalidering och korrigeringsloop. Ren deterministisk Python-kärna, först begränsad till evidensbundna standardkopplingar. Renderer äger fortsatt presentation; eventuell delad validator först efter separat beslut. [DEV-014](docs/dev-014-buildability-validation.md). Ingen fullständig fysik-/hållfasthets- eller monteringsgaranti. Befintligt beteende oförändrat tills implementation och acceptans.


DEV-014D: blockerande leveransgate och fysisk reparationsplan implementerade som källändringar; full official CI, faktisk paketering och oberoende verifiering återstår. Ingen release, Renderer-ändring eller Modal. DEV-014D är inte COMPLETE. Se [DEV-014D](docs/dev-014d-delivery-gate.md).
