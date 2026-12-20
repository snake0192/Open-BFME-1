cmake_minimum_required(VERSION 3.22.1)
project(bfme_android LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

add_library(bfme_core STATIC
    core/bfmd1_patcher.cpp
    core/big_archive.cpp
    core/options_ini.cpp
    core/rts_input.cpp
)
target_include_directories(bfme_core PUBLIC ${CMAKE_CURRENT_SOURCE_DIR})

add_library(bfme_android SHARED
    jni_bridge.cpp
)
target_link_libraries(bfme_android
    PRIVATE
        bfme_core
        android
        EGL
        GLESv3
        log
)
