# DEV-014D – blockerande leveransgate

Baslinje 2e7ac81d3d8e2245f893d94cc7bc5ce207faeddc, main CI 48606148029 PASS. DEV-014C mergad. Status: implemented_pending_ci; inte COMPLETE.

- Befintlig statisk förkontroll behålls och är uttryckligen en format-/diagnostikfunktion, inte leveransbevis.
- Leveransvalidatorn kräver scope-bunden fysisk PASS. Fysisk partial blockeras, med bibehållen diagnostik om osäkerhet, inte påstådd fysisk omöjlighet. Ingen skiss/override. Ingen sekvens krävs för geometri-only; given sekvens måste passera.
- Samma säkra exportväg återvaliderar före skrivning. Handoff prepare kräver aktuell internmodell och katalog och matchar en ny deterministisk export exakt byte för byte. Den rena bytehjälparen används endast för format-/receipt-unit-test, inte leverans.
- Historiska frånkopplade Studio-fixturer bevaras; positiva produktionsprov använder sammanfogade motsvarigheter. Ny gate-, reparations-, sekvens-, partial-, kollisions- och handoffregression.
- Tre stödda profiler. Ingen allmän mesh-, clutch-, stabilitets- eller monteringsåtkomstgaranti. Ingen release, extern Renderer-ändring eller Modal. Versionspinning 1.6.33 oförändrad.

Full CI, faktiskt projekt-ZIP, fem runtimepaket och LEGO Engine samt oberoende artefaktkontroll krävs innan COMPLETE. Lokal GPT Byggaren Engine saknas i aktuell arbetsyta; ingen lokal paketering eller hostacceptans påstås.

Initial official CI [48619296113](https://github.com/erland/gpt-lego-builder/actions/runs/48619296113): official catalog 25235 parts/322 colors, pinned geometrievidence PASS, DEV-014A–D and 8/8 evals PASS; distribution build failed because assembly section title changed. Restore canonical section identifier without reverting gate semantics; extend partial/repair package tests and exact-byte mismatch test. Full fresh CI still required.
