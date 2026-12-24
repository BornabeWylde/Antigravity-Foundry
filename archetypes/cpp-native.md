# ⚙️ Archetype: Modern C++20/23 Native, Unreal, Audio DSP & Emulator (`cpp-native`)

- **Best For:** **VST3 / CLAP real-time audio & DSP plugins**, **Unreal Engine 5.x plugins/modules**, **emulators**, Vulkan/SDL3 native apps, and ultra-low-latency cross-OS C/C++ libraries.
- **Stack:** **C++20/23** + **CMake `3.28+` (`CMakePresets.json`)** + **Ninja** + **`clangd` / `clang-tidy` / `clang-format`** + **`ASan`/`UBSan`** + **Catch2 / GoogleTest (`ctest`)**.
- **Pre-Flight Tool Checks:** `cmake --version`, `ninja --version`, `clang++ --version`, `clang-tidy --version`, `clang-format --version`.
- **Tracked Skeleton:** `CMakeLists.txt`, `CMakePresets.json`, `.clang-format`, `.clang-tidy`, `include/<pkg>/`, `src/` (pure core + thin host/plugin adapter), `tests/`, `.editorconfig`, `.gitignore`.
- **Ignore Extras:** `build/`, `out/`, `CMakeFiles/`, `CMakeCache.txt`, `compile_commands.json` *(symlink or build dir)*, `Binaries/`, `Intermediate/`, `DerivedDataCache/`, `Saved/`, `.cache/`.
- **Domain Rule Key Points:**
  - Strict RAII (`std::unique_ptr`, `std::span`, `std::expected`, zero naked `new`/`delete`); document every FFI/SIMD/pointer invariant with `// SAFETY:` (and `UPROPERTY()` GC roots in Unreal).
  - Run `-Wall -Wextra -Wpedantic -Werror`, `.clang-tidy`, and **`ASan` + `UBSan`** on every `ctest` run.
  - **Real-Time Audio / Render Airlock:** Zero heap allocations, mutex locks, syscalls, or disk I/O on audio (`processBlock`), DSP, or emulator hot threads—push events over a lock-free SPSC ring buffer to a background worker.
  - **Portability & Zero-Leak Diagnostics (Pillars A, B & D):** Abstract Linux XDG / Win32 / macOS paths via `std::filesystem`, guard SIMD intrinsics with portable/ARM64 fallbacks, and expose read-only `--diagnostics` / plugin support copy routed through unit-tested `scrub_sensitive_text()`.
- **AGY IDE Profile:** `C++ Native`.
