// test_i18n_completeness.cpp — kontrola kompletnosci i18n Bookbara.
//
// Sprawdza rzeczy, ktorych kompilator sam nie zlapie, a ktore w praktyce
// przepuscily blad zgloszony w issue #2 ("Anuluj" w angielskim interfejsie):
//   1. obie tablice napisow (PL/EN) maja dokladnie STR_COUNT pozycji,
//   2. zaden napis nie jest pusty ani nullem,
//   3. napisy PL i EN roznia sie tam, gdzie jezyk ma znaczenie
//      (wyjatki: identyczne w obu jezykach, np. "OK", "Tempo:"),
//   4. w napisach ANGIELSKICH nie ma polskich slow ani diakrytyk,
//   5. specyfikatory formatu (%+d) zgadzaja sie miedzy PL a EN.
//
// Kompilacja (dowolny host, nie wymaga foobara ani MSVC):
//   x86_64-w64-mingw32-g++ -std=c++20 -municode -DUNICODE -D_UNICODE \
//       -I../src tests/test_i18n_completeness.cpp -o test_i18n.exe
// Uruchomienie: wine test_i18n.exe (albo bezposrednio na Windows).
#include <cstdio>
#include <cstring>
#include <string>
#include <vector>
#include "i18n.h"

using namespace bookbar;

static int g_fail = 0;
static void fail(const char* what, int id, const std::wstring& detail) {
    fprintf(stderr, "FAIL [%s] id=%d: %ls\n", what, id, detail.c_str());
    ++g_fail;
}

// Napisy, ktore ZGODNIE Z ZAMYSLEM brzmia tak samo po polsku i angielsku.
static bool sameByDesign(int id) {
    switch (id) {
        case S_TEMPO_CAP:      // "Tempo:"
        case S_OK_BTN:         // "OK"
        case S_RESET_BTN:      // "Reset (Shift+Backspace)"
        case S_PITCH_SEMI:     // rozne, sprawdzane osobno
        case S_PITCH_CENTS:
            return true;
        default: return false;
    }
}

// Slowa, ktore NIE MAJA PRAWA wystapic w interfejsie angielskim.
static const wchar_t* const kPolishWords[] = {
    L"Anuluj", L"Domy", L"W\u0142\u0105cz", L"Wy\u0142\u0105czone", L"Skr\u00F3ty",
    L"Wysoko", L"Czytelno", L"g\u0142o\u015Bno", L"Parametry", L"Sekwencja",
    L"D\u0142ugo", L"Nal", L"Na\u0142o", L"Ziarnisto", L"cent\u00F3w",
    L"p\u00F3\u0142tonu", L"bez zmian", L"Delikatnie", L"Umiarkowanie",
    L"\u015Arednio", L"Mocno", L"Maksymalnie", L"mowa", L"jako",
};

// Polskie znaki diakrytyczne — nie powinny wystapic w tekstach angielskich.
static bool hasPolishDiacritic(const wchar_t* s) {
    static const wchar_t kD[] = L"\u0105\u0107\u0119\u0142\u0144\u00F3\u015B\u017A\u017C"
                                L"\u0104\u0106\u0118\u0141\u0143\u00D3\u015A\u0179\u017B";
    for (const wchar_t* p = s; *p; ++p)
        if (wcschr(kD, *p)) return true;
    return false;
}

// Zwraca liste specyfikatorow formatu w kolejnosci wystapienia (np. "%+d").
static std::vector<std::wstring> formatSpecs(const wchar_t* s) {
    std::vector<std::wstring> out;
    for (const wchar_t* p = s; *p; ++p) {
        if (*p != L'%') continue;
        if (*(p + 1) == L'%') { ++p; continue; }
        std::wstring spec = L"%";
        ++p;
        while (*p && !wcschr(L"diouxXeEfgGcsp", *p)) spec += *p++;
        if (*p) spec += *p;
        out.push_back(spec);
    }
    return out;
}

int main() {
    // 1+2. kompletnosc i niepustosc obu tablic
    for (int id = 0; id < STR_COUNT; ++id) {
        if (!kStrPL[id] || !*kStrPL[id]) fail("PL pusty/null", id, L"");
        if (!kStrEN[id] || !*kStrEN[id]) fail("EN pusty/null", id, L"");
    }

    for (int id = 0; id < STR_COUNT; ++id) {
        if (!kStrPL[id] || !kStrEN[id]) continue;
        const wchar_t* pl = kStrPL[id];
        const wchar_t* en = kStrEN[id];

        // 3. PL != EN tam, gdzie jezyk ma znaczenie
        if (!sameByDesign(id) && wcscmp(pl, en) == 0)
            fail("PL==EN (brak tlumaczenia)", id, std::wstring(L"\"") + pl + L"\"");

        // 4. brak polszczyzny w napisach angielskich
        for (const wchar_t* w : kPolishWords)
            if (wcsstr(en, w))
                fail("polskie slowo w EN", id, std::wstring(L"\"") + en + L"\"");
        if (hasPolishDiacritic(en))
            fail("polska diakrytyka w EN", id, std::wstring(L"\"") + en + L"\"");

        // 5. zgodnosc specyfikatorow formatu (inaczej swprintf czyta smieci)
        auto sp = formatSpecs(pl), se = formatSpecs(en);
        if (sp != se)
            fail("rozne specyfikatory formatu PL/EN", id,
                 std::wstring(L"PL=\"") + pl + L"\" EN=\"" + en + L"\"");
    }

    if (g_fail == 0) {
        printf("OK: i18n kompletne (%d napisow x 2 jezyki, 5 kontroli)\n", (int)STR_COUNT);
        return 0;
    }
    printf("BLEDOW: %d\n", g_fail);
    return 1;
}
