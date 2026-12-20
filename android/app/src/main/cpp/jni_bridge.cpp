#include <android/log.h>
#include <android/native_window_jni.h>
#include <EGL/egl.h>
#include <GLES3/gl3.h>
#include <jni.h>

#include <memory>
#include <mutex>
#include <sstream>
#include <string>
#include <vector>

#include "core/bfmd1_patcher.h"
#include "core/big_archive.h"
#include "core/options_ini.h"
#include "core/rts_input.h"

namespace {
constexpr const char* kLogTag = "BFMEAndroidNative";

std::mutex g_input_mutex;
bfme::core::RtsInputEngine g_input_engine(1920, 1080);

jstring to_jstring(JNIEnv* env, const std::string& s) {
    return env->NewStringUTF(s.c_str());
}

std::string from_jstring(JNIEnv* env, jstring s) {
    if (!s) return "";
    const char* chars = env->GetStringUTFChars(s, nullptr);
    std::string out(chars ? chars : "");
    if (chars) env->ReleaseStringUTFChars(s, chars);
    return out;
}
}  // namespace

extern "C" {

JNIEXPORT jstring JNICALL
Java_com_openbfme_modern_android_NativeBridge_nativeGetVersion(JNIEnv* env, jobject) {
    return to_jstring(env, "BFME Modern Android Testbuild (NDK arm64-v8a / 0.31 Unified Core)");
}

JNIEXPORT jbyteArray JNICALL
Java_com_openbfme_modern_android_NativeBridge_nativeApplyBfmd1Delta(
    JNIEnv* env, jobject, jbyteArray jsource, jbyteArray jpatch) {
    if (!jsource || !jpatch) return nullptr;

    const jsize src_len = env->GetArrayLength(jsource);
    const jsize patch_len = env->GetArrayLength(jpatch);
    jbyte* src_ptr = env->GetByteArrayElements(jsource, nullptr);
    jbyte* patch_ptr = env->GetByteArrayElements(jpatch, nullptr);

    auto res = bfme::core::apply_bfmd1_delta(
        reinterpret_cast<const uint8_t*>(src_ptr), static_cast<size_t>(src_len),
        reinterpret_cast<const uint8_t*>(patch_ptr), static_cast<size_t>(patch_len));

    env->ReleaseByteArrayElements(jsource, src_ptr, JNI_ABORT);
    env->ReleaseByteArrayElements(jpatch, patch_ptr, JNI_ABORT);

    if (!res.ok) {
        __android_log_print(ANDROID_LOG_ERROR, kLogTag, "BFMD1 patch failed: %s", res.error.c_str());
        return nullptr;
    }

    jbyteArray out = env->NewByteArray(static_cast<jsize>(res.output.size()));
    env->SetByteArrayRegion(
        out, 0, static_cast<jsize>(res.output.size()),
        reinterpret_cast<const jbyte*>(res.output.data()));
    return out;
}

JNIEXPORT jstring JNICALL
Java_com_openbfme_modern_android_NativeBridge_nativeValidateBigHeader(
    JNIEnv* env, jobject, jbyteArray jdata) {
    if (!jdata) return to_jstring(env, "ERROR: null buffer");
    const jsize len = env->GetArrayLength(jdata);
    jbyte* ptr = env->GetByteArrayElements(jdata, nullptr);
    auto info = bfme::core::parse_big_archive_header(
        reinterpret_cast<const uint8_t*>(ptr), static_cast<size_t>(len), 16);
    env->ReleaseByteArrayElements(jdata, ptr, JNI_ABORT);

    if (!info.valid) {
        return to_jstring(env, "INVALID: " + info.error);
    }
    std::ostringstream ss;
    ss << "OK|" << info.magic << "|entries=" << info.entry_count
       << "|size=" << info.archive_size;
    return to_jstring(env, ss.str());
}

JNIEXPORT jstring JNICALL
Java_com_openbfme_modern_android_NativeBridge_nativeGenerateOptionsIni(
    JNIEnv* env, jobject, jint preset, jint width, jint height, jint fps_limit,
    jint aniso, jboolean bloom, jboolean hor_plus, jfloat fov) {
    auto opts = bfme::core::options_for_preset(
        static_cast<bfme::core::GraphicsPreset>(preset), width, height);
    opts.fps_limit = fps_limit;
    opts.anisotropic_level = aniso;
    opts.bloom_enabled = (bloom == JNI_TRUE);
    opts.widescreen_hor_plus = (hor_plus == JNI_TRUE);
    opts.camera_fov_deg = fov;
    return to_jstring(env, bfme::core::serialize_options_ini(opts));
}

JNIEXPORT void JNICALL
Java_com_openbfme_modern_android_NativeBridge_nativeSetViewport(
    JNIEnv*, jobject, jint width, jint height) {
    std::lock_guard<std::mutex> lock(g_input_mutex);
    g_input_engine.set_viewport(width, height);
}

JNIEXPORT jfloatArray JNICALL
Java_com_openbfme_modern_android_NativeBridge_nativeUpdateGamepad(
    JNIEnv* env, jobject,
    jfloat lx, jfloat ly, jfloat rx, jfloat ry, jfloat lt, jfloat rt, jfloat dt) {
    std::lock_guard<std::mutex> lock(g_input_mutex);
    g_input_engine.update_gamepad(lx, ly, rx, ry, lt, rt, dt);
    const auto& s = g_input_engine.state();
    jfloat vals[6] = {s.x, s.y, s.camera_pan_x, s.camera_pan_y, s.camera_zoom_delta,
                      s.box_selecting ? 1.0f : 0.0f};
    jfloatArray out = env->NewFloatArray(6);
    env->SetFloatArrayRegion(out, 0, 6, vals);
    return out;
}

JNIEXPORT jfloatArray JNICALL
Java_com_openbfme_modern_android_NativeBridge_nativeUpdateTouch(
    JNIEnv* env, jobject, jint action, jfloat x, jfloat y, jint pointers, jfloat pinch_delta) {
    std::lock_guard<std::mutex> lock(g_input_mutex);
    if (action == 0) {
        g_input_engine.on_touch_down(x, y, pointers);
    } else if (action == 1) {
        g_input_engine.on_touch_move(x, y, pointers, pinch_delta);
    } else {
        g_input_engine.on_touch_up(pointers);
    }
    const auto& s = g_input_engine.state();
    jfloat vals[8] = {s.x, s.y, s.box_start_x, s.box_start_y,
                      s.box_selecting ? 1.0f : 0.0f,
                      s.camera_pan_x, s.camera_pan_y, s.camera_zoom_delta};
    jfloatArray out = env->NewFloatArray(8);
    env->SetFloatArrayRegion(out, 0, 8, vals);
    return out;
}

JNIEXPORT jstring JNICALL
Java_com_openbfme_modern_android_NativeBridge_nativeProbeGpu(JNIEnv* env, jobject) {
    EGLDisplay display = eglGetDisplay(EGL_DEFAULT_DISPLAY);
    if (display == EGL_NO_DISPLAY || !eglInitialize(display, nullptr, nullptr)) {
        return to_jstring(env, "GPU: EGL unavailable");
    }
    const EGLint attribs[] = {
        EGL_SURFACE_TYPE, EGL_PBUFFER_BIT,
        EGL_RENDERABLE_TYPE, EGL_OPENGL_ES3_BIT,
        EGL_NONE
    };
    EGLConfig config;
    EGLint num_configs = 0;
    if (!eglChooseConfig(display, attribs, &config, 1, &num_configs) || num_configs == 0) {
        eglTerminate(display);
        return to_jstring(env, "GPU: GLES3 config unavailable");
    }
    const EGLint pbuffer_attribs[] = {EGL_WIDTH, 16, EGL_HEIGHT, 16, EGL_NONE};
    EGLSurface surface = eglCreatePbufferSurface(display, config, pbuffer_attribs);
    const EGLint ctx_attribs[] = {EGL_CONTEXT_CLIENT_VERSION, 3, EGL_NONE};
    EGLContext ctx = eglCreateContext(display, config, EGL_NO_CONTEXT, ctx_attribs);

    std::ostringstream ss;
    if (ctx != EGL_NO_CONTEXT && surface != EGL_NO_SURFACE &&
        eglMakeCurrent(display, surface, surface, ctx)) {
        const char* vendor = reinterpret_cast<const char*>(glGetString(GL_VENDOR));
        const char* renderer = reinterpret_cast<const char*>(glGetString(GL_RENDERER));
        const char* version = reinterpret_cast<const char*>(glGetString(GL_VERSION));
        GLint max_tex = 0;
        glGetIntegerv(GL_MAX_TEXTURE_SIZE, &max_tex);
        ss << "Vendor=" << (vendor ? vendor : "unknown")
           << " | Renderer=" << (renderer ? renderer : "unknown")
           << " | GL=" << (version ? version : "unknown")
           << " | MaxTex=" << max_tex;
        eglMakeCurrent(display, EGL_NO_SURFACE, EGL_NO_SURFACE, EGL_NO_CONTEXT);
    } else {
        ss << "GPU: EGL context creation failed";
    }
    if (ctx != EGL_NO_CONTEXT) eglDestroyContext(display, ctx);
    if (surface != EGL_NO_SURFACE) eglDestroySurface(display, surface);
    eglTerminate(display);
    return to_jstring(env, ss.str());
}

}  // extern "C"
