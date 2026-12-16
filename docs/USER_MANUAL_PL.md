# NMR Similarity Lab — instrukcja

Wersja 0.1.7. Instrukcja obejmuje publiczną paczkę Windows x64, własne analizy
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

Dolne tabele obejmują wyniki A–D, statystyki wewnętrzne, skale/przesunięcia,
interpolację, QC, udział regionów w różnicach i metadane. Kliknięcie wyniku lub
komórki macierzy pokazuje odpowiednią parę i jej różnicę. Zakładka diagnostyki
obejmuje lokalne podobieństwo, PCA, grupowanie i przesunięcia.

## Tryby A–D: co faktycznie porównujesz

**Oblicz A–D [F5]** zachowuje cztery odpowiedzi na różne pytania naukowe.
Wybór trybu określa, które różnice zachowujesz, a które świadomie traktujesz
jako dopuszczalne do usunięcia. Poprawa podobieństwa po dopasowaniu nie dowodzi,
że usunięta różnica była błędem pomiaru. Żaden tryb nie jest automatycznie najlepszy.

| Tryb | Skalowanie intensywności | Dodatkowe przesunięcie ppm | Pytanie |
|---|---|---|---|
| A | Brak | Brak | Jak różnią się widma po zatwierdzonym przetwarzaniu? |
| B | Jeden dodatni mnożnik na transformowaną jednostkę | Brak | Jak różnią się profile po usunięciu ogólnej różnicy amplitudy? |
| C | Brak | Sztywne wyrównanie według wybranej konfiguracji | Jak różnią się widma po dopasowaniu pozycji sygnałów, z zachowaniem skali intensywności? |
| D | Jak w B | Jak w C, po normalizacji | Co pozostaje różne po usunięciu skali i dopuszczonych przesunięć? |

Przez jednostkę rozumiemy pojedyncze widmo, średnią przygotowania lub średnią
grupy, zależnie od **poziomu transformacji**. Znaczenie tego ustawienia opisano niżej.
Nazwy B/D nie określają same w sobie metody normalizacji, a C/D nie określają,
czy wyrównanie jest globalne czy lokalne. Te parametry trzeba raportować osobno.

### Co poprzedza wszystkie cztery tryby

A nie jest surowym FID-em. Wszystkie tryby korzystają z widm po apodyzacji,
FFT, ustawionej fazie, zastosowanej korekcji bazy i odniesieniu ppm. Następnie
widma są interpolowane na wspólną siatkę w obsługiwanym przecięciu zakresów.
Wybrane ROI i wykluczenia określają oceniane punkty. Interpolacja na wspólną
siatkę sama nie wyrównuje położeń pików i nie normalizuje amplitudy.

Transformacje analityczne nie zastępują zapisanych FID-ów i przetworzonych
widm. Ich wyniki są osobną warstwą analizy. Przełącznik widoczności bazy
lub widma sprzed korekcji również nie zmienia trybu analitycznego.

Gdy wyrównanie jest skonfigurowane, program usuwa z ocenianego wspólnego
zakresu margines równy maksymalnemu przesunięciu przy jego zewnętrznych
granicach. Także A i B używają tych samych podpartych punktów. Unika się
w ten sposób poprawy wyniku wynikającej jedynie z ekstrapolacji lub zmiany
liczby punktów. Sama zmiana limitu przesunięcia może więc zmienić oceniany
zakres na jego brzegach także dla A/B; nie zmienia ich intensywności.

### A — zachowanie skali i położeń po przetwarzaniu

A porównuje istniejące intensywności w istniejących pozycjach ppm, bez
dodatkowego skalowania i wyrównania analitycznego. Zachowuje różnice
amplitudy, pozycji, szerokości, względnych proporcji i obecności sygnałów.

Jeżeli próbka daje sygnały o 20% wyższe, A zachowuje te 20%. Jeżeli wszystkie
piki są przesunięte o 0,006 ppm, A również zachowuje tę różnicę. Wąskie piki
mogą wtedy dawać duże różnice punktowe, mimo podobnych całek i kształtów.

A jest właściwym punktem wyjścia, gdy pytasz o powtarzalność pomiaru,
porównywalność całego przygotowania lub chcesz zachować informację o ilości
substancji i przesunięciach chemicznych. Interpretacja amplitudy jako stężenia
wymaga jednak odpowiednich warunków ilościowych oraz kontroli akwizycji,
przygotowania, fazy, bazy i wpływu tłumienia wody. A sam nie ustanawia qNMR.

Program nie wykonuje zwalidowanej korekcji receiver gain ani dzielenia przez
liczbę skanów. Przeliczenie JEOL i kompensacja po stronie akwizycji pozostają
niepotwierdzone. Różnicy amplitudy A nie wolno zatem automatycznie przypisać
różnicy stężenia ani samej elektronice odbiornika.

### B — dopasowanie jednej skali intensywności

B mnoży całą transformowaną jednostkę przez jedną dodatnią liczbę c:
`y_B(ppm) = c * y_A(ppm)`. Czynnik wynika z wybranej metody i obszarów
normalizacji względem oryginalnego odniesienia analitycznego. Domyślnie
odniesieniem może być średnia grupy; nie jest to osobne dopasowanie każdej
wyświetlanej pary do siebie. Jedna normalizacja nie dobiera osobnej skali
do każdego ocenianego ROI.

Dla `y = 1,20 * x`, przy zgodnych kształtach i poprawnym obszarze dopasowania,
czynnik wynosi około `1/1,20 = 0,8333`. Widma po skalowaniu mogą się pokrywać.
B odpowiada wtedy na pytanie o profil po usunięciu ogólnej różnicy amplitudy.

Zachowywane są względne proporcje sygnałów wewnątrz danego widma. B nie
naprawia fazy, bazy, szerokości linii, przesunięć ani selektywnego tłumienia.
Jeżeli wybrane sygnały są zniekształcone inaczej niż pozostałe, jeden mnożnik
tego nie skoryguje i może przenieść błąd na inne regiony.

Założenie B brzmi: **ogólną różnicę amplitudy wolno w tym pytaniu pominąć**.
Może to być uzasadnione przy porównaniu profilu po kontrolowanym rozcieńczeniu.
Jeżeli celem jest wykrycie różnicy zawartości API lub błędów przygotowania,
ta sama normalizacja może usunąć właśnie poszukiwaną informację. Czynnik c
trzeba zachować w wyniku i interpretować wraz z resztami.

### Jaką normalizację wybierać w B/D

Nie istnieje jedna metoda właściwa dla każdego porównania. Najpierw określ,
jaki sygnał lub jaka wielkość ma stanowić niezmienne odniesienie.

| Metoda | Co program dopasowuje | Założenie i ograniczenie |
|---|---|---|
| L2 | Długość wektora: `c = sqrt(sum(x_i^2)) / sqrt(sum(y_i^2))` | Duże intensywności mają silny wpływ przez kwadrat. Wartość zależy też od szerokości i kształtu pików. Nie jest to wyrównanie ilości API. |
| Maksimum bezwzględne | Największą bezwzględną wysokość w wybranych obszarach | Najsilniejszy punkt musi być wiarygodny. Nakładanie sygnałów, szum, szerokość linii i artefakty mogą sterować skalą. |
| Całka bezwzględna | Pole pod `abs(widmo)` w wybranych obszarach | Dodatnie i ujemne fragmenty nie znoszą się, ale ujemne artefakty oraz szum również wnoszą pole. |
| Całka wybranego ROI ze znakiem | Dodatnią całkę absorpcyjną wybranego obszaru | Należy uzasadnić skład i stałość tego obszaru. Błędy fazy i bazy mogą zmieniać całkę przez znoszenie znaków. |
| TSP | Całkę wybranego regionu TSP | Wymaga potwierdzonego stężenia/dodania wzorca, przydatności w matrycy oraz poprawnej akwizycji i sygnału. Ustawienie 0 ppm nie potwierdza normalizacji ilościowej. |
| Najmniejsze kwadraty bez wyrazu wolnego | Minimalizuje sumę kwadratów `c*y - x` w obszarze dopasowania; `c = sum(x_i*y_i)/sum(y_i^2)` | To jawne dopasowanie do odniesienia. Może częściowo pochłonąć rzeczywiste zmiany; nie dopasowuje offsetu bazy. |
| PQN | Odwrotność mediany ilorazów intensywności porównania do odniesienia | Wymaga uzasadnienia, że większość informatywnych sygnałów reprezentuje wspólny efekt rozcieńczenia. To opcja eksploracyjna, nie domyślny dowód porównywalności formulacji peptydu. |

W L2 `x_i` i `y_i` są intensywnościami w punktach obszaru normalizacji.
PQN w tej implementacji używa punktów o zgodnych znakach i niepomijalnej
intensywności odniesienia. Nie jest to dopasowanie osobnych stężeń związków.
Kontekst i założenia PQN opisuje [Dieterle i wsp., 2006](https://pubmed.ncbi.nlm.nih.gov/16808434/).

**Pusta lista obszarów normalizacji oznacza wszystkie aktywne pojedyncze ROI
analityczne, po wykluczeniach.** Przy domyślnym presecie mogą to być zarówno
regiony API, jak i fenol oraz glikol propylenowy. Wybranie wykresu Combined API
nie zawęża automatycznie dopasowania do API. Jeśli pytanie dotyczy profilu API,
obszar normalizacji należy wskazać świadomie. Normalizacja do sygnałów API
usuwa informację o jego ogólnej amplitudzie; normalizacja do składnika formulacji
zakłada z kolei jego przydatność jako odniesienia. Nie są to równoważne założenia.

### C — dopasowanie pozycji przy zachowaniu skali amplitudy

C stosuje sztywne przesunięcie na osi ppm. W konfiguracji globalnej wybierana
jest jedna wartość s dla całej transformowanej jednostki:
`y_C(ppm) = y_A(ppm - s)`. Liczba s oznacza przesunięcie dodawane do
współrzędnych ppm porównania. Sygnał przy 8,106 ppm wymagający przesunięcia
do 8,100 ppm daje zatem około `s = -0,006 ppm`.

Program szuka dopasowania przez korelację z odniesieniem, w zadanym limicie,
a następnie doprecyzowuje przesunięcie także poniżej kroku siatki. Celem
jest korelacja, a nie gwarantowane minimum RMSE. Dopasowanie globalne może
poprawić zgodność jednych ROI i pogorszyć innych.

Globalne oznacza tu **jedno przesunięcie oszacowane z sumy aktywnych ROI
analitycznych**. Nie musi to być dopasowanie wszystkich punktów całego
widma. Wybór pojedynczego ROI w polu podglądu nie zmienia automatycznie
tego obszaru dopasowania. Jasne, intensywne sygnały mogą silnie wpływać na wynik.

Idealne przesunięcie ciągłej funkcji nie zmienia jej szerokości ani amplitudy.
Program realizuje je przez interpolację; dyskretne wysokości i całki mogą więc
nieznacznie się zmienić. Nie jest to dekonwolucja ani korekcja szerokości linii.

Założenie C brzmi: **przesunięcie wolno potraktować jako różnicę nieistotną
dla obecnego pytania**. Uzasadnieniem może być resztkowa wspólna niepewność
odniesienia ppm. Przesunięcia mogą jednak także odzwierciedlać rzeczywiste
różnice środowiska chemicznego. Wpływ pH, temperatury czy siły jonowej
opisuje [Vu i Laukens, 2013](https://www.mdpi.com/2218-1989/3/2/259).
Sama wartość s nie wskazuje, który z tych mechanizmów wystąpił w próbce.

Jeżeli przesunięcia chemiczne są ocenianą cechą produktu, C/D usuwa część
tej informacji. Szczególnie po poprawnym odniesieniu do wzorca nie należy
automatycznie traktować dalszego przesuwania API jako naprawienia skali ppm.

### Wyrównanie globalne a lokalne

W konfiguracji **lokalnej** C i D szacują osobne sztywne przesunięcie dla
każdego pojedynczego ROI, z wykorzystaniem otoczenia do ustawionego limitu.
Nie jest to osobne dopasowanie każdego piku, ale model ma więcej swobody
niż jedno przesunięcie całego widma.

Zgodność uzyskana lokalnie nie dowodzi istnienia jednego wspólnego błędu
referencji. Można w ten sposób częściowo usunąć rzeczywisty wzorzec
różnych przesunięć w różnych regionach. Wynik Combined API jest wtedy
analizą osobnych segmentów, a nie jednym ciągłym, fizycznie przestawionym
widmem. Nakładające się regiony są przypisywane jednokrotnie, według
zapisanej kolejności ROI.

Limit przesunięcia należy wyprowadzić z celu analizy i rzeczywistej
powtarzalności odniesienia, nie z poszukiwania najniższego błędu. Przeliczenie
to `Hz = ppm * częstotliwość spektrometru w MHz`: 0,02 ppm odpowiada
12 Hz przy 600 MHz. Nie jest to uniwersalnie mała ani zwalidowana tolerancja.
Oszacowanie dochodzące do limitu jest oznaczane w QC. Sprawdź sygnały i model,
zamiast automatycznie zwiększać limit.

### D — normalizacja, następnie wyrównanie

D wykonuje operacje B i C w tej kolejności:
`y_D(ppm) = c * y_A(ppm - s)`. Przy wyrównaniu lokalnym różne segmenty
otrzymują różne wartości s. Czynnik c nadal wynika z wybranej normalizacji.

D odpowiada na pytanie: **jak podobne są profile po pominięciu ogólnej
różnicy amplitudy i dopuszczonych różnic położenia?** Przy globalnym
wyrównaniu model usuwa jeden czynnik skali i jedno przesunięcie na jednostkę.
Wyrównanie lokalne usuwa więcej stopni swobody.

D może być użyteczny do diagnostyki kształtu, względnych proporcji i nowych
sygnałów po kontrolowanym rozcieńczeniu i niepewności odniesienia. Nie wystarcza
do wniosku o tej samej zawartości, takich samych przesunięciach chemicznych,
strukturze lub równoważności produktu. Oba rodzaje różnic mogły zostać
świadomie usunięte przed oceną.

Program nie dodaje w D offsetu bazy, nie zmienia osobno amplitud pików i nie
koryguje selektywnie artefaktów WATERGATE. Nowy sygnał lub różnica szerokości
może pozostać w resztach, a przy niewielkim udziale w szerokim ROI mieć mały
wpływ na metrykę zbiorczą. Dlatego przegląd reszt i poszczególnych ROI jest istotny.

### Prosty przykład myślowy

Przyjmijmy, że porównywane widmo ma taki sam profil jak odniesienie, lecz
jest o 20% wyższe i przesunięte o +0,006 ppm. Poniższe wartości są przykładem,
nie wynikiem analizy RD-1355/RD-838.

| Tryb | Co w idealnym przykładzie pozostanie |
|---|---|
| A | Różnica wysokości 20% i przesunięcie 0,006 ppm. |
| B | Po mnożeniu przez około 0,8333 pozostanie przesunięcie. |
| C globalne | Po przesunięciu o około -0,006 ppm pozostanie różnica amplitudy 20%. |
| D globalne | Obie proste różnice zostaną w dużej mierze usunięte. |

Jeżeli te 20% odpowiada rzeczywistej różnicy ilości API, a przesunięcie jest
realną cechą próbki, poprawny wynik D oznacza tylko zgodność **po ich usunięciu**.
Nie oznacza zgodności oryginalnych próbek w zakresie tych cech.

### Poziom transformacji i odniesienie

- **Pojedyncze widmo:** osobne c/s dla każdego pomiaru, potem średnia akwizycji technicznych w przygotowaniu i średnia niezależnych przygotowań w grupie.
- **Przygotowanie:** najpierw uśredniane są pomiary techniczne tego samego roztworu, potem dopasowywana jest jego średnia. Wyniki pojedynczych pomiarów pozostają oryginalne.
- **Grupa:** dopasowywane są wyłącznie średnie grup. Wyniki pojedynczych widm i przygotowań pozostają oryginalne. To diagnostyka średnich, a nie dowód zgodności wszystkich próbek; obwiednie zmienności są pomijane dla przekształconych średnich.

Każde niezależne przygotowanie ma równą wagę w średniej grupy, niezależnie od
liczby pomiarów technicznych. Normalizowanie/wyrównywanie osobno, a następnie
uśrednianie nie daje ogólnie tego samego wyniku co dopasowanie jednej średniej.
W szczególności wyrównywanie przed uśrednieniem może zmniejszać poszerzenie
średniej wynikające z rozrzutu pozycji pomiędzy próbkami.

Odniesienie do dopasowań jest oryginalnym wybranym widmem lub oryginalnie
obliczoną średnią grupy. Jeśli dopasowujesz pojedyncze widma do średniej
grupy odniesienia, przekształcane są również jej poszczególne próbki.
Pokazana później średnia tej grupy wynika z ich przekształconych widm,
choć kotwica użyta do szacowania czynników pozostaje oryginalna.

### Dlaczego Pearson może nie zmienić się po normalizacji

Dla konkretnej pary wektorów i tej samej maski Pearson oraz cosine są
niezmiennicze na mnożenie każdego wektora przez dodatnią stałą. Można mieć
`Pearson = 1` i `cosine = 1` dla `y = 2*x`, czyli przy dwukrotnej różnicy
intensywności. Wysoka korelacja nie dowodzi zgodności zawartości.

Dlatego dla porównania pojedynczych widm B może zmienić RMSE, MAD i MAD%,
pozostawiając Pearson i cosine takie same jak w A. Dla średnich grup wynik
korelacji może się zmienić, jeśli średnie są tworzone po indywidualnych
normalizacjach lub wyrównaniach. Zmieniają się wtedy same wektory średnich.

Program liczy `RMSE = sqrt(mean((y-x)^2))`, `MAD = mean(abs(y-x))`
oraz `MAD% = 100 * MAD / A_ref`. A_ref jest zakresem intensywności
oryginalnego wskazanego odniesienia dla ocenianego regionu, z uwzględnieniem
wybranej polityki mianownika. Dla porównania A–D przy ustalonej konfiguracji
pozostaje wspólny. **MAD% nie jest procentem zanieczyszczenia, różnicy
zawartości API ani udziałem niezgodnych cząsteczek.**

Metryki obliczane na tym samym obszarze, na którym dobierano c/s, opisują
zgodność po dopasowaniu do tych danych. Sam spadek błędu nie stanowi
niezależnej walidacji przyjętego modelu. Najmniejsze kwadraty minimalizują
błąd skali na swoim obszarze; wyrównanie w programie optymalizuje korelację.
Nie należy zakładać, że każdy kolejny tryb musi poprawiać każdą metrykę w każdym ROI.

### Jak dobrać tryb do pytania naukowego

| Pytanie | Podstawowy sposób oceny | Co trzeba uzasadnić |
|---|---|---|
| Czy zachowane są intensywności i pozycje po wspólnym przetwarzaniu? | A | Porównywalność przygotowania i akwizycji. |
| Czy profil API jest podobny niezależnie od ogólnej amplitudy? | B, z A jako odniesieniem diagnostycznym | Metodę i region normalizacji; pominięcie informacji o ogólnej amplitudzie API. |
| Czy różnice wynikają ze wspólnego przesunięcia referencji? | C globalne, zestawione z A | Niezależne podstawy do uznania przesunięcia za techniczne; wartość s i limit. |
| Czy profile pozostają różne po pominięciu skali i globalnego przesunięcia? | D globalne, zestawione z A/B/C | Oba założenia oraz pozostałe reszty; bez wniosku o tej samej zawartości czy referencji. |
| Czy istnieją różnice pozycji pomiędzy regionami? | A/B, a lokalne C/D jako osobna diagnostyka | Zachowanie i raportowanie wzorca lokalnych przesunięć, zamiast jego ukrycia. |

Dla porównania formulacji API i substancji pomocniczych warto analizować je
w oddzielnych ROI, zamiast pozwalać, by jeden intensywny składnik dominował
normalizację i ocenę. WATERGATE nie uzasadnia automatycznie pomijania wpływu
akwizycji na względne intensywności; sam wybór B/D nie koryguje różnic
selektywnego tłumienia.

Przy trzech niezależnych przygotowaniach na grupę oglądaj wyniki każdej próbki,
zgodność wewnątrz grup i porównanie średnich. Dziewięć porównań między grupami
3 × 3 nie daje dziewięciu niezależnych próbek. Mały błąd średnich może także
maskować przeciwne odchylenia poszczególnych przygotowań. Rozrzut wewnątrz
grupy jest kontekstem opisowym, a nie automatycznym progiem równoważności.

### Co zapisać przed oceną i w raporcie

1. Cel: które cechy próbki mają być porównywalne i które wolno pominąć.
2. Przetwarzanie, odniesienie ppm, obszary API/pozostałych składników i wykluczenia.
3. Odniesienie analityczne i poziom transformacji.
4. Metodę i dokładne obszary normalizacji oraz czynnik c dla każdej jednostki.
5. Wyrównanie globalne/lokalne, obszary dopasowania, limit i rzeczywiste przesunięcia s.
6. Wynik A obok właściwego wariantu B/C/D, reszty, metryki regionalne, zmienność próbek i QC.
7. Uzasadnienie wyboru wariantu i ewentualnego kryterium akceptacji ustalone niezależnie od tego, który wariant daje najładniejsze dopasowanie.

Po wybraniu normalizacji **Brak** B odpowiada A, a D odpowiada C; po
wybraniu wyrównania **Brak** C odpowiada A, a D odpowiada B. Różne litery
nie gwarantują różnych operacji, jeśli ustawienia je wyłączają.

Źródłem opisu konkretnych operacji programu jest kod `nsl/analysis.py`,
`nsl/transforms.py` i `nsl/metrics.py` oraz dokumentacja metod. Literatura
normalizacji i wyrównania podaje kontekst i założenia, nie waliduje tej
implementacji ani nie ustanawia kryteriów równoważności badanych produktów.

## Zapis bieżącego widoku widm

W liście zakresów nad wykresem wybierz **Aktualny widok (zoom)** — to domyślna
pozycja obok nazw ROI i Combined ROI. W tej pozycji wykres pokazuje pełne krzywe
w widocznym zakresie osi, również pomiędzy regionami. Przykładowo zoom 6,5–8,5 ppm
obejmuje cały ten przedział, a nie tylko fenol i fragment ROI aromatycznego.
W widokach analitycznych wybranie nazwanego ROI ponownie ogranicza krzywe
do jego maski. Widma przetworzone zachowują swój pełny zakres danych.

Zakres zoomu jest zakresem prezentacji. Nie wyznacza nowych czynników normalizacji,
nie dopasowuje ponownie przesunięć i nie zastępuje ROI w obliczeniach. Wyniki
liczbowe, macierz oraz diagnostyka nadal dotyczą ostatnio wybranego analitycznego
ROI (domyślnie Combined API); jego nazwa jest podana w komunikacie nad wykresem
i w kolumnie ROI tabeli. Kliknięcie wyniku tabeli wybiera jego właściwy ROI.

Aktualny widok jest dostępny dla A/B oraz globalnego wyrównania C/D. Lokalne
wyrównanie C/D definiuje osobne segmenty ROI, nie ciągłe przekształcenie pomiędzy
nimi. Program zgłasza wtedy niedostępność pełnego widoku i nie zastępuje go
po cichu widmem bez wyrównania. Wybierz wyrównanie globalne, A/B albo nazwany ROI.

**Zapisz bieżący widok…** nad wykresem zapisuje krzywe faktycznie wyświetlane
w zakładce Widma. Ta sama funkcja jest dostępna na początku zakładki Eksport.
Nie wymaga uruchomienia Oblicz A–D i działa również dla widm przetworzonych.
Eksport powstaje z pełnej rozdzielczości danych na białym tle, z czarnymi osiami
i czytelnymi opisami, w formacie PNG, TIFF, SVG lub PDF.

1. W lewym drzewie włącz pola widoczności przy widmach, które mają się znaleźć
   na wykresie. Samo podświetlenie wiersza nie jest wyborem widoczności.
2. Wybierz **Widma przetworzone** albo **Widma przetworzone — rozsunięte**.
   Drugi wariant pokazuje te same przetworzone dane z pionowymi odstępami.
   Przy pierwszym przejściu do stackingu z zerowym odstępem program podpowiada
   niezerowy odstęp na podstawie amplitud widocznych widm. Ustaw dokładną wartość
   w **Odstęp widoku**. Rozsunięcie nie normalizuje intensywności i nie zmienia analizy.
3. Ustaw zoom ppm i skalę pionową. Eksport zachowa aktualne zakresy obu osi,
   kolejność, kolory, przezroczystość oraz rozsunięcie widocznych krzywych.
   Przy **Aktualny widok (zoom)** zachowane są również odcinki pomiędzy ROI.
4. Nad wykresem niezależnie ustaw **Obszary ROI**, **Podpisy ROI**,
   **Pokaż obszary bazy** oraz **Widmo przed korekcją bazy**. Wyłączone elementy
   nie trafią do zapisu. Podpisy można zachować przy ukrytych obszarach i odwrotnie.
   Ukrycie ROI nie wyłącza go z obliczeń; ukrycie masek bazy nie cofa korekcji.
5. Kliknij **Zapisz bieżący widok…**, wybierz rozmiar w mm, DPI, czcionkę,
   grubość linii, legendę i widoczność osi intensywności/siatki, a następnie
   wskaż plik docelowy. Ustawienia tego eksportu są zapamiętywane osobno.

Precyzja podpisów osi ppm zwiększa się automatycznie przy wąskim zoomie,
aby pobliskie wartości nie otrzymywały tych samych zaokrąglonych etykiet.

Zapisywany jest stan krzywych z chwili kliknięcia przycisku. Późniejsze zmiany
wyboru widm i przetwarzania nie zmieniają rozpoczętego eksportu. Pełne dane są
przycinane widocznymi zakresami osi podczas renderowania; redukcja liczby
punktów używana do płynnego wyświetlania na ekranie nie jest źródłem eksportu.

Jeśli wybrany widok analityczny pokazuje obwiednie zmienności lub dolny panel
różnic, zostaną one również odtworzone. Widok analityczny **Widma analizy —
rozsunięte** dotyczy danych wybranego trybu A–D, natomiast **Widma przetworzone
— rozsunięte** zawsze korzysta z danych po processingu, także po wykonaniu analizy.
Pusta lista widocznych krzywych zgłasza brak danych zamiast zapisywać wszystkie widma.

Wejście w narzędzie dodawania/edycji/podziału ROI pokazuje jego obszary,
a wejście w zaznaczanie bazy pokazuje maski bazy. Przed zapisem można je ponownie
ukryć. Kursor odniesienia i podgląd przeciąganego zaznaczenia są narzędziami
interakcji i nie są elementami dokumentacyjnego eksportu.

## Eksport analityczny i ograniczenia

**Eksport** renderuje niezależne wykresy publikacyjne; nie zapisuje zrzutów GUI.
Sekcja **Eksport wykresów analitycznych A–D** generuje wykres według wybranego
rodzaju i jednostek analizy. Dla zakresu **Aktualny widok (zoom)** dostępne są:

- **Bieżący widok widm** — zapis aktualnych krzywych i obu zakresów osi, w tym
  średnich grupowych, obwiedni i panelu reszt, jeśli wyświetla je widok.
- **stacked** — tworzy stack pojedynczych, widocznych próbek w aktualnym zoomie ppm.
  Działa również wtedy, gdy ekran pokazuje średnie grupowe. Domyślnie zachowuje
  okno intensywności każdego widma i przesuwa te okna razem z krzywymi.

### Jak zapisać stack aktualnego obszaru

1. W lewym drzewie ustaw pola widoczności próbek. Wybierz **Aktualny widok (zoom)**
   i ustaw żądany zakres ppm na wykresie.
2. W zakładce **Eksport**, w polu **Rodzaj wykresu**, wybierz **stacked**.
3. Ustaw **Odstęp w eksporcie (0 = auto dla zoomu)**. Dodatnia wartość jest
   dokładnym odstępem w jednostkach intensywności aktualnych danych. Wartość 0
   dobiera odstęp z wysokości widocznego okna osi Y, gdy zachowujesz zoom intensywności.
4. Pozostaw włączone **Zachowaj zoom intensywności w stacku**. Jeśli na ekranie
   oś Y obejmuje np. od -2 do 40 a.u., każde widmo zachowa takie okno przed
   rozsunięciem. Piki o wysokości kilku tysięcy pozostaną poza kadrem, jak na
   ekranie. Program nie dopasuje do nich skali i nie spłaszczy drobnych sygnałów.
   Przy odstępie 10 sześć okien obejmie łącznie -2 do 90 a.u. Duży ręczny odstęp,
   np. 500, zostawia dużo pustego miejsca; wybierz 0, jeśli chcesz dobrać go do zoomu.
5. Ustaw rozmiar, DPI i pozostałe opcje w tej samej zakładce. Kliknij **Podgląd**,
   a następnie **Eksport PNG TIFF SVG PDF**. Obie funkcje używają tego samego
   zakresu, odstępu i ustawień. Eksport powstaje na białym tle.

Wyłącz **Zachowaj zoom intensywności w stacku**, jeśli chcesz pokazać pełne
wysokości wszystkich pików w bieżącym przedziale ppm. Wtedy oś Y dopasowuje się
do pełnych amplitud, a odstęp 0 wynika z ich rozpiętości. Duży pik może w takim
widoku wizualnie spłaszczyć drobniejsze sygnały.

Zachowanie zoomu jest wyłącznie kadrowaniem każdego widma: dane nie są obcinane
liczbowo, zerowane, normalizowane ani ograniczane do płaskiego poziomu. Wierzchołki
poza oknem nie są rysowane i nie przechodzą przez sąsiednie okna stacku. Łączna
oś Y uwzględnia pionowe odstępy; nie jest to ponowna zmiana intensywności próbek.
Zmiana podglądu nie zmienia też zakresu osi w zakładce Widma.

Stack bierze dane przetworzone dla widoków **Widma przetworzone** i **Widma
przetworzone — rozsunięte**; dla widoków analitycznych używa danych wybranego
trybu A–D. Nie dodaje drugi raz odstępu ustawionego już na ekranie. Zachowuje
przełączniki obszarów i podpisów ROI oraz opcjonalne nakładki bazy wybranej próbki.
Nie przelicza normalizacji ani dopasowania i nie zmienia wyników liczbowych.

**Zapisz bieżący widok…** nad wykresem pozostaje dosłownym zapisem ekranu widm
z osobnymi ustawieniami: nie stosuje typu ani odstępu z zakładki Eksport.
Jeżeli ma zapisać stack, najpierw rozsuń widma na ekranie przez **Odstęp widoku**.
Pozostałe rodzaje wykresów analitycznych wymagają nazwanego ROI i przy zakresie
aktualnego widoku są nieaktywne. Eksport seryjny w tym zakresie otwiera zapis
pojedynczego widoku; do serii ROI wybierz nazwany region.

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
