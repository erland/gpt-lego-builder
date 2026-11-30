# CI och release – Engine 1.6.33

CI kör vid push, PR och manuell start. `scripts/check_migration_build.py` verifierar pinning, registry, workflows, lint, domänregression, evals, resursspegling, hygiene, kanoniskt bygge, arkivmanifest och offlinepakettester. `gpt-project.yaml` styr målen; registry är en kontrollerad artefaktvy. VERSION ändras inte av byggidentiteten.

Release körs automatiskt när en GitHub Release publiceras (release.published, inklusive prereleases). Manuell workflow_dispatch kvarstår för test eller uppladdning mot en befintlig tag. Checkout sker på taggen; versionsnumret härleds från taggen. Officiell LDraw complete.zip hämtas och katalogen byggs innan resursförberedelse. Katalogens release anges som latest (inte verifierat specifikt LDraw-versionsnummer). Testläge laddar upp Actions-artefakter. Migrationsstatus är historisk kvalitetsinformation och blockerar inte längre paketering eller uppladdning. Releaseidentitet och samtliga automatiska bygg- och domängates är fortsatt blockerande; inga befintliga filer skrivs över. En redan publicerad release kan därför sakna artefakter om en gate eller ett bygge misslyckas. Manuell Studio-verifiering rapporteras som varning för både stabil release och prerelease om status inte är pass; GUI-kompatibilitet påstås inte. Full officiell katalog och GitHub-hostkörning har inte testats lokalt.

Engine 1.6.33 levereras som installerade originalfiler, verifierade mot SHA-256 från MIG-03, separat från projektversionen. Fem runtime-ZIP, projekt-ZIP, manifest och checksummor produceras. Custom GPT och 1.5-validatorer är inte aktiva gates.

CI och release sätter `PYTHONDONTWRITEBYTECODE=1` på workflow-nivå, även vid katalogbygget före projektlint. GP200 för cachefiler förblir blockerande.
