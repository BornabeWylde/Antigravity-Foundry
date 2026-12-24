---
name: stack-cpp-native
description: >-
  Layer 2 C++20/23 Native, Unreal, DSP & Emulator SSoT: CMake + Ninja,
  clang-tidy/clang-format, RAII + ASan/UBSan, lock-free real-time threads, and
  scrubbed diagnostics. Load before editing C++ code.
---

# ⚙️ Layer 2 Blueprint — Modern C++20/23 Native, Unreal, DSP & Emulators (`stack-cpp-native`)

*Dormant blueprint — promote into `standards/<standards_plugin_name>/skills/stack-cpp-native/` when `/newproject` forges the first `cpp-native` repository.*

## Toolchain & Layout
- **Targets:** Modern **C++20/23** systems — **VST3 / CLAP Audio & DSP Plugins** (JUCE / `clap-wrapper` / pure DSP core), **Unreal Engine 5.x Plugins** (`*.uplugin`, `Source/<Module>/*.Build.cs`), **Emulators**, Vulkan/SDL3 native engines, and cross-OS C/C++ libraries.
- **Build Spine:** `CMakeLists.txt` (`3.28+`) + `CMakePresets.json` + **Ninja** (`CMAKE_EXPORT_COMPILE_COMMANDS=ON` for `clangd`), separating pure header/source `core/` (`include/`, `src/`) from OS/plugin/engine wrappers and `tests/`.

## Memory Safety, Real-Time Hot Paths & Contracts (Pillar F)
- **Strict RAII & Ownership:** Use `std::unique_ptr`, `std::span`, `std::string_view`, `std::optional`, and `std::expected`; forbid naked `new`/`delete` and raw owning pointers. Every FFI, SIMD, or low-level pointer cast must carry a `// SAFETY:` invariant comment; in Unreal, guard reflected pointers with `UPROPERTY()` / `TWeakObjectPtr`.
- **Compiler & Sanitizer Gates:** Enable `-Wall -Wextra -Wpedantic -Werror` (`/W4 /WX` on MSVC), `.clang-tidy` (`bugprone-*`, `cppcoreguidelines-*`, `modernize-*`, `performance-*`), `.clang-format`, and an **`ASan` + `UBSan`** test preset (`-fsanitize=address,undefined`).
- **Real-Time Audio / Render Airlock:** **NEVER** allocate heap memory, lock a `std::mutex`, perform disk/network I/O, or log synchronously inside audio `processBlock()`, emulator cycle loops, or frame-critical render callbacks; push fixed-size events over a lock-free SPSC ring buffer to a background worker.

## Cross-OS Portability, Diagnostics & Zero-Leak Privacy (Pillars A, B & D)
- Use `std::filesystem::path` + XDG Base Directories on Linux (`$XDG_CONFIG_HOME`, `$XDG_STATE_HOME`) and native Win32/macOS equivalents—never assume x86-only intrinsics without ARM64 (`NEON`) fallback or runtime CPU feature detection.
- Maintain bounded rotating background logs + scrubbed crash/signal summary (`last-crash.log`), expose read-only `--diagnostics` (or plugin **Copy Diagnostics**), and route all text through unit-tested `scrub_sensitive_text()`.

## Verification Loop (Sandboxed)
1. `clang-format --dry-run --Werror <tracked-sources>`
2. `cmake --preset dev-asan && cmake --build --preset dev-asan`
3. `ctest --preset dev-asan --output-on-failure`
4. `clang-tidy -p build/dev-asan <tracked-sources>`
