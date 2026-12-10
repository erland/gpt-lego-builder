# DEV-014D – blockerande leveransgate

Baslinje 2e7ac81d3d8e2245f893d94cc7bc5ce207faeddc, main CI 48606148029 PASS. DEV-014C mergad. Status: COMPLETE offline efter verifiering av implementationen 1aab29d2aa20fb52617326b58f4d7092bdccafca.

- Befintlig statisk förkontroll behålls och är uttryckligen en format-/diagnostikfunktion, inte leveransbevis.
- Leveransvalidatorn kräver scope-bunden fysisk PASS. Fysisk partial blockeras, med bibehållen diagnostik om osäkerhet, inte påstådd fysisk omöjlighet. Ingen skiss/override. Ingen sekvens krävs för geometri-only; given sekvens måste passera.
- Samma säkra exportväg återvaliderar före skrivning. Handoff prepare kräver aktuell internmodell och katalog och matchar en ny deterministisk export exakt byte för byte. Den rena bytehjälparen används endast för format-/receipt-unit-test, inte leverans.
- Historiska frånkopplade Studio-fixturer bevaras; positiva produktionsprov använder sammanfogade motsvarigheter. Ny gate-, reparations-, sekvens-, partial-, kollisions- och handoffregression.
- Tre stödda profiler. Ingen allmän mesh-, clutch-, stabilitets- eller monteringsåtkomstgaranti. Ingen release, extern Renderer-ändring eller Modal. Versionspinning 1.6.33 oförändrad.

Full CI, faktiskt projekt-ZIP, fem runtimepaket och LEGO Engine samt oberoende artefaktkontroll krävs innan COMPLETE. Lokal GPT Byggaren Engine saknas i aktuell arbetsyta; ingen lokal paketering eller hostacceptans påstås.

Initial official CI [48619296113](https://github.com/erland/gpt-lego-builder/actions/runs/48619296113): official catalog 25235 parts/322 colors, pinned geometrievidence PASS, DEV-014A–D and 8/8 evals PASS; distribution build failed because assembly section title changed. Restore canonical section identifier without reverting gate semantics; extend partial/repair package tests and exact-byte mismatch test. Subsequent full CI passed.


## Verifiering

- Implementation `1aab29d2aa20fb52617326b58f4d7092bdccafca`: [official PR CI 48619555501](https://github.com/erland/gpt-lego-builder/actions/runs/48619555501), [push CI 48619548979](https://github.com/erland/gpt-lego-builder/actions/runs/48619548979) PASS. Official katalog 25 235 delar, 322 färger; samtliga pinnade geometriprofilhashar; DEV-014A–D, 8/8 evals, hygiene, fem paketerade runtimeprov, strict Engine preflight/negative tests och pinnad Renderer-parser PASS. Distribution engine 1.6.33 (10 pinnade originalfiler) PASS.
- [Distribution 16440195799](https://github.com/erland/gpt-lego-builder/actions/runs/48619555501/artifacts/16440195799): SHA-256 `1e0b4c36c41a5be17566bac500a09d858a11485fea488c9791453b694e772d35`. Oberoende CRC, SHA256SUMS, delivery manifest, alla sju ZIP och interna manifest där de finns PASS. Engine ZIP SHA-256 `4c852545389a4942ff9328ec2630b595f929f079e429790c4e5979ee5629c9e5`. Samtliga kopior av nio Python-moduler byte-identiska med projekt-ZIP.
- [Geometrievidens 16440846116](https://github.com/erland/gpt-lego-builder/actions/runs/48619555501/artifacts/16440846116): SHA-256 `9c9e6bd8537c293fea28c927315f2157ef0c075ce62b1107b3edf3355bb7476f`; nedladdad JSON exakt lika med DEV-014A:s pinnade evidens.
- Oberoende faktisk offlinekörning från de uppackade paketens CLI-entrypoints i sex separata Python-processer med isolerade arbetskataloger, 25 anrop per runtime/Engine (150 totalt). Samma official_release-katalog utan fixtureflagga. Sju testfall: frånkopplad modell BV101, frånkopplat montage BV302, reparerat montage PASS, halvstud-offset PARTIAL BV092 (leverans FAIL), fysisk kollision BV201, frånkopplat mellanliggande steg BV302 trots sammanhängande slutmodell, korrigerad sekvens PASS. För negativa fall verifierad blockerad export och reparationsplan; positiva export och handoff; befintlig fil får inte skrivas över vid blockerad validering; stale source och ändrade bytes blockerar handoff. Sju rapporter byte-identiska över alla sex paket.
- Första lokala oberoende subprocess-batch nådde verktygets tidsgräns. Kortare entrypoint-körning i samma isolerade process per paket slutfördes. Ett lokalt testskript valde först .mpd-filnamn utan explicit --format för enkel rot och fick korrekt format/byte-blockering vid handoff; omkörning med explicit --format mpd PASS. Befintlig CLI-standard väljer LDR för enkel rot om format inte anges. Canonical flöde anger explicit format.
- Kvar: GP504, känd OpenCode native-adapterbegränsning med verifierat CLI-fallback, tidigare release-/värd-/Studio-grindar, DEV-014E:s integrerade referenser och manuell fysisk provbyggnation. Ingen full fysikgaranti. Ingen ny release, Renderer-ändring eller Modal.

Nästa DEV-014E efter merge av PR #19 och gröna checks. Completion commit innehåller endast status/dokumentation.
