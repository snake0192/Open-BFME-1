// SPDX-License-Identifier: MIT
#define COBJMACROS
#include <windows.h>
#include <d3d9.h>
#include <stdio.h>

static int clicked;
static LRESULT CALLBACK events(HWND window, UINT msg, WPARAM w, LPARAM l) {
    if (msg == WM_LBUTTONDOWN) clicked = 1;
    if (msg == WM_DESTROY) PostQuitMessage(0);
    return DefWindowProcA(window, msg, w, l);
}

int main(void) {
    WNDCLASSA wc = {0};
    wc.lpfnWndProc = events;
    wc.hInstance = GetModuleHandleA(NULL);
    wc.lpszClassName = "BFMEProbe";
    if (!RegisterClassA(&wc)) return 1;
    HWND hwnd = CreateWindowA(wc.lpszClassName, "Win32 D3D9 - click blue for green",
        WS_OVERLAPPEDWINDOW | WS_VISIBLE, 60, 60, 500, 300, NULL, NULL, wc.hInstance, NULL);
    if (!hwnd) return 2;
    printf("Win32 %u bit HWND created\n", (unsigned)(sizeof(void*)*8));
    IDirect3D9 *api = Direct3DCreate9(D3D_SDK_VERSION);
    if (!api) return 3;
    D3DPRESENT_PARAMETERS p = {0};
    p.Windowed = TRUE;
    p.SwapEffect = D3DSWAPEFFECT_DISCARD;
    p.hDeviceWindow = hwnd;
    IDirect3DDevice9 *device = NULL;
    if (FAILED(IDirect3D9_CreateDevice(api, 0, D3DDEVTYPE_HAL, hwnd,
        D3DCREATE_SOFTWARE_VERTEXPROCESSING, &p, &device))) return 4;
    static unsigned char tone[4000];
    for (int i=0; i<4000; ++i) tone[i] = i%20 < 10 ? 150 : 106;
    WAVEFORMATEX fmt = {WAVE_FORMAT_PCM,1,8000,8000,1,8,0};
    WAVEHDR hdr = {0};
    hdr.lpData = (char*)tone;
    hdr.dwBufferLength = sizeof(tone);
    HWAVEOUT audio = NULL;
    int sound = waveOutOpen(&audio,WAVE_MAPPER,&fmt,0,0,CALLBACK_NULL);
    if (!sound) sound = waveOutPrepareHeader(audio,&hdr,sizeof(hdr));
    if (!sound) sound = waveOutWrite(audio,&hdr,sizeof(hdr));
    printf("waveOut status=%d\n", sound);
    MSG msg;
    DWORD start = GetTickCount();
    int frames = 0;
    while (GetTickCount()-start < 15000) {
        while (PeekMessageA(&msg,NULL,0,0,PM_REMOVE)) {
            if (msg.message == WM_QUIT) goto done;
            DispatchMessageA(&msg);
        }
        if (FAILED(IDirect3DDevice9_Clear(device,0,NULL,D3DCLEAR_TARGET,
            clicked ? 0xff20bd60 : 0xff2460db,1,0))) return 5;
        if (FAILED(IDirect3DDevice9_Present(device,NULL,NULL,NULL,NULL))) return 6;
        if (++frames == 1) { puts("D3D9 Present OK"); fflush(stdout); }
        Sleep(33);
    }
done:
    printf("frames=%d click=%d audioDone=%d\n",frames,clicked,!!(hdr.dwFlags & WHDR_DONE));
    if (audio) {
        waveOutReset(audio);
        waveOutUnprepareHeader(audio,&hdr,sizeof(hdr));
        waveOutClose(audio);
    }
    IDirect3DDevice9_Release(device);
    IDirect3D9_Release(api);
    return frames && clicked ? 0 : 7;
}
