#!/usr/bin/env bash
set -euo pipefail

# Reproducibly cross-compiles Box64 v0.4.4 (ARM64 Dynarec, MIT License) for Android arm64-v8a
# and packages it as jniLibs/arm64-v8a/libbox64.so (Android 10+ SELinux W^X compliant).

ROOT_DIR="$(cd "$(dirname "$0")/../.." && pwd)"
NDK_DIR="${ANDROID_NDK_HOME:-${ANDROID_HOME}/ndk/27.2.12479018}"
NDK_BIN="${NDK_DIR}/toolchains/llvm/prebuilt/linux-x86_64/bin"
SRC_DIR="${ROOT_DIR}/build/box64-src"
BUILD_DIR="${ROOT_DIR}/build/box64-android"
OUT_SO="${ROOT_DIR}/android/app/src/main/jniLibs/arm64-v8a/libbox64.so"

if [ ! -d "${SRC_DIR}" ]; then
    git clone --depth 1 --branch v0.4.4 https://github.com/ptitSeb/box64.git "${SRC_DIR}"
fi

rm -rf "${BUILD_DIR}"
cmake -S "${SRC_DIR}" -B "${BUILD_DIR}" -G Ninja \
    -DCMAKE_TOOLCHAIN_FILE="${NDK_DIR}/build/cmake/android.toolchain.cmake" \
    -DANDROID_ABI=arm64-v8a \
    -DANDROID_PLATFORM=android-28 \
    -DANDROID=1 \
    -DTERMUX=1 \
    -DARM64=1 \
    -DARM_DYNAREC=ON \
    -DBOX32=OFF \
    -DNOGIT=1 \
    -DCMAKE_BUILD_TYPE=Release

cat << 'EOF' > "${BUILD_DIR}/android_sysv_sem.c"
#include <sys/syscall.h>
#include <unistd.h>
#include <stdarg.h>
#include <sys/ipc.h>
#include <sys/sem.h>

int semget(key_t key, int nsems, int semflg) {
    return (int)syscall(__NR_semget, key, nsems, semflg);
}
int semop(int semid, struct sembuf *sops, size_t nsops) {
    return (int)syscall(__NR_semop, semid, sops, nsops);
}
int semtimedop(int semid, struct sembuf *sops, size_t nsops, const struct timespec *timeout) {
    return (int)syscall(__NR_semtimedop, semid, sops, nsops, timeout);
}
int semctl(int semid, int semnum, int cmd, ...) {
    va_list ap;
    unsigned long arg = 0;
    va_start(ap, cmd);
    arg = va_arg(ap, unsigned long);
    va_end(ap);
    return (int)syscall(__NR_semctl, semid, semnum, cmd, arg);
}
EOF

"${NDK_BIN}/aarch64-linux-android28-clang" -O2 -fPIC -c "${BUILD_DIR}/android_sysv_sem.c" -o "${BUILD_DIR}/android_sysv_sem.o"
"${NDK_BIN}/llvm-ar" rcs "${BUILD_DIR}/libandroid-sysv-semaphore.a" "${BUILD_DIR}/android_sysv_sem.o"
sed -i 's|-landroid-sysv-semaphore|libandroid-sysv-semaphore.a|g' "${BUILD_DIR}/build.ninja"

cmake --build "${BUILD_DIR}" --parallel
mkdir -p "$(dirname "${OUT_SO}")"
"${NDK_BIN}/llvm-strip" --strip-unneeded "${BUILD_DIR}/box64" -o "${OUT_SO}"
ls -lh "${OUT_SO}"
