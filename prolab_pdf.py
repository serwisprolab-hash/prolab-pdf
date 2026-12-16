# -*- coding: utf-8 -*-
"""
PROLAB PDF - prosty, funkcjonalny edytor i przeglądarka PDF.

Funkcje:
  * przeglądanie, powiększanie, miniatury stron
  * wyszukiwanie tekstu (Ctrl+F)
  * OCR skanów (rozpoznawanie tekstu - polski + angielski), dokument staje się przeszukiwalny
  * edycja: dodawanie tekstu, zamiana tekstu, wymazywanie obszaru, podświetlanie,
    podkreślanie, przekreślanie, notatki, rysowanie, prostokąty, wstawianie obrazów
  * strony: obracanie, usuwanie, wstawianie, przenoszenie, scalanie plików, wyodrębnianie
  * drukowanie
  * cofnij / ponów
  * skojarzenie plików .pdf z programem
"""
import os
import sys
import traceback

import pymupdf
from PySide6.QtCore import Qt, QRectF, QPointF, QThread, Signal, QTimer, QSettings, QSize, QSizeF
from PySide6.QtGui import (QAction, QActionGroup, QPalette, QBrush, QColor, QFont, QGuiApplication, QIcon, QImage,
                           QKeySequence, QPainter, QPainterPath, QPen, QPixmap, QTransform)
from PySide6.QtPrintSupport import QAbstractPrintDialog, QPrintDialog, QPrinter, QPrinterInfo
from PySide6.QtGui import QPageLayout, QPageSize
from PySide6.QtWidgets import (QApplication, QCheckBox, QColorDialog, QComboBox, QDialog,
                               QDialogButtonBox, QDoubleSpinBox, QFileDialog, QFormLayout, QFrame,
                               QGraphicsPathItem, QGraphicsPixmapItem, QGraphicsRectItem,
                               QGraphicsScene, QGraphicsView, QHBoxLayout, QLabel, QLineEdit,
                               QListWidget, QListWidgetItem, QMainWindow, QMenu, QMessageBox,
                               QPlainTextEdit, QProgressDialog, QPushButton, QRadioButton,
                               QSpinBox, QSplitter, QToolBar, QToolButton, QVBoxLayout, QWidget,
                               QAbstractItemView)

APP_NAME = "PROLAB PDF"
APP_VERSION = "1.2.0"
ORG_NAME = "PROLAB"
PROG_ID = "PROLAB.PDF"
ACCENT = "#d52027"
PAGE_GAP = 12.0
MAX_UNDO = 30


# --------------------------------------------------------------------------- pomocnicze

def resource_path(rel):
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, rel)


def find_font_file():
    """Czcionka TrueType z polskimi znakami (do wstawiania tekstu)."""
    cands = [resource_path(os.path.join("fonts", "DejaVuSans.ttf"))]
    windir = os.environ.get("WINDIR", r"C:\Windows")
    cands += [os.path.join(windir, "Fonts", "arial.ttf"),
              os.path.join(windir, "Fonts", "segoeui.ttf"),
              "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
              "/usr/share/fonts/dejavu/DejaVuSans.ttf",
              "/usr/share/fonts/TTF/DejaVuSans.ttf",
              "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
              "/System/Library/Fonts/Supplemental/Arial.ttf",
              "/Library/Fonts/Arial.ttf"]
    for c in cands:
        if c and os.path.isfile(c):
            return c
    return None


FONT_FILE = find_font_file()


def font_kwargs():
    if FONT_FILE:
        return {"fontname": "ProlabSans", "fontfile": FONT_FILE}
    return {"fontname": "helv"}


# --- czcionki systemowe (do edycji tekstu)
# rodzina: (pliki Windows [zwykła, pogrubiona, kursywa, pogr.+kursywa], zamienniki Linux)
FONT_FAMILIES = {
    "Arial": (["arial.ttf", "arialbd.ttf", "ariali.ttf", "arialbi.ttf"],
              ["LiberationSans-Regular.ttf", "LiberationSans-Bold.ttf",
               "LiberationSans-Italic.ttf", "LiberationSans-BoldItalic.ttf"]),
    "Times New Roman": (["times.ttf", "timesbd.ttf", "timesi.ttf", "timesbi.ttf"],
                        ["LiberationSerif-Regular.ttf", "LiberationSerif-Bold.ttf",
                         "LiberationSerif-Italic.ttf", "LiberationSerif-BoldItalic.ttf"]),
    "Calibri": (["calibri.ttf", "calibrib.ttf", "calibrii.ttf", "calibriz.ttf"],
                ["Carlito-Regular.ttf", "Carlito-Bold.ttf", "Carlito-Italic.ttf",
                 "Carlito-BoldItalic.ttf"]),
    "Cambria": (["cambria.ttc", "cambriab.ttf", "cambriai.ttf", "cambriaz.ttf"],
                ["Caladea-Regular.ttf", "Caladea-Bold.ttf", "Caladea-Italic.ttf",
                 "Caladea-BoldItalic.ttf"]),
    "Verdana": (["verdana.ttf", "verdanab.ttf", "verdanai.ttf", "verdanaz.ttf"],
                ["DejaVuSans.ttf", "DejaVuSans-Bold.ttf", "DejaVuSans-Oblique.ttf",
                 "DejaVuSans-BoldOblique.ttf"]),
    "Tahoma": (["tahoma.ttf", "tahomabd.ttf", "tahoma.ttf", "tahomabd.ttf"],
               ["DejaVuSans.ttf", "DejaVuSans-Bold.ttf", "DejaVuSans-Oblique.ttf",
                "DejaVuSans-BoldOblique.ttf"]),
    "Segoe UI": (["segoeui.ttf", "segoeuib.ttf", "segoeuii.ttf", "segoeuiz.ttf"],
                 ["DejaVuSans.ttf", "DejaVuSans-Bold.ttf", "DejaVuSans-Oblique.ttf",
                  "DejaVuSans-BoldOblique.ttf"]),
    "Georgia": (["georgia.ttf", "georgiab.ttf", "georgiai.ttf", "georgiaz.ttf"],
                ["DejaVuSerif.ttf", "DejaVuSerif-Bold.ttf", "DejaVuSerif-Italic.ttf",
                 "DejaVuSerif-BoldItalic.ttf"]),
    "DejaVu Sans": (["DejaVuSans.ttf", "DejaVuSans-Bold.ttf", "DejaVuSans-Oblique.ttf",
                     "DejaVuSans-BoldOblique.ttf"], []),
    "DejaVu Serif": (["DejaVuSerif.ttf", "DejaVuSerif-Bold.ttf", "DejaVuSerif-Italic.ttf",
                      "DejaVuSerif-BoldItalic.ttf"], []),
    "DejaVu Sans Mono": (["DejaVuSansMono.ttf", "DejaVuSansMono-Bold.ttf",
                          "DejaVuSansMono-Oblique.ttf", "DejaVuSansMono-BoldOblique.ttf"], []),
    "Courier New": (["cour.ttf", "courbd.ttf", "couri.ttf", "courbi.ttf"],
                    ["LiberationMono-Regular.ttf", "LiberationMono-Bold.ttf",
                     "LiberationMono-Italic.ttf", "LiberationMono-BoldItalic.ttf"]),
    "Consolas": (["consola.ttf", "consolab.ttf", "consolai.ttf", "consolaz.ttf"],
                 ["DejaVuSansMono.ttf", "DejaVuSansMono-Bold.ttf", "DejaVuSansMono-Oblique.ttf",
                  "DejaVuSansMono-BoldOblique.ttf"]),
}
_FONT_INDEX = None


def _font_index():
    """Mapa: nazwa pliku (małe litery) -> pełna ścieżka, dla czcionek systemowych."""
    global _FONT_INDEX
    if _FONT_INDEX is None:
        _FONT_INDEX = {}
        dirs = [os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts"),
                os.path.join(os.environ.get("LOCALAPPDATA", ""), "Microsoft", "Windows", "Fonts"),
                resource_path("fonts"), "/usr/share/fonts", "/usr/local/share/fonts",
                os.path.expanduser("~/.local/share/fonts"), "/Library/Fonts",
                "/System/Library/Fonts/Supplemental"]
        for d in dirs:
            if not d or not os.path.isdir(d):
                continue
            for root, _, files in os.walk(d):
                for f in files:
                    if f.lower().endswith((".ttf", ".ttc", ".otf")):
                        _FONT_INDEX.setdefault(f.lower(), os.path.join(root, f))
    return _FONT_INDEX


def font_file(family, bold=False, italic=False):
    idx = _font_index()
    win, alt = FONT_FAMILIES.get(family, FONT_FAMILIES["Arial"])
    k = (1 if bold else 0) + (2 if italic else 0)
    for names in (win, alt):
        for kk in (k, 1 if bold else 0, 0):
            pth = idx.get(names[kk].lower())
            if pth:
                return pth
    return FONT_FILE


def available_families():
    idx = _font_index()
    out = []
    for fam, (win, alt) in FONT_FAMILIES.items():
        if idx.get(win[0].lower()) or idx.get(alt[0].lower()):
            out.append(fam)
    return out or ["Arial"]


FONT_NAME_HINTS = [
    ("dejavusansmono", "DejaVu Sans Mono"), ("dejavuserif", "DejaVu Serif"),
    ("dejavusans", "DejaVu Sans"), ("dejavu", "DejaVu Sans"), ("verasans", "DejaVu Sans"),
    ("calibri", "Calibri"), ("carlito", "Calibri"), ("cambria", "Cambria"),
    ("caladea", "Cambria"), ("timesnewroman", "Times New Roman"), ("times", "Times New Roman"),
    ("liberationserif", "Times New Roman"), ("tinos", "Times New Roman"),
    ("georgia", "Georgia"), ("verdana", "Verdana"), ("tahoma", "Tahoma"),
    ("segoe", "Segoe UI"), ("couriernew", "Courier New"), ("courier", "Courier New"),
    ("liberationmono", "Courier New"), ("cousine", "Courier New"), ("consolas", "Consolas"),
    ("arial", "Arial"), ("helvetica", "Arial"), ("liberationsans", "Arial"),
    ("arimo", "Arial"), ("notoserif", "Times New Roman"), ("ptserif", "Times New Roman"),
    ("garamond", "Times New Roman"), ("notosans", "Arial"), ("opensans", "Arial"),
    ("roboto", "Arial"), ("sourcesans", "Arial"), ("ptsans", "Arial"), ("lato", "Arial")]


def family_from_name(pdf_font):
    """Rodzina na podstawie nazwy czcionki z PDF albo None."""
    n = (pdf_font or "").split("+")[-1].lower().replace(" ", "").replace("-", "").replace("_", "")
    for key, fam in FONT_NAME_HINTS:
        if key in n and fam in available_families():
            return fam
    return None


def guess_family(pdf_font, flags=0):
    fam = family_from_name(pdf_font)
    if fam:
        return fam
    n = (pdf_font or "").lower()
    if flags & 8 or "mono" in n:
        return "Courier New"
    if "sans" not in n and (flags & 4 or "serif" in n):
        return "Times New Roman"
    return "Arial"


_FONT_CACHE = {}


def width_error(family, bold, italic, size, chars):
    """Średni błąd szerokości liter oryginału względem danej czcionki (0 = idealnie)."""
    path = font_file(family, bold, italic)
    if not path:
        return 9e9
    f = _FONT_CACHE.get(path)
    if f is None:
        try:
            f = pymupdf.Font(fontfile=path)
        except Exception:
            f = False
        _FONT_CACHE[path] = f
    if not f:
        return 9e9
    err = tot = 0.0
    for c, r in chars:
        if c.isspace() or r.width <= 0 or not f.has_glyph(ord(c)):
            continue
        err += abs(f.text_length(c, fontsize=size) - r.width)
        tot += r.width
    return err / tot if tot else 9e9


def best_family(pdf_font, flags, bold, italic, size, chars):
    """Najlepsza rodzina: z nazwy, jeśli pasuje kształtem; inaczej najlepiej pasująca."""
    errs = {fam: width_error(fam, bold, italic, size, chars) for fam in available_families()}
    best = min(errs, key=errs.get)
    named = family_from_name(pdf_font)
    if named and errs.get(named, 9e9) <= errs[best] * 1.3 + 0.02:
        return named
    if errs[best] >= 9e9:
        return guess_family(pdf_font, flags)
    return best


def style_of(pdf_font, flags=0):
    n = (pdf_font or "").lower()
    bold = bool(flags & 16) or any(k in n for k in ("bold", "black", "heavy", "semibold", ",bd"))
    italic = bool(flags & 2) or "italic" in n or "oblique" in n
    return bold, italic


def find_tessdata():
    cands = [resource_path("tessdata"), os.environ.get("TESSDATA_PREFIX"),
             r"C:\Program Files\Tesseract-OCR\tessdata",
             "/usr/share/tesseract-ocr/5/tessdata", "/usr/share/tesseract-ocr/4.00/tessdata",
             "/usr/share/tessdata", "/usr/local/share/tessdata"]
    for c in cands:
        if c and os.path.isfile(os.path.join(c, "eng.traineddata")):
            return c
    return None


def pix_to_qimage(pix):
    if pix.n == 1:
        return QImage(pix.samples, pix.width, pix.height, pix.stride,
                      QImage.Format_Grayscale8).copy()
    fmt = QImage.Format_RGBA8888 if pix.alpha else QImage.Format_RGB888
    return QImage(pix.samples, pix.width, pix.height, pix.stride, fmt).copy()


def qcolor_to_rgb(c):
    return (c.redF(), c.greenF(), c.blueF())


def int_to_rgb(v):
    return (((v >> 16) & 255) / 255, ((v >> 8) & 255) / 255, (v & 255) / 255)


def make_icon(text, bg=ACCENT, fg="white", size=64):
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.setBrush(QColor(bg))
    p.setPen(Qt.NoPen)
    p.drawRoundedRect(QRectF(2, 2, size - 4, size - 4), size * 0.18, size * 0.18)
    f = QFont("Arial")
    f.setBold(True)
    f.setPixelSize(int(size * (0.52 if len(text) == 1 else 0.36)))
    p.setFont(f)
    p.setPen(QColor(fg))
    p.drawText(QRectF(0, 0, size, size), Qt.AlignCenter, text)
    p.end()
    return QIcon(pm)


def app_icon():
    ico = resource_path("prolab_pdf.ico")
    if os.path.isfile(ico):
        return QIcon(ico)
    return make_icon("P")


def words_in_rect(page, rect, frac=0.5):
    """Słowa (unrot) w większości leżące w prostokącie."""
    out = []
    for w in page.get_text("words", sort=True):
        wr = pymupdf.Rect(w[:4])
        inter = wr & rect
        if not inter.is_empty and inter.get_area() >= frac * max(wr.get_area(), 0.01):
            out.append(w)
    return out


def text_in_rect(page, rect):
    lines, key = [], None
    for w in words_in_rect(page, rect):
        k = (w[5], w[6])
        if k != key:
            lines.append([])
            key = k
        lines[-1].append(w[4])
    return "\n".join(" ".join(l) for l in lines)


def looks_scanned(doc):
    """True jeśli dokument wygląda na skan (obrazy bez warstwy tekstowej)."""
    n = min(len(doc), 5)
    if n == 0:
        return False
    no_text = 0
    for i in range(n):
        pg = doc[i]
        if len(pg.get_text("text").strip()) < 20 and pg.get_images():
            no_text += 1
    return no_text >= max(1, n // 2 + (n % 2))


# --------------------------------------------------------------------------- OCR

def ocr_document(data, language, tessdata, pages, only_empty, progress=None, cancelled=None):
    """Dodaje niewidoczną warstwę tekstu OCR do stron. Zwraca (bajty_pdf, liczba_stron)."""
    doc = pymupdf.open("pdf", data)
    font = pymupdf.Font(fontfile=FONT_FILE) if FONT_FILE else pymupdf.Font("helv")
    fk = font_kwargs()
    asc, desc = font.ascender, font.descender
    if asc - desc <= 0:
        asc, desc = 0.9, -0.2
    done = 0
    for k, i in enumerate(pages):
        if cancelled and cancelled():
            break
        if progress:
            progress(k, len(pages))
        page = doc[i]
        if only_empty and len(page.get_text("text").strip()) >= 20:
            continue
        tp = page.get_textpage_ocr(flags=0, language=language, dpi=300, full=True,
                                   tessdata=tessdata)
        words = page.get_text("words", textpage=tp)
        if not words:
            continue
        shape = page.new_shape()
        for w in words:
            x0, y0, x1, y1, txt = w[0], w[1], w[2], w[3], w[4]
            if not txt.strip() or x1 <= x0 or y1 <= y0:
                continue
            h = y1 - y0
            fs = h / (asc - desc)
            tl = font.text_length(txt, fontsize=fs)
            if tl <= 0:
                continue
            sx = (x1 - x0) / tl
            origin = pymupdf.Point(x0, y1 + desc * fs)
            try:
                shape.insert_text(origin, txt, fontsize=fs, render_mode=3,
                                  morph=(origin, pymupdf.Matrix(sx, 1)), **fk)
            except Exception:
                pass
        shape.commit()
        done += 1
    if progress:
        progress(len(pages), len(pages))
    try:
        doc.subset_fonts()
    except Exception:
        pass
    out = doc.tobytes(garbage=3, deflate=True)
    doc.close()
    return out, done


class OcrThread(QThread):
    progressed = Signal(int, int)
    finished_ok = Signal(bytes, int)
    failed = Signal(str)

    def __init__(self, data, language, tessdata, pages, only_empty):
        super().__init__()
        self.args = (data, language, tessdata, pages, only_empty)
        self._cancel = False

    def cancel(self):
        self._cancel = True

    def run(self):
        try:
            out, n = ocr_document(*self.args, progress=lambda a, b: self.progressed.emit(a, b),
                                  cancelled=lambda: self._cancel)
            self.finished_ok.emit(out, n)
        except Exception as e:
            self.failed.emit(f"{e}\n\n{traceback.format_exc()}")


# --------------------------------------------------------------------------- dialogi

class ColorButton(QPushButton):
    def __init__(self, color):
        super().__init__()
        self.color = QColor(color)
        self.setFixedWidth(60)
        self.clicked.connect(self.pick)
        self._paint()

    def _paint(self):
        self.setStyleSheet(f"background:{self.color.name()}; border:1px solid #888; min-height:20px")

    def pick(self):
        c = QColorDialog.getColor(self.color, self, "Wybierz kolor")
        if c.isValid():
            self.color = c
            self._paint()


class TextDialog(QDialog):
    """Okienko tekstu: treść + czcionka, rozmiar, styl, kolor."""

    def __init__(self, parent, title, text="", size=12.0, color="#000000", family="Arial",
                 bold=False, italic=False, original=None, show_fill=False, fill_default=False):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.resize(520, 340)
        lay = QVBoxLayout(self)
        if original:
            info = QLabel(f"Wykryto oryginalny styl: <b>{original}</b>. Tekst zostanie wstawiony "
                          "w tym samym miejscu i tym samym stylem – możesz go zmienić poniżej.")
            info.setWordWrap(True)
            lay.addWidget(info)
        self.edit = QPlainTextEdit(text)
        lay.addWidget(self.edit)
        form = QFormLayout()
        self.font = QComboBox()
        if original:
            self.font.addItem(f"Oryginalna czcionka z dokumentu", "__orig__")
        for fam in available_families():
            self.font.addItem(fam, fam)
        if not original:
            k = self.font.findData(family)
            self.font.setCurrentIndex(max(0, k))
        row = QHBoxLayout()
        row.addWidget(self.font, 1)
        self.bold = QCheckBox("Pogrubienie")
        self.bold.setChecked(bold)
        self.italic = QCheckBox("Kursywa")
        self.italic.setChecked(italic)
        row.addWidget(self.bold)
        row.addWidget(self.italic)
        form.addRow("Czcionka:", row)
        self.size = QDoubleSpinBox()
        self.size.setRange(3, 200)
        self.size.setDecimals(1)
        self.size.setValue(size)
        self.size.setSuffix(" pt")
        form.addRow("Rozmiar:", self.size)
        self.color = ColorButton(color)
        form.addRow("Kolor:", self.color)
        self.fill = QCheckBox("Zamaluj tło starego tekstu na biało (dla skanów)")
        self.fill.setChecked(fill_default)
        self.fill.setVisible(show_fill)
        form.addRow("", self.fill)
        lay.addLayout(form)
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bb.button(QDialogButtonBox.Ok).setText("OK")
        bb.button(QDialogButtonBox.Cancel).setText("Anuluj")
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)
        self.font.currentIndexChanged.connect(self._font_changed)
        self._font_changed()
        self.edit.setFocus()

    def _font_changed(self):
        orig = self.font.currentData() == "__orig__"
        self.bold.setEnabled(not orig)
        self.italic.setEnabled(not orig)


class OcrDialog(QDialog):
    def __init__(self, parent, has_current):
        super().__init__(parent)
        self.setWindowTitle("Rozpoznawanie tekstu (OCR)")
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel("OCR odczyta tekst ze skanu i doda go jako niewidoczną warstwę.\n"
                             "Wygląd dokumentu się nie zmieni, ale będzie można\n"
                             "wyszukiwać, zaznaczać i kopiować tekst."))
        form = QFormLayout()
        self.lang = QComboBox()
        self.lang.addItem("Polski + angielski", "pol+eng")
        self.lang.addItem("Polski", "pol")
        self.lang.addItem("Angielski", "eng")
        form.addRow("Język:", self.lang)
        lay.addLayout(form)
        self.all_pages = QRadioButton("Wszystkie strony")
        self.all_pages.setChecked(True)
        self.cur_page = QRadioButton("Tylko bieżąca strona")
        self.cur_page.setEnabled(has_current)
        lay.addWidget(self.all_pages)
        lay.addWidget(self.cur_page)
        self.only_empty = QCheckBox("Pomiń strony, które już zawierają tekst")
        self.only_empty.setChecked(True)
        lay.addWidget(self.only_empty)
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bb.button(QDialogButtonBox.Ok).setText("Rozpoznaj")
        bb.button(QDialogButtonBox.Cancel).setText("Anuluj")
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)


# --------------------------------------------------------------------------- widok stron

def parse_page_range(text, n):
    """'1-3, 5, 8-' -> [0,1,2,4,7,...]; ValueError przy błędzie."""
    out = []
    for part in text.replace(";", ",").split(","):
        part = part.strip().replace(" ", "")
        if not part:
            continue
        if "-" in part:
            a, b = part.split("-", 1)
            a = int(a) if a else 1
            b = int(b) if b else n
        else:
            a = b = int(part)
        if a < 1 or b > n or a > b:
            raise ValueError(part)
        out.extend(range(a - 1, b))
    if not out:
        raise ValueError(text)
    return out


def page_orientation(page):
    r = page.rect
    return QPageLayout.Landscape if r.width > r.height else QPageLayout.Portrait


def print_layout(page_w, page_h, area_w, area_h, rotate_auto, scaling):
    """Położenie strony na arkuszu: (obrót_90, QRectF w jednostkach obszaru, skala)."""
    rot = rotate_auto and (page_w > page_h) != (area_w > area_h) and abs(page_w - page_h) > 1
    pw, ph = (page_h, page_w) if rot else (page_w, page_h)
    fit = min(area_w / pw, area_h / ph)
    s = fit if scaling == "fit" else (1.0 if scaling == "actual" else min(fit, 1.0))
    w, h = pw * s, ph * s
    return rot, QRectF((area_w - w) / 2, (area_h - h) / 2, w, h)


class PrintPreview(QWidget):
    """Podgląd jednego arkusza: papier, obszar druku i strona."""

    def __init__(self):
        super().__init__()
        self.setMinimumSize(360, 420)
        self.paper = QSizeF(595, 842)
        self.area = QRectF(18, 18, 559, 806)
        self.img = None
        self.rot = False
        self.target = QRectF()

    def set_sheet(self, paper, area, img, rot, target):
        self.paper, self.area, self.img, self.rot, self.target = paper, area, img, rot, target
        self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        p.fillRect(self.rect(), QColor("#6b6f73"))
        m = 16
        sc = min((self.width() - 2 * m) / self.paper.width(), (self.height() - 2 * m) / self.paper.height())
        pw, ph = self.paper.width() * sc, self.paper.height() * sc
        ox, oy = (self.width() - pw) / 2, (self.height() - ph) / 2
        p.fillRect(QRectF(ox + 4, oy + 4, pw, ph), QColor(0, 0, 0, 70))
        p.fillRect(QRectF(ox, oy, pw, ph), Qt.white)
        ar = QRectF(ox + self.area.x() * sc, oy + self.area.y() * sc,
                    self.area.width() * sc, self.area.height() * sc)
        pen = QPen(QColor("#b0b0b0"), 1, Qt.DashLine)
        p.setPen(pen)
        p.drawRect(ar)
        if self.img is not None:
            t = QRectF(ar.x() + self.target.x() * sc, ar.y() + self.target.y() * sc,
                       self.target.width() * sc, self.target.height() * sc)
            img = self.img.transformed(QTransform().rotate(90)) if self.rot else self.img
            p.save()
            p.setClipRect(ar)
            p.drawImage(t, img)
            p.restore()
            p.setPen(QPen(QColor("#d0d0d0"), 1))
            p.drawRect(t)
        p.end()


class PrintDialog(QDialog):
    PAPERS = [("A4", QPageSize.A4), ("A3", QPageSize.A3), ("A5", QPageSize.A5),
              ("Letter", QPageSize.Letter), ("Legal", QPageSize.Legal)]
    PDF_TARGET = "__pdf__"

    def __init__(self, win, doc, current):
        super().__init__(win)
        self.win, self.doc, self.current = win, doc, current
        self.setWindowTitle("Drukuj")
        self.resize(900, 620)
        self.st = win.settings
        self.printer = QPrinter(QPrinter.HighResolution)
        self.thumb_cache = {}
        self.sheet = 0
        main = QHBoxLayout(self)
        left = QVBoxLayout()
        main.addLayout(left, 0)
        form = QFormLayout()
        left.addLayout(form)

        self.printer_box = QComboBox()
        names = QPrinterInfo.availablePrinterNames()
        default = QPrinterInfo.defaultPrinterName()
        for n in names:
            self.printer_box.addItem(n, n)
        self.printer_box.addItem("Zapisz do pliku PDF", self.PDF_TARGET)
        last = self.st.value("print_printer", default)
        k = self.printer_box.findData(last if last in names else default)
        self.printer_box.setCurrentIndex(k if k >= 0 else 0)
        sysb = QPushButton("Właściwości…")
        sysb.setToolTip("Systemowe okno drukarki (ustawienia sterownika)")
        sysb.clicked.connect(self.system_dialog)
        prow = QHBoxLayout()
        prow.addWidget(self.printer_box, 1)
        prow.addWidget(sysb)
        form.addRow("Drukarka:", prow)

        self.copies = QSpinBox()
        self.copies.setRange(1, 999)
        self.collate = QCheckBox("Sortuj kopie")
        self.collate.setChecked(True)
        crow = QHBoxLayout()
        crow.addWidget(self.copies)
        crow.addWidget(self.collate)
        crow.addStretch()
        form.addRow("Kopie:", crow)

        # strony
        self.r_all = QRadioButton(f"Wszystkie ({len(doc)})")
        self.r_cur = QRadioButton(f"Bieżąca strona ({current + 1})")
        self.r_rng = QRadioButton("Zakres:")
        self.rng = QLineEdit()
        self.rng.setPlaceholderText("np. 1-3, 5, 8-10")
        self.r_all.setChecked(True)
        self.subset = QComboBox()
        self.subset.addItems(["Wszystkie strony z zakresu", "Tylko nieparzyste", "Tylko parzyste"])
        self.reverse = QCheckBox("Odwrotna kolejność")
        pg = QVBoxLayout()
        pg.addWidget(self.r_all)
        pg.addWidget(self.r_cur)
        rr = QHBoxLayout()
        rr.addWidget(self.r_rng)
        rr.addWidget(self.rng, 1)
        pg.addLayout(rr)
        pg.addWidget(self.subset)
        pg.addWidget(self.reverse)
        form.addRow("Strony:", pg)

        self.duplex = QComboBox()
        self.duplex.addItem("Jednostronnie", "none")
        self.duplex.addItem("Dwustronnie – obracanie wzdłuż długiej krawędzi", "long")
        self.duplex.addItem("Dwustronnie – obracanie wzdłuż krótkiej krawędzi", "short")
        self.duplex.addItem("Dwustronnie ręcznie (drukarka bez dupleksu)", "manual")
        k = self.duplex.findData(self.st.value("print_duplex", "none"))
        self.duplex.setCurrentIndex(max(0, k))
        form.addRow("Druk:", self.duplex)
        self.duplex_info = QLabel("")
        self.duplex_info.setStyleSheet("color:#8a6d00")
        self.duplex_info.setWordWrap(True)
        form.addRow("", self.duplex_info)

        self.paper = QComboBox()
        for name, pid in self.PAPERS:
            self.paper.addItem(name, name)
        k = self.paper.findData(self.st.value("print_paper", "A4"))
        self.paper.setCurrentIndex(max(0, k))
        form.addRow("Papier:", self.paper)

        self.orient = QComboBox()
        self.orient.addItem("Automatyczna (wg stron)", "auto")
        self.orient.addItem("Pionowa", "portrait")
        self.orient.addItem("Pozioma", "landscape")
        form.addRow("Orientacja:", self.orient)

        self.scaling = QComboBox()
        self.scaling.addItem("Dopasuj do papieru", "fit")
        self.scaling.addItem("Rozmiar rzeczywisty (100%)", "actual")
        self.scaling.addItem("Zmniejsz tylko za duże strony", "shrink")
        k = self.scaling.findData(self.st.value("print_scaling", "fit"))
        self.scaling.setCurrentIndex(max(0, k))
        form.addRow("Skalowanie:", self.scaling)

        self.gray = QCheckBox("Drukuj w skali szarości (czarno-biało)")
        self.gray.setChecked(self.st.value("print_gray", "false") == "true")
        form.addRow("", self.gray)
        left.addStretch()
        self.err = QLabel("")
        self.err.setStyleSheet("color:#c62828")
        left.addWidget(self.err)
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        self.ok_btn = bb.button(QDialogButtonBox.Ok)
        self.ok_btn.setText("Drukuj")
        bb.button(QDialogButtonBox.Cancel).setText("Anuluj")
        bb.accepted.connect(self.accept_print)
        bb.rejected.connect(self.reject)
        left.addWidget(bb)

        # podgląd
        right = QVBoxLayout()
        main.addLayout(right, 1)
        self.preview = PrintPreview()
        right.addWidget(self.preview, 1)
        nav = QHBoxLayout()
        self.prev_b = QPushButton("◀")
        self.next_b = QPushButton("▶")
        self.prev_b.setFixedWidth(40)
        self.next_b.setFixedWidth(40)
        self.prev_b.clicked.connect(lambda: self.go_sheet(-1))
        self.next_b.clicked.connect(lambda: self.go_sheet(1))
        self.nav_lbl = QLabel("")
        self.nav_lbl.setAlignment(Qt.AlignCenter)
        nav.addWidget(self.prev_b)
        nav.addWidget(self.nav_lbl, 1)
        nav.addWidget(self.next_b)
        right.addLayout(nav)

        for w in (self.printer_box, self.duplex, self.paper, self.orient, self.scaling, self.subset):
            w.currentIndexChanged.connect(self.refresh)
        for w in (self.r_all, self.r_cur, self.r_rng, self.gray, self.reverse):
            w.toggled.connect(self.refresh)
        self.rng.textChanged.connect(lambda _: (self.r_rng.setChecked(True), self.refresh()))
        self.refresh()

    # --- ustawienia
    def pages(self):
        n = len(self.doc)
        if self.r_cur.isChecked():
            pages = [self.current]
        elif self.r_rng.isChecked():
            pages = parse_page_range(self.rng.text(), n)
        else:
            pages = list(range(n))
        sub = self.subset.currentIndex()
        if sub == 1:
            pages = [p for p in pages if p % 2 == 0]
        elif sub == 2:
            pages = [p for p in pages if p % 2 == 1]
        if self.reverse.isChecked():
            pages = pages[::-1]
        if not pages:
            raise ValueError("brak stron")
        return pages

    def apply_settings(self, pages):
        pr = self.printer
        target = self.printer_box.currentData()
        if target == self.PDF_TARGET:
            pr.setOutputFormat(QPrinter.PdfFormat)
        else:
            pr.setOutputFormat(QPrinter.NativeFormat)
            pr.setPrinterName(target)
        pid = dict(self.PAPERS)[self.paper.currentData()]
        pr.setPageSize(QPageSize(pid))
        o = self.orient.currentData()
        if o == "auto":
            r = self.doc[pages[0]].rect
            o = "landscape" if r.width > r.height else "portrait"
        pr.setPageOrientation(QPageLayout.Landscape if o == "landscape" else QPageLayout.Portrait)
        d = self.duplex.currentData()
        pr.setDuplex({"long": QPrinter.DuplexLongSide, "short": QPrinter.DuplexShortSide}.get(
            d, QPrinter.DuplexNone))
        pr.setColorMode(QPrinter.GrayScale if self.gray.isChecked() else QPrinter.Color)
        pr.setDocName(os.path.basename(self.win.path or "dokument.pdf"))
        info = ""
        if d in ("long", "short") and target != self.PDF_TARGET:
            try:
                modes = QPrinterInfo.printerInfo(target).supportedDuplexModes()
                if modes and all(m in (QPrinter.DuplexNone,) for m in modes):
                    info = ("Ta drukarka prawdopodobnie nie obsługuje druku dwustronnego – "
                            "wybierz „Dwustronnie ręcznie”.")
            except Exception:
                pass
        if d == "manual":
            info = ("Najpierw wydrukują się strony nieparzyste. Potem program poprosi o "
                    "odwrócenie kartek i włożenie ich ponownie do podajnika.")
        self.duplex_info.setText(info)
        self.duplex_info.setVisible(bool(info))

    def refresh(self, *_):
        try:
            pages = self.pages()
            self.err.setText("")
            self.ok_btn.setEnabled(True)
        except ValueError:
            self.err.setText("Nieprawidłowy zakres stron (np. 1-3, 5, 8-10).")
            self.ok_btn.setEnabled(False)
            return
        self.apply_settings(pages)
        self.sheets = pages
        self.sheet = min(self.sheet, len(pages) - 1)
        self.show_sheet()

    def go_sheet(self, d):
        self.sheet = max(0, min(self.sheet + d, len(self.sheets) - 1))
        self.show_sheet()

    def show_sheet(self):
        i = self.sheets[self.sheet]
        if self.orient.currentData() == "auto":
            self.printer.setPageOrientation(page_orientation(self.doc[i]))
        lay = self.printer.pageLayout()
        full = lay.fullRect(QPageLayout.Point)
        paint = lay.paintRect(QPageLayout.Point)
        gray = self.gray.isChecked()
        key = (i, gray)
        img = self.thumb_cache.get(key)
        if img is None:
            pg = self.doc[i]
            z = 700 / max(pg.rect.width, pg.rect.height)
            pix = pg.get_pixmap(matrix=pymupdf.Matrix(z, z), annots=True,
                                colorspace=pymupdf.csGRAY if gray else pymupdf.csRGB)
            img = pix_to_qimage(pix)
            self.thumb_cache[key] = img
        r = self.doc[i].rect
        rot, target = print_layout(r.width, r.height, paint.width(), paint.height(),
                                   self.orient.currentData() == "auto", self.scaling.currentData())
        self.preview.set_sheet(full.size(), paint, img, rot, target)
        side = " · " + ("poziomo" if lay.orientation() == QPageLayout.Landscape else "pionowo")
        if self.duplex.currentData() != "none":
            side = f" · {'przód' if self.sheet % 2 == 0 else 'tył'} kartki {self.sheet // 2 + 1}"
        self.nav_lbl.setText(f"Strona {self.sheet + 1} z {len(self.sheets)} "
                             f"(strona dokumentu {i + 1}){side}")
        self.prev_b.setEnabled(self.sheet > 0)
        self.next_b.setEnabled(self.sheet < len(self.sheets) - 1)

    def system_dialog(self):
        if self.printer_box.currentData() == self.PDF_TARGET:
            return
        dlg = QPrintDialog(self.printer, self)
        dlg.setWindowTitle("Właściwości drukarki")
        dlg.setOption(QAbstractPrintDialog.PrintPageRange, False)
        if dlg.exec() == QDialog.Accepted:
            k = self.printer_box.findData(self.printer.printerName())
            if k >= 0:
                self.printer_box.blockSignals(True)
                self.printer_box.setCurrentIndex(k)
                self.printer_box.blockSignals(False)
            self.show_sheet()

    def accept_print(self):
        try:
            pages = self.pages()
        except ValueError:
            return
        if self.printer_box.currentData() == self.PDF_TARGET:
            base = os.path.splitext(self.win.path or "dokument.pdf")[0]
            path, _ = QFileDialog.getSaveFileName(self, "Zapisz wydruk jako PDF",
                                                  base + "_wydruk.pdf", "Dokument PDF (*.pdf)")
            if not path:
                return
            self.printer.setOutputFileName(path)
        else:
            self.st.setValue("print_printer", self.printer_box.currentData())
        self.st.setValue("print_duplex", self.duplex.currentData())
        self.st.setValue("print_paper", self.paper.currentData())
        self.st.setValue("print_scaling", self.scaling.currentData())
        self.st.setValue("print_gray", "true" if self.gray.isChecked() else "false")
        self.result_pages = pages
        self.accept()


class PageSlot:
    __slots__ = ("rect", "bg", "item", "zoom")

    def __init__(self, rect, bg, item):
        self.rect, self.bg, self.item, self.zoom = rect, bg, item, None


RECT_TOOLS = ("select", "highlight", "whiteout", "image", "rect", "edittext")


class PdfView(QGraphicsView):
    pageChanged = Signal(int)
    zoomChanged = Signal(float)

    def __init__(self, win):
        super().__init__()
        self.win = win
        self.setScene(QGraphicsScene(self))
        self.setBackgroundBrush(QColor("#525659"))
        self.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        self.setTransformationAnchor(QGraphicsView.AnchorViewCenter)
        self.setResizeAnchor(QGraphicsView.AnchorViewCenter)
        self.setAcceptDrops(False)
        self.doc = None
        self.slots = []
        self.zoom = 1.0
        self.fit_mode = "width"
        self.tool = "hand"
        self.overlays = []
        self.temp = None
        self.drag_start = None
        self.drag_page = -1
        self.ink = []
        self._last_page = -1
        self.char_cache = {}
        self.sel = None          # (strona_a, poz_a, strona_b, poz_b)
        self.sel_anchor = None
        self.sel_items = []
        self.selecting = False
        self.pan_last = None
        self.viewport().setMouseTracking(True)
        self.render_timer = QTimer(self)
        self.render_timer.setSingleShot(True)
        self.render_timer.setInterval(25)
        self.render_timer.timeout.connect(self.render_visible)
        self.verticalScrollBar().valueChanged.connect(self._scrolled)
        self.horizontalScrollBar().valueChanged.connect(lambda _: self.render_timer.start())
        self.set_tool("textsel")

    # --- dokument
    def set_document(self, doc, keep_view=False):
        cur = self.current_page() if keep_view else 0
        vpos = self.verticalScrollBar().value() if keep_view else 0
        self.doc = doc
        self.scene().clear()
        self.slots = []
        self.overlays = []
        self.sel_items = []
        self.sel = None
        self.char_cache = {}
        self.temp = None
        if doc is None:
            return
        y = 0.0
        maxw = 1.0
        for page in doc:
            r = page.rect
            maxw = max(maxw, r.width)
            rect = QRectF(-r.width / 2, y, r.width, r.height)
            bg = self.scene().addRect(rect, QPen(QColor("#3a3a3a"), 0), QBrush(Qt.white))
            bg.setZValue(0)
            it = QGraphicsPixmapItem()
            it.setTransformationMode(Qt.SmoothTransformation)
            it.setPos(rect.topLeft())
            it.setZValue(1)
            self.scene().addItem(it)
            self.slots.append(PageSlot(rect, bg, it))
            y += r.height + PAGE_GAP
        self.scene().setSceneRect(QRectF(-maxw / 2 - 12, -12, maxw + 24, y + 12))
        if keep_view:
            self.apply_zoom(self.zoom)
            self.verticalScrollBar().setValue(vpos)
            if cur >= len(self.slots):
                self.go_to_page(len(self.slots) - 1)
        else:
            self.fit_width()
            self.go_to_page(0)
        self.render_timer.start()

    def invalidate(self, pages=None):
        for i, s in enumerate(self.slots):
            if pages is None or i in pages:
                s.zoom = None
                self.char_cache.pop(i, None)
        self.render_timer.start()

    def render_visible(self):
        if not self.doc or self.win.busy:
            return
        vis = self.mapToScene(self.viewport().rect()).boundingRect()
        m = vis.height()
        near = vis.adjusted(0, -m, 0, m)
        far = vis.adjusted(0, -4 * m, 0, 4 * m)
        z = min(self.zoom * self.devicePixelRatioF(), 8.0)
        for i, s in enumerate(self.slots):
            if s.rect.intersects(near):
                if s.zoom != z:
                    try:
                        pix = self.doc[i].get_pixmap(matrix=pymupdf.Matrix(z, z), annots=True)
                        s.item.setPixmap(QPixmap.fromImage(pix_to_qimage(pix)))
                        s.item.setScale(1.0 / z)
                        s.zoom = z
                    except Exception:
                        s.zoom = z
            elif s.zoom is not None and not s.rect.intersects(far):
                s.item.setPixmap(QPixmap())
                s.zoom = None

    # --- nawigacja i zoom
    def _scrolled(self, _=None):
        self.render_timer.start()
        p = self.current_page()
        if p != self._last_page:
            self._last_page = p
            self.pageChanged.emit(p)

    def current_page(self):
        if not self.slots:
            return -1
        c = self.mapToScene(self.viewport().rect().center())
        best, bd = 0, 1e18
        for i, s in enumerate(self.slots):
            if s.rect.top() <= c.y() <= s.rect.bottom() + PAGE_GAP:
                return i
            d = min(abs(c.y() - s.rect.top()), abs(c.y() - s.rect.bottom()))
            if d < bd:
                best, bd = i, d
        return best

    def go_to_page(self, i, rect=None):
        if not (0 <= i < len(self.slots)):
            return
        s = self.slots[i]
        if rect is not None:
            r = rect.translated(s.rect.left(), s.rect.top())
            self.centerOn(r.center())
        else:
            vh = self.viewport().height() / self.zoom
            self.centerOn(QPointF(self.mapToScene(self.viewport().rect().center()).x(),
                                  s.rect.top() - 10 + vh / 2))
        self._scrolled()

    def apply_zoom(self, z):
        z = max(0.1, min(z, 8.0))
        self.zoom = z
        self.setTransform(QTransform.fromScale(z, z))
        self.zoomChanged.emit(z)
        self.render_timer.start()

    def set_zoom(self, z):
        self.fit_mode = None
        self.apply_zoom(z)

    def fit_width(self):
        if not self.slots:
            return
        self.fit_mode = "width"
        w = max(s.rect.width() for s in self.slots)
        self.apply_zoom(min((self.viewport().width() - 4) / (w + 24), 2.0))

    def fit_page(self):
        if not self.slots:
            return
        self.fit_mode = "page"
        s = self.slots[max(0, self.current_page())]
        z = min((self.viewport().width() - 4) / (s.rect.width() + 24),
                (self.viewport().height() - 4) / (s.rect.height() + PAGE_GAP + 12))
        p = self.current_page()
        self.apply_zoom(z)
        self.go_to_page(p)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        if self.fit_mode == "width":
            self.fit_width()
        self.render_timer.start()

    def wheelEvent(self, e):
        if e.modifiers() & Qt.ControlModifier:
            self.setTransformationAnchor(QGraphicsView.AnchorUnderMouse)
            f = 1.15 if e.angleDelta().y() > 0 else 1 / 1.15
            self.set_zoom(self.zoom * f)
            self.setTransformationAnchor(QGraphicsView.AnchorViewCenter)
            e.accept()
        else:
            super().wheelEvent(e)

    # --- wyróżnienia wyszukiwania
    def clear_overlays(self):
        for it in self.overlays:
            self.scene().removeItem(it)
        self.overlays = []

    def show_hits(self, hits, current):
        self.clear_overlays()
        for k, (i, r) in enumerate(hits):
            s = self.slots[i]
            qr = QRectF(r.x0, r.y0, r.width, r.height).translated(s.rect.left(), s.rect.top())
            col = QColor(255, 120, 0, 130) if k == current else QColor(255, 225, 0, 100)
            it = self.scene().addRect(qr, QPen(Qt.NoPen), QBrush(col))
            it.setZValue(5)
            self.overlays.append(it)

    # --- narzędzia
    def set_tool(self, tool):
        self.tool = tool
        if tool == "hand":
            self.setDragMode(QGraphicsView.ScrollHandDrag)
            self.viewport().setCursor(Qt.OpenHandCursor)
        else:
            self.setDragMode(QGraphicsView.NoDrag)
            if tool == "textsel":
                self.viewport().setCursor(Qt.ArrowCursor)
            else:
                self.viewport().setCursor(Qt.IBeamCursor if tool in ("text",) else Qt.CrossCursor)
        if tool != "textsel":
            self.clear_selection()

    # --- zaznaczanie tekstu (jak w Adobe)
    def chars(self, i):
        """Znaki strony: lista (Rect w układzie wyświetlania, znak, id_linii) + prostokąty linii."""
        c = self.char_cache.get(i)
        if c is None:
            page = self.doc[i]
            m = page.rotation_matrix
            chars, lines, lid = [], {}, 0
            try:
                d = page.get_text("rawdict", sort=True)
            except Exception:
                d = {"blocks": []}
            for b in d["blocks"]:
                for ln in b.get("lines", []):
                    lc = [(pymupdf.Rect(ch["bbox"]) * m, ch["c"])
                          for sp in ln["spans"] for ch in sp["chars"]]
                    if not lc:
                        continue
                    lr = pymupdf.Rect(lc[0][0])
                    for r, _ in lc[1:]:
                        lr |= r
                    prev = lines.get(lid)
                    # ten sam wiersz podzielony na kawałki (częste po OCR) -> scal
                    if prev is not None:
                        pr = prev[0]
                        ov = min(pr.y1, lr.y1) - max(pr.y0, lr.y0)
                        if ov > 0.5 * min(pr.height, lr.height) and lr.x0 >= pr.x1 - 2:
                            if not chars[-1][1].isspace():
                                chars.append((pymupdf.Rect(pr.x1, pr.y0, lr.x0, pr.y1), " ", lid))
                            for r, c in lc:
                                chars.append((r, c, lid))
                            lines[lid] = (pr | lr, prev[1], len(chars))
                            continue
                    lid += 1
                    start = len(chars)
                    for r, c in lc:
                        chars.append((r, c, lid))
                    lines[lid] = (lr, start, len(chars))
            c = (chars, lines)
            self.char_cache[i] = c
        return c

    def caret_at(self, i, pt):
        """Zwraca (pozycja_kursora, odległość_od_tekstu) dla punktu na stronie i."""
        chars, lines = self.chars(i)
        if not lines:
            return None, 1e9
        best, bd = None, 1e18
        for lid, (lr, a, b) in lines.items():
            dy = 0 if lr.y0 - 1 <= pt.y <= lr.y1 + 1 else min(abs(pt.y - lr.y0), abs(pt.y - lr.y1))
            dx = 0 if lr.x0 <= pt.x <= lr.x1 else min(abs(pt.x - lr.x0), abs(pt.x - lr.x1))
            dd = dy * 4 + dx
            if dd < bd:
                best, bd = (lr, a, b), dd
        lr, a, b = best
        for k in range(a, b):
            r = chars[k][0]
            if pt.x < (r.x0 + r.x1) / 2:
                return k, bd
        return b, bd

    def over_text(self, i, pt):
        _, d = self.caret_at(i, pt)
        return d <= 2

    def clear_selection(self):
        for it in self.sel_items:
            self.scene().removeItem(it)
        self.sel_items = []
        self.sel = None

    def iter_selection(self):
        """Generator (strona, [indeksy znaków]) dla bieżącego zaznaczenia."""
        if not self.sel:
            return
        pa, ia, pb, ib = self.sel
        if (pa, ia) > (pb, ib):
            pa, ia, pb, ib = pb, ib, pa, ia
        for p in range(pa, pb + 1):
            chars, _ = self.chars(p)
            a = ia if p == pa else 0
            b = ib if p == pb else len(chars)
            if b > a:
                yield p, range(a, b)

    def selection_line_rects(self):
        """{strona: [Rect wyświetlania dla każdej linii]}"""
        out = {}
        for p, idx in self.iter_selection():
            chars, _ = self.chars(p)
            cur, lid = None, None
            rects = []
            for k in idx:
                r, c, l = chars[k]
                if l != lid:
                    if cur is not None:
                        rects.append(cur)
                    cur, lid = pymupdf.Rect(r), l
                else:
                    cur |= r
            if cur is not None:
                rects.append(cur)
            out[p] = [r for r in rects if not r.is_empty]
        return out

    def selected_text(self):
        parts = []
        for p, idx in self.iter_selection():
            chars, _ = self.chars(p)
            lid, line = None, []
            lines = []
            for k in idx:
                r, c, l = chars[k]
                if l != lid and lid is not None:
                    lines.append("".join(line).rstrip())
                    line = []
                lid = l
                line.append(c)
            if line:
                lines.append("".join(line).rstrip())
            parts.append("\n".join(lines))
        return "\n".join(parts)

    def draw_selection(self):
        for it in self.sel_items:
            self.scene().removeItem(it)
        self.sel_items = []
        for p, rects in self.selection_line_rects().items():
            s = self.slots[p]
            for r in rects:
                qr = QRectF(r.x0, r.y0, r.width, r.height).translated(s.rect.left(), s.rect.top())
                it = self.scene().addRect(qr, QPen(Qt.NoPen), QBrush(QColor(0, 120, 215, 85)))
                it.setZValue(6)
                self.sel_items.append(it)

    def select_all(self):
        if not self.doc:
            return
        last = len(self.doc) - 1
        self.sel = (0, 0, last, len(self.chars(last)[0]))
        self.draw_selection()

    def point_in_selection(self, sp):
        return any(it.rect().contains(sp) for it in self.sel_items)

    def page_at(self, sp):
        for i, s in enumerate(self.slots):
            if s.rect.contains(sp):
                return i
        return -1

    def local(self, i, sp):
        s = self.slots[i]
        return pymupdf.Point(sp.x() - s.rect.left(), sp.y() - s.rect.top())

    def mousePressEvent(self, e):
        if self.tool == "hand" or not self.doc or e.button() != Qt.LeftButton:
            return super().mousePressEvent(e)
        sp = self.mapToScene(e.position().toPoint())
        i = self.page_at(sp)
        if self.tool == "textsel":
            pt = self.local(i, sp) if i >= 0 else None
            if i >= 0 and (e.modifiers() & Qt.ShiftModifier) and self.sel:
                pos, _ = self.caret_at(i, pt)
                self.sel = (self.sel[0], self.sel[1], i, pos)
                self.selecting = True
                self.draw_selection()
                return
            self.clear_selection()
            if i >= 0 and self.caret_at(i, pt)[1] <= 12:
                pos, _ = self.caret_at(i, pt)
                self.sel_anchor = (i, pos)
                self.sel = (i, pos, i, pos)
                self.selecting = True
            else:
                self.pan_last = e.position()
                self.viewport().setCursor(Qt.ClosedHandCursor)
            return
        if i < 0:
            return
        if self.tool == "text":
            self.win.add_text_at(i, self.local(i, sp))
            return
        if self.tool == "note":
            self.win.add_note_at(i, self.local(i, sp))
            return
        self.drag_page = i
        self.drag_start = sp
        if self.tool == "draw":
            self.ink = [sp]
            path = QPainterPath()
            path.moveTo(sp)
            self.temp = QGraphicsPathItem(path)
            pen = QPen(self.win.pen_color, self.win.pen_width)
            pen.setCapStyle(Qt.RoundCap)
            pen.setJoinStyle(Qt.RoundJoin)
            self.temp.setPen(pen)
        else:
            self.temp = QGraphicsRectItem(QRectF(sp, sp))
            pen = QPen(QColor(0, 110, 230), 0, Qt.DashLine)
            pen.setCosmetic(True)
            self.temp.setPen(pen)
            self.temp.setBrush(QColor(0, 110, 230, 40))
        self.temp.setZValue(10)
        self.scene().addItem(self.temp)

    def _clamp(self, sp):
        r = self.slots[self.drag_page].rect
        return QPointF(min(max(sp.x(), r.left()), r.right()), min(max(sp.y(), r.top()), r.bottom()))

    def mouseMoveEvent(self, e):
        if self.tool == "textsel" and self.doc:
            if self.pan_last is not None:
                d = e.position() - self.pan_last
                self.pan_last = e.position()
                self.horizontalScrollBar().setValue(self.horizontalScrollBar().value() - int(d.x()))
                self.verticalScrollBar().setValue(self.verticalScrollBar().value() - int(d.y()))
                return
            sp = self.mapToScene(e.position().toPoint())
            i = self.page_at(sp)
            if self.selecting and self.sel_anchor:
                if i < 0:
                    # poza stroną - najbliższa strona w pionie
                    i = min(range(len(self.slots)), key=lambda k: min(
                        abs(sp.y() - self.slots[k].rect.top()), abs(sp.y() - self.slots[k].rect.bottom())))
                pos, _ = self.caret_at(i, self.local(i, sp))
                if pos is not None:
                    self.sel = (self.sel_anchor[0], self.sel_anchor[1], i, pos)
                    self.draw_selection()
                # autoprzewijanie przy krawędzi
                y = e.position().y()
                vb = self.verticalScrollBar()
                if y < 10:
                    vb.setValue(vb.value() - 20)
                elif y > self.viewport().height() - 10:
                    vb.setValue(vb.value() + 20)
                return
            on_text = i >= 0 and self.over_text(i, self.local(i, sp))
            self.viewport().setCursor(Qt.IBeamCursor if on_text else Qt.ArrowCursor)
            return
        if self.temp is None or self.drag_start is None:
            return super().mouseMoveEvent(e)
        if not (e.buttons() & Qt.LeftButton):
            return
        vpos = e.position()
        if not self.viewport().rect().adjusted(-200, -200, 200, 200).contains(vpos.toPoint()):
            return      # błędne zdarzenie spoza okna
        sp = self._clamp(self.mapToScene(vpos.toPoint()))
        if self.tool == "draw":
            if self.ink:
                last = self.ink[-1]
                jump = ((sp.x() - last.x()) ** 2 + (sp.y() - last.y()) ** 2) ** 0.5
                if jump * self.zoom > 250:
                    return  # nienaturalny skok wskaźnika – pomijamy punkt
                if jump * self.zoom < 1:
                    return
            self.ink.append(sp)
            path = self.temp.path()
            path.lineTo(sp)
            self.temp.setPath(path)
        else:
            self.temp.setRect(QRectF(self.drag_start, sp).normalized())

    def mouseReleaseEvent(self, e):
        if self.tool == "textsel":
            if self.pan_last is not None:
                self.pan_last = None
                self.viewport().setCursor(Qt.ArrowCursor)
            if self.selecting:
                self.selecting = False
                if self.sel and (self.sel[0], self.sel[1]) == (self.sel[2], self.sel[3]):
                    self.clear_selection()
                else:
                    self.win.selection_changed()
            return
        if self.temp is None or self.drag_start is None:
            return super().mouseReleaseEvent(e)
        i = self.drag_page
        sp = self._clamp(self.mapToScene(e.position().toPoint()))
        temp, self.temp, self.drag_start = self.temp, None, None
        try:
            if self.tool == "draw":
                pts = [self.local(i, p) for p in self.ink]
                if len(pts) > 1:
                    self.win.add_ink(i, pts)
            else:
                qr = QRectF(temp.rect())
                if qr.width() < 3 or qr.height() < 3:
                    return
                a = self.local(i, qr.topLeft())
                b = self.local(i, qr.bottomRight())
                self.win.rect_selected(self.tool, i, pymupdf.Rect(a, b),
                                       e.globalPosition().toPoint())
        finally:
            self.scene().removeItem(temp)

    def mouseDoubleClickEvent(self, e):
        if self.tool != "textsel" or not self.doc or e.button() != Qt.LeftButton:
            return super().mouseDoubleClickEvent(e)
        sp = self.mapToScene(e.position().toPoint())
        i = self.page_at(sp)
        if i < 0:
            return
        pos, d = self.caret_at(i, self.local(i, sp))
        if pos is None or d > 4:
            return
        chars, lines = self.chars(i)
        k = min(pos, len(chars) - 1)
        lid = chars[k][2]
        _, la, lb = lines[lid]
        a = k
        while a > la and not chars[a - 1][1].isspace():
            a -= 1
        b = k
        while b < lb and not chars[b][1].isspace():
            b += 1
        if b == a:
            b = min(a + 1, lb)
        self.sel = (i, a, i, b)
        self.draw_selection()
        self.win.selection_changed()

    def contextMenuEvent(self, e):
        if not self.doc:
            return
        sp = self.mapToScene(e.pos())
        if self.sel_items and self.point_in_selection(sp):
            self.win.text_selection_menu(e.globalPos())
            return
        i = self.page_at(sp)
        if i >= 0:
            self.win.page_context_menu(i, self.local(i, sp), e.globalPos())


# --------------------------------------------------------------------------- okno główne

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.settings = QSettings(ORG_NAME, APP_NAME)
        self.doc = None
        self.path = None
        self.dirty = False
        self.busy = False
        self.undo_stack = []
        self.redo_stack = []
        self.hits = []
        self.hit_index = -1
        self.hits_query = None
        self.thumb_queue = []

        self.pen_color = QColor(self.settings.value("pen_color", "#d52027"))
        self.pen_width = float(self.settings.value("pen_width", 2.0))
        self.setWindowIcon(app_icon())
        self.resize(1250, 850)
        self.setAcceptDrops(True)

        self.view = PdfView(self)
        self.view.pageChanged.connect(self.on_page_changed)
        self.view.zoomChanged.connect(self.on_zoom_changed)

        self.thumbs = QListWidget()
        self.thumbs.setViewMode(QListWidget.IconMode)
        self.thumbs.setFlow(QListWidget.TopToBottom)
        self.thumbs.setWrapping(False)
        self.thumbs.setMovement(QListWidget.Static)
        self.thumbs.setResizeMode(QListWidget.Adjust)
        self.thumbs.setIconSize(QSize(120, 160))
        self.thumbs.setSpacing(6)
        self.thumbs.setUniformItemSizes(True)
        self.thumbs.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.thumbs.setMinimumWidth(170)
        self.thumbs.itemClicked.connect(lambda it: self.view.go_to_page(self.thumbs.row(it)))
        self.thumbs.setContextMenuPolicy(Qt.CustomContextMenu)
        self.thumbs.customContextMenuRequested.connect(self.thumbs_menu)
        self.thumb_timer = QTimer(self)
        self.thumb_timer.setInterval(10)
        self.thumb_timer.timeout.connect(self._thumb_step)

        # pasek z informacją o skanie
        self.banner = QFrame()
        self.banner.setStyleSheet("QFrame{background:#fff3cd;border-bottom:1px solid #e0c97a}")
        bl = QHBoxLayout(self.banner)
        bl.setContentsMargins(10, 4, 10, 4)
        bl.addWidget(QLabel("Ten dokument wygląda na skan – tekstu nie można jeszcze "
                            "wyszukiwać ani kopiować."))
        bl.addStretch()
        bb = QPushButton("Rozpoznaj tekst (OCR)")
        bb.clicked.connect(self.run_ocr)
        bl.addWidget(bb)
        close_b = QToolButton()
        close_b.setText("✕")
        close_b.clicked.connect(self.banner.hide)
        bl.addWidget(close_b)
        self.banner.hide()

        right = QWidget()
        rl = QVBoxLayout(right)
        rl.setContentsMargins(0, 0, 0, 0)
        rl.setSpacing(0)
        rl.addWidget(self.banner)
        rl.addWidget(self.view)

        split = QSplitter()
        split.addWidget(self.thumbs)
        split.addWidget(right)
        split.setStretchFactor(1, 1)
        split.setSizes([190, 1000])
        self.setCentralWidget(split)

        self._build_actions()
        self._build_menus()
        self._build_toolbars()
        self.status_page = QLabel()
        self.status_zoom = QLabel()
        self.statusBar().addPermanentWidget(self.status_page)
        self.statusBar().addPermanentWidget(self.status_zoom)
        self.update_ui()

    # ------------------------------------------------------------------ akcje
    def act(self, text, slot, shortcut=None, icon=None, tip=None, checkable=False):
        a = QAction(text, self)
        if icon is not None:
            a.setIcon(icon)
        if shortcut:
            a.setShortcut(QKeySequence(shortcut))
        if tip:
            a.setToolTip(tip)
            a.setStatusTip(tip)
        a.setCheckable(checkable)
        if slot:
            a.triggered.connect(slot)
        return a

    def _build_actions(self):
        st = self.style()
        from PySide6.QtWidgets import QStyle
        self.a_open = self.act("&Otwórz…", self.open_dialog, QKeySequence.Open,
                               st.standardIcon(QStyle.SP_DialogOpenButton), "Otwórz plik PDF")
        self.a_save = self.act("&Zapisz", self.save, QKeySequence.Save,
                               st.standardIcon(QStyle.SP_DialogSaveButton), "Zapisz")
        self.a_save_as = self.act("Zapisz &jako…", self.save_as, QKeySequence("Ctrl+Shift+S"))
        self.a_print = self.act("&Drukuj…", self.print_doc, QKeySequence.Print,
                                make_icon("🖶", "#455a64"), "Drukuj")
        self.a_close = self.act("Zamknij dokument", self.close_doc, QKeySequence("Ctrl+W"))
        self.a_export_img = self.act("Eksportuj stronę jako obraz…", self.export_page_image)
        self.a_props = self.act("Właściwości dokumentu…", self.show_properties)
        self.a_quit = self.act("Zakończ", self.close, QKeySequence("Ctrl+Q"))

        self.a_undo = self.act("Cofnij", self.undo, QKeySequence.Undo,
                               make_icon("↶", "#546e7a"), "Cofnij (Ctrl+Z)")
        self.a_redo = self.act("Ponów", self.redo, QKeySequence("Ctrl+Y"),
                               make_icon("↷", "#546e7a"), "Ponów (Ctrl+Y)")
        self.a_find = self.act("Znajdź…", self.focus_search, QKeySequence.Find)
        self.a_find_next = self.act("Znajdź następny", lambda: self.find_step(1), QKeySequence("F3"))
        self.a_find_prev = self.act("Znajdź poprzedni", lambda: self.find_step(-1),
                                    QKeySequence("Shift+F3"))
        self.a_copy_all = self.act("Kopiuj cały tekst strony", self.copy_page_text)
        self.a_copy = self.act("Kopiuj zaznaczony tekst", self.copy_selection, QKeySequence.Copy)
        self.a_select_all = self.act("Zaznacz cały tekst", self.select_all_text, QKeySequence.SelectAll)

        self.a_zoom_in = self.act("Powiększ", lambda: self.view.set_zoom(self.view.zoom * 1.2),
                                  QKeySequence.ZoomIn, make_icon("+", "#37474f"), "Powiększ")
        self.a_zoom_out = self.act("Pomniejsz", lambda: self.view.set_zoom(self.view.zoom / 1.2),
                                   QKeySequence.ZoomOut, make_icon("−", "#37474f"), "Pomniejsz")
        self.a_fit_w = self.act("Dopasuj do szerokości", self.view.fit_width, QKeySequence("Ctrl+2"),
                                make_icon("↔", "#37474f"), "Dopasuj do szerokości")
        self.a_fit_p = self.act("Cała strona", self.view.fit_page, QKeySequence("Ctrl+1"),
                                make_icon("▢", "#37474f"), "Cała strona")
        self.a_100 = self.act("Rozmiar rzeczywisty (100%)", lambda: self.view.set_zoom(1.0),
                              QKeySequence("Ctrl+0"))
        self.a_thumbs = self.act("Panel miniatur", lambda on: self.thumbs.setVisible(on),
                                 QKeySequence("F4"), checkable=True)
        self.a_thumbs.setChecked(True)

        self.a_rot_r = self.act("Obróć stronę w prawo", lambda: self.rotate_pages(90),
                                QKeySequence("Ctrl+R"), make_icon("⟳", "#5d4037"), "Obróć w prawo")
        self.a_rot_l = self.act("Obróć stronę w lewo", lambda: self.rotate_pages(-90),
                                QKeySequence("Ctrl+L"), make_icon("⟲", "#5d4037"), "Obróć w lewo")
        self.a_del_page = self.act("Usuń stronę/strony", self.delete_pages, None,
                                   make_icon("✕", "#5d4037"), "Usuń zaznaczone strony")
        self.a_blank = self.act("Wstaw pustą stronę", self.insert_blank)
        self.a_insert_file = self.act("Wstaw strony z pliku…", self.insert_from_file)
        self.a_merge = self.act("Dołącz pliki na końcu (scal)…", self.merge_files)
        self.a_extract = self.act("Wyodrębnij zaznaczone strony do pliku…", self.extract_pages)
        self.a_move_up = self.act("Przesuń stronę w górę", lambda: self.move_page(-1))
        self.a_move_down = self.act("Przesuń stronę w dół", lambda: self.move_page(1))

        self.a_ocr = self.act("Rozpoznaj tekst (OCR)…", self.run_ocr, QKeySequence("Ctrl+Shift+O"),
                              make_icon("OCR", "#2e7d32"), "Rozpoznaj tekst ze skanu (OCR)")
        self.a_assoc = self.act("Ustaw PROLAB PDF jako program do plików PDF…",
                                self.register_association)
        self.a_about = self.act("O programie", self.about)

        # narzędzia
        self.tool_group = QActionGroup(self)
        self.tool_actions = {}
        tools = [("textsel", "Zaznacz tekst", "I", "#0b62c4",
                  "Zaznaczanie tekstu myszką – Ctrl+C kopiuje (V)", "V"),
                 ("hand", "Przewijanie", "✋", "#1565c0", "Przesuwanie widoku (H)", "H"),
                 ("select", "Zaznacz obszar", "⬚", "#1565c0",
                  "Zaznacz obszar: kopiuj, podświetl, edytuj, wymaż (S)", "S"),
                 ("highlight", "Podświetl", "H", "#f9a825", "Podświetl tekst", None),
                 ("text", "Dodaj tekst", "T", "#6a1b9a", "Kliknij, aby dodać tekst", "T"),
                 ("edittext", "Edytuj tekst", "Ť", "#6a1b9a",
                  "Zaznacz istniejący tekst, aby go zmienić", "E"),
                 ("whiteout", "Wymaż", "⌫", "#424242",
                  "Zaznacz obszar do trwałego usunięcia (na biało)", None),
                 ("note", "Notatka", "✎", "#ef6c00", "Kliknij, aby dodać notatkę", None),
                 ("draw", "Rysuj", "〰", "#c62828", "Rysowanie odręczne", None),
                 ("rect", "Ramka", "□", "#c62828", "Narysuj ramkę", None),
                 ("image", "Obraz", "🖼", "#00838f",
                  "Zaznacz obszar, w który wstawić obraz/podpis", None)]
        for key, name, sym, col, tip, sc in tools:
            a = self.act(name, None, sc, make_icon(sym, col), tip, checkable=True)
            a.triggered.connect(lambda _=False, k=key: self.set_tool(k))
            self.tool_group.addAction(a)
            self.tool_actions[key] = a
        self.tool_actions["textsel"].setChecked(True)

        self.doc_actions = [self.a_save, self.a_save_as, self.a_print, self.a_close,
                            self.a_export_img, self.a_props, self.a_find, self.a_find_next,
                            self.a_find_prev, self.a_copy_all, self.a_copy, self.a_select_all, self.a_zoom_in, self.a_zoom_out,
                            self.a_fit_w, self.a_fit_p, self.a_100, self.a_rot_r, self.a_rot_l,
                            self.a_del_page, self.a_blank, self.a_insert_file, self.a_merge,
                            self.a_extract, self.a_move_up, self.a_move_down, self.a_ocr]
        self.doc_actions += list(self.tool_actions.values())

    def _build_menus(self):
        mb = self.menuBar()
        m = mb.addMenu("&Plik")
        m.addAction(self.a_open)
        self.recent_menu = m.addMenu("Ostatnio otwierane")
        self.recent_menu.aboutToShow.connect(self.fill_recent)
        m.addAction(self.a_save)
        m.addAction(self.a_save_as)
        m.addSeparator()
        m.addAction(self.a_print)
        m.addAction(self.a_export_img)
        m.addAction(self.a_props)
        m.addSeparator()
        m.addAction(self.a_close)
        m.addAction(self.a_quit)

        m = mb.addMenu("&Edycja")
        m.addAction(self.a_undo)
        m.addAction(self.a_redo)
        m.addSeparator()
        m.addAction(self.a_find)
        m.addAction(self.a_find_next)
        m.addAction(self.a_find_prev)
        m.addSeparator()
        m.addAction(self.a_copy)
        m.addAction(self.a_select_all)
        m.addAction(self.a_copy_all)
        m.addSeparator()
        for a in self.tool_actions.values():
            m.addAction(a)

        m = mb.addMenu("&Widok")
        for a in (self.a_zoom_in, self.a_zoom_out, self.a_fit_w, self.a_fit_p, self.a_100):
            m.addAction(a)
        m.addSeparator()
        m.addAction(self.a_thumbs)

        m = mb.addMenu("&Strony")
        for a in (self.a_rot_r, self.a_rot_l, self.a_del_page, None, self.a_blank,
                  self.a_insert_file, self.a_merge, self.a_extract, None, self.a_move_up,
                  self.a_move_down):
            m.addSeparator() if a is None else m.addAction(a)

        m = mb.addMenu("&Narzędzia")
        m.addAction(self.a_ocr)
        m.addSeparator()
        m.addAction(self.a_assoc)

        m = mb.addMenu("Pomo&c")
        m.addAction(self.a_about)

    def _build_toolbars(self):
        tb = QToolBar("Główny")
        tb.setIconSize(QSize(22, 22))
        tb.setMovable(False)
        self.addToolBar(tb)
        tb.addAction(self.a_open)
        tb.addAction(self.a_save)
        tb.addAction(self.a_print)
        tb.addSeparator()
        tb.addAction(self.a_undo)
        tb.addAction(self.a_redo)
        tb.addSeparator()
        tb.addAction(self.a_zoom_out)
        self.zoom_box = QComboBox()
        self.zoom_box.setEditable(True)
        self.zoom_box.setFixedWidth(80)
        self.zoom_box.addItems(["50%", "75%", "100%", "125%", "150%", "200%", "300%", "400%"])
        self.zoom_box.lineEdit().returnPressed.connect(self._zoom_box_entered)
        self.zoom_box.activated.connect(lambda _: self._zoom_box_entered())
        tb.addWidget(self.zoom_box)
        tb.addAction(self.a_zoom_in)
        tb.addAction(self.a_fit_w)
        tb.addAction(self.a_fit_p)
        tb.addSeparator()
        tb.addWidget(QLabel(" Strona "))
        self.page_spin = QSpinBox()
        self.page_spin.setMinimum(1)
        self.page_spin.setKeyboardTracking(False)
        self.page_spin.valueChanged.connect(lambda v: self.view.go_to_page(v - 1))
        tb.addWidget(self.page_spin)
        self.page_count_lbl = QLabel(" / 0 ")
        tb.addWidget(self.page_count_lbl)
        tb.addSeparator()
        tb.addAction(self.a_rot_l)
        tb.addAction(self.a_rot_r)
        tb.addSeparator()
        tb.addAction(self.a_ocr)
        tb.addSeparator()
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("Szukaj w dokumencie…  (Enter)")
        self.search_edit.setClearButtonEnabled(True)
        self.search_edit.setFixedWidth(230)
        self.search_edit.returnPressed.connect(self.search_enter)
        self.search_edit.textChanged.connect(lambda _: self._clear_search_if_empty())
        tb.addWidget(self.search_edit)
        prev_b = QToolButton()
        prev_b.setText("▲")
        prev_b.setToolTip("Poprzedni wynik (Shift+F3)")
        prev_b.clicked.connect(lambda: self.find_step(-1))
        next_b = QToolButton()
        next_b.setText("▼")
        next_b.setToolTip("Następny wynik (F3)")
        next_b.clicked.connect(lambda: self.find_step(1))
        tb.addWidget(prev_b)
        tb.addWidget(next_b)
        self.search_lbl = QLabel("")
        self.search_lbl.setMinimumWidth(70)
        tb.addWidget(self.search_lbl)

        tb2 = QToolBar("Narzędzia edycji")
        tb2.setIconSize(QSize(20, 20))
        tb2.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
        tb2.setMovable(False)
        self.addToolBarBreak()
        self.addToolBar(tb2)
        for a in self.tool_actions.values():
            tb2.addAction(a)
        tb2.addSeparator()
        tb2.addSeparator()
        self.pen_btn = QToolButton()
        self.pen_btn.setToolTip("Kolor rysowania i ramek")
        self.pen_btn.setText("Kolor")
        self.pen_btn.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
        self.pen_btn.clicked.connect(self.pick_pen_color)
        tb2.addWidget(self.pen_btn)
        self.pen_size = QComboBox()
        self.pen_size.setToolTip("Grubość linii")
        for wv in (0.5, 1, 1.5, 2, 3, 5, 8, 12):
            self.pen_size.addItem(f"{wv:g} pt", wv)
        k = self.pen_size.findData(self.pen_width)
        self.pen_size.setCurrentIndex(k if k >= 0 else 3)
        self.pen_size.currentIndexChanged.connect(self._pen_size_changed)
        tb2.addWidget(self.pen_size)
        self._update_pen_icon()
        tb2.addSeparator()
        tb2.addAction(self.a_del_page)
        self.search_widgets = [self.search_edit, prev_b, next_b, self.zoom_box, self.page_spin]

    # ------------------------------------------------------------------ stan UI
    def update_ui(self):
        has = self.doc is not None
        for a in self.doc_actions:
            a.setEnabled(has)
        for w in self.search_widgets:
            w.setEnabled(has)
        self.a_undo.setEnabled(has and bool(self.undo_stack))
        self.a_redo.setEnabled(has and bool(self.redo_stack))
        name = os.path.basename(self.path) if self.path else ("Nowy dokument" if has else "")
        title = APP_NAME if not has else f"{name}{' *' if self.dirty else ''} – {APP_NAME}"
        self.setWindowTitle(title)
        n = len(self.doc) if has else 0
        self.page_spin.blockSignals(True)
        self.page_spin.setMaximum(max(1, n))
        self.page_spin.blockSignals(False)
        self.page_count_lbl.setText(f" / {n} ")

    def on_page_changed(self, i):
        if i < 0:
            return
        self.page_spin.blockSignals(True)
        self.page_spin.setValue(i + 1)
        self.page_spin.blockSignals(False)
        self.status_page.setText(f"Strona {i + 1} z {len(self.doc) if self.doc else 0}  ")
        if 0 <= i < self.thumbs.count():
            it = self.thumbs.item(i)
            if len(self.thumbs.selectedItems()) <= 1:
                self.thumbs.blockSignals(True)
                self.thumbs.setCurrentItem(it)
                self.thumbs.blockSignals(False)
            self.thumbs.scrollToItem(it)

    def on_zoom_changed(self, z):
        t = f"{round(z * 100)}%"
        self.zoom_box.setEditText(t)
        self.status_zoom.setText(f"Powiększenie: {t}  ")

    def _zoom_box_entered(self):
        txt = self.zoom_box.currentText().replace("%", "").strip().replace(",", ".")
        try:
            self.view.set_zoom(float(txt) / 100)
        except ValueError:
            self.on_zoom_changed(self.view.zoom)

    def _update_pen_icon(self):
        pm = QPixmap(20, 20)
        pm.fill(Qt.transparent)
        p = QPainter(pm)
        p.setRenderHint(QPainter.Antialiasing)
        p.setBrush(self.pen_color)
        p.setPen(QPen(QColor("#555"), 1))
        p.drawEllipse(2, 2, 16, 16)
        p.end()
        self.pen_btn.setIcon(QIcon(pm))

    def pick_pen_color(self):
        c = QColorDialog.getColor(self.pen_color, self, "Kolor rysowania")
        if c.isValid():
            self.pen_color = c
            self.settings.setValue("pen_color", c.name())
            self._update_pen_icon()

    def _pen_size_changed(self):
        self.pen_width = float(self.pen_size.currentData())
        self.settings.setValue("pen_width", self.pen_width)

    def set_tool(self, key):
        self.tool_actions[key].setChecked(True)
        self.view.set_tool(key)
        hints = {"text": "Kliknij na stronie w miejscu, gdzie ma się zacząć tekst.",
                 "edittext": "Zaznacz prostokątem tekst, który chcesz zmienić.",
                 "whiteout": "Zaznacz obszar do trwałego wymazania.",
                 "select": "Zaznacz obszar, a następnie wybierz akcję z menu.",
                 "highlight": "Zaznacz tekst do podświetlenia.",
                 "note": "Kliknij, aby przypiąć notatkę.",
                 "draw": "Rysuj, przytrzymując lewy przycisk myszy.",
                 "rect": "Zaznacz obszar, aby narysować ramkę.",
                 "image": "Zaznacz obszar, w który wstawić obraz (np. podpis, pieczątkę)."}
        self.statusBar().showMessage(hints.get(key, ""), 6000)

    # ------------------------------------------------------------------ plik
    def maybe_save(self):
        if not self.doc or not self.dirty:
            return True
        r = QMessageBox.question(self, APP_NAME, "Dokument zawiera niezapisane zmiany.\n"
                                 "Czy zapisać je przed zamknięciem?",
                                 QMessageBox.Save | QMessageBox.Discard | QMessageBox.Cancel)
        if r == QMessageBox.Save:
            return self.save()
        return r == QMessageBox.Discard

    def open_dialog(self):
        if not self.maybe_save():
            return
        start = self.settings.value("last_dir", os.path.expanduser("~"))
        path, _ = QFileDialog.getOpenFileName(
            self, "Otwórz", start,
            "Dokumenty PDF (*.pdf);;Obrazy / skany (*.png *.jpg *.jpeg *.tif *.tiff *.bmp);;"
            "Wszystkie obsługiwane (*.pdf *.png *.jpg *.jpeg *.tif *.tiff *.bmp *.xps *.epub);;"
            "Wszystkie pliki (*)")
        if path:
            self.open_file(path)

    def open_file(self, path):
        try:
            with open(path, "rb") as f:
                data = f.read()
            ext = os.path.splitext(path)[1].lower().lstrip(".")
            doc = pymupdf.open(stream=data, filetype=ext or "pdf")
            if doc.needs_pass:
                from PySide6.QtWidgets import QInputDialog
                while True:
                    pw, ok = QInputDialog.getText(self, "Hasło", "Dokument jest chroniony hasłem.\n"
                                                  "Podaj hasło:", QLineEdit.Password)
                    if not ok:
                        return False
                    if doc.authenticate(pw):
                        break
                data = doc.tobytes(encryption=pymupdf.PDF_ENCRYPT_NONE)
                doc = pymupdf.open("pdf", data)
            converted = False
            if not doc.is_pdf:
                doc = pymupdf.open("pdf", doc.convert_to_pdf())
                converted = True
        except Exception as e:
            QMessageBox.critical(self, APP_NAME, f"Nie można otworzyć pliku:\n{path}\n\n{e}")
            return False
        self.path = None if converted else os.path.abspath(path)
        self.undo_stack.clear()
        self.redo_stack.clear()
        self.dirty = converted
        self.settings.setValue("last_dir", os.path.dirname(os.path.abspath(path)))
        self.add_recent(os.path.abspath(path))
        self.set_doc(doc)
        self.banner.setVisible(looks_scanned(doc))
        return True

    def set_doc(self, doc, keep_view=False):
        old = self.doc
        self.doc = doc
        self.view.set_document(doc, keep_view)
        if old is not None and old is not doc:
            old.close()
        self.reset_search()
        if not keep_view:
            self.search_edit.clear()
        self.rebuild_thumbs()
        self.update_ui()
        self.on_page_changed(self.view.current_page())

    def close_doc(self):
        if not self.maybe_save():
            return
        self.view.set_document(None)
        if self.doc:
            self.doc.close()
        self.doc = None
        self.path = None
        self.dirty = False
        self.undo_stack.clear()
        self.redo_stack.clear()
        self.thumbs.clear()
        self.banner.hide()
        self.reset_search()
        self.update_ui()

    def _write(self, path):
        tmp = path + ".prolab_tmp"
        try:
            try:
                self.doc.subset_fonts()
            except Exception:
                pass
            self.doc.save(tmp, garbage=3, deflate=True)
            os.replace(tmp, path)
        except Exception as e:
            if os.path.exists(tmp):
                try:
                    os.remove(tmp)
                except OSError:
                    pass
            QMessageBox.critical(self, APP_NAME, f"Nie udało się zapisać pliku:\n{path}\n\n{e}")
            return False
        self.path = path
        self.dirty = False
        self.add_recent(path)
        self.update_ui()
        self.statusBar().showMessage(f"Zapisano: {path}", 5000)
        return True

    def save(self):
        if not self.doc:
            return False
        if not self.path:
            return self.save_as()
        return self._write(self.path)

    def save_as(self):
        if not self.doc:
            return False
        start = self.path or os.path.join(self.settings.value("last_dir", os.path.expanduser("~")),
                                          "dokument.pdf")
        path, _ = QFileDialog.getSaveFileName(self, "Zapisz jako", start, "Dokument PDF (*.pdf)")
        if not path:
            return False
        if not path.lower().endswith(".pdf"):
            path += ".pdf"
        return self._write(path)

    def add_recent(self, path):
        rec = [p for p in (self.settings.value("recent", []) or []) if p != path]
        if isinstance(rec, str):
            rec = [rec]
        rec.insert(0, path)
        self.settings.setValue("recent", rec[:10])

    def fill_recent(self):
        self.recent_menu.clear()
        rec = self.settings.value("recent", []) or []
        if isinstance(rec, str):
            rec = [rec]
        for p in rec:
            if os.path.exists(p):
                a = self.recent_menu.addAction(p)
                a.triggered.connect(lambda _=False, x=p: self.maybe_save() and self.open_file(x))
        if not self.recent_menu.actions():
            self.recent_menu.addAction("(brak)").setEnabled(False)

    def export_page_image(self):
        i = self.view.current_page()
        base = os.path.splitext(self.path or "dokument.pdf")[0]
        path, _ = QFileDialog.getSaveFileName(self, "Eksportuj stronę", f"{base}_strona{i + 1}.png",
                                              "PNG (*.png);;JPEG (*.jpg)")
        if path:
            self.doc[i].get_pixmap(dpi=200, annots=True).save(path)
            self.statusBar().showMessage(f"Zapisano obraz: {path}", 5000)

    def show_properties(self):
        md = self.doc.metadata or {}
        lines = [f"Plik: {self.path or '(niezapisany)'}", f"Liczba stron: {len(self.doc)}"]
        names = {"title": "Tytuł", "author": "Autor", "subject": "Temat", "creator": "Aplikacja",
                 "producer": "Producent", "creationDate": "Utworzono", "modDate": "Zmodyfikowano",
                 "format": "Format"}
        for k, v in names.items():
            if md.get(k):
                lines.append(f"{v}: {md[k]}")
        if self.path and os.path.exists(self.path):
            lines.append(f"Rozmiar: {os.path.getsize(self.path) / 1024:.1f} KB")
        QMessageBox.information(self, "Właściwości", "\n".join(lines))

    # ------------------------------------------------------------------ druk
    def print_doc(self):
        if not self.doc:
            return
        dlg = PrintDialog(self, self.doc, max(0, self.view.current_page()))
        if dlg.exec() != QDialog.Accepted:
            return
        opts = {"rotate_auto": dlg.orient.currentData() == "auto",
                "scaling": dlg.scaling.currentData(), "gray": dlg.gray.isChecked()}
        pages = dlg.result_pages
        printer = dlg.printer
        copies, collate = dlg.copies.value(), dlg.collate.isChecked()
        if dlg.duplex.currentData() == "manual":
            odd, even = pages[0::2], pages[1::2]
            seq = []
            for _ in range(copies):
                seq += odd
            if not self.print_pages(printer, seq, **opts):
                return
            if even:
                QMessageBox.information(
                    self, "Druk dwustronny – krok 2",
                    "Wydrukowano pierwsze strony kartek.\n\nWyjmij wydruk, odwróć kartki i włóż "
                    "je z powrotem do podajnika (zwykle zadrukowaną stroną do góry, górną "
                    "krawędzią do drukarki – zależnie od modelu).\n\nKliknij OK, aby wydrukować "
                    "drugie strony.")
                seq = []
                for _ in range(copies):
                    seq += even
                self.print_pages(printer, seq, **opts)
            return
        if copies > 1:
            if printer.supportsMultipleCopies():
                printer.setCopyCount(copies)
                printer.setCollateCopies(collate)
            else:
                pages = (pages * copies) if collate else [p for p in pages for _ in range(copies)]
        self.print_pages(printer, pages, **opts)

    def print_pages(self, printer, pages, rotate_auto=True, scaling="fit", gray=False):
        dpi = min(max(printer.resolution(), 150), 300)
        prog = QProgressDialog("Drukowanie…", "Anuluj", 0, len(pages), self)
        prog.setWindowTitle("Drukowanie")
        prog.setWindowModality(Qt.WindowModal)
        prog.setMinimumDuration(300)
        if rotate_auto and pages:
            printer.setPageOrientation(page_orientation(self.doc[pages[0]]))
        painter = QPainter()
        if not painter.begin(printer):
            QMessageBox.critical(self, APP_NAME, "Nie można rozpocząć drukowania.")
            return False
        ok = True
        try:
            for k, i in enumerate(pages):
                if prog.wasCanceled():
                    ok = False
                    break
                prog.setValue(k)
                prog.setLabelText(f"Drukowanie strony {k + 1} z {len(pages)}…")
                QApplication.processEvents()
                page = self.doc[i]
                if k:
                    if rotate_auto:
                        # orientacja arkusza zgodna ze stroną (pionowa / pozioma)
                        printer.setPageOrientation(page_orientation(page))
                    printer.newPage()
                pix = page.get_pixmap(dpi=dpi, annots=True,
                                      colorspace=pymupdf.csGRAY if gray else pymupdf.csRGB)
                img = pix_to_qimage(pix)
                res = printer.resolution()
                area = printer.pageLayout().paintRectPixels(res)
                f = res / 72.0
                rot, t = print_layout(page.rect.width, page.rect.height, area.width() / f,
                                      area.height() / f, rotate_auto, scaling)
                if rot:
                    img = img.transformed(QTransform().rotate(90))
                painter.save()
                painter.setClipRect(QRectF(0, 0, area.width(), area.height()))
                painter.drawImage(QRectF(t.x() * f, t.y() * f, t.width() * f, t.height() * f), img)
                painter.restore()
        finally:
            painter.end()
            prog.setValue(len(pages))
        if ok:
            self.statusBar().showMessage("Wysłano do drukarki.", 5000)
        return ok

    # ------------------------------------------------------------------ zmiany / cofanie
    def change(self, fn, pages=None, structural=False):
        """Wykonuje modyfikację dokumentu z obsługą cofania."""
        snap = self.doc.tobytes()
        try:
            res = fn()
        except Exception as e:
            QMessageBox.critical(self, APP_NAME, f"Operacja nie powiodła się:\n{e}")
            try:
                self.set_doc(pymupdf.open("pdf", snap), keep_view=True)
            except Exception:
                pass
            return None
        self.undo_stack.append(snap)
        del self.undo_stack[:-MAX_UNDO]
        self.redo_stack.clear()
        self.dirty = True
        if structural:
            self.set_doc(self.doc, keep_view=True)
        else:
            self.view.invalidate(pages)
            for p in (pages if pages is not None else range(len(self.doc))):
                self.update_thumb(p)
            if self.hits_query:
                self.run_search(self.hits_query, keep_index=True)
        self.update_ui()
        return res

    def _restore(self, data):
        self.set_doc(pymupdf.open("pdf", data), keep_view=True)
        self.dirty = True
        self.update_ui()

    def undo(self):
        if self.undo_stack:
            self.redo_stack.append(self.doc.tobytes())
            self._restore(self.undo_stack.pop())

    def redo(self):
        if self.redo_stack:
            self.undo_stack.append(self.doc.tobytes())
            self._restore(self.redo_stack.pop())

    # ------------------------------------------------------------------ edycja
    @staticmethod
    def to_unrot(page, obj):
        return obj * page.derotation_matrix

    def add_text_at(self, i, pt):
        st = self.settings
        dlg = TextDialog(self, "Dodaj tekst", size=float(st.value("text_size", 12)),
                         color=st.value("text_color", "#000000"),
                         family=st.value("text_family", "Arial"),
                         bold=st.value("text_bold", "false") == "true",
                         italic=st.value("text_italic", "false") == "true")
        if dlg.exec() != QDialog.Accepted or not dlg.edit.toPlainText().strip():
            return
        text = dlg.edit.toPlainText()
        fs = dlg.size.value()
        col = qcolor_to_rgb(dlg.color.color)
        fam, bold, italic = dlg.font.currentData(), dlg.bold.isChecked(), dlg.italic.isChecked()
        st.setValue("text_size", fs)
        st.setValue("text_color", dlg.color.color.name())
        st.setValue("text_family", fam)
        st.setValue("text_bold", "true" if bold else "false")
        st.setValue("text_italic", "true" if italic else "false")

        def do():
            page = self.doc[i]
            fname = self._load_font(page, fam, bold, italic)
            p = self.to_unrot(page, pymupdf.Point(pt.x, pt.y + fs * 0.85))
            page.insert_text(p, text, fontsize=fs, fontname=fname, color=col, rotate=page.rotation)
        self.change(do, [i])

    @staticmethod
    def _load_font(page, family, bold, italic, buffer=None):
        """Wstawia czcionkę do strony i zwraca jej nazwę zasobu."""
        if buffer is not None:
            name = "PLorig%d" % (abs(hash(buffer)) % 100000000)
            page.insert_font(fontname=name, fontbuffer=buffer)
            return name
        path = font_file(family, bold, italic)
        if not path:
            return "helv"
        name = "PL%d" % (abs(hash(path)) % 100000000)
        page.insert_font(fontname=name, fontfile=path)
        return name

    def add_note_at(self, i, pt):
        from PySide6.QtWidgets import QInputDialog
        text, ok = QInputDialog.getMultiLineText(self, "Notatka", "Treść notatki:")
        if not ok or not text.strip():
            return

        def do():
            page = self.doc[i]
            a = page.add_text_annot(self.to_unrot(page, pt), text, icon="Note")
            a.set_info(title=os.environ.get("USERNAME") or os.environ.get("USER") or APP_NAME)
            a.update()
        self.change(do, [i])

    def add_ink(self, i, pts):
        def do():
            page = self.doc[i]
            a = page.add_ink_annot([[tuple(self.to_unrot(page, p)) for p in pts]])
            a.set_colors(stroke=qcolor_to_rgb(self.pen_color))
            a.set_border(width=self.pen_width)
            a.update()
        self.change(do, [i])

    def rect_selected(self, tool, i, rect, gpos):
        if tool == "select":
            self.selection_menu(i, rect, gpos)
        elif tool == "highlight":
            self.markup(i, rect, "highlight")
        elif tool == "whiteout":
            self.whiteout(i, rect)
        elif tool == "edittext":
            self.edit_text(i, rect)
        elif tool == "rect":
            def do():
                page = self.doc[i]
                a = page.add_rect_annot(self.to_unrot(page, rect))
                a.set_colors(stroke=qcolor_to_rgb(self.pen_color))
                a.set_border(width=self.pen_width)
                a.update()
            self.change(do, [i])
        elif tool == "image":
            self.insert_image(i, rect)

    def selection_menu(self, i, rect, gpos):
        m = QMenu(self)
        page = self.doc[i]
        ur = self.to_unrot(page, rect)
        txt = text_in_rect(page, ur).strip()
        a_copy = m.addAction("Kopiuj tekst")
        a_copy.setEnabled(bool(txt))
        a_img = m.addAction("Kopiuj jako obraz")
        m.addSeparator()
        a_hl = m.addAction("Podświetl")
        a_ul = m.addAction("Podkreśl")
        a_so = m.addAction("Przekreśl")
        m.addSeparator()
        a_edit = m.addAction("Edytuj / zamień tekst…")
        a_wo = m.addAction("Wymaż obszar (na biało)")
        a_frame = m.addAction("Obrysuj ramką")
        if not txt:
            m.addSeparator()
            m.addAction("(brak tekstu w zaznaczeniu – skan? użyj OCR)").setEnabled(False)
        ch = m.exec(gpos)
        if ch == a_copy:
            QGuiApplication.clipboard().setText(txt)
            self.statusBar().showMessage("Skopiowano tekst do schowka.", 3000)
        elif ch == a_img:
            pix = page.get_pixmap(dpi=200, clip=ur, annots=True)
            QGuiApplication.clipboard().setImage(pix_to_qimage(pix))
            self.statusBar().showMessage("Skopiowano obraz do schowka.", 3000)
        elif ch in (a_hl, a_ul, a_so):
            self.markup(i, rect, {a_hl: "highlight", a_ul: "underline", a_so: "strikeout"}[ch])
        elif ch == a_edit:
            self.edit_text(i, rect)
        elif ch == a_wo:
            self.whiteout(i, rect)
        elif ch == a_frame:
            self.rect_selected("rect", i, rect, gpos)

    def markup(self, i, rect, kind):
        def do():
            page = self.doc[i]
            ur = self.to_unrot(page, rect)
            quads = [pymupdf.Rect(w[:4]).quad for w in words_in_rect(page, ur, 0.4)]
            target = quads if quads else ur
            fn = {"highlight": page.add_highlight_annot, "underline": page.add_underline_annot,
                  "strikeout": page.add_strikeout_annot}[kind]
            a = fn(target)
            if kind != "highlight":
                a.set_colors(stroke=(0.85, 0, 0))
            a.update()
        self.change(do, [i])

    def whiteout(self, i, rect):
        def do():
            page = self.doc[i]
            page.add_redact_annot(self.to_unrot(page, rect), fill=(1, 1, 1))
            page.apply_redactions(images=pymupdf.PDF_REDACT_IMAGE_PIXELS)
        self.change(do, [i])

    def _analyze_style(self, page, words):
        """Styl i położenie zaznaczonego tekstu: linie (początek linii bazowej), czcionka itd."""
        clip = pymupdf.Rect()
        for w in words:
            clip |= pymupdf.Rect(w[:4])
        clip = clip + (-0.5, -0.5, 0.5, 0.5)
        lines = []
        for b in page.get_text("rawdict", clip=clip)["blocks"]:
            for ln in b.get("lines", []):
                spans = [sp for sp in ln["spans"] if "".join(c["c"] for c in sp["chars"]).strip()]
                if not spans:
                    continue
                main = max(spans, key=lambda sp: len(sp["chars"]))
                chs = [(c["c"], pymupdf.Rect(c["bbox"]), pymupdf.Point(c["origin"]))
                       for sp in spans for c in sp["chars"]
                       if clip.contains((pymupdf.Rect(c["bbox"]).tl + pymupdf.Rect(c["bbox"]).br) / 2)]
                if not "".join(c[0] for c in chs).strip():
                    continue
                lines.append({"origin": chs[0][2], "size": main["size"], "font": main["font"],
                              "color": main["color"], "flags": main["flags"],
                              "chars": [(c, r) for c, r, _ in chs]})
        # scal kawałki tej samej linii (np. po OCR)
        lines.sort(key=lambda l: (round(l["origin"].y, 0), l["origin"].x))
        merged = []
        for l in lines:
            if merged and abs(l["origin"].y - merged[-1]["origin"].y) < 0.3 * l["size"]:
                merged[-1]["chars"] += l["chars"]
            else:
                merged.append(l)
        # czy tekst jest niewidoczny (warstwa OCR na skanie)?
        invisible = False
        try:
            tr = [t for t in page.get_texttrace() if pymupdf.Rect(t["bbox"]).intersects(clip)]
            invisible = bool(tr) and all(t.get("type") == 3 for t in tr)
        except Exception:
            pass
        return merged, clip, invisible

    def _original_font(self, page, line):
        """Bufor osadzonej czcionki, jeśli da się jej bezpiecznie użyć."""
        target = line["font"].split("+")[-1]
        for f in page.get_fonts(full=True):
            if f[3].split("+")[-1] != target or f[1] in ("n/a", ""):
                continue
            try:
                buf = self.doc.extract_font(f[0])[3]
                if not buf:
                    continue
                fo = pymupdf.Font(fontbuffer=buf)
            except Exception:
                continue
            # sprawdzenie, czy mapowanie znaków czcionki jest poprawne (szerokości znaków)
            ok = bad = 0
            for c, r in line["chars"]:
                if c.isspace() or r.width <= 0:
                    continue
                if not fo.has_glyph(ord(c)):
                    bad += 1
                    continue
                adv = fo.text_length(c, fontsize=line["size"])
                if abs(adv - r.width) <= max(0.15 * r.width, 0.3):
                    ok += 1
                else:
                    bad += 1
            if ok and bad <= ok * 0.1:
                return buf, fo
        return None, None

    def edit_text(self, i, rect):
        page = self.doc[i]
        ur = self.to_unrot(page, rect)
        sel_words = words_in_rect(page, ur)
        if sel_words:
            # jak w Adobe: edytujemy całe linie, w których jest zaznaczenie
            keys = {(w[5], w[6]) for w in sel_words}
            sel_words = [w for w in page.get_text("words", sort=True) if (w[5], w[6]) in keys]
            ur = pymupdf.Rect()
            for w in sel_words:
                ur |= pymupdf.Rect(w[:4])
        old = text_in_rect(page, ur).strip()
        if not sel_words:
            QMessageBox.information(self, APP_NAME, "W zaznaczonym miejscu nie ma tekstu do edycji.\n"
                                    "Jeśli to skan – najpierw użyj OCR (Narzędzia → Rozpoznaj tekst).\n"
                                    "Aby dopisać nowy tekst, użyj narzędzia „Dodaj tekst”.")
            return
        lines, clip, invisible = self._analyze_style(page, sel_words)
        if not lines:
            return
        ref = max(lines, key=lambda l: len(l["chars"]))
        size = round(ref["size"], 1)
        color = QColor.fromRgbF(*int_to_rgb(ref["color"])).name()
        bold, italic = style_of(ref["font"], ref["flags"])
        family = best_family(ref["font"], ref["flags"], bold, italic, ref["size"], ref["chars"])
        if invisible:
            # skan: warstwa OCR – rozmiar szacujemy z wysokości linii, czcionka neutralna
            color = "#000000"
            family, bold, italic = "Arial", False, False
            hs = []
            for l in lines:
                hs.append(max((r.height for _, r in l["chars"] if not r.is_empty), default=0))
            if max(hs, default=0) > 0:
                size = round(max(hs) / 0.95 * 2) / 2
            orig_buf, orig_font = None, None
        else:
            orig_buf, orig_font = self._original_font(page, ref)
        label = None
        if not invisible:
            nm = ref["font"].split("+")[-1]
            label = f"{nm}, {size:g} pt" + (", pogrubiona" if bold else "")
        dlg = TextDialog(self, "Edytuj tekst", old, size, color, family, bold, italic,
                         original=label if orig_buf else None, show_fill=True,
                         fill_default=invisible)
        if not orig_buf:
            k = dlg.font.findData(family)
            dlg.font.setCurrentIndex(max(0, k))
        if dlg.exec() != QDialog.Accepted:
            return
        text = dlg.edit.toPlainText().rstrip("\n")
        fs = dlg.size.value()
        col = qcolor_to_rgb(dlg.color.color)
        choice = dlg.font.currentData()
        nb, ni = dlg.bold.isChecked(), dlg.italic.isChecked()
        fill = dlg.fill.isChecked()
        use_orig = choice == "__orig__" and orig_font is not None
        if use_orig and any(not orig_font.has_glyph(ord(c)) for c in set(text) if not c.isspace()):
            use_orig = False      # brakuje liter w osadzonej (okrojonej) czcionce
            choice = family
            nb, ni = bold, italic
            self.statusBar().showMessage(f"Oryginalna czcionka nie zawiera wszystkich liter – "
                                         f"użyto podobnej: {family}.", 8000)

        # położenie kolejnych linii: oryginalne linie bazowe, dalej ten sam odstęp
        origins = [l["origin"] for l in lines]
        if len(origins) >= 2:
            step = (origins[-1] - origins[0]) / (len(origins) - 1)
        else:
            m = page.derotation_matrix
            step = pymupdf.Point(0, fs * 1.2) * m - pymupdf.Point(0, 0) * m

        def do():
            pg = self.doc[i]
            for l in lines:
                lr = pymupdf.Rect()
                for _, r in l["chars"]:
                    if not r.is_empty:
                        lr |= r
                if lr.is_empty:
                    continue
                dy = lr.height * 0.2
                pg.add_redact_annot(pymupdf.Rect(lr.x0, lr.y0 + dy, lr.x1, lr.y1 - dy))
            pg.apply_redactions(images=pymupdf.PDF_REDACT_IMAGE_NONE)
            if fill:
                pg.draw_rect(clip + (-1, -1, 1, 1), color=None, fill=(1, 1, 1), overlay=True)
            if not text.strip():
                return
            fname = self._load_font(pg, choice, nb, ni, orig_buf if use_orig else None)
            for k, line in enumerate(text.split("\n")):
                o = origins[k] if k < len(origins) else origins[0] + step * k
                if line.strip():
                    pg.insert_text(o, line, fontsize=fs, fontname=fname, color=col,
                                   rotate=pg.rotation)
        self.change(do, [i])

    def insert_image(self, i, rect):
        path, _ = QFileDialog.getOpenFileName(self, "Wybierz obraz",
                                              self.settings.value("img_dir", ""),
                                              "Obrazy (*.png *.jpg *.jpeg *.bmp *.gif *.tif *.tiff)")
        if not path:
            return
        self.settings.setValue("img_dir", os.path.dirname(path))

        def do():
            page = self.doc[i]
            page.insert_image(self.to_unrot(page, rect), filename=path, keep_proportion=True,
                              rotate=(-page.rotation) % 360)
        self.change(do, [i])

    def page_context_menu(self, i, pt, gpos):
        page = self.doc[i]
        up = self.to_unrot(page, pt)
        hit = None
        for a in page.annots() or []:
            if a.rect.contains(up):
                hit = a
        m = QMenu(self)
        a_edit = a_del = None
        if hit is not None:
            if hit.type[0] in (pymupdf.PDF_ANNOT_TEXT, pymupdf.PDF_ANNOT_FREE_TEXT,
                               pymupdf.PDF_ANNOT_HIGHLIGHT):
                a_edit = m.addAction("Edytuj komentarz adnotacji…")
            a_del = m.addAction(f"Usuń adnotację ({hit.type[1]})")
            m.addSeparator()
        a_copy = m.addAction("Kopiuj tekst strony")
        m.addSeparator()
        a_rr = m.addAction("Obróć stronę w prawo")
        a_rl = m.addAction("Obróć stronę w lewo")
        a_dp = m.addAction("Usuń tę stronę")
        a_bl = m.addAction("Wstaw pustą stronę za tą")
        ch = m.exec(gpos)
        if ch is None:
            return
        xref = hit.xref if hit is not None else None
        if ch == a_del:
            self.change(lambda: self.doc[i].delete_annot(self._annot(i, xref)), [i])
        elif ch == a_edit:
            from PySide6.QtWidgets import QInputDialog
            txt, ok = QInputDialog.getMultiLineText(self, "Komentarz", "Treść:",
                                                    hit.info.get("content", ""))
            if ok:
                def do():
                    an = self._annot(i, xref)
                    an.set_info(content=txt)
                    an.update()
                self.change(do, [i])
        elif ch == a_copy:
            QGuiApplication.clipboard().setText(page.get_text("text"))
        elif ch in (a_rr, a_rl):
            self.rotate_pages(90 if ch == a_rr else -90, [i])
        elif ch == a_dp:
            self.delete_pages([i])
        elif ch == a_bl:
            self.insert_blank(i)

    def _annot(self, i, xref):
        for a in self.doc[i].annots() or []:
            if a.xref == xref:
                return a
        raise RuntimeError("Nie znaleziono adnotacji.")

    def selection_changed(self):
        n = len(self.view.selected_text())
        if n:
            self.statusBar().showMessage(f"Zaznaczono {n} znaków – Ctrl+C kopiuje, prawy przycisk "
                                         f"myszy: więcej opcji.", 6000)

    def copy_selection(self):
        fw = QApplication.focusWidget()
        if isinstance(fw, (QLineEdit, QPlainTextEdit)):
            fw.copy()
            return
        txt = self.view.selected_text()
        if txt:
            QGuiApplication.clipboard().setText(txt)
            self.statusBar().showMessage(f"Skopiowano {len(txt)} znaków do schowka.", 4000)
        elif self.doc:
            self.statusBar().showMessage("Najpierw zaznacz tekst myszką (narzędzie „Zaznacz tekst”). "
                                         "Jeśli to skan – użyj OCR.", 6000)

    def select_all_text(self):
        fw = QApplication.focusWidget()
        if isinstance(fw, (QLineEdit, QPlainTextEdit)):
            fw.selectAll()
            return
        self.set_tool("textsel")
        self.view.select_all()
        self.selection_changed()

    def text_selection_menu(self, gpos):
        m = QMenu(self)
        a_copy = m.addAction("Kopiuj\tCtrl+C")
        m.addSeparator()
        a_hl = m.addAction("Podświetl")
        a_ul = m.addAction("Podkreśl")
        a_so = m.addAction("Przekreśl")
        rects = self.view.selection_line_rects()
        a_edit = None
        if len(rects) == 1:
            m.addSeparator()
            a_edit = m.addAction("Edytuj zaznaczony tekst…")
        ch = m.exec(gpos)
        if ch == a_copy:
            self.copy_selection()
        elif ch in (a_hl, a_ul, a_so):
            kind = {a_hl: "highlight", a_ul: "underline", a_so: "strikeout"}[ch]

            def do():
                for p, rs in rects.items():
                    page = self.doc[p]
                    quads = [(r * page.derotation_matrix).quad for r in rs]
                    fn = {"highlight": page.add_highlight_annot,
                          "underline": page.add_underline_annot,
                          "strikeout": page.add_strikeout_annot}[kind]
                    a = fn(quads)
                    if kind != "highlight":
                        a.set_colors(stroke=(0.85, 0, 0))
                    a.update()
            self.view.clear_selection()
            self.change(do, list(rects.keys()))
        elif a_edit is not None and ch == a_edit:
            p, rs = next(iter(rects.items()))
            box = pymupdf.Rect(rs[0])
            for r in rs[1:]:
                box |= r
            self.view.clear_selection()
            self.edit_text(p, box)

    def copy_page_text(self):
        i = self.view.current_page()
        txt = self.doc[i].get_text("text")
        QGuiApplication.clipboard().setText(txt)
        if txt.strip():
            self.statusBar().showMessage("Skopiowano tekst strony.", 3000)
        else:
            self.statusBar().showMessage("Strona nie zawiera tekstu – użyj OCR.", 5000)

    # ------------------------------------------------------------------ strony
    def selected_pages(self):
        rows = sorted({self.thumbs.row(it) for it in self.thumbs.selectedItems()})
        cur = self.view.current_page()
        if len(rows) <= 1:
            return [cur] if cur >= 0 else []
        return rows

    def rotate_pages(self, deg, pages=None):
        pages = pages if pages is not None else self.selected_pages()

        def do():
            for p in pages:
                pg = self.doc[p]
                pg.set_rotation((pg.rotation + deg) % 360)
        self.change(do, structural=True)

    def delete_pages(self, pages=None):
        pages = pages if pages is not None else self.selected_pages()
        if not pages:
            return
        if len(pages) >= len(self.doc):
            QMessageBox.warning(self, APP_NAME, "Nie można usunąć wszystkich stron dokumentu.")
            return
        lbl = ", ".join(str(p + 1) for p in pages[:15]) + ("…" if len(pages) > 15 else "")
        if QMessageBox.question(self, APP_NAME, f"Usunąć stronę/strony: {lbl}?") != QMessageBox.Yes:
            return
        self.change(lambda: self.doc.delete_pages(pages), structural=True)

    def insert_blank(self, after=None):
        after = self.view.current_page() if after is None or after is False else after
        r = self.doc[after].rect if len(self.doc) else pymupdf.paper_rect("a4")

        def do():
            self.doc.new_page(after + 1, width=r.width, height=r.height)
        self.change(do, structural=True)
        self.view.go_to_page(after + 1)

    def _open_for_insert(self, path):
        src = pymupdf.open(path)
        if not src.is_pdf:
            src = pymupdf.open("pdf", src.convert_to_pdf())
        return src

    def insert_from_file(self):
        paths, _ = QFileDialog.getOpenFileNames(self, "Wstaw strony z pliku",
                                                self.settings.value("last_dir", ""),
                                                "PDF i obrazy (*.pdf *.png *.jpg *.jpeg *.tif *.tiff *.bmp)")
        if not paths:
            return
        at = self.view.current_page() + 1

        def do():
            pos = at
            for p in paths:
                src = self._open_for_insert(p)
                n = len(src)
                self.doc.insert_pdf(src, start_at=pos)
                pos += n
        self.change(do, structural=True)
        self.view.go_to_page(at)

    def merge_files(self):
        paths, _ = QFileDialog.getOpenFileNames(self, "Dołącz pliki", self.settings.value("last_dir", ""),
                                                "PDF i obrazy (*.pdf *.png *.jpg *.jpeg *.tif *.tiff *.bmp)")
        if not paths:
            return

        def do():
            for p in paths:
                self.doc.insert_pdf(self._open_for_insert(p))
        self.change(do, structural=True)

    def extract_pages(self):
        pages = self.selected_pages()
        if not pages:
            return
        base = os.path.splitext(self.path or "dokument.pdf")[0]
        path, _ = QFileDialog.getSaveFileName(self, "Zapisz wyodrębnione strony",
                                              base + "_wyciag.pdf", "Dokument PDF (*.pdf)")
        if not path:
            return
        out = pymupdf.open()
        for p in pages:
            out.insert_pdf(self.doc, from_page=p, to_page=p)
        out.save(path, garbage=3, deflate=True)
        out.close()
        self.statusBar().showMessage(f"Zapisano {len(pages)} str. do: {path}", 6000)

    def move_page(self, d):
        i = self.view.current_page()
        j = i + d
        if not (0 <= j < len(self.doc)):
            return
        self.change(lambda: self.doc.move_page(i, j if d < 0 else j + 1), structural=True)
        self.view.go_to_page(j)

    def thumbs_menu(self, pos):
        if not self.doc:
            return
        it = self.thumbs.itemAt(pos)
        if it and not it.isSelected():
            self.thumbs.setCurrentItem(it)
        m = QMenu(self)
        for a in (self.a_rot_r, self.a_rot_l, self.a_del_page, self.a_extract, None,
                  self.a_blank, self.a_insert_file, None, self.a_move_up, self.a_move_down):
            m.addSeparator() if a is None else m.addAction(a)
        m.exec(self.thumbs.mapToGlobal(pos))

    # ------------------------------------------------------------------ miniatury
    def rebuild_thumbs(self):
        self.thumbs.clear()
        self.thumb_queue = []
        if not self.doc:
            return
        ph = QPixmap(120, 160)
        ph.fill(Qt.transparent)
        for i in range(len(self.doc)):
            it = QListWidgetItem(QIcon(ph), str(i + 1))
            it.setTextAlignment(Qt.AlignHCenter)
            self.thumbs.addItem(it)
        self.thumb_queue = list(range(len(self.doc)))
        self.thumb_timer.start()

    def _thumb_step(self):
        if self.busy or not self.doc:
            return
        for _ in range(3):
            if not self.thumb_queue:
                self.thumb_timer.stop()
                return
            self.update_thumb(self.thumb_queue.pop(0))

    def update_thumb(self, i):
        if not self.doc or not (0 <= i < self.thumbs.count()) or i >= len(self.doc):
            return
        page = self.doc[i]
        z = 150 / max(page.rect.width, page.rect.height)
        pix = page.get_pixmap(matrix=pymupdf.Matrix(z, z), annots=True)
        img = pix_to_qimage(pix).scaled(120, 160, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        canvas = QPixmap(120, 160)
        canvas.fill(Qt.transparent)
        p = QPainter(canvas)
        p.drawImage((120 - img.width()) // 2, (160 - img.height()) // 2, img)
        p.end()
        ic = QIcon()
        ic.addPixmap(canvas, QIcon.Normal)
        ic.addPixmap(canvas, QIcon.Selected)
        ic.addPixmap(canvas, QIcon.Active)
        self.thumbs.item(i).setIcon(ic)

    # ------------------------------------------------------------------ wyszukiwanie
    def focus_search(self):
        self.search_edit.setFocus()
        self.search_edit.selectAll()

    def reset_search(self):
        self.hits = []
        self.hit_index = -1
        self.hits_query = None
        self.search_lbl.setText("")
        self.view.clear_overlays()

    def _clear_search_if_empty(self):
        if not self.search_edit.text():
            self.reset_search()

    def search_enter(self):
        q = self.search_edit.text().strip()
        if not q or not self.doc:
            return
        if q == self.hits_query and self.hits:
            self.find_step(1)
        else:
            self.run_search(q)

    def run_search(self, q, keep_index=False):
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            hits = []
            for i, page in enumerate(self.doc):
                m = page.rotation_matrix
                for r in page.search_for(q):
                    hits.append((i, r * m))
        finally:
            QApplication.restoreOverrideCursor()
        self.hits = hits
        self.hits_query = q
        if not hits:
            self.hit_index = -1
            self.view.clear_overlays()
            self.search_lbl.setText(" brak ")
            if not keep_index:
                total = sum(len(p.get_text("text").strip()) for p in self.doc)
                if total < 20 * len(self.doc):
                    if QMessageBox.question(
                            self, APP_NAME, "Nie znaleziono. Dokument prawie nie zawiera tekstu "
                            "(prawdopodobnie jest to skan).\n\nCzy uruchomić rozpoznawanie tekstu "
                            "(OCR)?") == QMessageBox.Yes:
                        self.run_ocr()
                else:
                    self.statusBar().showMessage(f"Nie znaleziono: „{q}”", 5000)
            return
        if keep_index:
            self.hit_index = min(max(self.hit_index, 0), len(hits) - 1)
            self._show_hit(scroll=False)
        else:
            cur = self.view.current_page()
            self.hit_index = next((k for k, (i, _) in enumerate(hits) if i >= cur), 0)
            self._show_hit()

    def find_step(self, d):
        if not self.hits:
            if self.search_edit.text().strip():
                self.run_search(self.search_edit.text().strip())
            return
        self.hit_index = (self.hit_index + d) % len(self.hits)
        self._show_hit()

    def _show_hit(self, scroll=True):
        self.view.show_hits(self.hits, self.hit_index)
        self.search_lbl.setText(f" {self.hit_index + 1} z {len(self.hits)} ")
        if scroll:
            i, r = self.hits[self.hit_index]
            self.view.go_to_page(i, QRectF(r.x0, r.y0, r.width, r.height))

    # ------------------------------------------------------------------ OCR
    def run_ocr(self):
        if not self.doc or self.busy:
            return
        tess = find_tessdata()
        if not tess:
            QMessageBox.critical(self, APP_NAME, "Brak danych językowych OCR (folder „tessdata”).\n"
                                 "Zainstaluj program ponownie.")
            return
        dlg = OcrDialog(self, True)
        if dlg.exec() != QDialog.Accepted:
            return
        lang = dlg.lang.currentData()
        for l in lang.split("+"):
            if not os.path.isfile(os.path.join(tess, f"{l}.traineddata")):
                QMessageBox.critical(self, APP_NAME, f"Brak danych języka: {l}")
                return
        pages = [self.view.current_page()] if dlg.cur_page.isChecked() else list(range(len(self.doc)))
        self.busy = True
        snap = self.doc.tobytes()
        self.ocr_thread = OcrThread(snap, lang, tess, pages, dlg.only_empty.isChecked())
        prog = QProgressDialog("Rozpoznawanie tekstu…", "Anuluj", 0, len(pages), self)
        prog.setWindowTitle("OCR")
        prog.setWindowModality(Qt.WindowModal)
        prog.setMinimumDuration(0)
        prog.setValue(0)
        prog.canceled.connect(self.ocr_thread.cancel)
        self.ocr_thread.progressed.connect(
            lambda a, b: (prog.setValue(a), prog.setLabelText(f"Rozpoznawanie tekstu… strona "
                                                             f"{min(a + 1, b)} z {b}")))

        def ok(data, n):
            prog.reset()
            self.busy = False
            if n:
                self.undo_stack.append(snap)
                self.redo_stack.clear()
                self.set_doc(pymupdf.open("pdf", data), keep_view=True)
                self.dirty = True
                self.update_ui()
                self.banner.hide()
            QMessageBox.information(self, "OCR", f"Rozpoznano tekst na {n} stronach.\n"
                                    + ("Teraz możesz wyszukiwać i kopiować tekst. "
                                       "Pamiętaj, aby zapisać dokument." if n else
                                       "Strony zawierały już tekst lub operację anulowano."))

        def fail(msg):
            prog.reset()
            self.busy = False
            self.view.invalidate()
            QMessageBox.critical(self, "OCR", f"Błąd OCR:\n{msg[:1500]}")

        self.ocr_thread.finished_ok.connect(ok)
        self.ocr_thread.failed.connect(fail)
        self.ocr_thread.start()

    # ------------------------------------------------------------------ skojarzenie plików
    def register_association(self):
        try:
            if sys.platform.startswith("win"):
                register_windows_association()
                extra = ("" if getattr(sys, "frozen", False) else
                         "UWAGA: program działa teraz przez Pythona (uruchom.bat), więc w oknie "
                         "„Otwórz za pomocą” Windows może pokazywać ikonę Pythona. Po instalacji "
                         "wersji .exe (build_windows.bat → instalator) będzie ikona PROLAB.\n\n")
                QMessageBox.information(
                    self, APP_NAME,
                    extra + "PROLAB PDF został zarejestrowany jako program do plików PDF.\n\n"
                    "Windows wymaga potwierdzenia przez użytkownika – za chwilę otworzą się "
                    "Ustawienia → Aplikacje domyślne. Wybierz tam PROLAB PDF dla typu „.pdf”.\n\n"
                    "Możesz też: prawy przycisk na pliku PDF → Otwórz za pomocą → "
                    "Wybierz inną aplikację → PROLAB PDF → Zawsze.")
                try:
                    os.startfile("ms-settings:defaultapps?registeredAppUser=PROLAB%20PDF")
                except Exception:
                    try:
                        os.startfile("ms-settings:defaultapps")
                    except Exception:
                        pass
            elif sys.platform.startswith("linux"):
                register_linux_association()
                QMessageBox.information(self, APP_NAME, "Ustawiono PROLAB PDF jako domyślny "
                                        "program do plików PDF.")
            else:
                QMessageBox.information(self, APP_NAME, "Na tym systemie ustaw skojarzenie "
                                        "w ustawieniach systemu (Otwórz za pomocą…).")
        except Exception as e:
            QMessageBox.critical(self, APP_NAME, f"Nie udało się ustawić skojarzenia:\n{e}")

    def about(self):
        logo = resource_path("prolab_logo.png").replace("\\", "/")
        QMessageBox.about(self, "O programie",
                          f"<p><img src='file:///{logo.lstrip('/')}' width='240'></p>"
                          f"<h2 style='color:{ACCENT}'>{APP_NAME}</h2>"
                          f"<p>Wersja {APP_VERSION}</p>"
                          "<p>Prosty i funkcjonalny program do przeglądania, edycji, "
                          "wyszukiwania, OCR i drukowania dokumentów PDF.</p>"
                          "<p>Silnik PDF: MuPDF / PyMuPDF (AGPL). Interfejs: Qt (PySide6). "
                          "OCR: Tesseract.</p>")

    # ------------------------------------------------------------------ zdarzenia okna
    def keyPressEvent(self, e):
        if e.key() == Qt.Key_Escape:
            self.view.clear_selection()
        super().keyPressEvent(e)

    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls():
            e.acceptProposedAction()

    def dropEvent(self, e):
        urls = [u.toLocalFile() for u in e.mimeData().urls() if u.isLocalFile()]
        if not urls:
            return
        if self.doc and len(urls) >= 1 and (e.modifiers() & Qt.ControlModifier):
            def do():
                for p in urls:
                    self.doc.insert_pdf(self._open_for_insert(p))
            self.change(do, structural=True)
        elif self.maybe_save():
            self.open_file(urls[0])

    def closeEvent(self, e):
        if self.busy:
            e.ignore()
            return
        if self.maybe_save():
            self.settings.setValue("geometry", self.saveGeometry())
            e.accept()
        else:
            e.ignore()


# --------------------------------------------------------------------------- rejestracja

def _launch_command():
    if getattr(sys, "frozen", False):
        return f'"{sys.executable}"', sys.executable
    exe = sys.executable
    pyw = os.path.join(os.path.dirname(exe), "pythonw.exe")
    if os.path.isfile(pyw):
        exe = pyw
    return f'"{exe}" "{os.path.abspath(__file__)}"', exe


def _find_icon(name, exe):
    for c in (os.path.join(os.path.dirname(exe), name), resource_path(name)):
        if os.path.isfile(c):
            return os.path.abspath(c)
    return None


def refresh_windows_icons():
    """Odświeża pamięć ikon Eksploratora Windows."""
    import ctypes
    import subprocess
    ctypes.windll.shell32.SHChangeNotify(0x08000000, 0x1000, None, None)  # SHCNE_ASSOCCHANGED
    try:
        subprocess.run(["ie4uinit.exe", "-show"], creationflags=0x08000000, timeout=20)
    except Exception:
        pass


def register_windows_association():
    import winreg
    launch, exe = _launch_command()
    cmd = f'{launch} "%1"'
    doc_ico = _find_icon("prolab_pdf_doc.ico", exe)
    app_ico = _find_icon("prolab_pdf.ico", exe)
    doc_icon = f'"{doc_ico}",0' if doc_ico else f'"{exe}",0'
    app_icon_ref = f'"{app_ico}",0' if app_ico else f'"{exe}",0'
    H = winreg.HKEY_CURRENT_USER

    def setval(path, name, value, typ=winreg.REG_SZ):
        with winreg.CreateKey(H, path) as k:
            winreg.SetValueEx(k, name, 0, typ, value)

    base = "Software\\Classes\\" + PROG_ID
    setval(base, "", "Dokument PDF (PROLAB PDF)")
    setval(base, "FriendlyTypeName", "Dokument PDF (PROLAB PDF)")
    setval(base + r"\DefaultIcon", "", doc_icon)
    # nazwa i ikona programu widoczne w oknie "Otwórz za pomocą"
    setval(base + r"\Application", "ApplicationName", APP_NAME)
    setval(base + r"\Application", "ApplicationIcon", app_icon_ref)
    setval(base + r"\Application", "ApplicationCompany", ORG_NAME)
    setval(base + r"\shell", "", "open")
    setval(base + r"\shell\open", "FriendlyAppName", APP_NAME)
    setval(base + r"\shell\open", "Icon", app_icon_ref)
    setval(base + r"\shell\open\command", "", cmd)
    setval(base + r"\shell\print\command", "", f'{launch} --print "%1"')
    setval(r"Software\Classes\.pdf\OpenWithProgids", PROG_ID, b"", winreg.REG_NONE)
    if getattr(sys, "frozen", False):
        app = "Software\\Classes\\Applications\\" + os.path.basename(exe)
        setval(app, "FriendlyAppName", APP_NAME)
        setval(app + r"\shell\open\command", "", cmd)
        setval(app + r"\SupportedTypes", ".pdf", "")
        setval(app + r"\DefaultIcon", "", doc_icon)
    cap = r"Software\PROLAB\PROLAB PDF\Capabilities"
    setval(cap, "ApplicationName", APP_NAME)
    setval(cap, "ApplicationDescription", "Przeglądarka i edytor PDF")
    setval(cap, "ApplicationIcon", app_icon_ref)
    setval(cap + r"\FileAssociations", ".pdf", PROG_ID)
    setval(r"Software\RegisteredApplications", APP_NAME, cap)
    refresh_windows_icons()


def register_linux_association():
    import subprocess
    launch, _ = _launch_command()
    apps = os.path.expanduser("~/.local/share/applications")
    os.makedirs(apps, exist_ok=True)
    desktop = os.path.join(apps, "prolab-pdf.desktop")
    with open(desktop, "w", encoding="utf-8") as f:
        f.write("[Desktop Entry]\nType=Application\nName=PROLAB PDF\n"
                "Comment=Przeglądarka i edytor PDF\n"
                f"Exec={launch} %f\nIcon={resource_path('prolab_pdf.png')}\n"
                "MimeType=application/pdf;\nCategories=Office;Viewer;\nTerminal=false\n")
    subprocess.run(["xdg-mime", "default", "prolab-pdf.desktop", "application/pdf"], check=False)
    subprocess.run(["update-desktop-database", apps], check=False)


# --------------------------------------------------------------------------- start

STYLE = f"""
QToolBar {{ background:#f5f5f5; border-bottom:1px solid #d6d6d6; spacing:3px; padding:2px; }}
QToolBar QToolButton {{ color:#1a1a1a; }}
QMenuBar {{ background:#f5f5f5; color:#1a1a1a; }}
QToolButton:checked {{ background:#ffcdd2; border:1px solid {ACCENT}; border-radius:3px; }}
QToolButton:hover {{ background:#e8e8e8; border-radius:3px; }}
QListWidget {{ background:#3c3f41; color:#eeeeee; border:none; }}
QListWidget::item {{ color:#eeeeee; border:2px solid transparent; border-radius:4px; }}
QListWidget::item:selected {{ background:rgba(213,32,39,60); border:2px solid {ACCENT}; color:white; }}
QStatusBar {{ background:#f0f0f0; }}
"""


def light_palette():
    p = QPalette()
    roles = {QPalette.Window: "#f3f3f3", QPalette.WindowText: "#1a1a1a", QPalette.Base: "#ffffff",
             QPalette.AlternateBase: "#f6f6f6", QPalette.ToolTipBase: "#ffffe1",
             QPalette.ToolTipText: "#1a1a1a", QPalette.Text: "#1a1a1a", QPalette.Button: "#f0f0f0",
             QPalette.ButtonText: "#1a1a1a", QPalette.BrightText: "#ffffff",
             QPalette.Highlight: "#0b62c4", QPalette.HighlightedText: "#ffffff",
             QPalette.Link: "#0b62c4", QPalette.PlaceholderText: "#8a8a8a",
             QPalette.Light: "#ffffff", QPalette.Midlight: "#e3e3e3", QPalette.Mid: "#b4b4b4",
             QPalette.Dark: "#9a9a9a", QPalette.Shadow: "#505050"}
    for role, col in roles.items():
        p.setColor(role, QColor(col))
    for role in (QPalette.WindowText, QPalette.Text, QPalette.ButtonText):
        p.setColor(QPalette.Disabled, role, QColor("#a0a0a0"))
    return p


def excepthook(t, v, tb):
    msg = "".join(traceback.format_exception(t, v, tb))
    sys.stderr.write(msg)
    try:
        QMessageBox.critical(None, APP_NAME, f"Wystąpił nieoczekiwany błąd:\n\n{msg[-2000:]}")
    except Exception:
        pass


def main():
    sys.excepthook = excepthook
    if sys.platform.startswith("win"):
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("PROLAB.PDF.1")
        except Exception:
            pass
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setOrganizationName(ORG_NAME)
    app.setWindowIcon(app_icon())
    try:
        app.styleHints().setColorScheme(Qt.ColorScheme.Light)
    except Exception:
        pass
    app.setStyle("Fusion")
    app.setPalette(light_palette())
    app.setStyleSheet(STYLE)

    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if "--register" in sys.argv:
        if sys.platform.startswith("win"):
            register_windows_association()
        elif sys.platform.startswith("linux"):
            register_linux_association()
        return 0

    w = MainWindow()
    geo = w.settings.value("geometry")
    if geo:
        w.restoreGeometry(geo)
    w.show()
    if args and os.path.isfile(args[0]):
        w.open_file(args[0])
        if "--print" in sys.argv and w.doc:
            QTimer.singleShot(300, w.print_doc)
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
