# Anno 1800 · Map Seed Explorer & Kartgalleri

Ett lokalt webbprogram (körs bara på din egen dator) för att utforska, jämföra och spara **map seeds i Anno 1800** – med viktorianska sjökort i bildgalleri, filter för alla karttyper, DLC 12 (*New World Rising*), flodfria topplistor, slumpade kartor, kända community-seeds och din egen samling med betyg, taggar, anteckningar och skärmdumpar från spelet.

## Starta appen

Dubbelklicka på **`start.bat`** i mappen `C:\projekt\anno1800-seed-explorer`.

- En svart kommandoruta öppnas och webbläsaren startar automatiskt på `http://127.0.0.1:8000`.
- Låt kommandorutan vara öppen medan du använder appen. Stäng den (eller tryck `Ctrl+C`) för att avsluta.
- Allt körs lokalt på datorn – ingen data skickas någonstans.
- Språket växlas med **SV / EN**-knappen högst upp till höger (se *Språk* nedan).

### Om du behöver starta manuellt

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
- Allt sparas lokalt i `user_data/collection.json` och `user_data/screenshots/`.
- En bokmärkt startpost för seed `1707095715` finns för att visa hur samlingen fungerar – den kan redigeras eller tas bort.

## Teknik & arkitektur

| Del | Fil(er) | Beskrivning |
| --- | --- | --- |
| Start | `start.bat`, `run.py` | Startar Uvicorn på `127.0.0.1:8000` och öppnar webbläsaren. |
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

## Utveckling, Git & versioner

Projektet versionshanteras med Git och har två långlivade grenar:

| Gren | Roll |
| --- | --- |
| `main` | **Produktion** – endast färdig, testad och släppt kod. Här ligger den senaste färdiga applikationen och alla versionstaggar. |
| `development` | **Utveckling** – allt pågående arbete sker här. När en förbättring är klar och testad förs den över till `main` och en ny version taggas. |

- Första versionen är taggad **`v1.0.0`** på `main` (innehåller kartgalleri, Min Samling, DLC 12, flodfria topplistor, rättad kartplacering och språkstöd SV/EN).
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
- Lokala data (`user_data/`, `.venv/`) och cachar ignoreras av Git.

## Felsökning

- **Sidan laddar inte:** kontrollera att kommandorutan fortfarande är öppen och att adressen är `http://127.0.0.1:8000`.
- **Port 8000 är upptagen:** stäng andra program på porten eller starta med en annan port, t.ex. i PowerShell:
  ```powershell
  $env:ANNO_EXPLORER_PORT = "8010"
  .\.venv\Scripts\python.exe run.py
  ```
- **Skärmdumpar syns inte:** de ligger i `user_data/screenshots/` och kan säkerhetskopieras tillsammans med `user_data/collection.json`.
- **Rensa cache:** du kan när som helst radera innehållet i `user_data/cache/`; bilderna ritas då om automatiskt vid behov.

## Krediter

Kartgenerator, C-DLL, ö-data och bildmaterial kommer från **pan324/anno1800_seedfinder** (MIT/licens enligt originalrepot). Detta projekt är ett fristående gränssnitt och galleri byggt ovanpå den motorn för lokalt bruk.
