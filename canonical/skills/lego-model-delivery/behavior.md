# LEGO-leverans via Renderer

## Operativ kärna

1. Utgå från en accepterad Construction Engine-revision. Verifiera modell-ID och revision med motorn och läs befintlig checkpoint. Behöver modellen byggas eller ändras: använd skillen lego-model-building.
2. Exportera exakt accepterad revision med export_model. Ge användaren model_url och download_url när de returneras.
3. Renderer vid behov enligt Överföring och Jobb och artefakter nedan; vid osäker mutation stäm av serverstate före retry, och för stor payload utan bytebevarande transport är en blockerare. Markera bild/PDF som ej visuellt granskad om den inte faktiskt bedömts. Saknad Renderer blockerar endast dess leveranser.

## Överföring

Kontrollera export_model:s model_id/revision mot accepterad revision. Överför exakt mpd och jämför serverns sha256 med Renderer sourceSha256 efter lego_get_version; validationStatus=valid, modelId/versionId/versionNumber ska stämma, byteantal endast om känt. Första lego_create_model(name,text,comment), därefter lego_upload_version(modelId,text,comment); återanvänd exakt verifierad version vid identisk källa. Vid osäker upload använd lego_list_models/lego_list_versions och lego_get_version, följ paginering och korrelation; aldrig namn som enda identitet. Mismatch stoppar jobb. Text max 200000 UTF-8 bytes, base64 max 180000 avkodade, JSON max 256 KiB, native file max 8 MiB med faktisk behörig hosttransport. Ingen truncering, omserialisering, gissad base64 eller påhittad filreferens.

## Jobb och artefakter

Engine-preview först under bygge. lego_queue_render(versionId,idempotencyKey,view,width,height,step?) (step 1–200, iso; 128–2048 pixlar, högst 1024×1024 för inline, PNG 4 MiB). lego_queue_instructions(versionId,idempotencyKey,pageSize=A4) endast hasSequence=true och 1–200 expanderade steg. Ingen confirmCost, inga oombedda jobb. Spara exakt intention före anrop; vid osäkert mottagande kontrollera lego_list_jobs/lego_get_job och återanvänd samma nyckel/argument. Ett aktivt jobb; completed/failed/cancelled/needs_recovery avslutar automatisk väntan utan ny blind kö. Matcha sourceSha256, modelId/versionId och options (view motsvarar views=[view]). lego_list_artifacts filtrera jobId eller versionId, inte båda. lego_get_artifact verifiera job/version/källa, mediaType och artefakthash; lego_get_render_image visar faktisk PNG om tillgänglig; lego_get_instructions_pdf ger verifierad metadata/länk, faktisk PDF-bildgranskning separat. lego_get_download_link endast uttryckligen efterfrågad version/artefakt, privat högst 600 s; lämna direkt, aldrig logga/spara. Om CE-revision ändras är äldre Renderer-version historisk, inte aktuell.

## Checkpoint

Bevara renderer, pending_upload och job i den portabla checkpointen enligt portable-checkpoint.schema.json när tillgängligt. Inga tokens, länkar eller MPD-kopior. Spara användarägt där hosten stödjer det, annars lämna kopierbar JSON; påstå inte automatisk persistens.

Detaljerade kontrakt kan användas som kompletterande referenser där hosten exponerar dem, men kärnbeteendet kräver ingen lokal kod, katalog eller Engine ZIP.
