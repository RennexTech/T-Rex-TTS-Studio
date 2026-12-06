@echo off
rem TrexStudio WinAPI build (MinGW g++ or MSVC cl). In Visual Studio just add TrexStudio.cpp to a Windows Desktop project.
setlocal
where g++ >nul 2>nul && (
  g++ -O2 -std=c++17 -mwindows -static -o TrexStudio.exe TrexStudio.cpp -lgdiplus -lgdi32 -luser32 -lshell32 -lole32 -luuid
  goto :end
)
where cl >nul 2>nul && (
  cl /nologo /O2 /EHsc /std:c++17 TrexStudio.cpp /link /SUBSYSTEM:WINDOWS gdiplus.lib gdi32.lib user32.lib shell32.lib
  goto :end
)
echo No compiler found (need g++ or cl on PATH).
:end
endlocal
