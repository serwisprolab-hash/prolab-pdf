# PROLAB PDF

Prosty i funkcjonalny program do plików PDF, podobny do Adobe Readera, z możliwością edycji.

## Funkcje

**Kopiowanie tekstu:** narzędzie „Zaznacz tekst” jest domyślne. Przeciągnij myszką po tekście, a zaznaczenie podświetli się na niebiesko. Ctrl+C kopiuje, dwuklik zaznacza słowo, Ctrl+A zaznacza cały tekst, Shift+klik rozszerza zaznaczenie. Prawy przycisk na zaznaczeniu daje opcje: kopiuj, podświetl, podkreśl, przekreśl, edytuj. Przeciąganie poza tekstem przesuwa stronę.

| Obszar | Co potrafi |
|---|---|
| **Przeglądanie** | miniatury stron, powiększanie (Ctrl + kółko myszy), dopasowanie do szerokości lub całej strony, przeciąganie pliku na okno, ostatnio otwierane pliki, pliki z hasłem |
| **Wyszukiwanie** | Ctrl+F, Enter lub F3 przechodzi do następnego wyniku, Shift+F3 do poprzedniego; wyniki są podświetlone na stronach |
| **OCR (skany)** | rozpoznaje tekst po polsku i angielsku; po OCR skan da się przeszukiwać i kopiować z niego tekst, a wygląd się nie zmienia. Program sam wykrywa skan i proponuje OCR. Działa offline, nic nie trzeba doinstalowywać |
| **Edycja** | dodawanie tekstu (z polskimi znakami), edycja i zamiana istniejącego tekstu, trwałe wymazywanie obszaru, podświetlanie, podkreślanie, przekreślanie, notatki, rysowanie odręczne, ramki, wstawianie obrazu (np. podpisu lub pieczątki) |
| **Strony** | obracanie, usuwanie, wstawianie pustej strony, wstawianie stron z innego PDF lub ze zdjęcia, scalanie plików, wyodrębnianie stron do nowego pliku, przesuwanie stron |
| **Druk** | wszystkie strony, bieżąca strona albo zakres; strony poziome obracają się automatycznie |
| **Inne** | cofnij i ponów (Ctrl+Z / Ctrl+Y), eksport strony do PNG lub JPG, otwieranie obrazów i skanów JPG/PNG/TIFF jako PDF |
| **Skojarzenie** | instalator ustawia PROLAB PDF jako program do plików .pdf; można to też zrobić w menu Narzędzia |

Kliknięcie prawym przyciskiem na stronie otwiera menu: usuwanie adnotacji, obracanie i usuwanie stron, kopiowanie tekstu.
Narzędzie **Zaznacz** po zaznaczeniu obszaru pokazuje menu z opcjami: kopiuj tekst, kopiuj jako obraz, podświetl, edytuj, wymaż.

## Instalacja na Windows

### Sposób A: zbudowanie instalatora na swoim komputerze
1. Zainstaluj **Python 3.12** ze strony python.org i zaznacz opcję „Add python.exe to PATH”.
2. Zainstaluj **Inno Setup 6** ze strony https://jrsoftware.org/isdl.php. Jest potrzebny tylko do zbudowania instalatora.
3. Kliknij dwukrotnie `build_windows.bat`.
4. Gotowy instalator pojawi się tutaj: `dist\PROLAB_PDF_Setup_1.0.0.exe`.

W trakcie instalacji zostaw zaznaczoną opcję **„Otwieraj pliki PDF w PROLAB PDF”**.

> W Windows 10 i 11 system może jeszcze poprosić o potwierdzenie programu domyślnego. Wtedy kliknij prawym przyciskiem dowolny plik PDF, wybierz
> **Otwórz za pomocą → Wybierz inną aplikację → PROLAB PDF** i zaznacz **„Zawsze”**.

### Sposób B: GitHub
W projekcie jest plik `.github/workflows/build.yml`. Po wrzuceniu projektu na GitHub wejdź w zakładkę
**Actions → Build PROLAB PDF → Run workflow**. Gotowy instalator `.exe` pobierzesz z sekcji „Artifacts”.

### Sposób C: uruchomienie bez instalacji
Wymaga zainstalowanego Pythona. Kliknij dwukrotnie `uruchom.bat`.

## Linux
```bash
pip install -r requirements.txt
```
```bash
python3 prolab_pdf.py plik.pdf
```
Program ustawisz jako domyślny dla PDF w menu Narzędzia → Ustaw PROLAB PDF jako program do plików PDF.

## Pliki projektu
- `prolab_pdf.py`: cały program
- `tessdata/`: dane OCR dla języka polskiego i angielskiego
- `prolab_pdf.spec`: konfiguracja budowania pliku .exe (PyInstaller)
- `installer.iss`: instalator Windows z rejestracją plików .pdf (Inno Setup)
- `prolab_pdf_doc.ico`: ikona plików PDF skojarzonych z programem
- `build_windows.bat`: buduje program i instalator jednym kliknięciem

## Licencja
Program korzysta z biblioteki PyMuPDF/MuPDF na licencji AGPL-3.0. Do użytku wewnętrznego w firmie nie ma to znaczenia.
Jeśli program będzie sprzedawany lub rozpowszechniany, trzeba udostępnić jego kod źródłowy albo kupić licencję komercyjną od Artifex.
