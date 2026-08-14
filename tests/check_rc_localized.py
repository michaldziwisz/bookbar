#!/usr/bin/env python3
"""Kontrola: kazda kontrolka z tekstem w src/bookbar.rc jest lokalizowana w kodzie
- OSOBNO DLA KAZDEGO DIALOGU.

PO CO TO ISTNIEJE (issue #2): napisy w .rc sa gole ASCII, a realne, dwujezyczne
etykiety ustawia gui.cpp przez setTextW(h, ID, T(...)). Jesli ktos doda kontrolke
do .rc i zapomni o setTextW, jej tekst zostanie z zasobu, czyli PO POLSKU, takze
w interfejsie angielskim. Dokladnie tak przycisk IDCANCEL czytal "Anuluj"
w wersji angielskiej (zgloszenie blindpk, Bookbar 1.1.0). Kompilator tego nie
widzi, test tablic i18n tez nie - to luka MIEDZY zasobem a kodem.

DLACZEGO PER DIALOG, A NIE GLOBALNIE (zmierzone mutacja przy pisaniu tej kontroli):
pierwsza wersja szukala setTextW dla danego ID w CALYM gui.cpp. Poniewaz IDOK
i IDCANCEL wystepuja w OBU dialogach, wystarczylo jedno wystapienie w kodzie, by
kontrola przepuscila brak drugiego - usuniecie setTextW(h, IDCANCEL, ...) z okna
zaawansowanego dawalo wynik "OK". Czyli kontrola byla slepa na sam blad z issue #2.
Dlatego region kodu jest wyznaczany per dialog wg mapy DIALOG_TO_FUNC.

Uruchomienie (z korzenia repo):  python3 tests/check_rc_localized.py
Kod wyjscia 0 = brak luk, 1 = sa kontrolki bez lokalizacji.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RC = ROOT / "src" / "bookbar.rc"
GUI = ROOT / "src" / "gui.cpp"

# Ktora funkcja w gui.cpp ustawia napisy ktorego dialogu (WM_INITDIALOG i pochodne).
# Nowy dialog w .rc bez wpisu tutaj = blad kontroli, zeby luka nie ucichla.
DIALOG_TO_FUNC = {
    "IDD_MAIN": "MainProc",
    "IDD_ADVANCED": "advLoadFromParams",
}

# Kontrolki, ktorych tekstu Z ZALOZENIA nie tlumaczymy, bo kod nadpisuje go
# wartoscia liczbowa/stanem na biezaco (etykiety obok suwakow). Tekst w .rc to
# tylko placeholder widoczny przez chwile przed WM_INITDIALOG.
DYNAMIC_VALUE_LABELS = {
    "IDC_TEMPO_LABEL", "IDC_PITCH_LABEL", "IDC_RATE_LABEL",
    "IDC_ENH_LOUD_LBL", "IDC_ENH_CLAR_LBL",
}

CTRL_RE = re.compile(
    r'^\s*(LTEXT|PUSHBUTTON|DEFPUSHBUTTON|AUTOCHECKBOX|AUTORADIOBUTTON|GROUPBOX|CONTROL)'
    r'\s+"([^"]*)"\s*,\s*([A-Za-z_][A-Za-z_0-9]*)',
    re.M,
)
DIALOG_RE = re.compile(r'^([A-Za-z_][A-Za-z_0-9]*)\s+DIALOGEX\b', re.M)


def parse_dialogs(rc: str):
    """Zwraca {nazwa_dialogu: [(kind, text, control_id), ...]} z sekcji BEGIN..END."""
    out, starts = {}, list(DIALOG_RE.finditer(rc))
    for i, m in enumerate(starts):
        end = starts[i + 1].start() if i + 1 < len(starts) else len(rc)
        body = rc[m.start():end]
        b, e = body.find("BEGIN"), body.rfind("END")
        if b == -1 or e == -1:
            continue
        out[m.group(1)] = CTRL_RE.findall(body[b:e])
    return out


def func_body(src: str, name: str) -> str:
    """Cialo funkcji o podanej nazwie (od pierwszej '{' do zbalansowanej '}')."""
    m = re.search(r'\b' + re.escape(name) + r'\s*\(', src)
    if not m:
        raise SystemExit(f"BLAD KONTROLI: nie znaleziono funkcji {name}() w {GUI.name}")
    i = src.find("{", m.end())
    if i == -1:
        raise SystemExit(f"BLAD KONTROLI: brak ciala funkcji {name}()")
    depth, j = 0, i
    while j < len(src):
        if src[j] == "{":
            depth += 1
        elif src[j] == "}":
            depth -= 1
            if depth == 0:
                return src[i:j + 1]
        j += 1
    raise SystemExit(f"BLAD KONTROLI: niezbalansowane klamry w {name}()")


def main() -> int:
    rc = RC.read_text(encoding="utf-8", errors="replace")
    gui = GUI.read_text(encoding="utf-8", errors="replace")

    dialogs = parse_dialogs(rc)
    if not dialogs:
        print(f"BLAD KONTROLI: nie sparsowano zadnego dialogu z {RC.name}")
        return 1

    unknown = sorted(set(dialogs) - set(DIALOG_TO_FUNC))
    if unknown:
        print("BLAD KONTROLI: dialogi w .rc bez wpisu w DIALOG_TO_FUNC: " + ", ".join(unknown))
        print("Dopisz je do mapy w tym skrypcie, inaczej ich napisy nie sa sprawdzane.")
        return 1

    missing, checked = [], 0
    for dlg, ctrls in sorted(dialogs.items()):
        body = func_body(gui, DIALOG_TO_FUNC[dlg])
        for kind, text, cid in ctrls:
            if not text.strip() or cid in DYNAMIC_VALUE_LABELS:
                continue
            checked += 1
            pat = r'(setTextW|SetDlgItemTextW)\s*\(\s*h\s*,\s*' + re.escape(cid) + r'\s*,'
            if not re.search(pat, body):
                missing.append((dlg, cid, kind, text))

    if missing:
        print("BLAD: kontrolki z tekstem w .rc BEZ lokalizacji w odpowiedniej funkcji gui.cpp:")
        for dlg, cid, kind, text in missing:
            print(f'  {dlg:14} {cid:22} {kind:14} "{text}"  (brak w {DIALOG_TO_FUNC[dlg]}())')
        print()
        print("Napraw: dodaj setTextW(h, <ID>, T(<S_...>)) w funkcji tego dialogu")
        print("oraz napis do kStrPL/kStrEN w src/i18n.h.")
        return 1

    print(f"OK: {checked} kontrolek z tekstem w {len(dialogs)} dialogach, "
          "wszystkie lokalizowane w swojej funkcji")
    return 0


if __name__ == "__main__":
    sys.exit(main())
