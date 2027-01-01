/* Synchronous launches for small, trusted jobs from a single-threaded Mac
   process. No shell, path search, inherited extra descriptors or daemon. */
#define PY_SSIZE_T_CLEAN
#include <Python.h>
#include <crt_externs.h>
#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <signal.h>
#include <spawn.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <sys/wait.h>
#include <unistd.h>

#ifndef POSIX_SPAWN_CLOEXEC_DEFAULT
#error "Requires the macOS close-by-default spawn option"
#endif

enum { LIMIT = 8 * 1024 * 1024, CHUNK = 16384 };

typedef struct {
    char *data;
    size_t used;
    size_t capacity;
} Buffer;

static int append(Buffer *b, const char *src, size_t n) {
    if (n > LIMIT - b->used) return EFBIG;
    if (b->used + n > b->capacity) {
        size_t cap = b->capacity ? b->capacity : 1024;
        while (cap < b->used + n) cap *= 2;
        void *next = realloc(b->data, cap);
        if (!next) return ENOMEM;
        b->data = next;
        b->capacity = cap;
    }
    memcpy(b->data + b->used, src, n);
    b->used += n;
    return 0;
}

static void close_one(int *fd) {
    if (*fd >= 0) {
        close(*fd);
        *fd = -1;
    }
}

/* Drain both channels fairly. If a result exceeds the bound keep draining
   and reap the child before reporting an error. No partial result escapes. */
static int collect(int out, int err, Buffer buf[2]) {
    struct pollfd channels[2] = {{out, POLLIN, 0}, {err, POLLIN, 0}};
    int failure = 0;
    char bytes[CHUNK];
    while (channels[0].fd >= 0 || channels[1].fd >= 0) {
        int ready = poll(channels, 2, -1);
        if (ready < 0) {
            if (errno == EINTR) continue;
            return errno;
        }
        for (int i = 0; i < 2; i++) {
            if (channels[i].fd < 0 || !channels[i].revents) continue;
            if (channels[i].revents & POLLNVAL) return EBADF;
            if (!(channels[i].revents & (POLLIN | POLLHUP))) return EIO;
            ssize_t n = read(channels[i].fd, bytes, sizeof(bytes));
            if (n < 0) {
                if (errno == EINTR) continue;
                return errno;
            }
            if (!n) channels[i].fd = -1;
            else if (!failure) failure = append(&buf[i], bytes, (size_t)n);
        }
    }
    return failure;
}

static int dispatch(char *const *argv, int *code, Buffer buf[2]) {
    int ends[4] = {-1, -1, -1, -1};
    posix_spawn_file_actions_t actions;
    posix_spawnattr_t attr;
    int actions_ready = 0, attr_ready = 0, failure = 0;
    sigset_t defaults;
    pid_t child;
    for (int fd = 0; fd < 3; ++fd)
        if (fcntl(fd, F_GETFD) < 0) return errno;
    if (pipe(ends) < 0 || pipe(ends + 2) < 0) {
        failure = errno;
        goto done;
    }
    for (int i = 0; i < 4; ++i) {
        if (fcntl(ends[i], F_SETFD, FD_CLOEXEC) < 0) {
            failure = errno;
            goto done;
        }
    }
    sigemptyset(&defaults);
    sigaddset(&defaults, SIGPIPE);
#ifdef SIGXFSZ
    sigaddset(&defaults, SIGXFSZ);
#endif
#ifdef SIGXFZ
    sigaddset(&defaults, SIGXFZ);
#endif
#define CHECK(call) do { failure = (call); if (failure) goto done; } while (0)
    CHECK(posix_spawnattr_init(&attr));
    attr_ready = 1;
    CHECK(posix_spawn_file_actions_init(&actions));
    actions_ready = 1;
    CHECK(posix_spawnattr_setsigdefault(&attr, &defaults));
    CHECK(posix_spawnattr_setflags(&attr, POSIX_SPAWN_CLOEXEC_DEFAULT | POSIX_SPAWN_SETSIGDEF));
    CHECK(posix_spawn_file_actions_addopen(&actions, 0, "/dev/null", O_RDONLY, 0));
    CHECK(posix_spawn_file_actions_adddup2(&actions, ends[1], 1));
    CHECK(posix_spawn_file_actions_adddup2(&actions, ends[3], 2));
    CHECK(posix_spawn(&child, argv[0], &actions, &attr, argv, *_NSGetEnviron()));
#undef CHECK
    close_one(&ends[1]);
    close_one(&ends[3]);
    failure = collect(ends[0], ends[2], buf);
    close_one(&ends[0]);
    close_one(&ends[2]);
    int status;
    pid_t got;
    do {
        got = waitpid(child, &status, 0);
    } while (got < 0 && errno == EINTR);
    if (got < 0) failure = errno;
    else if (WIFEXITED(status)) *code = WEXITSTATUS(status);
    else if (WIFSIGNALED(status)) *code = -WTERMSIG(status);
    else failure = ECHILD;
done:
    if (actions_ready) posix_spawn_file_actions_destroy(&actions);
    if (attr_ready) posix_spawnattr_destroy(&attr);
    for (int i = 0; i < 4; ++i) close_one(&ends[i]);
    return failure;
}

static PyObject *launch(PyObject *self, PyObject *args) {
    (void)self;
    if (!PyTuple_CheckExact(args) && !PyList_CheckExact(args)) {
        PyErr_SetString(PyExc_TypeError, "expected a plain list or tuple");
        return NULL;
    }
    PyObject *seq = PySequence_Tuple(args);
    if (!seq) return NULL;
    Py_ssize_t n = PyTuple_GET_SIZE(seq);
    if (n < 1 || n > 4096) {
        Py_DECREF(seq);
        PyErr_SetString(PyExc_ValueError, "expected 1 to 4096 arguments");
        return NULL;
    }
    PyObject *result = NULL;
    PyObject *owners = PyTuple_New(n);
    char **argv = PyMem_Calloc((size_t)n + 1, sizeof(*argv));
    Buffer buf[2] = {{0}, {0}};
    if (!owners || !argv) {
        PyErr_NoMemory();
        goto done;
    }
    for (Py_ssize_t i = 0; i < n; i++) {
        PyObject *obj = PyTuple_GET_ITEM(seq, i);
        PyObject *encoded;
        if (PyUnicode_CheckExact(obj)) encoded = PyUnicode_EncodeFSDefault(obj);
        else if (PyBytes_CheckExact(obj)) encoded = Py_NewRef(obj);
        else {
            PyErr_SetString(PyExc_TypeError, "arguments must be plain str or bytes");
            goto done;
        }
        if (!encoded) goto done;
        PyTuple_SET_ITEM(owners, i, encoded);
        argv[i] = PyBytes_AS_STRING(encoded);
        if (memchr(argv[i], 0, (size_t)PyBytes_GET_SIZE(encoded))) {
            PyErr_SetString(PyExc_ValueError, "embedded NUL in argument");
            goto done;
        }
    }
    if (argv[0][0] != '/') {
        PyErr_SetString(PyExc_ValueError, "absolute executable path required");
        goto done;
    }
    PyObject *path = PyTuple_GET_ITEM(seq, 0);
    if (PySys_Audit("subprocess.Popen", "OOOO", path, seq, Py_None, Py_None) < 0) goto done;
    int code = 0, failure;
    Py_BEGIN_ALLOW_THREADS
    failure = dispatch(argv, &code, buf);
    Py_END_ALLOW_THREADS
    if (PyErr_CheckSignals() < 0) goto done;
    if (failure) {
        if (failure == EFBIG) PyErr_SetString(PyExc_OverflowError, "stream exceeds 8 MiB");
        else if (failure == ENOMEM) PyErr_NoMemory();
        else {
            errno = failure;
            PyErr_SetFromErrnoWithFilenameObject(PyExc_OSError, path);
        }
        goto done;
    }
    result = Py_BuildValue("(iy#y#)", code,
                           buf[0].data ? buf[0].data : "", (Py_ssize_t)buf[0].used,
                           buf[1].data ? buf[1].data : "", (Py_ssize_t)buf[1].used);
done:
    free(buf[0].data);
    free(buf[1].data);
    PyMem_Free(argv);
    Py_XDECREF(owners);
    Py_DECREF(seq);
    return result;
}

static PyMethodDef ops[] = {
    {"run", launch, METH_O, "run(argv) -> (returncode, stdout_bytes, stderr_bytes)"},
    {NULL, NULL, 0, NULL}
};

static struct PyModuleDef definition = {
    PyModuleDef_HEAD_INIT, "direct_launch", "Bounded synchronous command runs on macOS.",
    -1, ops, NULL, NULL, NULL, NULL
};
PyMODINIT_FUNC PyInit_direct_launch(void) { return PyModule_Create(&definition); }
