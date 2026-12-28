# Verifieringsunderlag för mcp-v2-referenserna

Utvecklingsdokumentation. Följer inte med i skillpaketen.

## Från construction-workflow.md

Kontraktet jämfördes ursprungligen med Construction Engine main ac629ab. Verktygslista, stegtak, delmodellgräns, lager- och ledverktyg är avstämda mot be72fe4; övriga svarsdetaljer är inte omprövade. Ursprungliga källor: lego_engine/build_steps.py och tests/test_build_steps.py, test_step_search.py, test_construction_options.py, test_construction_space.py, test_submodels.py, test_submodel_edits.py och test_mcp_placement.py. Testfilerna är källa för svarsemantik, inte exekverad uppströms testsvit i denna PR. Lokalt kontrakttest spelar syntetiska/representativa svar mot en liten test-only verifieringsmodell; ingen live motor, ingen ny runtimevalidator, inga påståenden om LLM-följsamhet eller fysisk passform. Actual MCP end-to-end kommer i F. Verktygsschema i host är auktoritativt; välj exakta tillgängliga argument, testa vid ändring, använd inte exemplen som fabricerad framgång.

## Från use-cases.md

Lagerflödet avstämt mot Construction Engine main dd14050 (verktygsnamn uppdaterade mot be72fe4) (part_identity.py, set_inventory.py, mcp_server.py) och ett faktiskt setuppslag. Övriga avsnitt är inte omprövade mot verkliga byggen. Upstream-testkod är referens för kontrakt, inte live-exekverad här. Syntetiska scenario-/kontraktprov i scripts/test_dev017c_use_cases.py verifierar krav-, lager-, preview- och stegpolicy som testorakel, inte faktisk LLM-följsamhet. DEV-017F ska verifiera verkliga byggen och bilder.

## Från state-and-renderer.md

Kontrakt granskat mot Construction Engine commit be72fe4 (lego_engine/engine.py, export_model) och Renderer commit e68f243396a2aa4b1bd1c3437710cd86ee7f53d5 (docs/interface-contract.md, service/src/app.ts, service/src/jobs/contract.ts, service/src/repositories.ts), samt exponerade MCP-verktyg. Offlineprov av schema och handoffregler ingår i befintlig CI. Testoraklen är inte produktionskod eller en faktisk host. Faktisk cross-session-persistens, transport, jobb, bild/PDF och hostparitet provas i F; inga livejobb startas i D.
