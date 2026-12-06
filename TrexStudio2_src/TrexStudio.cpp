// TrexStudio (WinAPI / C++ / GDI+) - native port of Trex-Studio.pyw v0.4.0
//
//  * Same look: cream light theme + dark theme, rounded cards with soft shadows,
//    status pills, segmented filter, search box, slim scrollbar, activity console.
//  * Same logic: verifies each studio (venv python + syntax + tkinter), launches / stops
//    studios, batch launch, "uv sync", live output in the activity console.
//
// Put TrexStudio.exe in your TTS workspace folder (next to KittenTTS, KokoroTTS, ...).
// If it sits somewhere else (e.g. x64\Debug) it walks up the folders to find them, or you can
// pass the workspace folder as the first command line argument.
//
// Build (MSVC, in VS): add this file to a Windows Desktop (Subsystem: Windows) project.
// Build (MinGW):  g++ -O2 -std=c++17 -mwindows -static -o TrexStudio.exe TrexStudio.cpp
//                 -lgdiplus -lgdi32 -luser32 -lshell32 -lole32 -luuid

#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#define _CRT_SECURE_NO_WARNINGS
#ifndef UNICODE
#define UNICODE
#endif
#ifndef _UNICODE
#define _UNICODE
#endif
#include <windows.h>
#include <windowsx.h>
#include <shellapi.h>
#include <algorithm>
using std::min;
using std::max;
#include <objidl.h>
#include <gdiplus.h>
#include <string>
#include <vector>
#include <memory>
#include <cmath>
#include <cstdio>
#include <cstdarg>
#include <cwchar>
#include <cwctype>

#ifdef _MSC_VER
#pragma comment(lib, "gdiplus.lib")
#pragma comment(lib, "gdi32.lib")
#pragma comment(lib, "user32.lib")
#pragma comment(lib, "shell32.lib")
#endif

using namespace Gdiplus;

#define APP_TITLE   L"TrexStudio | TTS Control Center"
#define APP_VERSION L"0.4.0"

// ============================================================ theme
enum Kind { KB_PRIMARY = 0, KB_NEUTRAL, KB_DANGER, KB_GHOST, KB_CONSOLE };
enum Pill { P_READY = 0, P_RUN, P_ISSUE, P_INFO, P_NEUTRAL };

struct Theme {
    unsigned bg, header, card, cardBorder, shadow;
    int shadowA;
    unsigned input, inputBorder, text, secondary, muted, accent, accentFg, accentHover;
    unsigned btnBg[5], btnHover[5], btnFg[5];
    unsigned ghostLine, btnDisBg, btnDisFg;
    unsigned segBg, segSel, segLine;
    unsigned pillBg[5], pillFg[5];
    unsigned console, consoleFg, consoleMuted, select, thumb, thumbHover, checkLine;
};

static Theme MakeLight() {
    Theme t = {};
    t.bg = 0xF4EEE1; t.header = 0xFBF7EE; t.card = 0xFFFCF5; t.cardBorder = 0xE8DEC9;
    t.shadow = 0x7A5C1E; t.shadowA = 46;
    t.input = 0xFFFCF5; t.inputBorder = 0xDDD0B6;
    t.text = 0x2A2318; t.secondary = 0x6C604C; t.muted = 0x9A8E78;
    t.accent = 0x0F766E; t.accentFg = 0xFFFFFF; t.accentHover = 0x0B5F58;
    t.btnBg[KB_PRIMARY] = 0x0F766E; t.btnHover[KB_PRIMARY] = 0x0B5F58; t.btnFg[KB_PRIMARY] = 0xFFFFFF;
    t.btnBg[KB_NEUTRAL] = 0xEDE4D1; t.btnHover[KB_NEUTRAL] = 0xE3D7BD; t.btnFg[KB_NEUTRAL] = 0x3A3123;
    t.btnBg[KB_DANGER] = 0xF7E0DA;  t.btnHover[KB_DANGER] = 0xF0CBC2;  t.btnFg[KB_DANGER] = 0xB23A2B;
    t.btnBg[KB_GHOST] = 0xFFFCF5;   t.btnHover[KB_GHOST] = 0xF3EBDA;   t.btnFg[KB_GHOST] = 0x5A4F3C;
    t.btnBg[KB_CONSOLE] = 0x3B3325; t.btnHover[KB_CONSOLE] = 0x4B4130; t.btnFg[KB_CONSOLE] = 0xE9DFC9;
    t.ghostLine = 0xDDD0B6; t.btnDisBg = 0xEFE8D8; t.btnDisFg = 0xB5AA92;
    t.segBg = 0xE9E0CC; t.segSel = 0xFFFCF5; t.segLine = 0xDCCFB4;
    t.pillBg[P_READY] = 0xDCEFE0; t.pillFg[P_READY] = 0x1E7A47;
    t.pillBg[P_RUN] = 0xCBEAE5;   t.pillFg[P_RUN] = 0x0F766E;
    t.pillBg[P_ISSUE] = 0xF8DBD5; t.pillFg[P_ISSUE] = 0xB23A2B;
    t.pillBg[P_INFO] = 0xDFE8F7;  t.pillFg[P_INFO] = 0x2F5DA8;
    t.pillBg[P_NEUTRAL] = 0xEDE4D1; t.pillFg[P_NEUTRAL] = 0x8A7D66;
    t.console = 0x2B2519; t.consoleFg = 0xE9DFC9; t.consoleMuted = 0xA39880; t.select = 0x5A4B2C;
    t.thumb = 0xD6C9AD; t.thumbHover = 0xB9AA89; t.checkLine = 0xCDBF9F;
    return t;
}

static Theme MakeDark() {
    Theme t = {};
    t.bg = 0x12161D; t.header = 0x171C25; t.card = 0x1B212C; t.cardBorder = 0x2A3242;
    t.shadow = 0x000000; t.shadowA = 120;
    t.input = 0x1B212C; t.inputBorder = 0x2F384A;
    t.text = 0xEEF1F6; t.secondary = 0x9AA6B8; t.muted = 0x6B778B;
    t.accent = 0x2DD4BF; t.accentFg = 0x062B27; t.accentHover = 0x5EEAD4;
    t.btnBg[KB_PRIMARY] = 0x2DD4BF; t.btnHover[KB_PRIMARY] = 0x5EEAD4; t.btnFg[KB_PRIMARY] = 0x062B27;
    t.btnBg[KB_NEUTRAL] = 0x252D3B; t.btnHover[KB_NEUTRAL] = 0x2F3A4D; t.btnFg[KB_NEUTRAL] = 0xDDE3EE;
    t.btnBg[KB_DANGER] = 0x3B2630;  t.btnHover[KB_DANGER] = 0x4B2F3B;  t.btnFg[KB_DANGER] = 0xFCA5A5;
    t.btnBg[KB_GHOST] = 0x1B212C;   t.btnHover[KB_GHOST] = 0x252D3B;   t.btnFg[KB_GHOST] = 0xB6C0D0;
    t.btnBg[KB_CONSOLE] = 0x171D27; t.btnHover[KB_CONSOLE] = 0x202838; t.btnFg[KB_CONSOLE] = 0xB9C6D8;
    t.ghostLine = 0x2F384A; t.btnDisBg = 0x1F2531; t.btnDisFg = 0x566176;
    t.segBg = 0x0E1219; t.segSel = 0x242C3A; t.segLine = 0x2F384A;
    t.pillBg[P_READY] = 0x133A32; t.pillFg[P_READY] = 0x4ADE9A;
    t.pillBg[P_RUN] = 0x12403B;   t.pillFg[P_RUN] = 0x2DD4BF;
    t.pillBg[P_ISSUE] = 0x45242B; t.pillFg[P_ISSUE] = 0xF87171;
    t.pillBg[P_INFO] = 0x1B2D4A;  t.pillFg[P_INFO] = 0x7AB2FF;
    t.pillBg[P_NEUTRAL] = 0x252D3B; t.pillFg[P_NEUTRAL] = 0x8793A8;
    t.console = 0x0C1016; t.consoleFg = 0xB9C6D8; t.consoleMuted = 0x5F6C80; t.select = 0x25466B;
    t.thumb = 0x2F384A; t.thumbHover = 0x46526A; t.checkLine = 0x46526A;
    return t;
}

static Theme g_light, g_dark;
static const Theme* g_T = &g_light;
static bool g_isDark = false;

static COLORREF CR(unsigned v) { return RGB((v >> 16) & 255, (v >> 8) & 255, v & 255); }
static Color Col(unsigned v, int a = 255) { return Color((BYTE)a, (BYTE)(v >> 16), (BYTE)(v >> 8), (BYTE)v); }

// ============================================================ engines
struct EngCfg { const wchar_t* name; const wchar_t* script; const wchar_t* desc; };
static const EngCfg CFG[] = {
    { L"KittenTTS",    L"kitten_studio.py",         L"Compact neural speech generation" },
    { L"KokoroTTS",    L"kokoro_studio_pro.py",     L"Expressive, high-quality voice generation" },
    { L"ParadeeTTS",   L"paradee_studio.py",        L"Paradee speech studio" },
    { L"PhononTTS",    L"phonon_studio.py",         L"Phonon speech studio" },
    { L"PiperTTS",     L"piper_studio_pro.py",      L"Fast local neural speech" },
    { L"PocketTTS",    L"pocket_studio.py",         L"Portable speech generation" },
    { L"SopranoTTS",   L"soprano_studio.py",        L"Soprano speech studio" },
    { L"SupertonicTTS", L"supertonic_studio_pro.py", L"Supertonic speech generation" },
    { L"TinyVocaTTS",  L"tiny_voca_studio.py",      L"TinyVoca voice studio" },
    { L"UnderdogTTS",  L"underdog_studio_pro.py",   L"Underdog speech generation" },
};
static const int NENG = (int)(sizeof(CFG) / sizeof(CFG[0]));

struct Engine {
    std::wstring name, scriptName, desc, folder, python, script;
    std::wstring status = L"NOT CHECKED", detail = L"Waiting for verification";
    double checkTime = 0;
    HANDLE proc = NULL;
    int gen = 0;
    bool checking = false, syncing = false, selected = false;
    bool Running() const { return proc && WaitForSingleObject(proc, 0) == WAIT_TIMEOUT; }
    bool Ready() const { return status == L"READY"; }
    bool Issue() const { return status == L"ERROR" || status == L"MISSING" || status == L"SLOW"; }
};
static std::vector<Engine> g_eng;
static std::vector<int> g_visible;       // engine indexes shown in the grid
static std::wstring g_ws;                // workspace folder
static std::wstring g_probe;             // probe .py in %TEMP%

// ============================================================ globals
static HWND g_main = NULL, g_search = NULL, g_console = NULL;
static HFONT g_hfEdit = NULL, g_hfMono = NULL;
static HBRUSH g_brInput = NULL, g_brCons = NULL;
static WNDPROC g_oldSearch = NULL;

static double g_sc = 1.0;
static int S(double v) { return (int)std::lround(v * g_sc); }

static bool g_closing = false, g_checking = false, g_conVisible = false, g_searchFocus = false;
static int g_filter = 0;                 // 0 all, 1 ready, 2 running, 3 issues
static std::wstring g_footer = L"TrexStudio ready";
static std::vector<int> g_batch;
static bool g_batchActive = false;
static std::vector<char> g_prevRunning;

static int g_scroll = 0, g_contentH = 0, g_cols = 2;
static bool g_dragSb = false; static int g_dragOff = 0;

#define WM_APP_VERIFY (WM_APP + 1)
#define WM_APP_LOG    (WM_APP + 2)
#define WM_APP_EXIT   (WM_APP + 3)
#define WM_APP_SYNC   (WM_APP + 4)
#define T_POLL  1
#define T_BATCH 2
#define T_START 3

// ============================================================ small helpers
static std::wstring Fmt(const wchar_t* f, ...) {
    wchar_t buf[2048];
    va_list ap;
    va_start(ap, f);
    _vsnwprintf(buf, 2047, f, ap);
    va_end(ap);
    buf[2047] = 0;
    return buf;
}

static std::wstring Widen(const std::string& s) {
    if (s.empty()) return L"";
    int n = MultiByteToWideChar(CP_UTF8, 0, s.data(), (int)s.size(), NULL, 0);
    std::wstring w(n, L'\0');
    MultiByteToWideChar(CP_UTF8, 0, s.data(), (int)s.size(), &w[0], n);
    return w;
}

static std::wstring Trim(const std::wstring& s) {
    size_t a = s.find_first_not_of(L" \t\r\n");
    if (a == std::wstring::npos) return L"";
    size_t b = s.find_last_not_of(L" \t\r\n");
    return s.substr(a, b - a + 1);
}

static std::vector<std::wstring> SplitLines(const std::wstring& s) {
    std::vector<std::wstring> out;
    size_t i = 0;
    while (i <= s.size()) {
        size_t j = s.find(L'\n', i);
        if (j == std::wstring::npos) j = s.size();
        std::wstring line = s.substr(i, j - i);
        while (!line.empty() && (line.back() == L'\r')) line.pop_back();
        out.push_back(line);
        i = j + 1;
    }
    return out;
}

static std::wstring LastLine(const std::wstring& s) {
    auto v = SplitLines(s);
    for (size_t i = v.size(); i-- > 0;) {
        std::wstring t = Trim(v[i]);
        if (!t.empty()) return t;
    }
    return L"";
}

static std::wstring ErrText(DWORD e) {
    wchar_t* buf = NULL;
    FormatMessageW(FORMAT_MESSAGE_ALLOCATE_BUFFER | FORMAT_MESSAGE_FROM_SYSTEM | FORMAT_MESSAGE_IGNORE_INSERTS,
                   NULL, e, 0, (LPWSTR)&buf, 0, NULL);
    std::wstring r = buf ? Trim(buf) : Fmt(L"error %lu", e);
    if (buf) LocalFree(buf);
    return r;
}

static bool IsFile(const std::wstring& p) {
    DWORD a = GetFileAttributesW(p.c_str());
    return a != INVALID_FILE_ATTRIBUTES && !(a & FILE_ATTRIBUTE_DIRECTORY);
}
static bool IsDir(const std::wstring& p) {
    DWORD a = GetFileAttributesW(p.c_str());
    return a != INVALID_FILE_ATTRIBUTES && (a & FILE_ATTRIBUTE_DIRECTORY);
}
static std::wstring Q(const std::wstring& s) { return L"\"" + s + L"\""; }

template <class F>
static void Spawn(F f) {
    F* p = new F(std::move(f));
    HANDLE h = CreateThread(NULL, 0, [](LPVOID q) -> DWORD {
        F* fp = (F*)q;
        (*fp)();
        delete fp;
        return 0;
    }, p, 0, NULL);
    if (h) CloseHandle(h); else delete p;
}

static void PostLog(const std::wstring& s) {
    if (g_main) PostMessageW(g_main, WM_APP_LOG, 0, (LPARAM) new std::wstring(s));
}

// ============================================================ settings (.trex-settings.json, same file as the python app)
static std::wstring SettingsPath() { return g_ws + L"\\.trex-settings.json"; }

static void LoadThemeSetting() {
    g_isDark = false;
    HANDLE h = CreateFileW(SettingsPath().c_str(), GENERIC_READ, FILE_SHARE_READ | FILE_SHARE_WRITE, NULL,
                           OPEN_EXISTING, 0, NULL);
    if (h != INVALID_HANDLE_VALUE) {
        char buf[4096] = {0};
        DWORD n = 0;
        ReadFile(h, buf, sizeof(buf) - 1, &n, NULL);
        CloseHandle(h);
        std::string s(buf, n);
        size_t p = s.find("\"theme\"");
        if (p != std::string::npos && s.find("dark", p) != std::string::npos) g_isDark = true;
    }
    g_T = g_isDark ? &g_dark : &g_light;
}

static void SaveThemeSetting() {
    HANDLE h = CreateFileW(SettingsPath().c_str(), GENERIC_WRITE, 0, NULL, CREATE_ALWAYS, 0, NULL);
    if (h == INVALID_HANDLE_VALUE) return;
    std::string s = std::string("{\n  \"theme\": \"") + (g_isDark ? "dark" : "light") + "\"\n}\n";
    DWORD n;
    WriteFile(h, s.data(), (DWORD)s.size(), &n, NULL);
    CloseHandle(h);
}

// ============================================================ running child processes
struct RunResult {
    bool started = false, timedOut = false;
    DWORD code = 0;
    std::string out;
    std::wstring err;
};

// Runs a hidden console process, captures stdout+stderr. timeoutMs may be INFINITE.
static RunResult RunCapture(const std::wstring& cmd, const std::wstring& cwd, DWORD timeoutMs) {
    RunResult r;
    SECURITY_ATTRIBUTES sa = { sizeof(sa), NULL, TRUE };
    HANDLE rd = NULL, wr = NULL;
    if (!CreatePipe(&rd, &wr, &sa, 0)) { r.err = L"CreatePipe failed"; return r; }
    SetHandleInformation(rd, HANDLE_FLAG_INHERIT, 0);
    HANDLE nul = CreateFileW(L"NUL", GENERIC_READ, FILE_SHARE_READ | FILE_SHARE_WRITE, &sa, OPEN_EXISTING, 0, NULL);

    STARTUPINFOW si = {};
    si.cb = sizeof(si);
    si.dwFlags = STARTF_USESTDHANDLES | STARTF_USESHOWWINDOW;
    si.wShowWindow = SW_HIDE;
    si.hStdInput = nul;
    si.hStdOutput = wr;
    si.hStdError = wr;
    PROCESS_INFORMATION pi = {};
    std::wstring c = cmd;
    BOOL ok = CreateProcessW(NULL, &c[0], NULL, NULL, TRUE, CREATE_NO_WINDOW, NULL,
                             cwd.empty() ? NULL : cwd.c_str(), &si, &pi);
    DWORD le = GetLastError();
    CloseHandle(wr);
    if (nul != INVALID_HANDLE_VALUE) CloseHandle(nul);
    if (!ok) { r.err = ErrText(le); CloseHandle(rd); return r; }
    r.started = true;

    ULONGLONG t0 = GetTickCount64();
    char buf[4096];
    auto drain = [&]() {
        for (;;) {
            DWORD avail = 0;
            if (!PeekNamedPipe(rd, NULL, 0, NULL, &avail, NULL) || !avail) break;
            DWORD n = 0;
            if (!ReadFile(rd, buf, std::min<DWORD>(avail, sizeof(buf)), &n, NULL) || !n) break;
            r.out.append(buf, n);
        }
    };
    for (;;) {
        drain();
        if (WaitForSingleObject(pi.hProcess, 0) != WAIT_TIMEOUT) break;
        if (timeoutMs != INFINITE && GetTickCount64() - t0 > timeoutMs) {
            TerminateProcess(pi.hProcess, 1);
            r.timedOut = true;
            break;
        }
        Sleep(25);
    }
    drain();
    WaitForSingleObject(pi.hProcess, 2000);
    GetExitCodeProcess(pi.hProcess, &r.code);
    CloseHandle(pi.hThread);
    CloseHandle(pi.hProcess);
    CloseHandle(rd);
    return r;
}

// ============================================================ verification
struct VJob { int idx; std::wstring folder, python, script, scriptName; };
struct VShared { std::vector<VJob> jobs; LONG next = 0; };
struct VerifyOut { int idx; std::wstring status, detail; double dur; };

static void WriteProbe() {
    wchar_t tmp[MAX_PATH] = {0};
    GetTempPathW(MAX_PATH, tmp);
    g_probe = std::wstring(tmp) + L"trexstudio_probe.py";
    const char* src =
        "import sys\n"
        "p = sys.argv[1]\n"
        "try:\n"
        "    compile(open(p, encoding='utf-8', errors='replace').read(), p, 'exec')\n"
        "except SyntaxError as e:\n"
        "    print('SYNTAX|%s|%s' % (e.lineno, e.msg))\n"
        "    sys.exit(3)\n"
        "import tkinter\n"
        "print('%d.%d | Tk %s' % (sys.version_info[0], sys.version_info[1], tkinter.TkVersion))\n";
    HANDLE h = CreateFileW(g_probe.c_str(), GENERIC_WRITE, 0, NULL, CREATE_ALWAYS, 0, NULL);
    if (h != INVALID_HANDLE_VALUE) {
        DWORD n;
        WriteFile(h, src, (DWORD)strlen(src), &n, NULL);
        CloseHandle(h);
    }
}

static VerifyOut VerifyEngine(const VJob& j) {
    LARGE_INTEGER fq, t0, t1;
    QueryPerformanceFrequency(&fq);
    QueryPerformanceCounter(&t0);
    auto done = [&](const std::wstring& st, const std::wstring& d) {
        QueryPerformanceCounter(&t1);
        VerifyOut o;
        o.idx = j.idx; o.status = st; o.detail = d;
        o.dur = (double)(t1.QuadPart - t0.QuadPart) / (double)fq.QuadPart;
        return o;
    };
    if (!IsDir(j.folder)) return done(L"MISSING", L"Engine directory not found");
    if (!IsFile(j.folder + L"\\pyproject.toml")) return done(L"MISSING", L"pyproject.toml not found");
    if (!IsFile(j.script)) return done(L"MISSING", L"Studio script not found: " + j.scriptName);
    if (!IsFile(j.python)) return done(L"MISSING", L"Virtual environment Python not found");

    std::wstring cmd = Q(j.python) + L" " + Q(g_probe) + L" " + Q(j.script);
    RunResult r = RunCapture(cmd, j.folder, 10000);
    if (!r.started) return done(L"ERROR", r.err);
    if (r.timedOut) return done(L"SLOW", L"Python verification exceeded 10s");
    std::wstring out = Widen(r.out);
    if (r.code == 0) return done(L"READY", LastLine(out));

    for (auto& line : SplitLines(out)) {
        if (line.compare(0, 7, L"SYNTAX|") == 0) {
            std::wstring rest = line.substr(7);
            size_t bar = rest.find(L'|');
            std::wstring ln = bar == std::wstring::npos ? rest : rest.substr(0, bar);
            std::wstring msg = bar == std::wstring::npos ? L"" : rest.substr(bar + 1);
            return done(L"ERROR", L"Syntax error on line " + ln + L": " + msg);
        }
    }
    std::wstring last = LastLine(out);
    if (last.empty()) last = L"Python/Tkinter verification failed";
    if (last.size() > 220) last.resize(220);
    return done(L"ERROR", last);
}

static void Log(const std::wstring& msg);
static void RefreshVisibility(bool resetScroll);
static void UpdateContent();

static void StartVerification() {
    if (g_checking || g_closing) return;
    auto sh = std::make_shared<VShared>();
    for (int i = 0; i < NENG; i++) {
        Engine& e = g_eng[i];
        if (e.Running() || e.syncing) continue;
        e.checking = true;
        VJob j;
        j.idx = i; j.folder = e.folder; j.python = e.python; j.script = e.script; j.scriptName = e.scriptName;
        sh->jobs.push_back(j);
    }
    if (sh->jobs.empty()) return;
    g_checking = true;
    Log(L"Starting studio verification.");
    int n = std::min<int>(5, (int)sh->jobs.size());
    for (int k = 0; k < n; k++) {
        Spawn([sh]() {
            for (;;) {
                LONG j = InterlockedIncrement(&sh->next) - 1;
                if (j >= (LONG)sh->jobs.size()) break;
                VerifyOut* o = new VerifyOut(VerifyEngine(sh->jobs[j]));
                if (g_main) PostMessageW(g_main, WM_APP_VERIFY, 0, (LPARAM)o); else delete o;
            }
        });
    }
    InvalidateRect(g_main, NULL, FALSE);
}

static void HandleVerify(VerifyOut* o) {
    if (o->idx >= 0 && o->idx < NENG) {
        Engine& e = g_eng[o->idx];
        e.checking = false;
        e.status = o->status;
        e.detail = o->detail;
        e.checkTime = o->dur;
        Log(Fmt(L"%ls: %ls \u2014 %ls (%.1fs)", e.name.c_str(), e.status.c_str(), e.detail.c_str(), o->dur));
    }
    bool any = false;
    for (auto& e : g_eng) if (e.checking) any = true;
    if (!any) {
        g_checking = false;
        Log(L"Studio verification completed.");
    }
    RefreshVisibility(false);
}

// ============================================================ launch / stop / sync
static std::vector<wchar_t> BuildEnv() {
    std::vector<wchar_t> out;
    std::wstring existing;
    wchar_t* base = GetEnvironmentStringsW();
    for (wchar_t* p = base; p && *p; p += wcslen(p) + 1) {
        std::wstring kv(p);
        size_t eq = kv.find(L'=', 1);
        std::wstring key = eq == std::wstring::npos ? kv : kv.substr(0, eq);
        if (_wcsicmp(key.c_str(), L"PYTHONPATH") == 0) {
            if (eq != std::wstring::npos) existing = kv.substr(eq + 1);
            continue;
        }
        if (_wcsicmp(key.c_str(), L"PYTHONUNBUFFERED") == 0) continue;
        out.insert(out.end(), kv.begin(), kv.end());
        out.push_back(0);
    }
    if (base) FreeEnvironmentStringsW(base);
    std::wstring pp = L"PYTHONPATH=" + g_ws + (existing.empty() ? L"" : L";" + existing);
    out.insert(out.end(), pp.begin(), pp.end());
    out.push_back(0);
    std::wstring pu = L"PYTHONUNBUFFERED=1";
    out.insert(out.end(), pu.begin(), pu.end());
    out.push_back(0);
    out.push_back(0);
    return out;
}

struct ExitMsg { int idx, gen; DWORD code; };
struct SyncMsg { int idx; int code; std::wstring output; };

static void ReaderThread(int idx, int gen, HANDLE proc, HANDLE rd, std::wstring name) {
    std::string pending;
    char buf[4096];
    DWORD n = 0;
    auto flushLine = [&](std::string line) {
        while (!line.empty() && (line.back() == '\r')) line.pop_back();
        PostLog(L"[" + name + L"] " + Widen(line));
    };
    while (ReadFile(rd, buf, sizeof(buf), &n, NULL) && n) {
        pending.append(buf, n);
        size_t pos;
        while ((pos = pending.find('\n')) != std::string::npos) {
            flushLine(pending.substr(0, pos));
            pending.erase(0, pos + 1);
        }
    }
    if (!pending.empty()) flushLine(pending);
    CloseHandle(rd);
    WaitForSingleObject(proc, INFINITE);
    DWORD code = (DWORD)-1;
    GetExitCodeProcess(proc, &code);
    CloseHandle(proc);
    if (g_main) PostMessageW(g_main, WM_APP_EXIT, 0, (LPARAM) new ExitMsg{ idx, gen, code });
}

static void LaunchEngine(int i) {
    Engine& e = g_eng[i];
    if (g_closing || e.Running() || e.syncing || e.checking) return;
    if (!e.Ready()) {
        std::wstring m = e.name + L" has not passed verification.\n\nRun Recheck first.";
        MessageBoxW(g_main, m.c_str(), L"Studio not ready", MB_OK | MB_ICONWARNING);
        return;
    }
    SECURITY_ATTRIBUTES sa = { sizeof(sa), NULL, TRUE };
    HANDLE rd = NULL, wr = NULL;
    if (!CreatePipe(&rd, &wr, &sa, 0)) return;
    SetHandleInformation(rd, HANDLE_FLAG_INHERIT, 0);
    HANDLE nul = CreateFileW(L"NUL", GENERIC_READ, FILE_SHARE_READ | FILE_SHARE_WRITE, &sa, OPEN_EXISTING, 0, NULL);

    STARTUPINFOW si = {};
    si.cb = sizeof(si);
    si.dwFlags = STARTF_USESTDHANDLES | STARTF_USESHOWWINDOW;
    si.wShowWindow = SW_HIDE;
    si.hStdInput = nul;
    si.hStdOutput = wr;
    si.hStdError = wr;
    PROCESS_INFORMATION pi = {};
    std::wstring cmd = Q(e.python) + L" " + Q(e.script);
    std::vector<wchar_t> env = BuildEnv();
    BOOL ok = CreateProcessW(NULL, &cmd[0], NULL, NULL, TRUE,
                             CREATE_NO_WINDOW | CREATE_NEW_PROCESS_GROUP | CREATE_UNICODE_ENVIRONMENT,
                             env.data(), e.folder.c_str(), &si, &pi);
    DWORD le = GetLastError();
    CloseHandle(wr);
    if (nul != INVALID_HANDLE_VALUE) CloseHandle(nul);
    if (!ok) {
        CloseHandle(rd);
        e.status = L"ERROR";
        e.detail = L"Launch failed: " + ErrText(le);
        Log(e.name + L": launch failed \u2014 " + ErrText(le));
        InvalidateRect(g_main, NULL, FALSE);
        return;
    }
    CloseHandle(pi.hThread);
    if (e.proc) { CloseHandle(e.proc); e.proc = NULL; }
    e.proc = pi.hProcess;
    e.gen++;
    HANDLE dup = NULL;
    DuplicateHandle(GetCurrentProcess(), pi.hProcess, GetCurrentProcess(), &dup,
                    SYNCHRONIZE | PROCESS_QUERY_LIMITED_INFORMATION, FALSE, 0);
    Log(Fmt(L"Launching %ls (PID %lu).", e.name.c_str(), pi.dwProcessId));
    int gen = e.gen;
    std::wstring name = e.name;
    Spawn([i, gen, dup, rd, name]() { ReaderThread(i, gen, dup, rd, name); });
    RefreshVisibility(false);
}

static void StopEngine(int i) {
    Engine& e = g_eng[i];
    if (!e.Running()) return;
    Log(L"Stopping " + e.name + L"...");
    if (!TerminateProcess(e.proc, 1)) {
        Log(e.name + L": stop request failed \u2014 " + ErrText(GetLastError()));
        return;
    }
    InvalidateRect(g_main, NULL, FALSE);
}

static void HandleExit(ExitMsg* m) {
    if (m->idx >= 0 && m->idx < NENG) {
        Engine& e = g_eng[m->idx];
        if (e.proc && e.gen == m->gen) {      // ignore stale events from an older process
            CloseHandle(e.proc);
            e.proc = NULL;
            g_prevRunning[m->idx] = 0;
            Log(Fmt(L"%ls exited with code %d.", e.name.c_str(), (int)m->code));
            RefreshVisibility(false);
        }
    }
}

static bool Available(const Engine& e) { return e.Ready() && !e.Running() && !e.syncing && !e.checking; }

static void LaunchNextBatch() {
    if (g_closing) { g_batch.clear(); g_batchActive = false; return; }
    if (g_batch.empty()) {
        g_batchActive = false;
        Log(L"Batch launch sequence completed.");
        InvalidateRect(g_main, NULL, FALSE);
        return;
    }
    int i = g_batch.front();
    g_batch.erase(g_batch.begin());
    if (Available(g_eng[i])) LaunchEngine(i);
    SetTimer(g_main, T_BATCH, 450, NULL);
}

static void StartBatch(const std::vector<int>& targets) {
    if (g_batchActive || g_closing) return;
    if (targets.empty()) { Log(L"No eligible studios to launch."); return; }
    g_batch = targets;
    g_batchActive = true;
    Log(Fmt(L"Batch launch started: %d studio(s).", (int)targets.size()));
    LaunchNextBatch();
}

static bool FindUv(std::wstring& out) {
    std::wstring local = g_ws + L"\\.trex-tools\\uv.exe";
    if (IsFile(local)) { out = local; return true; }
    wchar_t buf[MAX_PATH] = {0};
    if (SearchPathW(NULL, L"uv.exe", NULL, MAX_PATH, buf, NULL)) { out = buf; return true; }
    return false;
}

static void SyncEngine(int i) {
    Engine& e = g_eng[i];
    if (g_closing || e.Running() || e.syncing || e.checking) return;
    std::wstring uv;
    if (!FindUv(uv)) {
        MessageBoxW(g_main, L"TrexStudio could not find UV.\n\nExpected it in .trex-tools or on PATH.",
                    L"UV not found", MB_OK | MB_ICONERROR);
        return;
    }
    e.syncing = true;
    Log(L"Starting uv sync for " + e.name + L".");
    std::wstring folder = e.folder;
    Spawn([i, uv, folder]() {
        RunResult r = RunCapture(Q(uv) + L" sync --locked --python 3.11", folder, INFINITE);
        SyncMsg* m = new SyncMsg;
        m->idx = i;
        if (!r.started) { m->code = -1; m->output = r.err; }
        else { m->code = (int)r.code; m->output = Trim(Widen(r.out)); }
        if (g_main) PostMessageW(g_main, WM_APP_SYNC, 0, (LPARAM)m); else delete m;
    });
    RefreshVisibility(false);
}

static void HandleSync(SyncMsg* m) {
    if (m->idx >= 0 && m->idx < NENG) {
        Engine& e = g_eng[m->idx];
        e.syncing = false;
        if (!m->output.empty()) {
            auto lines = SplitLines(m->output);
            size_t from = lines.size() > 12 ? lines.size() - 12 : 0;
            for (size_t k = from; k < lines.size(); k++)
                if (!Trim(lines[k]).empty()) Log(L"[" + e.name + L"] " + lines[k]);
        }
        if (m->code == 0) {
            Log(e.name + L": uv sync completed successfully.");
        } else {
            e.status = L"ERROR";
            e.detail = Fmt(L"uv sync failed with exit code %d", m->code);
            Log(Fmt(L"%ls: uv sync failed (exit code %d).", e.name.c_str(), m->code));
        }
    }
    bool any = false;
    for (auto& e : g_eng) if (e.syncing) any = true;
    RefreshVisibility(false);
    if (!any) StartVerification();   // recheck after sync
}

// ============================================================ activity console + footer
static void Log(const std::wstring& message) {
    SYSTEMTIME st;
    GetLocalTime(&st);
    std::wstring line = Fmt(L"%02d:%02d:%02d  ", st.wHour, st.wMinute, st.wSecond) + message + L"\r\n";
    if (g_console) {
        int len = GetWindowTextLengthW(g_console);
        if (len > 250000) {
            SendMessageW(g_console, EM_SETSEL, 0, 100000);
            SendMessageW(g_console, EM_REPLACESEL, FALSE, (LPARAM)L"");
            len = GetWindowTextLengthW(g_console);
        }
        SendMessageW(g_console, EM_SETSEL, len, len);
        SendMessageW(g_console, EM_REPLACESEL, FALSE, (LPARAM)line.c_str());
        SendMessageW(g_console, EM_SCROLLCARET, 0, 0);
    }
    g_footer = message.substr(0, 110);
    if (g_main) InvalidateRect(g_main, NULL, FALSE);
}

// ============================================================ GDI+ drawing kit
static std::unique_ptr<FontFamily> g_famUI, g_famMono;
struct Fonts { std::unique_ptr<Font> r8, b8, r9, b9, r10, b10, b13, b19, b20, r11, r16, m8; };
static Fonts F;
static StringFormat *g_fmtL = NULL, *g_fmtC = NULL, *g_fmtR = NULL, *g_fmtWrap = NULL;
static HDC g_measDC = NULL;
static Graphics* g_meas = NULL;

static Font* MkFont(FontFamily* fam, double pt, bool bold) {
    return new Font(fam, (REAL)(pt * 96.0 / 72.0 * g_sc), bold ? FontStyleBold : FontStyleRegular, UnitPixel);
}

static void InitDrawKit() {
    g_famUI.reset(new FontFamily(L"Segoe UI"));
    if (g_famUI->GetLastStatus() != Ok) g_famUI.reset(FontFamily::GenericSansSerif()->Clone());
    g_famMono.reset(new FontFamily(L"Consolas"));
    if (g_famMono->GetLastStatus() != Ok) g_famMono.reset(FontFamily::GenericMonospace()->Clone());
    FontFamily* u = g_famUI.get();
    F.r8.reset(MkFont(u, 8, false));   F.b8.reset(MkFont(u, 8, true));
    F.r9.reset(MkFont(u, 9, false));   F.b9.reset(MkFont(u, 9, true));
    F.r10.reset(MkFont(u, 10, false)); F.b10.reset(MkFont(u, 10, true));
    F.b13.reset(MkFont(u, 13, true));  F.b19.reset(MkFont(u, 19, true));
    F.b20.reset(MkFont(u, 20, true));  F.r11.reset(MkFont(u, 11, false));
    F.r16.reset(MkFont(u, 16, false)); F.m8.reset(MkFont(g_famMono.get(), 8, false));

    auto mk = [](StringAlignment a, bool wrap) {
        StringFormat* f = new StringFormat(StringFormat::GenericTypographic());
        f->SetAlignment(a);
        f->SetLineAlignment(wrap ? StringAlignmentNear : StringAlignmentCenter);
        f->SetFormatFlags(wrap ? StringFormatFlagsNoClip : (StringFormatFlagsNoWrap | StringFormatFlagsNoClip |
                                                            StringFormatFlagsMeasureTrailingSpaces));
        return f;
    };
    g_fmtL = mk(StringAlignmentNear, false);
    g_fmtC = mk(StringAlignmentCenter, false);
    g_fmtR = mk(StringAlignmentFar, false);
    g_fmtWrap = mk(StringAlignmentNear, true);

    HDC sd = GetDC(NULL);
    g_measDC = CreateCompatibleDC(sd);
    ReleaseDC(NULL, sd);
    g_meas = new Graphics(g_measDC);
}

static void FreeDrawKit() {
    delete g_meas; g_meas = NULL;
    if (g_measDC) DeleteDC(g_measDC);
    delete g_fmtL; delete g_fmtC; delete g_fmtR; delete g_fmtWrap;
    g_fmtL = g_fmtC = g_fmtR = g_fmtWrap = NULL;
    F = Fonts();
    g_famUI.reset();
    g_famMono.reset();
}

static float TextW(const std::wstring& s, Font* f) {
    RectF b;
    g_meas->MeasureString(s.c_str(), -1, f, PointF(0, 0), g_fmtL, &b);
    return b.Width;
}

static void TxtL(Graphics& g, const std::wstring& s, Font* f, unsigned c, float x, float cy) {
    SolidBrush b(Col(c));
    g.DrawString(s.c_str(), -1, f, RectF(x, cy - 40.f * (float)g_sc, 2000.f * (float)g_sc, 80.f * (float)g_sc), g_fmtL, &b);
}
static void TxtC(Graphics& g, const std::wstring& s, Font* f, unsigned c, float x, float cy) {
    SolidBrush b(Col(c));
    g.DrawString(s.c_str(), -1, f, RectF(x - 1000.f * (float)g_sc, cy - 40.f * (float)g_sc, 2000.f * (float)g_sc, 80.f * (float)g_sc), g_fmtC, &b);
}
static void TxtR(Graphics& g, const std::wstring& s, Font* f, unsigned c, float x, float cy) {
    SolidBrush b(Col(c));
    g.DrawString(s.c_str(), -1, f, RectF(x - 2000.f * (float)g_sc, cy - 40.f * (float)g_sc, 2000.f * (float)g_sc, 80.f * (float)g_sc), g_fmtR, &b);
}

static void RRPath(GraphicsPath& p, float x, float y, float w, float h, float r) {
    float d = r * 2;
    if (d > w) d = w;
    if (d > h) d = h;
    if (d < 0.5f) { p.AddRectangle(RectF(x, y, w, h)); return; }
    p.AddArc(x, y, d, d, 180, 90);
    p.AddArc(x + w - d, y, d, d, 270, 90);
    p.AddArc(x + w - d, y + h - d, d, d, 0, 90);
    p.AddArc(x, y + h - d, d, d, 90, 90);
    p.CloseFigure();
}
static void FillRR(Graphics& g, float x, float y, float w, float h, float r, unsigned fill, int a = 255) {
    if (w < 1 || h < 1) return;
    GraphicsPath p;
    RRPath(p, x, y, w, h, r);
    SolidBrush b(Col(fill, a));
    g.FillPath(&b, &p);
}
static void FillRRO(Graphics& g, float x, float y, float w, float h, float r, unsigned fill, unsigned outline) {
    float o = std::max(1.0f, (float)std::floor(g_sc));
    FillRR(g, x, y, w, h, r, outline);
    FillRR(g, x + o, y + o, w - 2 * o, h - 2 * o, std::max(r - o, 0.f), fill);
}
static void CardShadow(Graphics& g, float x, float y, float w, float h, float r) {
    const Theme& T = *g_T;
    for (int k = 6; k >= 1; --k) {
        float e = k * 0.9f * (float)g_sc;
        FillRR(g, x - e, y - e + 3.f * (float)g_sc, w + 2 * e, h + 2 * e, r + e, T.shadow, (int)(T.shadowA * 0.14));
    }
}

// ============================================================ hit testing / layout
struct Hit { RECT r; int id; bool enabled; bool clip; };
static std::vector<Hit> g_hits;
static int g_hover = 0, g_down = 0;
static bool g_tracking = false;

enum {
    H_THEME = 1, H_WORKSPACE, H_RECHECK, H_LAUNCHALL, H_LAUNCHSEL, H_SELALL, H_CLEARSEL,
    H_TOGGLECON, H_CLEARCON, H_SEARCHX, H_SEG = 20,
    H_CHECK = 1000, H_LAUNCH = 2000, H_STOP = 3000, H_SYNC = 4000
};

struct Layout {
    int W = 0, H = 0;
    RECT theme, ws, recheck;
    int verRight = 0;
    RECT search, launchAll, launchSel, selAll, clearSel;
    RECT seg; int segW[4];
    RECT area, sb;
    RECT con, conClear, conEdit;
    RECT foot, footToggle;
};
static Layout L;
static const wchar_t* SEGL[4] = { L"All", L"Ready", L"Running", L"Issues" };

static RECT RC(int l, int t, int r, int b) { RECT x = { l, t, r, b }; return x; }
static int BtnW(const std::wstring& t, int padx, Font* f) { return (int)std::ceil(TextW(t, f)) + S(padx) * 2; }

static void UpdateContent() {
    int aw = L.area.right - L.area.left;
    double designW = aw / g_sc;
    g_cols = designW < 800 ? 1 : (designW < 1260 ? 2 : 3);
    int rows = ((int)g_visible.size() + g_cols - 1) / g_cols;
    g_contentH = rows * S(188);
    int ah = L.area.bottom - L.area.top;
    int maxS = std::max(0, g_contentH - ah);
    g_scroll = std::max(0, std::min(g_scroll, maxS));
}

static void Relayout() {
    if (!g_main || !g_search) return;
    RECT rc;
    GetClientRect(g_main, &rc);
    int W = rc.right, H = rc.bottom;
    if (W <= 0 || H <= 0) return;
    L.W = W; L.H = H;

    int hh = S(90), bh = S(38), by = (hh - bh) / 2, x = W - S(24);
    std::wstring themeTxt = g_isDark ? L"Light mode" : L"Dark mode";
    int w = BtnW(L"Recheck", 18, F.b9.get());           L.recheck = RC(x - w, by, x, by + bh); x -= w + S(8);
    w = BtnW(L"Open Workspace", 18, F.b9.get());        L.ws = RC(x - w, by, x, by + bh);      x -= w + S(8);
    w = BtnW(themeTxt, 18, F.b9.get());                 L.theme = RC(x - w, by, x, by + bh);   x -= w + S(18);
    L.verRight = x;

    int ty = S(91) + S(20), th = S(42);
    int r = W - S(22) - S(3);
    w = BtnW(L"Clear", 18, F.b9.get());                 L.clearSel = RC(r - w, ty, r, ty + th);  r -= w + S(6);
    w = BtnW(L"Select All", 18, F.b9.get());            L.selAll = RC(r - w, ty, r, ty + th);    r -= w + S(13);
    w = BtnW(L"Launch Selected", 20, F.b9.get());       L.launchSel = RC(r - w, ty, r, ty + th); r -= w + S(6);
    w = BtnW(L"Launch All", 22, F.b9.get());            L.launchAll = RC(r - w, ty, r, ty + th);
    int ctlLeft = L.launchAll.left - S(3);
    L.search = RC(S(22), ty, std::max<int>(S(200), ctlLeft - S(14)), ty + th);

    int rowTop = ty + th + S(6) + S(8), rowH = S(38);
    int total = S(8);
    for (int i = 0; i < 4; i++) { L.segW[i] = (int)std::ceil(TextW(SEGL[i], F.b9.get())) + S(32); total += L.segW[i]; }
    L.seg = RC(W - S(24) - total, rowTop, W - S(24), rowTop + rowH);
    int areaTop = rowTop + rowH + S(8);

    int footTop = H - S(36);
    L.foot = RC(0, footTop, W, H);
    std::wstring tg = g_conVisible ? L"Hide Activity" : L"Show Activity";
    int tw = (int)std::ceil(TextW(tg, F.b8.get()));
    L.footToggle = RC(W - S(22) - tw - S(8), footTop, W - S(14), H);

    int conBottom = footTop - S(10), conTop = conBottom - S(210);
    L.con = RC(S(22), conTop, W - S(22), conBottom);
    int in = S(14);
    int cw = (int)std::ceil(TextW(L"Clear", F.b8.get())) + S(14) * 2;
    L.conClear = RC(L.con.right - in - cw, L.con.top + in, L.con.right - in, L.con.top + in + S(26));
    L.conEdit = RC(L.con.left + in, L.con.top + in + S(26) + S(6), L.con.right - in, L.con.bottom - in);

    int areaBottom = (g_conVisible ? conTop : footTop) - S(6);
    L.area = RC(S(14), areaTop, W - S(30), std::max(areaTop + S(40), areaBottom));
    L.sb = RC(W - S(26), L.area.top + S(6), W - S(14), L.area.bottom - S(6));

    // child controls
    int eh = S(20);
    MoveWindow(g_search, L.search.left + S(40), L.search.top + (th - eh) / 2,
               std::max(S(40), (L.search.right - L.search.left) - S(40) - S(36)), eh, TRUE);
    MoveWindow(g_console, L.conEdit.left, L.conEdit.top, L.conEdit.right - L.conEdit.left,
               std::max(S(20), L.conEdit.bottom - L.conEdit.top), TRUE);
    ShowWindow(g_console, g_conVisible ? SW_SHOW : SW_HIDE);

    UpdateContent();
    InvalidateRect(g_main, NULL, FALSE);
}

static void RefreshVisibility(bool resetScroll) {
    wchar_t buf[256] = {0};
    if (g_search) GetWindowTextW(g_search, buf, 255);
    std::wstring q = Trim(buf);
    for (auto& c : q) c = (wchar_t)towlower(c);
    g_visible.clear();
    for (int i = 0; i < NENG; i++) {
        const Engine& e = g_eng[i];
        std::wstring nm = e.name, ds = e.desc;
        for (auto& c : nm) c = (wchar_t)towlower(c);
        for (auto& c : ds) c = (wchar_t)towlower(c);
        bool ms = q.empty() || nm.find(q) != std::wstring::npos || ds.find(q) != std::wstring::npos;
        bool mf = true;
        if (g_filter == 1) mf = e.Ready();
        else if (g_filter == 2) mf = e.Running();
        else if (g_filter == 3) mf = e.Issue();
        if (ms && mf) g_visible.push_back(i);
    }
    if (resetScroll) g_scroll = 0;
    UpdateContent();
    if (g_main) InvalidateRect(g_main, NULL, FALSE);
}

// ============================================================ painting
static void DrawBtn(Graphics& g, RECT r, const std::wstring& text, int kind, Font* font, bool en, int id,
                    bool clip = false) {
    const Theme& T = *g_T;
    bool hov = en && g_hover == id, dn = hov && g_down == id;
    unsigned fill = en ? ((hov || dn) ? T.btnHover[kind] : T.btnBg[kind]) : T.btnDisBg;
    unsigned fg = en ? T.btnFg[kind] : T.btnDisFg;
    float w = (float)(r.right - r.left), h = (float)(r.bottom - r.top);
    float rad = std::max(8.f, std::floor(h / (float)g_sc * 0.32f)) * (float)g_sc;
    if (en && kind == KB_GHOST) FillRRO(g, (float)r.left, (float)r.top, w, h, rad, fill, T.ghostLine);
    else FillRR(g, (float)r.left, (float)r.top, w, h, rad, fill);
    TxtC(g, text, font, fg, r.left + w / 2, r.top + h / 2 + (dn ? 1.f : 0.f));
    if (id) { Hit ht = { r, id, en, clip }; g_hits.push_back(ht); }
}

struct View {
    std::wstring status, detail;
    int pill = P_NEUTRAL;
    bool running = false, launch = false, stop = false, sync = false;
};

static View GetView(const Engine& e) {
    View v;
    v.status = e.status;
    v.detail = e.detail;
    bool run = e.Running();
    v.running = run;
    if (run) { v.status = L"RUNNING"; v.detail = L"Studio process is active"; v.pill = P_RUN; }
    else if (e.syncing) { v.status = L"SYNCING"; v.detail = L"Updating environment with uv"; v.pill = P_INFO; }
    else if (e.checking) { v.status = L"CHECKING"; v.detail = L"Verifying Python and Tkinter"; v.pill = P_INFO; }
    else if (e.Ready()) v.pill = P_READY;
    else if (e.Issue()) v.pill = P_ISSUE;
    else v.pill = P_NEUTRAL;
    v.launch = e.Ready() && !run && !e.syncing && !e.checking && !g_closing;
    v.stop = run && !g_closing;
    v.sync = !run && !e.syncing && !e.checking && !g_closing;
    return v;
}

static void DrawCard(Graphics& g, int ei, int x, int y, int cw, int ch) {
    const Theme& T = *g_T;
    const Engine& e = g_eng[ei];
    View v = GetView(e);
    int m = S(8);
    float bw = (float)(cw - 2 * m), bh = (float)(ch - 2 * m);

    CardShadow(g, (float)(x + m), (float)(y + m), bw, bh, 18.f * (float)g_sc);
    FillRRO(g, (float)(x + m), (float)(y + m), bw, bh, 18.f * (float)g_sc, T.card,
            v.running ? T.accent : T.cardBorder);

    // checkbox
    {
        int cs = S(20);
        RECT r = RC(x + m + S(18), y + m + S(17), x + m + S(18) + cs, y + m + S(17) + cs);
        bool hov = g_hover == H_CHECK + ei;
        if (e.selected) {
            FillRR(g, (float)r.left, (float)r.top, (float)cs, (float)cs, 6.f * (float)g_sc, T.accent);
            Pen pen(Col(T.accentFg), std::max(2.f, 2.f * (float)g_sc));
            pen.SetStartCap(LineCapRound); pen.SetEndCap(LineCapRound); pen.SetLineJoin(LineJoinRound);
            PointF pts[3] = { PointF(r.left + cs * 0.27f, r.top + cs * 0.52f), PointF(r.left + cs * 0.43f, r.top + cs * 0.69f),
                              PointF(r.left + cs * 0.74f, r.top + cs * 0.33f) };
            g.DrawLines(&pen, pts, 3);
        } else {
            FillRRO(g, (float)r.left, (float)r.top, (float)cs, (float)cs, 6.f * (float)g_sc, T.input,
                    hov ? T.accent : T.checkLine);
        }
        Hit ht = { r, H_CHECK + ei, true, true };
        g_hits.push_back(ht);
    }

    // name
    TxtL(g, e.name, F.b13.get(), T.text, (float)(x + m + S(50)), (float)(y + m + S(27)));

    // status pill
    {
        bool dot = v.pill != P_NEUTRAL;
        float tw = TextW(v.status, F.b8.get());
        float pw = tw + S(24) + (dot ? S(12) : 0), ph = (float)S(24);
        float px = x + cw - m - S(18) - pw, py = (float)(y + m + S(15));
        FillRR(g, px, py, pw, ph, ph / 2, T.pillBg[v.pill]);
        float tx = px + S(12);
        if (dot) {
            SolidBrush b(Col(T.pillFg[v.pill]));
            g.FillEllipse(&b, tx, py + ph / 2 - S(3), (REAL)S(6), (REAL)S(6));
            tx += S(12);
        }
        TxtL(g, v.status, F.b8.get(), T.pillFg[v.pill], tx, py + ph / 2);
    }

    // description + divider
    TxtL(g, e.desc, F.r9.get(), T.secondary, (float)(x + m + S(20)), (float)(y + m + S(60)));
    {
        Pen pen(Col(T.cardBorder), 1.f);
        g.DrawLine(&pen, (REAL)(x + m + S(20)), (REAL)(y + m + S(78)), (REAL)(x + cw - m - S(20)), (REAL)(y + m + S(78)));
    }

    // detail (max two lines)
    {
        std::wstring d = v.detail;
        for (auto& c : d) if (c == L'\n' || c == L'\r') c = L' ';
        if (d.size() > 130) d = d.substr(0, 127) + L"\u2026";
        SolidBrush b(Col(T.muted));
        RectF rf((REAL)(x + m + S(20)), (REAL)(y + m + S(88)), (REAL)(bw - S(40)), (REAL)S(32));
        g.DrawString(d.c_str(), -1, F.m8.get(), rf, g_fmtWrap, &b);
    }

    // buttons
    int top = y + ch - m - S(16) - S(36);
    DrawBtn(g, RC(x + m + S(18), top, x + m + S(18) + S(100), top + S(36)), L"Launch", KB_PRIMARY, F.b9.get(),
            v.launch, H_LAUNCH + ei, true);
    DrawBtn(g, RC(x + m + S(18) + S(108), top, x + m + S(18) + S(108) + S(80), top + S(36)), L"Stop", KB_DANGER,
            F.b9.get(), v.stop, H_STOP + ei, true);
    int sr = x + cw - m - S(18);
    DrawBtn(g, RC(sr - S(88), top + S(3), sr, top + S(3) + S(30)), L"uv Sync", KB_GHOST, F.b8.get(), v.sync,
            H_SYNC + ei, true);
}

static bool Thumb(int& y1, int& y2) {
    int h = L.sb.bottom - L.sb.top;
    int ah = L.area.bottom - L.area.top;
    if (g_contentH <= ah || h <= 0) return false;
    double lo = (double)g_scroll / g_contentH, hi = (double)(g_scroll + ah) / g_contentH;
    y1 = L.sb.top + (int)(lo * h);
    y2 = L.sb.top + (int)(hi * h);
    if (y2 - y1 < S(36)) y2 = y1 + S(36);
    return true;
}

static void PaintArea(Graphics& g) {
    const Theme& T = *g_T;
    RECT a = L.area;
    int aw = a.right - a.left, ah = a.bottom - a.top;
    if (aw <= 0 || ah <= 0) return;
    g.SetClip(Rect(a.left, a.top, aw, ah));
    int cw = aw / g_cols, ch = S(188);
    if (g_visible.empty()) {
        TxtC(g, L"No studios match this view.", F.r11.get(), T.muted, (float)(a.left + aw / 2), (float)(a.top + S(80)));
    }
    for (size_t k = 0; k < g_visible.size(); ++k) {
        int col = (int)k % g_cols, row = (int)k / g_cols;
        int x = a.left + col * cw, y = a.top + row * ch - g_scroll;
        if (y + ch < a.top || y > a.bottom) continue;
        DrawCard(g, g_visible[k], x, y, cw, ch);
    }
    g.ResetClip();

    int y1, y2;
    if (Thumb(y1, y2)) {
        bool hot = g_dragSb || g_hover == -1;
        Pen pen(Col(hot ? T.thumbHover : T.thumb), 6.f * (float)g_sc);
        pen.SetStartCap(LineCapRound); pen.SetEndCap(LineCapRound);
        float cx = (L.sb.left + L.sb.right) / 2.f;
        g.DrawLine(&pen, cx, (REAL)(y1 + S(4)), cx, (REAL)(y2 - S(4)));
    }
}

static bool AnySelectedReady() {
    for (auto& e : g_eng) if (e.selected && Available(e)) return true;
    return false;
}
static bool AnyAvailable() {
    for (auto& e : g_eng) if (Available(e)) return true;
    return false;
}

static void PaintHeader(Graphics& g) {
    const Theme& T = *g_T;
    int W = L.W, hh = S(90);
    SolidBrush hb(Col(T.header));
    g.FillRectangle(&hb, 0, 0, W, hh);
    SolidBrush lb(Col(T.cardBorder));
    g.FillRectangle(&lb, 0, hh, W, std::max(1, S(1)));

    int ls = S(46), lx = S(26), ly = (hh - ls) / 2;
    FillRR(g, (float)lx, (float)ly, (float)ls, (float)ls, 14.f * (float)g_sc, T.accent);
    TxtC(g, L"T", F.b20.get(), T.accentFg, lx + ls / 2.f, ly + ls / 2.f - 1);

    float tx = (float)(lx + ls + S(14));
    float t1 = TextW(L"TREX", F.b19.get());
    TxtL(g, L"TREX", F.b19.get(), T.text, tx, (float)S(37));
    TxtL(g, L"STUDIO", F.b19.get(), T.accent, tx + t1 + S(2), (float)S(37));
    TxtL(g, L"Your TTS fleet. One control center.", F.r9.get(), T.secondary, tx, (float)S(61));

    TxtR(g, std::wstring(L"MANAGER  \u00b7  v") + APP_VERSION, F.b8.get(), T.muted, (float)L.verRight, hh / 2.f);
    DrawBtn(g, L.theme, g_isDark ? L"Light mode" : L"Dark mode", KB_GHOST, F.b9.get(), true, H_THEME);
    DrawBtn(g, L.ws, L"Open Workspace", KB_NEUTRAL, F.b9.get(), true, H_WORKSPACE);
    DrawBtn(g, L.recheck, L"Recheck", KB_NEUTRAL, F.b9.get(), true, H_RECHECK);
}

static void PaintToolbar(Graphics& g) {
    const Theme& T = *g_T;
    // search field
    RECT s = L.search;
    float sw = (float)(s.right - s.left), sh = (float)(s.bottom - s.top);
    FillRRO(g, (float)s.left, (float)s.top, sw, sh, 14.f * (float)g_sc, T.input,
            g_searchFocus ? T.accent : T.inputBorder);
    unsigned ic = g_searchFocus ? T.accent : T.muted;
    float cx = s.left + S(22), cy = s.top + sh / 2 - 1;
    Pen pen(Col(ic), std::max(2.f, 2.f * (float)g_sc));
    pen.SetStartCap(LineCapRound); pen.SetEndCap(LineCapRound);
    g.DrawEllipse(&pen, cx - S(7), cy - S(7), (REAL)S(10), (REAL)S(10));
    g.DrawLine(&pen, cx + S(2), cy + S(2), cx + S(8), cy + S(8));
    if (GetWindowTextLengthW(g_search) > 0) {
        RECT xr = RC(s.right - S(34), s.top + (int)(sh / 2) - S(14), s.right - S(6), s.top + (int)(sh / 2) + S(14));
        TxtC(g, L"\u00d7", F.r16.get(), g_hover == H_SEARCHX ? T.accent : T.muted, (float)(s.right - S(20)), s.top + sh / 2 - 1);
        Hit ht = { xr, H_SEARCHX, true, false };
        g_hits.push_back(ht);
    }

    DrawBtn(g, L.launchAll, L"Launch All", KB_PRIMARY, F.b9.get(), AnyAvailable() && !g_closing, H_LAUNCHALL);
    DrawBtn(g, L.launchSel, L"Launch Selected", KB_NEUTRAL, F.b9.get(), AnySelectedReady() && !g_closing, H_LAUNCHSEL);
    DrawBtn(g, L.selAll, L"Select All", KB_GHOST, F.b9.get(), true, H_SELALL);
    DrawBtn(g, L.clearSel, L"Clear", KB_GHOST, F.b9.get(), true, H_CLEARSEL);
}

static void PaintStatusRow(Graphics& g) {
    const Theme& T = *g_T;
    int total = NENG, ready = 0, running = 0, issues = 0, checking = 0, syncing = 0;
    for (auto& e : g_eng) {
        if (e.Ready()) ready++;
        if (e.Running()) running++;
        if (e.Issue()) issues++;
        if (e.checking) checking++;
        if (e.syncing) syncing++;
    }
    struct Item { const wchar_t* label; int n; int tok; };   // tok: -1 none, else pill index
    std::vector<Item> items = { { L"studios", total, -1 }, { L"ready", ready, P_READY },
                                { L"running", running, P_RUN }, { L"issues", issues, P_ISSUE } };
    if (checking) items.push_back({ L"checking", checking, P_INFO });
    if (syncing) items.push_back({ L"syncing", syncing, P_INFO });

    float x = (float)(S(24) + S(2));
    float cy = (L.seg.top + L.seg.bottom) / 2.f;
    for (auto& it : items) {
        if (it.tok >= 0) {
            SolidBrush b(Col(T.pillFg[it.tok]));
            g.FillEllipse(&b, x, cy - S(4), (REAL)S(8), (REAL)S(8));
            x += S(14);
        }
        std::wstring num = Fmt(L"%d", it.n);
        TxtL(g, num, F.b10.get(), T.text, x, cy);
        x += TextW(num, F.b10.get()) + S(5);
        TxtL(g, it.label, F.r9.get(), T.secondary, x, cy);
        x += TextW(it.label, F.r9.get()) + S(24);
    }

    // segmented filter
    int h = L.seg.bottom - L.seg.top;
    FillRR(g, (float)L.seg.left, (float)L.seg.top, (float)(L.seg.right - L.seg.left), (float)h, h / 2.f, T.segBg);
    int sx = L.seg.left + S(4);
    for (int i = 0; i < 4; i++) {
        RECT r = RC(sx, L.seg.top, sx + L.segW[i], L.seg.bottom);
        bool active = g_filter == i, hov = g_hover == H_SEG + i;
        if (active) {
            float ih = (float)(h - S(8));
            FillRRO(g, (float)r.left, (float)(L.seg.top + S(4)), (float)L.segW[i], ih, ih / 2, T.segSel, T.segLine);
        }
        TxtC(g, SEGL[i], F.b9.get(), (active || hov) ? T.text : T.secondary, (r.left + r.right) / 2.f,
             (r.top + r.bottom) / 2.f);
        Hit ht = { r, H_SEG + i, true, false };
        g_hits.push_back(ht);
        sx += L.segW[i];
    }
}

static void PaintConsole(Graphics& g) {
    if (!g_conVisible) return;
    const Theme& T = *g_T;
    RECT c = L.con;
    FillRRO(g, (float)c.left, (float)c.top, (float)(c.right - c.left), (float)(c.bottom - c.top), 16.f * (float)g_sc,
            T.console, T.cardBorder);
    TxtL(g, L"ACTIVITY", F.b8.get(), T.consoleMuted, (float)(c.left + S(14)), (float)(c.top + S(14) + S(13)));
    DrawBtn(g, L.conClear, L"Clear", KB_CONSOLE, F.b8.get(), true, H_CLEARCON);
}

static void PaintFooter(Graphics& g) {
    const Theme& T = *g_T;
    RECT f = L.foot;
    SolidBrush b(Col(T.header));
    g.FillRectangle(&b, f.left, f.top, f.right - f.left, f.bottom - f.top);
    float cy = (f.top + f.bottom) / 2.f;
    TxtL(g, g_footer, F.r8.get(), T.secondary, (float)S(22), cy);
    bool hov = g_hover == H_TOGGLECON;
    TxtR(g, g_conVisible ? L"Hide Activity" : L"Show Activity", F.b8.get(), hov ? T.accentHover : T.accent,
         (float)(f.right - S(22)), cy);
    Hit ht = { L.footToggle, H_TOGGLECON, true, false };
    g_hits.push_back(ht);
}

static void PaintAll(HDC dc, int W, int H) {
    Graphics g(dc);
    g.SetSmoothingMode(SmoothingModeAntiAlias);
    g.SetPixelOffsetMode(PixelOffsetModeHalf);
    g.SetTextRenderingHint(TextRenderingHintClearTypeGridFit);
    g_hits.clear();
    SolidBrush bg(Col(g_T->bg));
    g.FillRectangle(&bg, 0, 0, W, H);
    PaintArea(g);
    PaintHeader(g);
    PaintToolbar(g);
    PaintStatusRow(g);
    PaintConsole(g);
    PaintFooter(g);
}

// double buffer
static HDC g_bufDC = NULL;
static HBITMAP g_bufBmp = NULL, g_bufOld = NULL;
static int g_bufW = 0, g_bufH = 0;

static void OnPaint(HWND h) {
    PAINTSTRUCT ps;
    HDC hdc = BeginPaint(h, &ps);
    RECT rc;
    GetClientRect(h, &rc);
    int W = rc.right, H = rc.bottom;
    if (W > 0 && H > 0) {
        if (!g_bufDC || W != g_bufW || H != g_bufH) {
            if (g_bufDC) {
                SelectObject(g_bufDC, g_bufOld);
                DeleteObject(g_bufBmp);
                DeleteDC(g_bufDC);
            }
            g_bufDC = CreateCompatibleDC(hdc);
            g_bufBmp = CreateCompatibleBitmap(hdc, W, H);
            g_bufOld = (HBITMAP)SelectObject(g_bufDC, g_bufBmp);
            g_bufW = W; g_bufH = H;
        }
        PaintAll(g_bufDC, W, H);
        BitBlt(hdc, 0, 0, W, H, g_bufDC, 0, 0, SRCCOPY);
    }
    EndPaint(h, &ps);
}

// ============================================================ input
static int HitAt(int x, int y) {
    POINT p = { x, y };
    for (auto& h : g_hits) {
        if (!PtInRect(&h.r, p)) continue;
        if (h.clip && !PtInRect(&L.area, p)) continue;
        return h.id;
    }
    return 0;
}
static bool HitEnabled(int id) {
    for (auto& h : g_hits) if (h.id == id) return h.enabled;
    return false;
}

static void ApplyThemeBrushes() {
    if (g_brInput) DeleteObject(g_brInput);
    if (g_brCons) DeleteObject(g_brCons);
    g_brInput = CreateSolidBrush(CR(g_T->input));
    g_brCons = CreateSolidBrush(CR(g_T->console));
    if (g_search) InvalidateRect(g_search, NULL, TRUE);
    if (g_console) InvalidateRect(g_console, NULL, TRUE);
}

static void ToggleTheme() {
    g_isDark = !g_isDark;
    g_T = g_isDark ? &g_dark : &g_light;
    SaveThemeSetting();
    ApplyThemeBrushes();
    Relayout();
}

static void OpenWorkspace() {
    HINSTANCE r = ShellExecuteW(g_main, L"open", g_ws.c_str(), NULL, NULL, SW_SHOWNORMAL);
    if ((INT_PTR)r <= 32) MessageBoxW(g_main, L"Could not open the workspace folder.", L"Workspace error", MB_OK | MB_ICONERROR);
}

static void CloseApp() {
    if (g_closing) return;
    std::vector<int> running;
    for (int i = 0; i < NENG; i++) if (g_eng[i].Running()) running.push_back(i);
    if (!running.empty()) {
        std::wstring m = Fmt(L"%d studio(s) are still running.\n\n"
                             L"Yes  \u2014 Close TrexStudio and leave them running.\n"
                             L"No   \u2014 Close TrexStudio and stop them.\n"
                             L"Cancel \u2014 Return to TrexStudio.", (int)running.size());
        int c = MessageBoxW(g_main, m.c_str(), L"Studios are running", MB_YESNOCANCEL | MB_ICONQUESTION);
        if (c == IDCANCEL) return;
        if (c == IDNO) for (int i : running) TerminateProcess(g_eng[i].proc, 1);
    }
    g_closing = true;
    Log(L"TrexStudio shutting down.");
    DestroyWindow(g_main);
}

static void Activate(int id) {
    if (id == H_THEME) ToggleTheme();
    else if (id == H_WORKSPACE) OpenWorkspace();
    else if (id == H_RECHECK) StartVerification();
    else if (id == H_LAUNCHALL) {
        std::vector<int> t;
        for (int i = 0; i < NENG; i++) if (Available(g_eng[i])) t.push_back(i);
        StartBatch(t);
    } else if (id == H_LAUNCHSEL) {
        std::vector<int> t;
        for (int i = 0; i < NENG; i++) if (g_eng[i].selected && Available(g_eng[i])) t.push_back(i);
        StartBatch(t);
    } else if (id == H_SELALL) {
        for (int i : g_visible) if (g_eng[i].Ready() && !g_eng[i].Running()) g_eng[i].selected = true;
    } else if (id == H_CLEARSEL) {
        for (auto& e : g_eng) e.selected = false;
    } else if (id == H_TOGGLECON) {
        g_conVisible = !g_conVisible;
        Relayout();
        if (g_conVisible) SendMessageW(g_console, EM_SCROLLCARET, 0, 0);
    } else if (id == H_CLEARCON) {
        SetWindowTextW(g_console, L"");
    } else if (id == H_SEARCHX) {
        SetWindowTextW(g_search, L"");
        SetFocus(g_search);
    } else if (id >= H_SEG && id < H_SEG + 4) {
        g_filter = id - H_SEG;
        RefreshVisibility(true);
    } else if (id >= H_CHECK && id < H_CHECK + NENG) {
        g_eng[id - H_CHECK].selected = !g_eng[id - H_CHECK].selected;
    } else if (id >= H_LAUNCH && id < H_LAUNCH + NENG) {
        LaunchEngine(id - H_LAUNCH);
    } else if (id >= H_STOP && id < H_STOP + NENG) {
        StopEngine(id - H_STOP);
    } else if (id >= H_SYNC && id < H_SYNC + NENG) {
        SyncEngine(id - H_SYNC);
    }
    InvalidateRect(g_main, NULL, FALSE);
}

static void ScrollTo(int v) {
    int maxS = std::max(0, g_contentH - (L.area.bottom - L.area.top));
    g_scroll = std::max(0, std::min(v, maxS));
    InvalidateRect(g_main, NULL, FALSE);
}

// search box: paints a "Search studios..." placeholder while it is empty
static LRESULT CALLBACK SearchProc(HWND h, UINT m, WPARAM w, LPARAM l) {
    LRESULT r = CallWindowProcW(g_oldSearch, h, m, w, l);
    if ((m == WM_PAINT || m == WM_SETFOCUS || m == WM_KILLFOCUS) && GetWindowTextLengthW(h) == 0) {
        HDC dc = GetDC(h);
        if (dc) {
            HGDIOBJ old = SelectObject(dc, g_hfEdit);
            SetBkMode(dc, TRANSPARENT);
            SetTextColor(dc, CR(g_T->muted));
            RECT rc;
            GetClientRect(h, &rc);
            TextOutW(dc, 2, 0, L"Search studios\u2026", 15);
            SelectObject(dc, old);
            ReleaseDC(h, dc);
        }
    }
    return r;
}

static LRESULT CALLBACK MainProc(HWND h, UINT m, WPARAM w, LPARAM l) {
    switch (m) {
    case WM_CREATE: {
        g_main = h;
        g_hfEdit = CreateFontW(-S(13.4), 0, 0, 0, FW_NORMAL, FALSE, FALSE, FALSE, DEFAULT_CHARSET, OUT_DEFAULT_PRECIS,
                               CLIP_DEFAULT_PRECIS, CLEARTYPE_QUALITY, DEFAULT_PITCH, L"Segoe UI");
        g_hfMono = CreateFontW(-S(12), 0, 0, 0, FW_NORMAL, FALSE, FALSE, FALSE, DEFAULT_CHARSET, OUT_DEFAULT_PRECIS,
                               CLIP_DEFAULT_PRECIS, CLEARTYPE_QUALITY, FIXED_PITCH, L"Consolas");
        HINSTANCE hi = GetModuleHandleW(NULL);
        g_search = CreateWindowExW(0, L"EDIT", L"", WS_CHILD | WS_VISIBLE | ES_AUTOHSCROLL, 0, 0, 100, 20, h,
                                   (HMENU)(INT_PTR)101, hi, NULL);
        SendMessageW(g_search, WM_SETFONT, (WPARAM)g_hfEdit, TRUE);
        g_oldSearch = (WNDPROC)SetWindowLongPtrW(g_search, GWLP_WNDPROC, (LONG_PTR)SearchProc);
        g_console = CreateWindowExW(0, L"EDIT", L"", WS_CHILD | ES_MULTILINE | ES_READONLY | ES_AUTOVSCROLL | WS_VSCROLL,
                                    0, 0, 100, 100, h, (HMENU)(INT_PTR)102, hi, NULL);
        SendMessageW(g_console, WM_SETFONT, (WPARAM)g_hfMono, TRUE);
        SendMessageW(g_console, EM_SETLIMITTEXT, 1000000, 0);
        ApplyThemeBrushes();
        SetTimer(h, T_POLL, 1200, NULL);
        SetTimer(h, T_START, 250, NULL);
        return 0;
    }
    case WM_GETMINMAXINFO: {
        RECT r = { 0, 0, S(780), S(560) };
        AdjustWindowRect(&r, WS_OVERLAPPEDWINDOW, FALSE);
        ((MINMAXINFO*)l)->ptMinTrackSize.x = r.right - r.left;
        ((MINMAXINFO*)l)->ptMinTrackSize.y = r.bottom - r.top;
        return 0;
    }
    case WM_SIZE:
        if (w != SIZE_MINIMIZED) Relayout();
        return 0;
    case WM_ERASEBKGND:
        return 1;
    case WM_PAINT:
        OnPaint(h);
        return 0;
    case WM_CTLCOLOREDIT:
    case WM_CTLCOLORSTATIC: {
        HDC dc = (HDC)w;
        HWND ctl = (HWND)l;
        if (ctl == g_search) {
            SetTextColor(dc, CR(g_T->text));
            SetBkColor(dc, CR(g_T->input));
            return (LRESULT)g_brInput;
        }
        if (ctl == g_console) {
            SetTextColor(dc, CR(g_T->consoleFg));
            SetBkColor(dc, CR(g_T->console));
            return (LRESULT)g_brCons;
        }
        break;
    }
    case WM_COMMAND:
        if (LOWORD(w) == 101) {
            int code = HIWORD(w);
            if (code == EN_CHANGE) { RefreshVisibility(true); }
            else if (code == EN_SETFOCUS) { g_searchFocus = true; InvalidateRect(h, NULL, FALSE); }
            else if (code == EN_KILLFOCUS) { g_searchFocus = false; InvalidateRect(h, NULL, FALSE); }
        }
        return 0;
    case WM_MOUSEMOVE: {
        int x = GET_X_LPARAM(l), y = GET_Y_LPARAM(l);
        if (!g_tracking) {
            TRACKMOUSEEVENT t = { sizeof(t), TME_LEAVE, h, 0 };
            TrackMouseEvent(&t);
            g_tracking = true;
        }
        if (g_dragSb) {
            int hh = L.sb.bottom - L.sb.top;
            if (hh > 0) ScrollTo((int)((double)(y - g_dragOff - L.sb.top) / hh * g_contentH));
            return 0;
        }
        int id = HitAt(x, y);
        POINT p = { x, y };
        int y1, y2;
        if (!id && Thumb(y1, y2) && p.x >= L.sb.left && p.x <= L.sb.right && p.y >= y1 && p.y <= y2) id = -1;
        if (id != g_hover) { g_hover = id; InvalidateRect(h, NULL, FALSE); }
        return 0;
    }
    case WM_MOUSELEAVE:
        g_tracking = false;
        if (g_hover || g_down) { g_hover = 0; g_down = 0; InvalidateRect(h, NULL, FALSE); }
        return 0;
    case WM_SETCURSOR:
        if (LOWORD(l) == HTCLIENT && g_hover > 0 && HitEnabled(g_hover)) {
            SetCursor(LoadCursor(NULL, IDC_HAND));
            return TRUE;
        }
        break;
    case WM_LBUTTONDOWN: {
        int x = GET_X_LPARAM(l), y = GET_Y_LPARAM(l);
        SetFocus(h);
        int y1, y2;
        if (x >= L.sb.left - S(4) && x <= L.sb.right + S(4) && y >= L.sb.top && y <= L.sb.bottom && Thumb(y1, y2)) {
            if (y >= y1 && y <= y2) {
                g_dragSb = true;
                g_dragOff = y - y1;
                SetCapture(h);
            } else {
                int ah = L.area.bottom - L.area.top;
                ScrollTo(g_scroll + (y > y2 ? ah : -ah));
            }
            return 0;
        }
        int id = HitAt(x, y);
        g_down = (id > 0 && HitEnabled(id)) ? id : 0;
        InvalidateRect(h, NULL, FALSE);
        return 0;
    }
    case WM_LBUTTONUP: {
        if (g_dragSb) {
            g_dragSb = false;
            ReleaseCapture();
            InvalidateRect(h, NULL, FALSE);
            return 0;
        }
        int x = GET_X_LPARAM(l), y = GET_Y_LPARAM(l);
        int id = HitAt(x, y), was = g_down;
        g_down = 0;
        if (was && id == was) Activate(id);
        else InvalidateRect(h, NULL, FALSE);
        return 0;
    }
    case WM_MOUSEWHEEL: {
        POINT p = { GET_X_LPARAM(l), GET_Y_LPARAM(l) };
        ScreenToClient(h, &p);
        if (PtInRect(&L.area, p)) {
            int d = GET_WHEEL_DELTA_WPARAM(w);
            ScrollTo(g_scroll + (d > 0 ? -S(80) : S(80)));
        }
        return 0;
    }
    case WM_TIMER:
        if (w == T_POLL) {
            if (g_closing) return 0;
            bool changed = false;
            for (int i = 0; i < NENG; i++) {
                char run = g_eng[i].Running() ? 1 : 0;
                if (run != g_prevRunning[i]) { g_prevRunning[i] = run; changed = true; }
            }
            if (changed) RefreshVisibility(false);
        } else if (w == T_BATCH) {
            KillTimer(h, T_BATCH);
            LaunchNextBatch();
        } else if (w == T_START) {
            KillTimer(h, T_START);
            StartVerification();
        }
        return 0;
    case WM_APP_VERIFY: {
        VerifyOut* o = (VerifyOut*)l;
        HandleVerify(o);
        delete o;
        return 0;
    }
    case WM_APP_LOG: {
        std::wstring* s = (std::wstring*)l;
        Log(*s);
        delete s;
        return 0;
    }
    case WM_APP_EXIT: {
        ExitMsg* e = (ExitMsg*)l;
        HandleExit(e);
        delete e;
        return 0;
    }
    case WM_APP_SYNC: {
        SyncMsg* s = (SyncMsg*)l;
        HandleSync(s);
        delete s;
        return 0;
    }
    case WM_CLOSE:
        CloseApp();
        return 0;
    case WM_DESTROY:
        KillTimer(h, T_POLL);
        PostQuitMessage(0);
        return 0;
    }
    return DefWindowProcW(h, m, w, l);
}

// ============================================================ entry
// finds the first icon group in the exe so whatever icon you put in the .rc is used for the window / taskbar
struct IconName { bool found = false, isInt = false; WORD id = 0; wchar_t str[128] = {0}; };
static BOOL CALLBACK IconEnum(HMODULE, LPCWSTR, LPWSTR name, LONG_PTR p) {
    IconName* n = (IconName*)p;
    n->found = true;
    if (IS_INTRESOURCE(name)) { n->isInt = true; n->id = (WORD)(ULONG_PTR)name; }
    else { n->isInt = false; wcsncpy(n->str, name, 127); }
    return FALSE;
}

static void DiscoverWorkspace(const std::wstring& start) {
    auto hasEngines = [](const std::wstring& dir) {
        for (int i = 0; i < NENG; i++) if (IsDir(dir + L"\\" + CFG[i].name)) return true;
        return false;
    };
    std::wstring dir = start;
    for (int up = 0; up < 6; up++) {
        if (hasEngines(dir)) { g_ws = dir; return; }
        size_t p = dir.find_last_of(L'\\');
        if (p == std::wstring::npos || p < 3) break;
        dir = dir.substr(0, p);
    }
    g_ws = start;
}

static int RunApp(HINSTANCE hi) {
    HDC sd = GetDC(NULL);
    int dpi = GetDeviceCaps(sd, LOGPIXELSX);
    ReleaseDC(NULL, sd);
    g_sc = dpi / 96.0;

    g_light = MakeLight();
    g_dark = MakeDark();

    // workspace: argument 1, else the exe folder (walking up to find the studios)
    std::wstring start;
    int argc = 0;
    LPWSTR* argv = CommandLineToArgvW(GetCommandLineW(), &argc);
    if (argv && argc > 1) start = argv[1];
    if (start.empty()) {
        wchar_t exe[MAX_PATH] = {0};
        GetModuleFileNameW(NULL, exe, MAX_PATH);
        start = exe;
        size_t p = start.find_last_of(L'\\');
        if (p != std::wstring::npos) start.resize(p);
    }
    if (argv) LocalFree(argv);
    while (start.size() > 3 && start.back() == L'\\') start.pop_back();
    DiscoverWorkspace(start);

    LoadThemeSetting();
    WriteProbe();
    InitDrawKit();

    g_eng.resize(NENG);
    g_prevRunning.assign(NENG, 0);
    for (int i = 0; i < NENG; i++) {
        Engine& e = g_eng[i];
        e.name = CFG[i].name;
        e.scriptName = CFG[i].script;
        e.desc = CFG[i].desc;
        e.folder = g_ws + L"\\" + e.name;
        e.python = e.folder + L"\\.venv\\Scripts\\python.exe";
        e.script = e.folder + L"\\" + e.scriptName;
    }

    WNDCLASSW wc = {};
    wc.lpfnWndProc = MainProc;
    wc.hInstance = hi;
    wc.hCursor = LoadCursor(NULL, IDC_ARROW);
    wc.hbrBackground = NULL;
    wc.lpszClassName = L"TrexStudioMain";
    IconName ic;
    EnumResourceNamesW(hi, RT_GROUP_ICON, IconEnum, (LONG_PTR)&ic);
    if (ic.found) wc.hIcon = LoadIconW(hi, ic.isInt ? MAKEINTRESOURCEW(ic.id) : ic.str);
    RegisterClassW(&wc);

    RECT r = { 0, 0, S(1180), S(790) };
    DWORD style = WS_OVERLAPPEDWINDOW | WS_CLIPCHILDREN;
    AdjustWindowRect(&r, style, FALSE);
    int ow = r.right - r.left, oh = r.bottom - r.top;
    int sx = (GetSystemMetrics(SM_CXSCREEN) - ow) / 2, sy = (GetSystemMetrics(SM_CYSCREEN) - oh) / 2;
    HWND w = CreateWindowExW(0, wc.lpszClassName, APP_TITLE, style, std::max(0, sx), std::max(0, sy), ow, oh, NULL,
                             NULL, hi, NULL);
    if (!w) return 1;
    if (ic.found) {
        HICON big = (HICON)LoadImageW(hi, ic.isInt ? MAKEINTRESOURCEW(ic.id) : ic.str, IMAGE_ICON,
                                      GetSystemMetrics(SM_CXICON), GetSystemMetrics(SM_CYICON), 0);
        HICON small_ = (HICON)LoadImageW(hi, ic.isInt ? MAKEINTRESOURCEW(ic.id) : ic.str, IMAGE_ICON,
                                         GetSystemMetrics(SM_CXSMICON), GetSystemMetrics(SM_CYSMICON), 0);
        if (big) SendMessageW(w, WM_SETICON, ICON_BIG, (LPARAM)big);
        if (small_) SendMessageW(w, WM_SETICON, ICON_SMALL, (LPARAM)small_);
    }

    Log(L"TrexStudio initialized.");
    Log(L"Workspace: " + g_ws);
    Log(Fmt(L"Registered studios: %d", NENG));

    RefreshVisibility(true);
    Relayout();
    ShowWindow(w, SW_SHOW);
    UpdateWindow(w);

    MSG msg;
    while (GetMessageW(&msg, NULL, 0, 0) > 0) {
        TranslateMessage(&msg);
        DispatchMessageW(&msg);
    }

    if (g_bufDC) {
        SelectObject(g_bufDC, g_bufOld);
        DeleteObject(g_bufBmp);
        DeleteDC(g_bufDC);
    }
    FreeDrawKit();
    return (int)msg.wParam;
}

int WINAPI WinMain(HINSTANCE hi, HINSTANCE, LPSTR, int) {
    SetProcessDPIAware();
    GdiplusStartupInput in;
    ULONG_PTR tok = 0;
    GdiplusStartup(&tok, &in, NULL);
    int rc = RunApp(hi);
    GdiplusShutdown(tok);
    return rc;
}
