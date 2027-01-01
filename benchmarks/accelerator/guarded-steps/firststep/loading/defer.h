/* Include after the public declaration of firststep_v1 in the CPython bridge.
   Only for a trusted, fixed, absolute installation. No file name comes from a
   program, request or repository search path. Never unload Rust code with TLS. */
#include <dlfcn.h>
#include <pthread.h>
#include <stdlib.h>

typedef int32_t (*FirstStep)(uint32_t, const uint8_t *, size_t, const uint8_t *,
                              size_t, const int64_t *, size_t, const uint8_t *,
                              size_t, int64_t *);
static FirstStep complete;
static pthread_once_t resolve_once = PTHREAD_ONCE_INIT;

static void resolve_full(void) {
    static const char name[] = "firststep-complete.so";
    Dl_info info;
    if (!dladdr((const void *)&resolve_full, &info) || !info.dli_fname ||
        info.dli_fname[0] != '/') return;
    const char *last = strrchr(info.dli_fname, '/');
    if (!last) return;
    size_t n = (size_t)(last - info.dli_fname) + 1;
    if (n > SIZE_MAX - sizeof(name)) return;
    char *path = malloc(n + sizeof(name));
    if (!path) return;
    memcpy(path, info.dli_fname, n);
    memcpy(path + n, name, sizeof(name));
    void *handle = dlopen(path, RTLD_LOCAL | RTLD_NOW);
    free(path);
    if (!handle) return;
    FirstStep entry = (FirstStep)dlsym(handle, "firststep_v1");
    if (entry && entry != firststep_v1) complete = entry;
}

static int32_t deferred(uint32_t mode, const uint8_t *source, size_t nsource,
                        const uint8_t *name, size_t nname, const int64_t *args,
                        size_t nargs, const uint8_t *data, size_t ndata, int64_t *out) {
    int32_t status = firststep_v1(mode, source, nsource, name, nname,
                                  args, nargs, data, ndata, out);
    if (status != 2) return status;
    /* A refusal on the small path could mean a missing compiler or a real
       arithmetic error. Only the complete engine may decide, from scratch. */
    if (pthread_once(&resolve_once, resolve_full) || !complete) {
        PyErr_SetString(PyExc_ImportError, "FirstStep companion unavailable");
        return -1;
    }
    memset(out, 0, 24 * sizeof(*out));
    out[1] = -1;
    for (size_t i = 18; i < 24; ++i) out[i] = -1;
    return complete(mode, source, nsource, name, nname, args, nargs, data, ndata, out);
}
