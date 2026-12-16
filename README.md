<div align="center">

# NMR Similarity Lab

**Od surowego FID do przejrzystego porównania widm ¹H NMR.**

Interaktywna aplikacja desktopowa do przetwarzania i diagnostycznego porównywania widm 1D NMR z plików JEOL JDF.

[![Windows verification](https://github.com/Prospero1988/NMR_Similarity_Lab/actions/workflows/tests.yml/badge.svg)](https://github.com/Prospero1988/NMR_Similarity_Lab/actions/workflows/tests.yml)
[![Release](https://img.shields.io/github/v/release/Prospero1988/NMR_Similarity_Lab)](https://github.com/Prospero1988/NMR_Similarity_Lab/releases/latest)
[![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](https://www.python.org/downloads/)
[![Windows x64](https://img.shields.io/badge/Windows-x64-0078D4)](#uruchomienie)
[![License: MIT](https://img.shields.io/badge/License-MIT-22c55e)](LICENSE)

[**Pobierz najnowszą wersję**](https://github.com/Prospero1988/NMR_Similarity_Lab/releases/latest) · [**Instrukcja po polsku**](docs/USER_MANUAL_PL.md) · [**Metody obliczeniowe**](docs/METHODS.md)

</div>

![Interfejs NMR Similarity Lab: porównanie średnich grup i tabela wyników A–D na danych syntetycznych](docs/images/overview.png)

*Rzeczywisty interfejs programu. Wszystkie ilustracje w tym README przedstawiają wyłącznie dane syntetyczne.*

## Co potrafi program?

NMR Similarity Lab łączy przygotowanie widm, organizację niezależnych próbek, porównanie ilościowe i eksport w jednym oknie. Interfejs jest dostępny po polsku i angielsku; raporty naukowe powstają w języku angielskim.

| Etap | Możliwości |
| --- | --- |
| **Import i organizacja** | Kompleksowe FID-y JEOL JDF, metadane akwizycji, grupy, niezależne przygotowania i pomiary techniczne. |
| **Przetwarzanie** | Apodyzacja, jawna liczba punktów FFT, interaktywna faza PH0/PH1 i pivot, korekcja linii bazowej oraz odniesienie ppm. |
| **Praca na widmie** | Zoom, przesuwanie, ROI i wykluczenia, interaktywne maski bazy, pionowy kursor odniesienia, dwuklik przywracający całe widmo w trybie zoom. |
| **Porównanie** | Cztery równoległe tryby A–D, Pearson, cosine, RMSE, MAD i MAD%, średnie grup, porównania parami i macierz podobieństwa. |
| **Diagnostyka** | Różnice i reszty, zmienność między próbkami, lokalne podobieństwo, przesunięcia, udział regionów w różnicach, eksploracyjne PCA i klasteryzacja. |
| **Eksport** | PNG, TIFF, SVG i PDF z ustawieniami publikacyjnymi; CSV/XLSX, widma CSV i raporty HTML/DOCX. |
| **Projekty** | Przenośne pliki `.nsl` z osadzonymi FID-ami i tablicami, kontrolą SHA256 oraz historią przetwarzania. |

Program działa samodzielnie — nie wymaga instalacji DOSY Lab ani qNMR Lab.

## Uruchomienie

Wymagania: **Windows x64, zainstalowany Python 3.12 x64 i Internet przy pierwszym uruchomieniu**.

1. Pobierz paczkę **`Windows_x64_PUBLIC.rar`** z [Releases](https://github.com/Prospero1988/NMR_Similarity_Lab/releases/latest) i rozpakuj cały folder.
2. Uruchom **`Start_NMR_Similarity_Lab.bat`**.
3. Launcher znajdzie systemowego Pythona, utworzy lokalne `.venv`, pobierze przypięte biblioteki i otworzy program.
4. Kliknij **Przykład syntetyczny**, aby poznać program, lub **Importuj pliki / Importuj folder**, aby wczytać własne dane.

Ten sam plik BAT obsługuje instalację, konfigurację i kolejne uruchomienia. Biblioteki są instalowane w folderze programu; kolejne starty korzystają z gotowego środowiska. Paczka nie zawiera instalatora Pythona ani bibliotek offline.

Możesz również sklonować repozytorium i uruchomić ten sam launcher:

```powershell
git clone https://github.com/Prospero1988/NMR_Similarity_Lab.git
cd NMR_Similarity_Lab
.\Start_NMR_Similarity_Lab.bat
```

**Repozytorium i publiczne wydania nie zawierają eksperymentalnych widm ani zapisanych projektów.** Przykład syntetyczny jest generowany w programie. Lokalne dane `data/`, surowe widma, `projects/`, raporty, środowiska i archiwa dystrybucyjne są wykluczone z Git.

## Pierwsze porównanie

1. **Wczytaj widma** i przypisz je do grup. Oznacz, które pomiary pochodzą z niezależnie przygotowanych próbek, a które są powtórzeniami technicznymi.
2. **Sprawdź fazę i odniesienie ppm.** Ustaw cel odniesienia i wskaż sygnał na widmie pionowym kursorem.
3. **Zaznacz obszary bazy** wolne od sygnałów. Wybierz źródło masek i zastosuj je do wszystkich widm; każda krzywa bazy zostanie dopasowana oddzielnie.
4. **Sprawdź ROI i wykluczenia**, wybierz odniesienie analityczne oraz sposób normalizacji i dopasowania przesunięcia.
5. Kliknij **Oblicz A–D**. Porównaj wyniki, wykresy różnic i diagnostykę, a następnie zapisz projekt lub wyeksportuj raport.

### Czytelny wykres podczas korekcji bazy

Maski bazy są **fioletowe z przerywanymi granicami**, ROI **błękitne z ciągłymi granicami**, a wykluczenia czerwone. Nad wykresem znajdują się dwa niezależne przełączniki:

- **Pokaż obszary bazy** — ukrywa lub pokazuje maski.
- **Widmo przed korekcją bazy** — nakłada widmo sprzed odjęcia bazy dla wybranej próbki.

Oba podglądy są domyślnie wyłączone, a program zapamiętuje wybór. Wejście w zaznaczanie bazy pokazuje maski. Zmiana widoczności nie zmienia korekcji ani wyników analizy.

![Fioletowe maski bazy i błękitne ROI z niezależnymi przełącznikami widoczności; przykład syntetyczny](docs/images/baseline-masks.png)

## Zapis tego, co widzisz na wykresie

W liście zakresów wybierz **Aktualny widok (zoom)**. Wykres i zapis obejmą cały
widoczny przedział ppm, również pomiędzy ROI. Nazwane ROI pozostają osobnymi
opcjami. Zoom nie zmienia dopasowań A–D ani zakresów metryk analitycznych.

Przycisk **Zapisz bieżący widok…** zachowuje widoczne widma, zoom obu osi,
kolory i pionowe odstępy. Tworzy wykres na białym tle do dokumentacji w formacie
PNG/TIFF/SVG/PDF, z ustawieniami rozmiaru, DPI, fontów i legendy. Korzysta z pełnych
danych i działa także dla widm przetworzonych, bez wcześniejszego Oblicz A–D.

Wybierz **Widma przetworzone — rozsunięte**, aby rozdzielić widma pionowo.
Ustaw **Odstęp widoku** i niezależnie włącz lub wyłącz **Obszary ROI**, **Podpisy ROI**,
maski bazy oraz widmo przed korekcją. Eksport bieżącego widoku respektuje te ustawienia.
Analityczny eksport A–D pozostaje osobną funkcją.

Aby utworzyć stack **aktualnego zoomu** w zakładce Eksport: wybierz zakres
**Aktualny widok (zoom)** → rodzaj **stacked** → **Odstęp w eksporcie**
(0 = automatyczny) → **Podgląd** / **Eksport**. Zapis obejmuje tylko widoczne
próbki i aktualny przedział ppm. Domyślne **Zachowaj zoom intensywności w stacku**
zachowuje okno Y dla każdego widma: wysokie piki poza kadrem nie spłaszczają
drobnych sygnałów. Wyłącz tę opcję, aby dopasować skalę do pełnych amplitud.
Podgląd i plik respektują te same ustawienia rozmiaru, DPI i odstępu.

![Eksport trzech widocznych widm syntetycznych z zachowaniem zoomu i pionowego rozsunięcia](docs/images/current-view-export.png)

## Cztery spojrzenia na te same dane

| Tryb | Dane użyte do porównania |
| --- | --- |
| **A — Original** | Widma po zatwierdzonym przetwarzaniu, z zachowaniem intensywności. |
| **B — Normalized** | Te same widma po wybranej normalizacji analitycznej. |
| **C — Aligned** | Widma po ograniczonym, sztywnym dopasowaniu przesunięcia ppm. |
| **D — Normalized + aligned** | Normalizacja, a następnie dopasowanie przesunięcia. |

Każdy tryb pozostaje dostępny do oceny. Program nie wybiera automatycznie „najlepszego” wyniku. Średnie uwzględniają hierarchię pomiarów, aby niezależne przygotowania miały równą wagę.

![Eksport publikacyjny porównujący tryby A–D na syntetycznych widmach o znanej różnicy amplitudy i przesunięcia](docs/images/comparison-modes.png)

*Przykład zawiera znaną zmianę amplitudy, przesunięcie 0,004 ppm i dodatkowy słaby sygnał. Pokazuje działanie przekształceń, nie stanowi walidacji eksperymentalnej.*

## Instrukcja i dokumentacja

| Dokument | Zawartość |
| --- | --- |
| [Instrukcja po polsku](docs/USER_MANUAL_PL.md) | Obsługa krok po kroku, przetwarzanie, ROI, analiza i eksport. |
| [Instrukcja HTML](INSTRUKCJA_PL.html) | Lokalna wersja instrukcji; otwórz pobrany plik w przeglądarce lub wybierz **Pomoc → Instrukcja** w programie. |
| [Metody obliczeniowe](docs/METHODS.md) | Konwencje FFT, faza, baza, interpolacja, normalizacja i definicje metryk. |
| [Weryfikacja](docs/VALIDATION.md) | Zakres testów i ograniczenia walidacji. |
| [Architektura](docs/ARCHITECTURE.md) | Podział modułów i zasady zachowania danych. |
| [Historia zmian](CHANGELOG.md) | Zmiany między wersjami. |

## Status naukowy

Program służy do porównań diagnostycznych. Nie ustala równoważności produktu ani progów akceptacji. Dobór ROI, fazy, odniesienia i interpretacja artefaktów WATERGATE wymagają oceny analityka.

Program nie dzieli intensywności przez receiver gain ani liczbę skanów: konwersja JEOL i ewentualna kompensacja po stronie aparatu nie zostały potwierdzone. Normalizacja analityczna jest osobną, jawną operacją. Opcjonalny model ogona rozpuszczalnika jest domyślnie wyłączony. Dokładna początkowa liczba punktów FFT wynosi 262144; historyczne określenie „268K” pozostaje nierozstrzygnięte. Szczegóły i pozostałe ograniczenia opisuje [dokumentacja metod](docs/METHODS.md).

## Rozwój i testy

Stos: **Python 3.12 · PySide6 · pyqtgraph · NumPy · SciPy · Matplotlib**.

```powershell
.\Start_NMR_Similarity_Lab.bat -PrepareOnly
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Wersja **0.1.7** przeszła lokalnie **85 testów** na Windows x64, obejmujące obliczenia, zapis projektów, import JDF, eksport i interakcje Qt. GitHub Actions uruchamia testy dla zmian w repozytorium. Obrazki README można odtworzyć poleceniem `python tools/capture_readme_images.py`; skrypt używa wyłącznie danych syntetycznych.

## Licencja

[MIT](LICENSE) © 2026 Prospero1988. Informacje o wykorzystanym kodzie i bibliotekach: [THIRD_PARTY.md](THIRD_PARTY.md).
