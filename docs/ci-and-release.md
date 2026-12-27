# CI och release – aktuell MCP-first (GPT Byggaren 1.7.1)

CI och release använder versionspinnade originalfiler i källprojektet. Pin och SHA-256 kontrolleras av `scripts/verify_engine_pin.py`. Projektets VERSION är separat; release-taggen bestämmer artefakternas version.

Ordinarie CI kör vid PR, push till main, manuell start eller workflow_call. Release körs vid release.published eller manuell workflow_dispatch med befintlig tag. Publicering sker endast vid release-event eller explicit publish=true; metadata, taggidentitet och automatiska grindar är blockerande. Manuell MCP-/Studio-/fysisk acceptans är rådgivande enligt ägarbeslut och får ske efter release.

Båda flödena kör check_migration_build (pin, registry, workflowkontrakt, canonical lint, MCP-kontraktprov och hygiene), canonical bygge, distributionsvalidering, delivery-validering med sex aktuella targets, releaseartefaktkontroll samt DEV-017E:s ZIP- och publiceringsregression. Sex runtime-ZIP och projekt-ZIP plus manifest/checksummor produceras. Ingen separat LEGO Engine ZIP, ingen Custom GPT och inget obligatoriskt lokalt LDraw-katalogbygge. Historiska forskningsworkflows är endast manuella. Inga lokala domänskript ingår i runtimepaketen.

Se [cutover](mcp-v2/cutover.md), [motoruppgradering](mcp-v2/builder-1.7.1-migration.md) och de faktiska [CI](../.github/workflows/ci.yml)- och [release](../.github/workflows/release.yml)-filerna.

---

## Historisk CI och release – Engine 1.6.33 (ersatt av DEV-017E)

Nedanstående beskriver tidigare lokal LEGO-motor och ska inte användas som aktuell releaseinstruktion.


CI kör vid pull request, push till main och manuell start. CI kan även anropas som återanvändbart workflow. Feature-branch-push utan PR startar inte ordinarie CI; en uppdaterad PR startar en enda ordinarie körning. `scripts/check_migration_build.py` verifierar pinning, registry, workflows, lint, domänregression, evals, resursspegling, hygiene, kanoniskt bygge, arkivmanifest och offlinepakettester. `gpt-project.yaml` styr målen; registry är en kontrollerad artefaktvy. VERSION ändras inte av byggidentiteten.

Release körs automatiskt när en GitHub Release publiceras (release.published, inklusive prereleases). Manuell workflow_dispatch kvarstår för test eller uppladdning mot en befintlig tag. Checkout sker på taggen; versionsnumret härleds från taggen. Officiell LDraw complete.zip hämtas och katalogen byggs innan resursförberedelse. Katalogens release anges som latest (inte verifierat specifikt LDraw-versionsnummer). Testläge laddar upp Actions-artefakter. Migrationsstatus är historisk kvalitetsinformation och blockerar inte längre paketering eller uppladdning. Releaseidentitet och samtliga automatiska bygg- och domängates är fortsatt blockerande; inga befintliga filer skrivs över. En redan publicerad release kan därför sakna artefakter om en gate eller ett bygge misslyckas. Manuell Studio-verifiering rapporteras som varning för både stabil release och prerelease om status inte är pass; GUI-kompatibilitet påstås inte. Full officiell katalog och GitHub-hostkörning har inte testats lokalt.

Engine 1.6.33 levereras som installerade originalfiler, verifierade mot SHA-256 från MIG-03, separat från projektversionen. Fem runtime-ZIP, projekt-ZIP, separat LEGO runtime-Engine ZIP, manifest och checksummor produceras. Custom GPT och 1.5-validatorer är inte aktiva gates.

CI och release sätter `PYTHONDONTWRITEBYTECODE=1` på workflow-nivå, även vid katalogbygget före projektlint. GP200 för cachefiler förblir blockerande.

DEV-04: PR och manuell CI kör hela kedjan med officiell LDraw-katalog, push till main behåller snabb fixture-regression. Release verifierar explicit production Engine (--require-official), katalogfingerprint, sju ZIP-paket, manifest och checksummor före uppladdning. Inget fixture-paket får publiceras. Katalogens exakta release-ID och licensvillkor för distribution återstår att verifiera; fingerprint dokumenterar faktiskt innehåll.

## CI-förenkling 2026-12-11 (PR #29)

Ordinarie CI har kvar officiell katalog och geometrievidens, full bygg-/paketregression, STEP-parserkontroll och DEV-015C:s automatiserade modellacceptans på PR/manuell körning. De omfattande referensmatriserna DEV-014E/F4 och DEV-015C kör alla modellfall i project-ZIP som standard, inte sju gånger. Samtliga sju arkiv verifieras fortfarande, inklusive DEV-014E:s kod-, profil-, katalog- och manifestparitet; test_migrated_runtime_packages, Engine-preflight och handoff-test är oförändrade och körs för respektive plattform. Ingen ändring av modellfall, negativa orakel eller produktionsgrind. Ingen Docker-/Renderer-byggning eller PDF-generering ingår längre i den automatiska CI:n. Push till main kör fortsatt fixture-regression som post-merge-kontroll. Concurrency avbryter äldre körningar för samma workflow, händelsetyp och PR/ref. Releaseflödet behåller alla publiceringsgrindar och kräver nu uttryckligen full acceptans (se nedan).

**PDF Acceptance** (`.github/workflows/pdf-acceptance.yml`) körs bara manuellt via Actions → PDF Acceptance → Run workflow (välj branch/ref). Den anropar samma CI-workflow med workflow_call i samma körning, producerar nya validerade modellartefakter och kör därefter det oförändrade pinnade Renderer-/PDF-testet med sex faktiska PDF:er. Ingen hämtning av inaktuella artefakter från tidigare körningar. Kör vid ändringar som påverkar PDF-presentation, byggsteg eller när visuell acceptans behövs. Ett nytt workflow måste först finnas på default-branchen för manuell start i GitHub Actions. Historisk DEV-015C-evidens kvarstår.

DEV-014F Shadow-studie är nu enbart manuell (samtliga tidigare kontroller finns kvar); dess snabba enhetstester för läsare, studpilot och hjulkit kvarstår i ordinarie CI. DEV-016A katalogbaseline körs fortfarande automatiskt vid relevanta käll-/scriptändringar och manuellt. Ordinarie CI och DEV-016A kan båda behövas på samma PR. Ingen runtime-/licensändring.

### Full Acceptance

Actions → Full Acceptance → Run workflow (välj branch/ref). Anropar ordinarie CI med full_acceptance=true, vilket kör båda omfattande matriserna i alla sju paket med oförändrade positiva/negativa testfall. Standardläge i de fristående testskripten och check_migration_build är fortsatt all, så manuella lokala körningar och tidigare anrop försvagas inte. CI väljer project explicit som standard, inklusive PDF Acceptance som bara behöver projektmodellartefakten. Summary anger acceptance_scope och faktiskt exekverade targets separat från arkiv-/paritetskontroller.

Release kräver explicit --acceptance-scope all och kör dessutom hela adaptiva acceptansen --scope all före publicering. Releaseartefakter och Engine-gates oförändrade. Ingen release har triggats för att verifiera ändringen. Nytt manuellt workflow måste finnas på default-branchen för workflow_dispatch. Tidigare faktiska DEV-014E/F4 och DEV-015C-resultat bevaras som historik, inte som evidens för nya commits.
