# DEV-014E – integrerad referensacceptans

Baslinje a59303a418bd029d39194b9191d2c553771aab85, main CI 48622471905 PASS, PR #19 mergad. Status: implemented_pending_ci.

14 frysta modellfall: sex positiva, sex kända/avgränsade negativa eller sekvensfel och partial-varianter (sammanlagt åtta blockerade). Referenser och explicit orakel i [cases.json](../examples/buildability-references/cases.json). Separat manual [acceptans](../examples/buildability-references/manual-acceptance.md) är not_run. Ingen runtimefunktion, exportpolicy eller versionspinning ändras; referenser/testkod hör till utvecklingsprojektet, inte fem runtimepaket eller Engine-allowlist. De faktiska paketerade CLI-resurserna testas med samma frysta indata. Official_release testar samtliga; fixture-push hoppar uttryckligen över tre official_only-fall, aldrig produktionsgodkännande.

Acceptans kräver samma valideringsrapport, delantal, komponenter, fysiska/sekvensstatusar, exakt LDraw type-1/STEP/FILE-orakel och fysisk BOM inklusive färgarv, repeterbar export, byteverifierad handoff, ingen negativ export, reparationsplan och källintegritet. Full CI och oberoende nedladdad artefaktkontroll krävs. Automatisk verifiering är inte praktisk provbyggnation/Studio eller hostacceptans.
