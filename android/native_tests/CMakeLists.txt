cmake_minimum_required(VERSION 3.22)
project(bfme_android_native_tests LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

enable_testing()

set(CORE_DIR "${CMAKE_CURRENT_SOURCE_DIR}/../app/src/main/cpp/core")

add_library(bfme_core STATIC
    ${CORE_DIR}/bfmd1_patcher.cpp
    ${CORE_DIR}/big_archive.cpp
    ${CORE_DIR}/options_ini.cpp
    ${CORE_DIR}/rts_input.cpp
)
target_include_directories(bfme_core PUBLIC "${CMAKE_CURRENT_SOURCE_DIR}/../app/src/main/cpp")

add_executable(test_bfme_core test_core.cpp)
target_link_libraries(test_bfme_core PRIVATE bfme_core)

add_test(NAME bfme_core_unit_tests COMMAND test_bfme_core)
