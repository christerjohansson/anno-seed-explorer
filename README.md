<div align="center">
  <img src="docs/logo.png" alt="Anno 1800 Map Seed Explorer" width="860" />
  <br /><br />

  [![Version](https://img.shields.io/badge/version-1.0.0-c9a25a?style=flat-square&labelColor=0f2234)](VERSION)
  [![Build](https://github.com/christerjohansson/anno-seed-explorer/actions/workflows/build.yml/badge.svg?branch=main)](https://github.com/christerjohansson/anno-seed-explorer/actions/workflows/build.yml)
  ![Python](https://img.shields.io/badge/python-3.13-4b8bbe?style=flat-square&labelColor=0f2234)
  ![Platform](https://img.shields.io/badge/platform-Windows%2010%20%7C%2011-2f6f8f?style=flat-square&labelColor=0f2234)
  ![DLC 12](https://img.shields.io/badge/DLC%2012-New%20World%20Rising-2e9e83?style=flat-square&labelColor=0f2234)
  ![Languages](https://img.shields.io/badge/languages-SV%20%7C%20EN-c9a25a?style=flat-square&labelColor=0f2234)
  ![Data](https://img.shields.io/badge/data-100%25%20local-2e9e83?style=flat-square&labelColor=0f2234)
</div>

# Anno 1800 · Map Seed Explorer & Kartgalleri

Ett lokalt webbprogram (körs bara på din egen dator) för att utforska, jämföra och spara **map seeds i Anno 1800** – med viktorianska sjökort i bildgalleri, filter för alla karttyper, DLC 12 (*New World Rising*), flodfria topplistor, slumpade kartor, kända community-seeds och din egen samling med betyg, taggar, anteckningar och skärmdumpar från spelet.

> **English?** Jump to the [English section](#english) below for a feature overview and download/build instructions.

## Skärmdumpar

![Galleri med viktorianska sjökort](docs/screenshots/gallery.png)

*Galleri – topplistor med flodfria seeds, triptyk-kartor för Gamla världen, Cape Trelawney och Nya världen, byggbara rutor per region och viktat betyg.*

![Kartinställningar](docs/screenshots/filters.png)

*Kartinställningar – karttyp, kart- och östorlekar, svårighetsgrad, spelläge, handlare/pirater, DLC 12 samt flodfiltren.*

![Detaljvy för seed 1707095715](docs/screenshots/detail.png)

*Detaljvy – stor karta med Diamant-/Kvadratvy, regionöversikt, handlare och pirater, ö-listor och formulär för Min Samling.*

![Min Samling](docs/screenshots/collection.png)

*Min Samling – sparade favoriter med betyg, taggar, egna anteckningar och skärmdumpar.*

> Skärmdumparna visar det engelska gränssnittet och genereras av `docs\capture_screenshots.py` (headless Edge/Chrome via Playwright mot en tillfällig datamapp – din egen samling påverkas inte).

## English

**Anno 1800 Map Seed Explorer** is a local, offline companion app for Anno 1800 map seeds. It runs a small web server on your own PC and opens a Victorian-style chart gallery in your browser – nothing is uploaded anywhere.

### Features
- **Explore Gallery** – ranked top lists from a precomputed 2.1-billion-seed database (745 riverless top seeds), live search in the C engine for other combinations, a random seed generator, curated famous seeds and lookup of any seed (0–2,147,483,647).
- **Victorian chart cards** – every seed is shown as a triptych of the Old World, Cape Trelawney (with Crown Falls) and the New World (with Manola when DLC 12 is enabled), with buildable tiles, island counts, river status and a weighted score.
- **Map settings** – all 5 map types, three map/island sizes, Normal/Hard, sandbox and campaign modes, trader and pirate counts, and separate riverless filters for the Old World + Cape and the New World.
- **Seed detail view** – large diamond or square charts, region overview, traders and pirates with portraits, full island lists (code, size, starter flag, buildable tiles, river) and one-click copying of the seed number.
- **My Collection** – save favourites with a title, 1–5 star rating, tags and notes, and attach your own in-game screenshots (file picker, drag & drop or Ctrl+V).
- **Swedish / English** – switch language instantly from the header (saved in `localStorage`); even the text baked into the chart images follows the selected language.
- **DLC 12: New World Rising** – toggle the expanded New World with Manola on or off.

### Download & run
1. Download **`Anno1800SeedExplorer-Setup-1.0.0.exe`** from the [Releases](https://github.com/christerjohansson/anno-seed-explorer/releases) page and run it – no Python and no admin rights needed.
2. Start **Anno 1800 Map Seed Explorer** from the Start Menu. The app opens in your browser and stays in the system tray as a compass icon (right-click → *Avsluta* to quit).
3. Prefer a portable copy? Download `Anno1800SeedExplorer-Portable-1.0.0.zip`, extract it anywhere and run `Anno1800SeedExplorer.exe`.

- **Your data:** installed version → `%LOCALAPPDATA%\Anno1800SeedExplorer\user_data`; portable version → `user_data\` next to the exe. Your collection survives upgrades, and uninstalling keeps it.
- **SmartScreen:** the binaries are not code-signed, so Windows may show a warning on first launch – choose *More info → Run anyway*.
- **Run from source:** `py -3.13 -m venv .venv`, `.venv\Scripts\python.exe -m pip install -r requirements.txt`, then `.venv\Scripts\python.exe run.py` (or double-click `start.bat`).
- **Build the release yourself:** `.venv\Scripts\python.exe -m pip install -r requirements-build.txt`, install [Inno Setup](https://jrsoftware.org/isinfo.php), then run `.\packaging\build_release.ps1`. Output lands in `release\`.
- **CI:** every push and pull request runs [`.github/workflows/build.yml`](.github/workflows/build.yml) – syntax checks, API smoke test, PyInstaller build, portable ZIP and `Setup.exe` as workflow artifacts.

### Repository layout
| Path | Contents |
| --- | --- |
| `backend/` | FastAPI server, seed engine wrapper, Pillow chart renderer, storage and translations |
| `frontend/` | Static HTML/CSS/JS interface (no build step) |
| `seedfinder_data/` | Map generator engine, C DLL, island data, sprites and precomputed seed lists |
| `packaging/` | PyInstaller spec, Inno Setup script, icons and `build_release.ps1` |
| `docs/` | Logo, README screenshots and the scripts that generate them |
| `release/` | Built installers/ZIPs (generated, ignored by Git) |

> **Note:** the generator and game art come from [pan324/anno1800_seedfinder](https://github.com/pan324/anno1800_seedfinder); the original repository has no license file and the island images belong to Ubisoft. This is a fan-made tool for local use – contact the original author before redistributing.

## Starta appen

### För dig som bara vill använda appen (installationsprogram eller portabel version)

Färdiga filer för användare ligger i mappen **`release\`**:

| Fil | Användning |
| --- | --- |
| `Anno1800SeedExplorer-Setup-1.0.0.exe` | **Rekommenderat.** Dubbelklicka och följ installationsguiden. Kräver varken Python eller administratörsbehörighet. |
| `Anno1800SeedExplorer-Portable-1.0.0.zip` | Portabel version: packa upp, dubbelklicka på `Anno1800SeedExplorer.exe`. Allt (inklusive din samling) hamnar i mappen – perfekt för USB-minne eller att flytta mellan datorer. |
| `SHA256SUMS-1.0.0.txt` | Kontrollsummor för att verifiera nedladdade filer. |

**Installationsprogrammet:**
- Installerar per användare i `%LOCALAPPDATA%\Programs\Anno1800SeedExplorer` och skapar genvägar i Startmenyn och (valfritt) på skrivbordet.
- Webbläsaren öppnas automatiskt på `http://127.0.0.1:8000`. Appen visas som en **kompassikon i systemfältet** (bredvid klockan): vänsterklicka för att öppna webbläsaren igen, högerklicka → **Avsluta** för att stänga appen.
- Din samling, dina skärmdumpar och kartcachen sparas i **`%LOCALAPPDATA%\Anno1800SeedExplorer\user_data\`** (inte i programmappen). Därför överlever samlingen både uppgraderingar och avinstallation.
- Loggfil (om något går fel): `%LOCALAPPDATA%\Anno1800SeedExplorer\user_data\logs\app.log`.

**Portabel version:**
- Packa upp ZIP-filen och dubbelklicka på `Anno1800SeedExplorer.exe`.
- Filen `portable.flag` gör att samlingen, skärmdumparna och cachen sparas i mappen `user_data` bredvid exe-filen. Ta inte bort `portable.flag` om du vill behålla portabelt läge.
- Stäng appen via kompassikonen i systemfältet → **Avsluta**.

> **Windows SmartScreen:** eftersom exe-filerna inte är kodsignerade kan Windows visa *"Windows har skyddat din dator"*. Klicka i så fall på **Mer information → Kör ändå**. Det försvinner om bygget senare signeras med ett code-signing-certifikat.

### Utvecklarläge (köra direkt från källkoden)

Dubbelklicka på **`start.bat`** i mappen `C:\projekt\anno1800-seed-explorer`.

- En svart kommandoruta öppnas och webbläsaren startar automatiskt på `http://127.0.0.1:8000`.
- Låt kommandorutan vara öppen medan du använder appen. Stäng den (eller tryck `Ctrl+C`) för att avsluta.
- Allt körs lokalt på datorn – ingen data skickas någonstans.
- Språket växlas med **SV / EN**-knappen högst upp till höger (se *Språk* nedan).

Eller manuellt:

```powershell
cd C:\projekt\anno1800-seed-explorer
$env:NO_BROWSER = "1"   # valfritt: öppna inte webbläsaren automatiskt
.\.venv\Scripts\python.exe run.py
```

Vill du byta port: sätt miljövariabeln `ANNO_EXPLORER_PORT` (standard `8000`).

### Installera om från scratch (behövs normalt inte)

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Funktioner

### 🧭 Utforska Galleri
- **Topplistor** – rankade seeds. Standardvalet *Corners + Large + Large + Normal + DLC 12 + flodfritt* använder en förberäknad databas med 745 flodfria topp-seeds (hämtad ur 2,1 miljarder genomsökta seeds). Övriga kombinationer söks live i C-motorn (cirka 1 miljon seeds/sekund).
- **Slumpa Nytt / Slumpa igen** – nya slumpade kartor varje gång. Med flodfilter på väljs slumpade flodfria kandidater ur den förberäknade databasen eller via live-sökning.
- **Kända Seeds** – kuraterade community- och jubileums-seeds (t.ex. 975, 1800, 12345, 25047, 1707095715) med korta beskrivningar.
- **Sök specifikt seed** – skriv in valfritt seed (0–2 147 483 647) och få hela analysen direkt.
- **Kartkort** – varje seed visas som en triptyk med alla tre regioner: **Gamla världen | Cape Trelawney | Nya världen**. Korten visar total byggbar yta, fördelning per region, antal stora/medel/små öar, flodstatus och viktat betyg.

### 🗺️ Kartinställningar (kugghjulet)
- **Karttyp:** Corners, Archipelago (Skärgård), Atoll, Island Arc (Öbåge), Snowflake (Snöflinga).
- **Kartstorlek:** Small / Medium / Large.
- **Ö-storlek:** Small / Medium / Large.
- **Svårighetsgrad:** Normal / Hard.
- **Spelläge:** Sandbox (Singleplayer), Sandbox (Multiplayer), Kampanj. Kampanj använder alltid karttypen Archipelago och storleken Large (så fungerar spelets kampanjkarta).
- **Handlare & pirater:** antal handlare i Gamla världen (0–2, utöver Sir Archibald Blake), pirat i Gamla världen (Anne Harlow), handlare i Nya världen (Isabel Sarmento), pirat i Nya världen (Jean La Fortune).
- **DLC 12: New World Rising** – slår på/av den utökade Nya världen inklusive ön **Manola**. Cape Trelawney med **Crown Falls** ingår alltid.
- **Flodfritt (Gamla världen & Cape)** och **Flodfritt (Nya världen)** – separata filter. Stäng av dem för att även tillåta öar med floder.
- **Visa etiketter** (på/av) samt **Diamantvy / Kvadratvy** för sjökorten.

### 🗺️ Detaljvy (klicka på ett kort)
- Stor karta med flikar för **Alla 3 regioner**, **Gamla världen**, **Cape Trelawney** och **Nya världen**.
- Växla mellan **Diamant** (matchar spelets egen minimap där Crown Falls och Manola ligger högst upp i norr) och **Kvadrat**.
- Översikt per region: byggbara rutor, antal öar, floder, samt om Crown Falls/Manola ingår.
- Lista över alla öar i vald region med ö-kod, storlek, startö-markering (★), antal byggbara rutor och flodmarkering.
- Handlare och pirater med porträtt.
- **Kopiera Seed**-knapp för att klistra in i spelets seed-fält.

### 🌐 Språk (Svenska / English)
- Växla mellan **svenska** och **engelska** med språkväljaren (`🌐 SV | EN`) i sidhuvudet. Valet sparas i webbläsarens `localStorage` och gäller nästa gång du öppnar appen.
- Hela gränssnittet översätts direkt utan omladdning: knappar, filter, kort, detaljvy, samling, meddelanden och bekräftelserutor.
- Även de **inbakade texterna i sjökorten** följer språket: regionrubriker (*Gamla världen / Old World*, *Nya världen / New World*), rubriken (*8 Stora · 6 Medel · 5 Små | 318 720 rutor | 10 floder* resp. *8 Large · 6 Medium · 5 Small | 339,395 tiles | No rivers*), kompassbokstäver (*Ö/V* resp. *E/W*) samt beskrivningar och källa för topplistor/kända seeds.
- Innehåll du själv har skrivit i Min Samling (titel, taggar, anteckningar) översätts inte – det visas precis som du skrev det.

### 📜 Min Samling
- Spara valfritt seed med egen titel, 1–5 stjärnor, taggar och egna anteckningar (t.ex. fertiliteter, gruvor, planer för Crown Falls).
- Ladda upp skärmdumpar från spelet via filväljaren, genom att släppa en bild på drop-zonen eller genom att klistra in med **Ctrl+V** när detaljvyn är öppen. Klicka på en miniatyr för att förstora.
- Sök bland sparade seeds på titel, seed-nummer, taggar eller anteckningar.
- Allt sparas lokalt: i utvecklarläget i `user_data/collection.json` och `user_data/screenshots/`, i den installerade versionen i `%LOCALAPPDATA%\Anno1800SeedExplorer\user_data\` och i den portabla versionen i `user_data\` bredvid exe-filen.
- En bokmärkt startpost för seed `1707095715` finns för att visa hur samlingen fungerar – den kan redigeras eller tas bort.

## Teknik & arkitektur

| Del | Fil(er) | Beskrivning |
| --- | --- | --- |
| Start | `start.bat`, `run.py` | Startar Uvicorn på `127.0.0.1:8000` och öppnar webbläsaren. I den frysta exe-filen körs appen utan konsolfönster med kompassikon i systemfältet och loggning till `user_data/logs/app.log`. |
| Sökvägar | `backend/paths.py` | Enhetlig hantering av resurser, version (`VERSION`), samt var användardata sparas (utvecklarläge, installerad, portabel). |
| Backend | `backend/app.py` | FastAPI-routes: `/api/meta`, `/api/gallery`, `/api/seed/{seed}`, `/api/render/{region}/{seed}.png`, `/api/collection` m.m. |
| Spelmotor | `backend/engine.py` | Trådsäker omslutning runt den reverse-engineerade kartgeneratorn och C-DLL:en i `seedfinder_data/`. Simulerar Gamla världen, Cape Trelawney och Nya världen. |
| Rendering | `backend/renderer.py`, `backend/island_meta.json` | Egen snabb Pillow-baserad sjökortsrenderare med ö-sprites från spelet, kompass, skala, etiketter, Crown Falls och Manola. Öarnas placering följer spelets kartmallar (se nedan). PNG cachas i `user_data/cache/`. |
| Översättning | `backend/i18n.py`, `frontend/i18n.js` | Inbyggd tvåspråkighet (svenska/engelska) för gränssnitt, API-meddelanden, källtexter och inbakade kartetiketter. Inga externa i18n-bibliotek. |
| Lagring | `backend/storage.py` | JSON-lagring av samlingen samt uppladdning/radering av skärmdumpar. |
| Gränssnitt | `frontend/index.html`, `frontend/style.css`, `frontend/app.js` | Responsivt gränssnitt (fungerar på liggande skärmar, porträttskärmar och smala fönster). Inga externa byggverktyg krävs. |
| Data | `seedfinder_data/` | Klonad från [pan324/anno1800_seedfinder](https://github.com/pan324/anno1800_seedfinder): `findseed.dll`, kartfiler, ö-mallar, bilder och förberäknade topplistor. |

### Viktigt att veta om exaktheten
- Kartgeneratorn och ö-placeringen är reverse-engineerad från spelet och återskapar vilka öar (koder som `L7`, `M3`, `S11` osv.) som hamnar var för ett givet seed och konfiguration.
- **Kartornas positioner:** spelets kartmallar anger varje ö-plats som det **övre vänstra hörnet** av öns kvadratiska yta (t.ex. `Crown Falls` 768×768 rutor, `Manola` 768×768 rutor, stora/medel/små öar 384/320/192 rutor). Appen ritar därför varje ö-sprite så att dess faktiska kartyta (från spelets `.a7minfo`-filer, `ActiveMapRect`, lagrade i `backend/island_meta.json`) hamnar på rätt plats – 1 ruta = 1 pixel i ö-bilderna. Tidigare versioner centrerade bilden på slot-koordinaten, vilket fick kartan att se mindre ut med en bred vattenmarginal mot norr/öst/väst; det är nu rättat (cache-version `v5`).
- Appen visar **inte** vilka fertiliteter eller gruvor varje ö får i spelet – det är därför anteckningsfältet i Min Samling finns. Skriv gärna ned sådant du ser när du startar kartan i spelet.
- Den förberäknade topplistan är framtagen för standardinställningarna (Large/Large/Normal/Sandbox/DLC 12/flodfritt). Andra kombinationer gör en live-sökning i C-motorn; vissa kombinationer (t.ex. Hard + Atoll + Medium + strikt flodfritt) kan vara långsamma eller sakna träffar.
- Nya världen med DLC 12 av aktiverat innehåller ön **Manola**; utan DLC 12 visas inte Manola.

## Bygga release (installationsprogram + portabel ZIP)

Allt som behövs för att bygga releases finns i `packaging/`. Versionsnumret står på ett ställe: filen **`VERSION`**.

### Engångsförberedelser

```powershell
# PyInstaller (byggverktyg) i den befintliga .venv-miljön
.\.venv\Scripts\python.exe -m pip install -r requirements-build.txt
# Inno Setup (skapar installationsprogrammet Setup.exe)
winget install JRSoftware.InnoSetup
```

### Bygga

```powershell
.\packaging\build_release.ps1                 # bygger allt med versionen i VERSION
.\packaging\build_release.ps1 -Version 1.1.0  # uppdaterar VERSION och bygger 1.1.0
.\packaging\build_release.ps1 -SkipInstaller  # hoppa över Setup.exe (bara exe + portabel zip)
```

Skriptet gör tre saker:

1. **PyInstaller (onedir, windowed)** utifrån `packaging\Anno1800SeedExplorer.spec` → `dist\Anno1800SeedExplorer\Anno1800SeedExplorer.exe` + `_internal\`.
   - `frontend\`, `seedfinder_data\`, `backend\island_meta.json`, ikonen och `VERSION` bäddas in automatiskt.
   - Windows-versioninfo (filversion, produktnamn, ikon) genereras från `packaging\version_info.txt.template` och `VERSION`.
   - Den färdiga exe-filen har ingen svart konsolruta; appen visas i systemfältet (kompassikon) med menyvalen *Öppna i webbläsaren* och *Avsluta*. Startar man exe-filen igen öppnas den redan körande appen i webbläsaren.
2. **Portabel ZIP** → `release\Anno1800SeedExplorer-Portable-<version>.zip` (mappen i zip:en innehåller `portable.flag` + `README.txt`, så samlingen hamnar i `user_data` bredvid exe-filen).
3. **Inno Setup** utifrån `packaging\installer.iss` → `release\Anno1800SeedExplorer-Setup-<version>.exe`.
   - Per-användarinstallation utan UAC, Startmeny-genväg, valfri skrivbordsgenväg, avinstallerare, svensk/engelsk guide.
   - Installerar i `%LOCALAPPDATA%\Programs\Anno1800SeedExplorer`. Användardata i `%LOCALAPPDATA%\Anno1800SeedExplorer\user_data` lämnas kvar vid avinstallation.
   - Enhetligt `AppId` i `installer.iss` gör att en ny version uppgraderar den gamla utan att skapa dubbletter.

Dessutom skrivs `release\SHA256SUMS-<version>.txt`. Hela `dist\`, `build\` och `release\` ignoreras av Git – byggresultaten checkas alltså inte in, utan laddas upp som release-tillgångar.

Övriga filer i `packaging\`:

| Fil | Roll |
| --- | --- |
| `Anno1800SeedExplorer.spec` | PyInstaller-spec (onedir, windowed, ikon, versioninfo, dolda importer). |
| `installer.iss` | Inno Setup-skript. |
| `version_info.txt.template` | Mall för Windows-versioninfo. |
| `make_icon.py` | Genererar `icon.ico` / `icon.png` (kompassros i mässing mot marinblått, samma motiv som favikonen). |
| `portable.flag` | Markörfil som slår på portabelt läge i ZIP-versionen. |
| `build_release.ps1` | Byggskript för hela releasen (fungerar både med `.venv` och med ett vanligt `python` i PATH, t.ex. i CI). |
| `smoke_test.ps1` | Röktest av API:et (meta, galleri, seed-analys, kartrendering, samling) mot en tillfällig datamapp och egen port. Används av CI. |

### Automatisk CI (GitHub Actions)

`.github\workflows\build.yml` körs vid varje push till `main`/`development`, på pull requests och för taggar `v*`:

1. **Smoke test** – Python- och JavaScript-syntaxkontroll samt `packaging\smoke_test.ps1` på Windows.
2. **Build** – installerar PyInstaller och Inno Setup, kör `packaging\build_release.ps1` och laddar upp `Setup.exe`, den portabla ZIP:en och `SHA256SUMS` som arbetsflödesartefakter.

Byggstatus-brickan högst upp i README visar resultatet för senaste körningen på `main`. Artefakterna från en grön körning kan laddas ner direkt från Actions-fliken och bifogas en GitHub-release.

### Skärmdumpar och logotyp

- `docs\capture_screenshots.py` tar om skärmdumparna i `docs\screenshots\` (kräver `.venv\Scripts\python.exe -m pip install playwright` samt Microsoft Edge eller Google Chrome; appen startas mot en tillfällig datamapp så din egen samling aldrig rörs).
- `docs\make_logo.py` genererar `docs\logo.png` av kompassikonen och typsnitten Cinzel och Cormorant Garamond i `docs\fonts\` (SIL Open Font License, se `OFL-*.txt`).

### Publicera på GitHub Releases

`release\`-mappen är tänkt att vara den enda platsen du behöver titta i när du skapar en release:

```powershell
# Första gången: koppla ihop det lokala repot med GitHub-repot (redan gjort: origin = git@github.com:christerjohansson/anno-seed-explorer.git)
git remote add origin git@github.com:christerjohansson/anno-seed-explorer.git
git push -u origin main
git push -u origin development
git push origin v1.0.0

# Skapa GitHub-release med filerna (kräver GitHub CLI "gh"), eller ladda upp dem i webbgränssnittet
gh release create v1.0.0 `
  release\Anno1800SeedExplorer-Setup-1.0.0.exe `
  release\Anno1800SeedExplorer-Portable-1.0.0.zip `
  release\SHA256SUMS-1.0.0.txt `
  --title "Anno 1800 Map Seed Explorer v1.0.0" `
  --notes "Första versionen: kartgalleri, Min Samling, DLC 12, flodfria topplistor, rättad kartplacering, SV/EN och färdigt installationsprogram."
```

I webbgränssnittet: **Releases → Draft a new release → välj tagg `v1.0.0` → släpp och bifoga sedan de tre filerna från `release\`**.

> **Observera:** Binärerna är inte kodsignerade, så SmartScreen kan varna första gången. Kontrollsumman i `SHA256SUMS-<version>.txt` kan användas för att verifiera filerna: `Get-FileHash .\Anno1800SeedExplorer-Setup-1.0.0.exe -Algorithm SHA256`.

## Utveckling, Git & versioner

Projektet versionshanteras med Git och har två långlivade grenar:

| Gren | Roll |
| --- | --- |
| `main` | **Produktion** – endast färdig, testad och släppt kod. Här ligger den senaste färdiga applikationen och alla versionstaggar. |
| `development` | **Utveckling** – allt pågående arbete sker här. När en förbättring är klar och testad förs den över till `main` och en ny version taggas. |

- Första versionen är taggad **`v1.0.0`** på `main` (innehåller kartgalleri, Min Samling, DLC 12, flodfria topplistor, rättad kartplacering, språkstöd SV/EN samt bygg- och installationsstöd för `Setup.exe` och portabel ZIP).
- Skapa en ny release lokalt:

  ```powershell
  git switch development
  # ... utveckla och testa ...
  git add -A; git commit -m "Beskrivning av ändringen"
  git switch main
  git merge --no-ff development -m "Release v1.1.0"
  git tag -a v1.1.0 -m "Anno 1800 Seed Explorer v1.1.0"
  ```

- `seedfinder_data/` (motorn och bildmaterialet från pan324/anno1800_seedfinder) är inlagt i repot så att `main` är komplett och körbart direkt efter `git clone` utan nätverk.
- Lokala data (`user_data/`, `.venv/`), cachar samt byggresultat (`dist/`, `build/`, `release/`) ignoreras av Git.

## Felsökning

- **Sidan laddar inte (utvecklarläge):** kontrollera att kommandorutan fortfarande är öppen och att adressen är `http://127.0.0.1:8000`.
- **Sidan laddar inte (installerad/portabel version):** titta i systemfältet efter kompassikonen och öppna appen därifrån. Om den saknas, läs `%LOCALAPPDATA%\Anno1800SeedExplorer\user_data\logs\app.log` (eller `user_data\logs\app.log` i den portabla mappen).
- **Port 8000 är upptagen:** stäng andra program på porten eller starta med en annan port, t.ex. i PowerShell:
  ```powershell
  $env:ANNO_EXPLORER_PORT = "8010"
  .\.venv\Scripts\python.exe run.py
  ```
- **Skärmdumpar syns inte:** de ligger i `screenshots/` inuti `user_data` och kan säkerhetskopieras tillsammans med `collection.json` (se *Min Samling* ovan för var `user_data` ligger i olika versioner).
- **Rensa cache:** du kan när som helst radera innehållet i `user_data/cache/`; bilderna ritas då om automatiskt vid behov.
- **Avinstallera:** använd *Installerade appar* i Windows eller `unins000.exe` i programmappen. Din samling i `%LOCALAPPDATA%\Anno1800SeedExplorer\user_data` raderas inte automatiskt – ta bort mappen manuellt om du vill bli av med den.

## Krediter

Kartgenerator, C-DLL, ö-data och bildmaterial kommer från **pan324/anno1800_seedfinder**. Originalrepot saknar licensfil och spelets bildmaterial tillhör Ubisoft – detta är ett fristående fanprojekt för lokalt bruk, och för offentlig spridning bör upphovsmannen kontaktas först. Appen är inte affilierad med Ubisoft.
