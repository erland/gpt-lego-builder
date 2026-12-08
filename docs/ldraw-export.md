# LDraw-export

Den interna JSON-modellen serialiseras deterministiskt av `scripts/ldraw_export.py`.

## Format

- En modell med exakt en submodell och utan submodellinstanser exporteras som `.ldr`.
- Flera submodeller exporteras som `.mpd` med `0 FILE <id>.ldr` / `0 NOFILE`.
- Fysiska delar och submodellinstanser serialiseras som LDraw type-1-rader.
- Position skrivs som X/Y/Z i LDU och rotation som nio värden i LDraws 3×3-matrisordning.
- Submodellinstanser använder färg 16 (current color) som standard.

## Determinism

Tal normaliseras utan onödiga decimaler och submodeller/delar behåller den explicita ordningen i canonical JSON. Samma input ger byte-identisk output.

## Ansvarsfördelning

Exportören verifierar serialisering och submodellreferenser, men ersätter inte katalogvalidering eller den statiska/geometriska validering som införs i kommande steg. En exporterad fil är därför inte automatiskt en verifierad LEGO-konstruktion.

## DEV-013B1 – temporär exportgrind
Intern modell kan innehålla `build_steps` efter B1:s blockerande strukturella validering. STEP-serialisering levereras i B2. För att undvika dataförlust avvisar exportören sekvensbärande modeller innan någon fil skrivs, även när sekvensen är giltig. Sekvenslösa exporter behåller befintliga bytes. Ingen automatiskt härledd byggsekvens.

## DEV-013B2 – STEP-serialisering
Ersätter B1:s temporära blockering. Varje submodels[].build_steps anger den lokala ordningen för type-1-rader; 0 STEP skrivs endast mellan stegen. Ett lokalt steg ger inget STEP. Delmodellreferenser, färg (inklusive ärvd 16), koordinater och rotationsmatris bevaras. En sekvenslös modell serialiseras som tidigare. Giltig sekvens exporteras genom export_validated_model.py efter samtliga gates; ogiltig eller partiell sekvens avvisas innan filskrivning. Sekvensbärande titlar blir kommentarer; radbrytningar i titel/beskrivning normaliseras. Renderer räknar expanderade event (lokala steg plus barnens steg för varje placerad instans), max 200 i aktuellt Renderer-kontrakt; hasSequence kräver minst en delmodell med flera lokala steg. Ingen fysisk monteringsgaranti. Parserkompatibilitet testas i PR-CI med fast Renderer-revision; faktisk Studio-import och live-PDF kvar i C.
