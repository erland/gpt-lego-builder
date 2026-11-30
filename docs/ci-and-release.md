# CI och release – Engine 1.6.33

CI kör vid push, PR och manuell start. `scripts/check_migration_build.py` verifierar pinning, registry, workflows, lint, domänregression, evals, resursspegling, hygiene, kanoniskt bygge, arkivmanifest och offlinepakettester. `gpt-project.yaml` styr målen; registry är en kontrollerad artefaktvy. VERSION ändras inte av byggidentiteten.

Release körs endast manuellt mot en befintlig GitHub Release-tag. Checkout sker på taggen; versionsnumret härleds från taggen. Officiell LDraw complete.zip hämtas och katalogen byggs innan resursförberedelse. Katalogens release anges som latest (inte verifierat specifikt LDraw-versionsnummer). Testläge laddar upp Actions-artefakter. Publiceringsläge kräver draft-release och `release_ready: true` i migrationsstatus; inga befintliga filer skrivs över. Stable-gate kräver manuell Studio-status pass. Slutligt publiceringsbeslut återstår i MIG-06. Full officiell katalog och GitHub-hostkörning har inte testats lokalt.

Engine 1.6.33 levereras som installerade originalfiler, verifierade mot SHA-256 från MIG-03, separat från projektversionen. Fem runtime-ZIP, projekt-ZIP, manifest och checksummor produceras. Custom GPT och 1.5-validatorer är inte aktiva gates.
