// SPDX-License-Identifier: MIT
#include <windows.h>
#include <shlobj.h>
#include <wchar.h>
#include <stdio.h>

static int fail(const wchar_t *step) {
    wchar_t text[512];
    swprintf(text, 512, L"%ls (Win32 %lu)", step, GetLastError());
    MessageBoxW(NULL, text, L"BFME Modern", MB_ICONERROR);
    return 1;
}

int WINAPI wWinMain(HINSTANCE instance, HINSTANCE prev, PWSTR args, int show) {
    wchar_t path[MAX_PATH], profile[MAX_PATH], dest[MAX_PATH];
    DWORD n = GetModuleFileNameW(NULL, path, MAX_PATH);
    if (!n || n >= MAX_PATH || !wcsrchr(path, L'\\')) return fail(L"Programmpfad");
    *wcsrchr(path, L'\\') = 0;
    if (!SetCurrentDirectoryW(path)) return fail(L"Spielordner");
    if (GetFileAttributesW(L"lotrbfme.exe") == INVALID_FILE_ATTRIBUTES)
        return fail(L"lotrbfme.exe fehlt");
    if (SHGetFolderPathW(NULL, CSIDL_APPDATA | CSIDL_FLAG_CREATE, NULL, 0, profile) != S_OK ||
        wcslen(profile) + 40 >= MAX_PATH) return fail(L"APPDATA");
    wcscat(profile, L"\\BFME-Modern-031");
    if (!CreateDirectoryW(profile,NULL) && GetLastError() != ERROR_ALREADY_EXISTS)
        return fail(L"Profilordner");
    const wchar_t *dirs[] = {L"Save", L"Maps", L"Replays"};
    for (int i=0; i<3; ++i) {
        swprintf(dest, MAX_PATH, L"%ls\\%ls", profile, dirs[i]);
        if (!CreateDirectoryW(dest,NULL) && GetLastError() != ERROR_ALREADY_EXISTS)
            return fail(dirs[i]);
    }
    swprintf(dest, MAX_PATH, L"%ls\\Options.ini", profile);
    if (!CopyFileW(L"BFME-Options.ini", dest, TRUE) && GetLastError() != ERROR_FILE_EXISTS)
        return fail(L"Options.ini");
    STARTUPINFOW startup = {0};
    startup.cb = sizeof(startup);
    PROCESS_INFORMATION process;
    wchar_t command[] = L"lotrbfme.exe";
    if (!CreateProcessW(L".\\lotrbfme.exe", command, NULL, NULL, FALSE, 0, NULL,
                        path, &startup, &process)) return fail(L"Start lotrbfme.exe");
    CloseHandle(process.hThread);
    WaitForSingleObject(process.hProcess, INFINITE);
    DWORD code = 1;
    GetExitCodeProcess(process.hProcess, &code);
    CloseHandle(process.hProcess);
    if (code) {
        SetLastError(code);
        fail(L"Spiel beendet");
    }
    return (int)code;
}
