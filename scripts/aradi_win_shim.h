/* aradi_win_shim.h - Windows build compatibility header (injected via -include).
 *
 * Upstream attack_8r_mitm.c starts with "#define _POSIX_C_SOURCE 200809L" and calls
 * posix_memalign() inside alloc64(), falling back to malloc() when the call fails.
 * On Linux/glibc the POSIX declaration is visible. On this Windows toolchain
 * (zig cc 0.17.1 / mingw-w64 libc) posix_memalign is neither declared nor exported
 * (lld-link: undefined symbol), so the upstream file cannot be compiled as-is.
 *
 * To keep the upstream source byte-identical, this header - which is injected
 * before the first line of the .c file - redirects the call to the source's own
 * malloc() fallback path. The only behavioural difference is that heap blocks are
 * not 64-byte aligned; the artifact uses no SIMD intrinsics (see upstream
 * artifacts/README.md), so alignment is a performance hint only.
 */
#ifndef ARADI_WIN_SHIM_H
#define ARADI_WIN_SHIM_H
#include <errno.h>
#define posix_memalign(memptr, alignment, size) (ENOMEM)
#endif
