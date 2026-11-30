# Migration till GPT Byggaren 1.6.33

MIG-01 Inventering: genomförd. Originalmotor självtestad (62 filer, integritet, installation, sex arkiv). Inventering och automatisk bedömning finns intill denna fil. Källprojektet är 1.0.0-rc.2, tidigare migration 1.5.0. Ingen produktkod ändrad.

MIG-02 Projektmodell: genomförd på källprojektnivå; se mig-02-verification.md. Föreslagen gemensam kärna och en Skill lego-model-building, guided, explicita resursberoenden. Bevara originalinstruktionen och spårbarheten. Klassificera 38 skriptkandidater, deklarera endast faktiska runtimeverktyg. Definiera artefakt-, capability-, verktygs- och workspacekontrakt. Fem runtime-mål; faktisk kompatibilitet måste verifieras.

MIG-03 Motor: genomförd. Originalmotor 1.6.33 installerad och SHA-256-verifierad; kanonisk projektpackning PASS; 11 domänkontroller och 8 evalfall PASS med fixture. Se mig-03-verification.md.

MIG-04 Fem distributioner: genomförd offline. Fem kanoniska ZIP, validatorer och 75/75 gemensamma tester PASS med fixture. Full hostparitet ej verifierad; OpenCode native-adapter blockerad, direkt CLI testad. Se mig-04-verification.md.

MIG-05 Dokumentation/filhygien: genomförd lokalt. Fem-målsregistry, manuell release, gemensam byggkontroll, dokumentation och genererade resurser uppdaterade. Historiska validatorer bevarade men avaktiverade. Se mig-05-verification.md. GitHub-hosttest och full officiell katalog återstår.

MIG-06 Slutverifiering: regression, evals, kanoniska validatorer, runtimeparitet och releasebedömning. Manuell Studio-gate kvarstår som not_run. Fixture får aldrig användas som produktionsverifierad katalog.

Föreslagen nästa projektversion: 1.1.0-rc.1. VERSION ändras inte i inventeringssteget. GitHub-arbetsflöde, push/PR CI och manuell release rekommenderas. Inga ändringar skickade till GitHub; inventering baserad på bifogad ZIP, inte verifierad mot aktuell main.

MIG-06 lokal slutgranskning genomförd med RC-byggidentitet 1.1.0-rc.1. Steget förblir öppet för releaseblockerare. Se mig-06-verification.md.
