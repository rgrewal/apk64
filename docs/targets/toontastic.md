# Target survey: Toontastic and Toontastic 3D

Surveyed 2026-12-11. Paul asked for "Tunetastic 2D and 3D"; he confirmed this means Google's
Toontastic apps.

## The games

| | Toontastic (2D) | Toontastic 3D |
|---|---|---|
| Publisher | Launchpad Toys (bought by Google in 2015) | Google LLC |
| Released | January 2011 | 12 January 2017 |
| Platforms | iPad only, as far as we can find. No Android build turns up on APKMirror or elsewhere. | Android and iOS |
| Engine | n/a for us | Unity 5.4.1f1, IL2CPP scripting backend |
| Status | Gone | Removed from iOS in 2022. Last Android build 1.0.5 (Nov 2017), never updated for 64-bit. |

**Conclusion for the 2D game:** there is no Android binary to convert. If Paul has an Android
APK of it, we'll survey that; otherwise Toontastic 3D is the only target from this pair.

## Toontastic 3D APK

- Package `com.google.toontastic`, version 1.0.5 (10005), min API 21, target API 22.
- Source: APKMirror, file `com.google.toontastic_1.0.5-10005_minAPI21(armeabi-v7a,x86)(nodpi)_apkmirror.com.apk`,
  32,177,410 bytes, SHA-256 `713bc62548c59f490f71befdc8b3fc3d87c8709c40d4fa6cade85188d851fb5e`.
  Signed by Google (APKMirror verifies signatures). Not committed to this repo.
- ABIs: `armeabi-v7a` and `x86`. No `arm64-v8a`.
- IL2CPP metadata: `assets/bin/Data/Managed/Metadata/global-metadata.dat`, 4.8 MB, magic
  `0xFAB11BAF`, version 21.
- Java side: stock `UnityPlayer`, RenderHeads AVPro Video (`com.RenderHeads.AVProVideo`) on top of
  ExoPlayer and MediaCodec. The Java/dex side needs no translation.

## Native libraries (armeabi-v7a)

| Library | Size | What it is | Code mode | Functions (`.ARM.exidx`) | Imports |
|---|---|---|---|---|---|
| `libunity.so` | 16.1 MB (14.0 MB `.text`) | Unity 5.4.1f1 engine runtime | ARM (A32) | 28,529 | 340 |
| `libil2cpp.so` | 16.6 MB (12.3 MB `.text`) | Game C# code AOT-compiled by IL2CPP, plus the IL2CPP VM and Boehm GC | ARM (A32) | 42,702 | 236 |
| `libsqlite3.so` | 344 KB | Stock SQLite | Thumb-2 | 1,168 | 67 |
| `libmain.so` | 19 KB | Unity's loader stub (`JNI_OnLoad`, dlopens `libunity`) | ARM | 39 | 29 |
| `libAVProLocal.so` | 14 KB | AVPro Video native glue | Mixed ARM/Thumb | 39 | 8 |

All five are `EM_ARM`, EABI5, NDK-built against old bionic (`libstdc++.so` stub, gnustl static).
No `.symtab`, so no mapping symbols (`$a`/`$t`/`$d`); `libil2cpp.so` keeps 2,887 dynamic exports
(the `il2cpp_*` API that `libunity` calls), `libunity.so` 122.

### Imports by area

- **libc / libm / pthread** (most of the 340 + 236): stdio, sockets, `getaddrinfo`, `stat` family,
  `readdir`, `mmap`/`munmap`, `mprotect` (il2cpp only), `pthread_*` incl. `pthread_cond_timedwait_relative_np`,
  `sem_*`, `sigaction`, `setjmp`/`longjmp`/`sigsetjmp`/`siglongjmp`, `fork`/`execl`/`waitpid`/`ptrace`/`kill`
  (Unity crash handler), `syscall`, `tkill`, `gettid`.
- **Data imports** (need guest-side copies, not function thunks): `__sF`, `_ctype_`, `_tolower_tab_`,
  `_toupper_tab_`, `__stack_chk_guard`, `environ`, `__data_start`.
- **C++ / unwinding**: `__cxa_*`, `__gnu_Unwind_Find_exidx`, `_Unwind_*` (`_Unwind_RaiseException`,
  `_Unwind_VRS_Get/Set`, `__aeabi_unwind_cpp_pr0/1`) – ARM EHABI exceptions.
- **Android NDK**: `ANativeWindow_*`, `AInputEvent_*`/`AKeyEvent_*`, `ALooper_*`, `ASensor*`,
  `__android_log_*`, `__system_property_get`.
- **EGL**: 19 `egl*` imports, linked directly.
- **GLES**: links `libGLESv2.so` but fetches 254 `gl*` entry points at runtime (strings in `libunity`,
  through `eglGetProcAddress`/`dlsym`). Requires **OpenGL ES 3.0** (the binary refuses ES 2).
- **Audio**: FMOD is linked statically into `libunity`. It `dlopen`s `libOpenSLES.so` and uses
  `SL_IID_ENGINE`, `SL_IID_PLAY`, `SL_IID_RECORD`, `SL_IID_ANDROIDSIMPLEBUFFERQUEUE`, with an AudioTrack
  (JNI) fallback. Recording matters: the app records the child's narration.
- **JNI**: `JNI_OnLoad` in `libmain`, `libunity` (also `JNI_OnUnload`) and `libAVProLocal`. Unity
  registers its native methods with `RegisterNatives` and calls back into Java constantly.
- **Other**: `libz`, `SHA1*` (from libc), `dlopen`/`dlsym` everywhere (libmain → libunity →
  libil2cpp, FMOD → OpenSL).

### Instruction features (linear sweep, ARM-mode decode for the big three)

| | libunity | libil2cpp | libsqlite3 (Thumb) |
|---|---|---|---|
| Raw `svc #0` | 0 | 0 | 0 |
| TLS reads `mrc p15,0,rX,c13,c0,3` | 0 | 0 | 0 |
| Cache maintenance (cp15 c7) | 0 | 0 | 0 |
| `ldrex`/`strex` | 12,974 | 3,444 | 2 |
| `dmb` | 13,431 | 3,360 | 2 |
| `blx reg` (indirect calls) | 21,385 | 21,662 | 242 |
| `bx reg` other than `lr` | 996 | 4,560 | 1 |
| Switch tables (`add pc, pc, rX`) | 438 | 92 | `tbb`/`tbh` 33 |
| NEON `vld*`/`vst*` | 200,860 | 19,245 | 116 |
| NEON quad arithmetic | 30,861 | 3 | 0 |
| Undecodable words (literal pools in `.text`) | 43,014 | 85,616 | 139 |
| `R_ARM_RELATIVE` relocs | – | 160,412 | – |

Totals for `libunity` + `libil2cpp`: about 6.5 M instructions. VFP/NEON is 9.4% of them. The top 100
mnemonics cover 97% and the top 150 cover 98.7%.

### JIT or self-modifying code

None found. IL2CPP is ahead-of-time by design and there is no `libmono.so` (the string exists in
`libmain` only as a fallback name). No library imports `__clear_cache` or `cacheflush`, none
contains cache-maintenance or raw syscall instructions, and nothing writes to text. `mprotect` in
`libil2cpp` is the Boehm GC / guard pages, not code generation. So a fully static translation is
possible; the interpreter fallback is only needed for indirect branches we failed to discover.

## Hard spots for translation

1. **The lifter.** Remill's README still says AArch32 support is "underway"; Thumb, VFP and NEON
   are not there. Toontastic is 99% A32 (only SQLite and a bit of AVPro are Thumb), which helps,
   but `libunity` has ~230k NEON instructions (FMOD mixing, skinning, math). We either finish
   Remill's AArch32 semantics for the ~150 mnemonics we need, or write our own A32 → LLVM IR
   lifter. This is the gating decision.
2. **No 64-bit Unity to swap in.** Unity 5.4 predates arm64 support (added in 2017.4/2018.x), and
   IL2CPP's runtime ABI changed between versions, so we can't drop in a 64-bit `libunity` from
   another Unity release. The whole 26 MB of engine plus game code must be translated.
3. **Indirect control flow at scale.** ~43k indirect call sites, C++ vtables in `libunity`, IL2CPP
   virtual-method tables and `MethodInfo` pointers in `libil2cpp`. The 160k relative relocations
   and `global-metadata.dat` (IL2CPP code registration lists every method pointer) give us the
   function-entry set; everything else needs a guest-address → host-function dispatch map with
   interpreter fallback.
4. **Calls across the host/guest boundary in both directions.** Guest calls into host libc/GL/EGL/NDK
   (thunks), and host calls into guest: `pthread_create` start routines, `sigaction` handlers,
   `qsort`/`bsearch` comparators, OpenSL buffer-queue callbacks on the audio thread, JNI
   `RegisterNatives` methods, `ANativeWindow`/looper callbacks. Every host-visible function pointer
   needs a host-callable trampoline into translated code.
5. **ABI and struct layout.** 32-bit bionic layouts for `struct stat`, `dirent`, `sigaction`,
   `pthread_attr_t`, `addrinfo`, `timespec`/`time_t`, `FILE` (`__sF` is accessed directly), `jmp_buf`.
   Thunks must marshal these, and data imports need guest-memory replicas.
6. **JNI.** `JNIEnv`/`JavaVM` are tables of function pointers; the guest expects 32-bit pointer
   tables and 32-bit `jobject` handles. Needs a guest-side JNIEnv shim that forwards to the real
   64-bit JNIEnv, including varargs (`Call*Method`) and `RegisterNatives`.
7. **Exceptions and unwinding.** ARM EHABI (`.ARM.exidx`) with `_Unwind_*` imported from the system.
   The unwinder must walk the guest stack. Simplest path: build a 32-bit ARM libgcc/libunwind
   unwinder and translate it with the game, instead of thunking `_Unwind_*` to the host.
8. **Garbage collector.** Boehm GC in `libil2cpp` stops threads with signals and scans stacks and
   registers. With guest stacks in guest memory this works if signal delivery saves guest
   registers into a guest-visible `ucontext`. Needs care in the signal bridge.
9. **Atomics.** ~16k `ldrex`/`strex` sites plus `dmb`. Map to AArch64 exclusives or CAS loops with
   matching memory ordering; mutex correctness under the GC depends on it.
10. **Data in code.** Literal pools are interleaved with code (~128k words in the two big libs); a
    recursive-descent disassembler that follows `.ARM.exidx` function starts is required, not a sweep.

Easy parts: no Thumb in the big libs, no JIT, no raw syscalls, no TLS register reads, few switch
tables, and `libsqlite3.so` is stock SQLite that we can replace with a native arm64 build instead
of translating it.

## Verdict

**Hard, but feasible, and a good first target.** It is a "worst normal case" for Unity games:
two very large A32 libraries and heavy NEON, but otherwise clean (no JIT, no anti-tamper, no
self-modifying code, standard NDK imports). A tool that converts Toontastic 3D will handle most
IL2CPP Unity 5.x games of that era with the same runtime bridge.

The biggest risk is the lifter (item 1), then the volume of the bridge (items 4–7).

## What to build first

1. **ELF32 loader and guest address space.** Map all five `.so`s into a 4 GB region, apply
   relocations, resolve imports to thunk stubs. Test: load `libmain` + `libunity` + `libil2cpp`
   and resolve every import with no unknowns.
2. **Function discovery.** Recursive descent from exports, `.ARM.exidx` starts, `R_ARM_RELATIVE`
   targets and IL2CPP code-registration pointers. Output: function list plus literal-pool map.
   Measure against the 71k exidx entries.
3. **Lifter coverage gate.** Run the chosen lifter (Remill AArch32 or our own) over every
   discovered instruction and report unsupported mnemonics. Decide Remill vs. custom from this
   number before building more.
4. **Bridge for libc/pthread/libm** (the shared 80% of imports), with struct marshalling, then
   `libsqlite3` replaced by a native build.
5. **Smoke test** without the Android framework: call `il2cpp_init` from a host harness on Linux
   arm64 and get the IL2CPP VM to boot and run a managed static constructor.
6. Then JNI shim, EGL/GLES 3 thunks, NDK window/input, OpenSL, and full APK repack.
