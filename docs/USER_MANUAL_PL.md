# NMR Similarity Lab — instrukcja

Wersja 0.1.3. Instrukcja obejmuje publiczną paczkę Windows x64, własne analizy
oraz opcjonalną prywatną paczkę z projektem sześciu widm WATERGATE.

## Pierwsze uruchomienie paczki RAR

1. Wypakuj CAŁĄ zawartość RAR do własnego folderu na komputerze. Nie uruchamiaj
   programu bezpośrednio z okna archiwizera. Zachowaj strukturę podfolderów.
2. Korzystając z już zainstalowanego w systemie Pythona 3.12 x64, uruchom
   `Start_NMR_Similarity_Lab.bat`. To jedyny plik startowy: tworzy lokalne
   środowisko `.venv`, sprawdza biblioteki i otwiera program.
3. Poczekaj na zakończenie pierwszej instalacji. Biblioteki pobiorą się
   z Internetu. Paczka nie zawiera kopii Pythona, instalatora ani bibliotek offline.
4. W publicznej paczce wybierz **Przykład syntetyczny** lub **Importuj pliki /
   Importuj folder**, aby wczytać własne widma. Publiczne repozytorium i release
   nie zawierają eksperymentalnych widm ani zapisanych projektów.
5. Kliknij **Oblicz A–D**, wybierz ROI i oglądaj wyniki średnich grup oraz próbek.

### Opcjonalna prywatna paczka z sześcioma widmami

Poniższy przykład dotyczy wyłącznie lokalnej paczki przygotowanej z danymi
analityka, a nie publicznego wydania GitHub.

1. Automatycznie otworzy się `projects/RD-1355vsRD-838.nsl`. Jeśli masz otwarty
   inny projekt, użyj **Otwórz** i wybierz ten plik z podfolderu `projects`.
2. Sprawdź drzewo: RD-1355 ma P01, P02, P03, a RD-838 ma P01, P02, P03.
   Są to po trzy niezależnie przygotowane próbki, zgodnie z potwierdzeniem analityka.
3. Kliknij **Oblicz A–D**. Po zakończeniu wybierz ROI, np. **Combined API**,
   i oglądaj wyniki średnich grup oraz porównania próbek.

Nie musisz ponownie importować sześciu plików. Projekt zawiera surowe FID-y,
przetworzone widma, metadane, fazę, odniesienie ppm, ROI i ustawienia analizy.
Pliki JDF w `data/watergate` są dodatkową lokalną kopią zapasową. Projekt wskazuje
je ścieżkami względnymi, ale otwieranie, ponowne przetwarzanie i obliczenia korzystają
z osadzonych danych i nie wymagają dostępu do pierwotnego dysku sieciowego.

W kopii projektu dołączonej do prywatnej paczki zachowano zapisane ręczne fazy i odniesienia
ppm. Istniejące maski bazy ze źródłowego widma RD-1355 P01 zastosowano jednakowo
we wszystkich sześciu widmach; samą krzywą bazy dopasowano oddzielnie. Jest to stan
roboczy do przeglądu przez analityka, nie automatycznie zwalidowany wynik laboratoryjny.

Program przeznaczony jest dla Windows 10/11 x64 z systemowym Pythonem 3.12 x64.
Internet jest potrzebny do pierwszego pobrania bibliotek, a następnie tylko po
zmianie zależności. Nie kopiuj samego pliku BAT. Wyniki zapisuj w `reports`, a własne
warianty projektu przez **Projekt → Zapisz jako**. Ustawienia paczki są lokalne,
w `settings.ini`; nie wymagają konfiguracji poprzedniej instalacji.

## Najkrótszy przebieg pracy

1. Otwórz gotowy projekt lub zaimportuj własne widma i przypisz przygotowania.
2. Sprawdź fazę i odniesienie ppm osobno dla każdego widma.
3. Zaznacz maski bazy w jednym widmie; obejrzyj podgląd i ustaw **Odejmij bazę**.
4. Wybierz to widmo w **Źródło masek bazy** i kliknij **Zastosuj maski bazy
   do WSZYSTKICH widm**, aby użyć tych samych zakresów we wszystkich próbkach.
5. Sprawdź kolejno widma, ROI, odniesienie analityczne i opcje analizy.
6. Kliknij **Oblicz A–D**, oceń wykresy i QC, a następnie zapisz projekt oraz eksporty.

## Start i projekt

Uruchom `Start_NMR_Similarity_Lab.bat`. Pierwszy start przygotowuje środowisko
w katalogu aplikacji, pobierając biblioteki z Internetu. Kolejny start
otwiera ostatni lokalny projekt lub projekt dołączony do paczki. **Nowy** tworzy
pusty projekt, **Otwórz** wczytuje `.nsl`, **Zapisz** zachowuje FID, widma,
parametry i konfigurację. **Projekt → Zapisz jako** zapisuje oddzielną kopię.
Przełącznik **PL / EN** zmienia interfejs. Raporty naukowe są po angielsku.

**Importuj folder** wyszukuje rekursywnie `*_wgh_perfect_echo-1-1.jdf`;
jeśli ich nie znajdzie, pokazuje dostępne JDF do importu. **Importuj pliki**
obsługuje wybór wielu plików. Czytnik odrzuca formaty inne niż obsługiwany surowy
zespolony 1D. Oryginały są tylko odczytywane.

Przy imporcie określ, czy pliki reprezentują niezależne przygotowania. Dla
powtórnych akwizycji tego samego roztworu używaj tego samego identyfikatora
przygotowania. **Edytuj** pozwala przypisać grupę, przygotowanie i jego status.
Grupy przechowują warunki, stężenie, produkt, serię i grupę nadrzędną.
Widmo można przeciągnąć do innej grupy. Strzałki zmieniają kolejność grup.

Pola wyboru przy widmach sterują wyłącznie widocznością. Wykluczenie z analizy
wymaga zmiany pola **Uwzględnij w analizie** w **Edytuj** oraz wpisania powodu.
Usuwanie z projektu nie usuwa plików źródłowych.

## Przetwarzanie

Wybierz pojedyncze widmo w drzewie. Zakładka **Przetwarzanie** pokazuje jego
parametry. Zmiany przeliczają widmo w tle, a zależne wyniki są czyszczone.
LB startuje od 0,3 Hz; FFT ma początkowo 262144 punktów, chyba że FID jest większy.
Wartość jest dokładną liczbą, niezależną od niepotwierdzonego historycznego „268K”.
Filtr jest korygowany tylko tam, gdzie odziedziczony czytnik rozpozna obsługiwany
model metadanych. Wstępny PH0 jest propozycją, a nie potwierdzoną fazą końcową.

**Interaktywna faza** otwiera odziedziczony edytor z podglądem zespolonego widma.
Lewy pionowy ruch zmienia PH0, prawy PH1, Shift pozwala na drobniejsze ruchy.
Zmiana pivota zachowuje tę samą funkcję fazy. Zatwierdzenie przelicza widmo;
anulowanie zachowuje dotychczasowe parametry.

Kliknij **Zaznacz bazę [B]** nad wykresem lub **Zaznacz obszary bazy na widmie [B]**
w zakładce Przetwarzanie i przeciągaj po obszarach bez sygnałów. Wyświetlane jest
wtedy tylko wybrane widmo. Możesz dodawać kolejne zakresy lub wprowadzić je liczbowo.
Jeśli pierwszy wąski zakres nie wystarcza do stabilnego dopasowania, zostaje
zachowany wraz z komunikatem; dodaj następne obszary. Żółta krzywa pojawia się,
gdy podgląd jest poprawnie dopasowany. Zaznaczenie **Odejmij bazę**
zatwierdza odejmowanie wielomianu. Domyślny stopień to 5; samo ustawienie stopnia
nie uruchamia korekcji. Maski zatwierdzonej bazy nie mogą przecinać aktywnych ROI.
Zachowany jest podgląd widma przed odjęciem bazy.

Nad wykresem, w wierszu **Wyświetlanie**, są dwa niezależne przełączniki:

- **Pokaż obszary bazy** — pokazuje lub ukrywa fioletowe maski z przerywanymi
   granicami. ROI mają błękitne wypełnienie i ciągłe granice, a wykluczenia są czerwone.
- **Widmo przed korekcją bazy** — włącza lub wyłącza dodatkowy przerywany przebieg
   wybranego widma przed odjęciem bazy. Jest dostępny po zastosowaniu korekcji
   w widoku **Widma przetworzone**.

Oba podglądy są domyślnie wyłączone, a wybór jest zapamiętywany w ustawieniach
aplikacji. Włączenie narzędzia **Zaznacz bazę [B]** pokazuje maski, aby ułatwić
ich wybieranie; możesz je ponownie ukryć przełącznikiem. Po ustaleniu korekcji
wyłącz widoczność masek, aby pozostawić czytelne widmo. Ukrywanie masek lub
widma sprzed korekcji nie usuwa masek, nie wyłącza odejmowania i nie zmienia
wyników analizy. Przełącznik **Odejmij bazę** w panelu Przetwarzanie nadal steruje
samą korekcją, a nie jej widocznością.

Model ogona rozpuszczalnika pochodzi z presaturacji w DOSY. Jest wyłączony.
Przed włączeniem oceń jego przydatność dla WATERGATE i wskaż środek rozpuszczalnika
oraz maski bez sygnałów na obu skrzydłach 0,15–1,50 ppm od środka. Model nie
stanowi zwalidowanej korekcji WATERGATE. Kontroluj podgląd i chemicznie istotne sygnały.

Dla odniesienia ppm ustaw **Cel [ppm]** nad wykresem, kliknij **Wskaż odniesienie
na widmie**. Pionowa linia z odczytem ppm podąża za kursorem; ustaw ją na
potwierdzonym sygnale wzorca na wybranym widmie i kliknij. Dla TSP
wartość docelowa wynosi 0,000 ppm. Po wskazaniu punktu program wraca do zoomu.
Program nie identyfikuje automatycznie TSP ani nie potwierdza jego przydatności.

## Wspólna baza dla wielu widm

**Maska bazy** oznacza zakresy ppm bez sygnałów, na których program dopasowuje
wielomian. Te same maski i stopień wielomianu można zastosować do wszystkich
próbek. Nie oznacza to odejmowania tej samej krzywej: współczynniki bazy są
wyliczane z intensywności każdego widma osobno.

1. Wybierz widmo, na którym wygodnie określisz obszary bez sygnałów.
2. Użyj **Zaznacz bazę [B]**, dodaj zakresy i poczekaj na podgląd.
3. Sprawdź **Źródło masek bazy** w zakładce Przetwarzanie. Po zmianie masek
   program ustawia tam edytowane widmo. Wybranie innych widm w drzewie nie
   przestawia źródła masek.
4. Jeśli chcesz od razu odejmować bazę, w widmie źródłowym włącz **Odejmij bazę**
   i poczekaj na przeliczenie. Gdy odejmowanie w źródle jest wyłączone, kopiujesz
   ustawienia podglądu; komunikat obok źródła pokazuje ten stan.
5. Kliknij **Zastosuj maski bazy do WSZYSTKICH widm**. Przenosi to wyłącznie
   maski i ustawienia bazy, zachowując indywidualną fazę, odniesienie, LB i FFT.
6. Przejrzyj widma po kolei i ponownie uruchom **Oblicz A–D**. Jeśli trzeba,
   użyj Ctrl+Z, aby cofnąć całą operację kopiowania jednym krokiem.

| Przycisk | Co kopiuje | Dokąd |
|---|---|---|
| Zastosuj maski bazy do WSZYSTKICH widm | Maski, stopień, stan odejmowania i pozostałe ustawienia bazy z pola Źródło masek bazy | Wszystkie widma projektu, również niewidoczne |
| Kopiuj parametry do zaznaczonych widm | Parametry przetwarzania z bieżącego widma oraz bazę z wybranego źródła | Wiersze podświetlone w drzewie, wybierane Ctrl/Shift; zaznaczona grupa obejmuje jej widma |
| Kopiuj parametry do całej grupy | Jak wyżej | Grupa wybrana w drzewie albo grupa bieżącego widma |
| Wyczyść maski bazy | Usuwa maski i wyłącza odejmowanie | Tylko bieżące widmo |

Pola wyboru przy widmach oznaczają widoczność, nie wybór celów kopiowania.
Przy kopiowaniu wszystkich parametrów faza, pivot, odniesienie ppm i opóźnienie
filtra pozostają indywidualne, chyba że świadomie włączysz **Kopiuj także fazę
i odniesienie**. Przycisk kopiowania samych masek zawsze je zachowuje.

Puste źródło nie kasuje istniejących masek docelowych. Przyciski kopiowania
są czasowo nieaktywne podczas przeliczania, aby nie pobrać niegotowych ustawień.
Jeżeli odejmowanie bazy nie powiedzie się dla któregoś widma, operacja nie
zapisuje częściowo zmienionego zestawu. Szczegóły są w **Dzienniku**.
Ctrl+Z/Ctrl+Y obsługuje cofanie/ponawianie ostatnich 12 zmian projektu.

## ROI i nawigacja

Domyślny preset **Semaglutide — API and formulation** obejmuje API methyl
0,54–1,01, aliphatic 1,29–3,20, aromatic 7,54–8,86, Phenol 6,82–7,08
i Propylene glycol 1,02–1,27 ppm. **Combined API** łączy trzy regiony API.
Zweryfikuj te historyczne zakresy na własnych widmach WATERGATE.

Dodawaj i edytuj ROI w tabeli lub myszą. `analysis` określa region analizy,
`exclude` jawnie wycina punkty z obliczeń i szacowania czynników normalizacji.
Własne połączenia i presety można zapisywać. Nakładające się punkty są liczone raz.
Nieobsługiwane ROI są raportowane jako błędy QC, bez ekstrapolacji.

| Skrót na aktywnym wykresie | Działanie |
|---|---|
| Z | Poziomy zoom przeciągnięciem |
| P | Przesuwanie |
| F | Pełny zakres |
| Dwuklik lewym przyciskiem w trybie Z | Przywrócenie pełnego zakresu widma |
| I | Dodanie ROI przeciągnięciem |
| M | Przesuwanie granic ROI |
| B | Dodawanie maski bazy |
| D | Podział ROI od jego granicy |
| R | Usunięcie ROI zaznaczonego w tabeli |
| Rolka | Wyłącznie skala pionowa widoku |
| Środkowy przycisk | Przesuwanie |
| Prawy przycisk i przeciągnięcie | Zoom ppm |

Wyświetlanie może być rozsunięte, przezroczyste i redukowane dla wydajności.
Obliczenia zawsze używają pełnej rozdzielczości; skala i odstęp widoku nie zmieniają danych.

## Porównanie

Wybierz odniesienie analityczne i oddzielnie widmo definiujące siatkę ppm.
W **Analiza** wybierz normalizację B/D, wyrównanie C/D, limit przesunięcia w ppm
lub Hz, poziom transformacji oraz politykę mianownika. Obszary normalizacji
można ustawić oddzielnie; pusta lista używa aktywnych regionów analitycznych.
Można jawnie wykluczyć wodę, artefakty i niewiarygodne fragmenty. Dla TSP potwierdź
stężenie, integralność sygnału, warunki akwizycji i efekty matrycy.

**Oblicz A–D [F5]** zachowuje cztery tryby. A jest wynikiem z oryginalnych
przetworzonych intensywności bez dodatkowej normalizacji i wyrównania. B stosuje
normalizację, C sztywne wyrównanie, D normalizację, a potem wyrównanie. Żaden tryb
nie jest automatycznie wybierany jako najlepszy. Korekcja receiver gain nie jest
dostępna, ponieważ jej przeliczenie JEOL i kompensacja po stronie akwizycji
nie zostały potwierdzone.

Normalizacje są przeliczane względem oryginalnego widma odniesienia. Domyślnie
transformowane są pojedyncze widma, później uśredniane akwizycje w przygotowaniach
i przygotowania w grupach. Tryb transformacji średnich grup jest osobną diagnostyką:
wyniki pojedynczych przygotowań pozostają wtedy oryginalne, a obwiednie zmienionych
średnich grup są pomijane, by nie udawać transformacji wariancji.

Dolne tabele obejmują wyniki A–D, statystyki wewnętrzne, skale/przesunięcia,
interpolację, QC, udział regionów w różnicach i metadane. Kliknięcie wyniku lub
komórki macierzy pokazuje odpowiednią parę i jej różnicę. Zakładka diagnostyki
obejmuje lokalne podobieństwo, PCA, grupowanie i przesunięcia.

## Eksport i ograniczenia

**Eksport** renderuje niezależne wykresy publikacyjne; nie zapisuje zrzutów GUI.
Ustaw format fizyczny, DPI, font, linie i opcje osi. Podgląd używa tego samego
renderera. Presety jednej/dwóch kolumn można uzupełnić własnymi ustawieniami
w projekcie. Dostępny jest eksport seryjny ROI i trybów.

Raporty HTML/DOCX i wyniki CSV/XLSX opisują rzeczywiste parametry, stan gain,
normalizacje, przesunięcia, błędy interpolacji i ograniczenia. Wartości
niezdefiniowane mają wyjaśnienia. Przed eksportem trzeba przeliczyć nieaktualną analizę.
PDF jest formatem figur; raport PDF można utworzyć z DOCX w zewnętrznym Wordzie.

## Przenoszenie na inny komputer

Najprościej przenieś oryginalną paczkę RAR i wypakuj ją w nowym miejscu. Po
uruchomieniu pliku BAT środowisko zostanie przygotowane w nowym folderze.
Własne zapisane pliki `.nsl` również przenoszą osadzone FID-y i ustawienia.
Do kontynuowania analizy nie trzeba odtwarzać katalogów sieciowych z laboratorium.
Jeśli przenosisz folder już używanej aplikacji, wirtualne środowisko `.venv`
może wskazywać poprzedniego Pythona; preferuj świeże wypakowanie RAR i skopiowanie
swoich projektów. Zmiana nazwy istniejącego `.venv` pozwala przygotować nowe
środowisko, a program nie usuwa automatycznie starych folderów. Python nie jest
instalowany przez program: wykorzystywana jest istniejąca instalacja systemowa.

## Typowe sytuacje

| Sytuacja | Postępowanie |
|---|---|
| Program pokazuje, że analiza wymaga przeliczenia | Kliknij Oblicz A–D po zakończeniu przetwarzania |
| Maski nie zostały przeniesione | Sprawdź Źródło masek bazy, liczbę obszarów i zakres przycisku; użyj osobnego przycisku dla wszystkich widm |
| Przyciski kopiowania są nieaktywne | Poczekaj na zakończenie bieżącej operacji; źródło musi mieć niepuste maski |
| Kliknięcie odniesienia nie daje oczekiwanej skali | Sprawdź wybrane pojedyncze widmo, linię kursora i wartość Cel [ppm] |
| Korelacja jest niezdefiniowana | Sprawdź, czy ROI nie jest puste lub płaskie; przeczytaj powód w tabeli/QC |
| Nie można eksportować raportu | Najpierw przelicz aktualną konfigurację |
| Pierwszy start kończy się błędem instalacji | Zachowaj pełną strukturę wypakowanej paczki, sprawdź komunikat konsoli i prawo zapisu do folderu |
| Potrzebujesz instrukcji w trakcie pracy | Pomoc → Instrukcja otwiera lokalny plik HTML bez połączenia z Internetem |

Wysokie podobieństwo nie dowodzi identyczności ani równoważności. Zakres różnic
wewnątrz grupy nie jest kryterium akceptacji. SD próbek nie jest przedziałem ufności;
liczba punktów widma nie jest liczbą niezależnych próbek. Przesunięć nie należy
automatycznie przypisywać zmianom pH.
