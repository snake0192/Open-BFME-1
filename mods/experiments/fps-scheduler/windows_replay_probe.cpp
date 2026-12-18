// Standalone D3D9 qualification. This program never attaches to BFME.
#include <windows.h>
#include <d3d9.h>
#include <cstdio>
#include <cstddef>
#include "bfme_replay_host.h"

using namespace bfme_render;

namespace {
typedef char MatchParameterSize[
    sizeof(ReplayPresentParameters)==sizeof(D3DPRESENT_PARAMETERS) ? 1 : -1];
typedef char MatchWindowOffset[offsetof(ReplayPresentParameters,window)==
                               offsetof(D3DPRESENT_PARAMETERS,hDeviceWindow) ? 1 : -1];
typedef char MatchSurfaceSize[sizeof(ReplaySurfaceDesc)==sizeof(D3DSURFACE_DESC) ? 1 : -1];

struct Platform {
    IDirect3DDevice9 *native;
    unsigned epoch;
    bool sceneClosed;
    unsigned currentThread() const { return GetCurrentThreadId(); }
    unsigned deviceEpoch() const { return epoch; }
    void *device() const { return native; }
    unsigned millis() const { return GetTickCount(); }
    bool outsideScene() const { return sceneClosed; }
    bool verifiedSwapChain() const { return true; } // Backend queries the actual chain.
    bool verifiedNormalImage() const { return sceneClosed; }
    bool verifiedOverwrite() const { return true; } // The fixture uses full target clears.
    bool canReleaseSurfaces(unsigned e) const { return e==epoch; }
};

struct Calls : ReplayD3D9 {
    bool injectFailure;
    unsigned presentCalls, successes;
    Calls():injectFailure(false),presentCalls(0),successes(0) {}
    bool present(void *device) {
        ++presentCalls;
        if(injectFailure || !ReplayD3D9::present(device)) return false;
        ++successes;
        return true;
    }
};

Context proof(unsigned sequence) {
    Context c;
    c.offline=c.active=c.device=c.snapshot=c.idle=c.normalComplete=c.ownerThread=
        c.fxStateSupported=c.uiUnlocked=c.resourcesPinned=SAFE;
    c.generation=sequence;
    for(unsigned i=0;i<COUNT;++i) c.operation[i]=SAFE;
    return c;
}

bool paint(Platform &p,D3DCOLOR color) {
    p.sceneClosed=false;
    if(FAILED(p.native->BeginScene())) return false;
    const HRESULT clear=p.native->Clear(0,0,D3DCLEAR_TARGET,color,1.0f,0);
    const HRESULT end=p.native->EndScene();
    p.sceneClosed=end==D3D_OK;
    return clear==D3D_OK && p.sceneClosed;
}

bool pixelsMatch(IDirect3DDevice9 *device,D3DCOLOR color) {
    IDirect3DSurface9 *back=0,*copy=0;
    D3DSURFACE_DESC info;
    D3DLOCKED_RECT lock;
    bool matches=false;
    if(SUCCEEDED(device->GetBackBuffer(0,0,D3DBACKBUFFER_TYPE_MONO,&back)) &&
       SUCCEEDED(back->GetDesc(&info)) &&
       SUCCEEDED(device->CreateOffscreenPlainSurface(info.Width,info.Height,info.Format,
                                                     D3DPOOL_SYSTEMMEM,&copy,0)) &&
       SUCCEEDED(device->GetRenderTargetData(back,copy)) &&
       SUCCEEDED(copy->LockRect(&lock,0,D3DLOCK_READONLY))) {
        matches=true;
        const char *row=static_cast<const char *>(lock.pBits);
        for(unsigned y=0;y<info.Height && matches;++y,row+=lock.Pitch) {
            const DWORD *pixel=reinterpret_cast<const DWORD *>(row);
            for(unsigned x=0;x<info.Width;++x) {
                if((pixel[x]&0xffffff)!=(color&0xffffff)) { matches=false;break; }
            }
        }
        copy->UnlockRect();
    }
    if(copy) copy->Release();
    if(back) back->Release();
    return matches;
}

bool exercise(IDirect3DDevice9 *device,D3DPRESENT_PARAMETERS &params) {
    Platform platform={device,1,false};
    Calls calls;
    BfmeReplayHost<Platform,Calls> host(platform,calls,true);
    bool passed=true;
    for(unsigned sequence=1;sequence<=3 && passed;++sequence) {
        // First deny by budget, then submit, then simulate a Present error
        // after the real backend has copied into the real backbuffer.
        calls.injectFailure=sequence==3;
        const unsigned before=calls.presentCalls, successes=calls.successes;
        host.beginUpdate(sequence);
        passed=paint(platform,0xff2255aa) && host.beforePresent(device);
        if(!passed) break;
        const HRESULT status=device->Present(0,0,0,0);
        host.afterPresent(device,status);
        // Probe starts at midpoint. This is a feasibility test, not a
        // measurement of BFME's actual limiter or its available budget.
        const unsigned now=platform.millis();
        passed=status==D3D_OK && host.beginWait(now-16,32,now);
        if(!passed) break;
        host.offer(sequence==1 ? 32 : 2,2,3,proof(sequence));
        host.endWait();
        const bool dispatched=calls.presentCalls==before+(sequence==1 ? 0u : 1u);
        const bool reported=calls.successes==successes+(sequence==2 ? 1u : 0u);
        const bool overwritten=paint(platform,0xff33bb44) && pixelsMatch(device,0xff33bb44);
        std::printf("case %u: dispatched=%u successful=%u overwrite=%u\n",
                    sequence,calls.presentCalls-before,calls.successes-successes,
                    overwritten ? 1u : 0u);
        passed=dispatched && reported && overwritten && host.faulted()==(sequence==3);
        if(sequence==2 && passed) {
            // A successful Reset on the same COM pointer needs a new epoch.
            passed=host.beginTransition();
            if(passed) {
                const HRESULT reset=device->Reset(&params);
                if(reset==D3D_OK) ++platform.epoch;
                passed=host.finishTransition(reset==D3D_OK);
                std::printf("Reset HRESULT: 0x%08lx\n",static_cast<unsigned long>(reset));
            }
        }
    }
    return host.beginTransition() && passed;
}
}

int main() {
    HWND window=CreateWindowA("STATIC","BFME D3D9 Replay Probe",WS_OVERLAPPEDWINDOW|WS_VISIBLE,
                              CW_USEDEFAULT,CW_USEDEFAULT,360,260,0,0,GetModuleHandleA(0),0);
    if(!window) return 2;
    IDirect3D9 *d3d=Direct3DCreate9(D3D_SDK_VERSION);
    if(!d3d) { DestroyWindow(window); return 2; }
    D3DPRESENT_PARAMETERS params={};
    params.BackBufferWidth=320;
    params.BackBufferHeight=200;
    params.BackBufferFormat=D3DFMT_X8R8G8B8;
    params.BackBufferCount=1;
    params.SwapEffect=D3DSWAPEFFECT_DISCARD;
    params.Windowed=TRUE;
    params.hDeviceWindow=window;
    params.PresentationInterval=D3DPRESENT_INTERVAL_IMMEDIATE;
    IDirect3DDevice9 *device=0;
    const HRESULT created=d3d->CreateDevice(D3DADAPTER_DEFAULT,D3DDEVTYPE_HAL,window,
                               D3DCREATE_SOFTWARE_VERTEXPROCESSING,&params,&device);
    const bool passed=created==D3D_OK && exercise(device,params);
    if(device) device->Release();
    d3d->Release();
    DestroyWindow(window);
    std::printf("CreateDevice HRESULT: 0x%08lx. Replay probe: %s\n",
                static_cast<unsigned long>(created),passed ? "PASS" : "FAIL");
    return passed ? 0 : 1;
}
