/* Optional CPython implementation of the SSE parser in sse.py.
 * No I/O and no pointers into input buffers survive a call. The Python
 * adapter owns lifecycle checks and chooses batch or one-event delivery.
 */
#define PY_SSIZE_T_CLEAN
#include <Python.h>
#include <string.h>

#define CAPSULE "streaming.sse_reader"

typedef struct {
    Py_ssize_t max_line, max_event, max_data, used;
    Py_ssize_t tail_size, tail_cap;
    char *tail;
    int first, cr, running;
    const char *errors;
    PyObject *make, *limit, *message, *newline, *names;
    PyObject *name, *body, *id, *retry;
} Reader;

static void release(Reader *s) {
    PyMem_Free(s->tail);
    Py_XDECREF(s->make);
    Py_XDECREF(s->limit);
    Py_XDECREF(s->names);
    Py_XDECREF(s->message);
    Py_XDECREF(s->newline);
    Py_XDECREF(s->name);
    Py_XDECREF(s->body);
    Py_XDECREF(s->id);
    Py_XDECREF(s->retry);
    PyMem_Free(s);
}

static void destroy(PyObject *handle) {
    Reader *s = PyCapsule_GetPointer(handle, CAPSULE);
    if (s != NULL) release(s);
}

static PyObject *create(PyObject *module, PyObject *args) {
    (void)module;
    PyObject *make, *limit, *names;
    Py_ssize_t line, event, data;
    int replace;
    if (!PyArg_ParseTuple(args, "OOOnnnp:create", &make, &limit, &names, &line, &event, &data, &replace))
        return NULL;
    if (line < 1 || event < 1 || data < 1 || !PyCallable_Check(make) ||
        !PyExceptionClass_Check(limit) || (names != Py_None && !PyFrozenSet_Check(names))) {
        PyErr_SetString(PyExc_ValueError, "invalid parser options");
        return NULL;
    }
    Reader *s = PyMem_Calloc(1, sizeof(*s));
    if (!s) return PyErr_NoMemory();
    s->max_line = line;
    s->max_event = event;
    s->max_data = data;
    s->first = 1;
    s->errors = replace ? "replace" : "strict";
    s->names = Py_NewRef(names);
    s->make = Py_NewRef(make);
    s->limit = Py_NewRef(limit);
    s->retry = Py_NewRef(Py_None);
    s->message = PyUnicode_FromString("message");
    s->newline = PyUnicode_FromString("\n");
    s->id = PyUnicode_FromString("");
    if (!s->message || !s->newline || !s->id) {
        release(s);
        return NULL;
    }
    PyObject *handle = PyCapsule_New(s, CAPSULE, destroy);
    if (!handle) release(s);
    return handle;
}

static int bounds(Reader *s, Py_ssize_t extra) {
    /* Subtract before adding. The optional partial BOM is at most 2 bytes. */
    if (extra > s->max_line - s->tail_size) {
        PyErr_SetString(s->limit, "SSE line exceeds max_line_bytes");
        return -1;
    }
    if (extra > s->max_event - s->used - s->tail_size) {
        PyErr_SetString(s->limit, "SSE block exceeds max_event_bytes");
        return -1;
    }
    return 0;
}

/* Call after bounds(), except for an initial prefix of the UTF-8 BOM. */
static int stash(Reader *s, const char *p, Py_ssize_t n) {
    if (!n) return 0;
    Py_ssize_t need = s->tail_size + n;
    if (s->tail_cap < need) {
        Py_ssize_t cap = s->tail_cap ? s->tail_cap : 64;
        while (cap < need) {
            if (cap > PY_SSIZE_T_MAX / 2) { cap = need; break; }
            cap *= 2;
        }
        char *tmp = PyMem_Realloc(s->tail, (size_t)cap);
        if (!tmp) { PyErr_NoMemory(); return -1; }
        s->tail = tmp;
        s->tail_cap = cap;
    }
    memcpy(s->tail + s->tail_size, p, (size_t)n);
    s->tail_size = need;
    return 0;
}

/* The usual single data line stays a string. Allocate a list only when a
 * second line arrives, then join exactly once on dispatch. Steals text. */
static int add_data(Reader *s, PyObject *text) {
    if (!s->body) {
        s->body = text;
        return 0;
    }
    Py_ssize_t count = PyList_Check(s->body) ? PyList_GET_SIZE(s->body) : 1;
    if (count >= s->max_data) {
        Py_DECREF(text);
        PyErr_SetString(s->limit, "too many data lines in one event");
        return -1;
    }
    if (!PyList_Check(s->body)) {
        PyObject *lines = PyList_New(2);
        if (!lines) { Py_DECREF(text); return -1; }
        PyList_SET_ITEM(lines, 0, s->body);
        PyList_SET_ITEM(lines, 1, text);
        s->body = lines;
        return 0;
    }
    int status = PyList_Append(s->body, text);
    Py_DECREF(text);
    return status;
}

static int dispatch(Reader *s, PyObject **out) {
    s->used = 0;
    if (!s->body) {
        Py_CLEAR(s->name);
        return 0;
    }
    PyObject *name = s->name && PyUnicode_GET_LENGTH(s->name) ? s->name : s->message;
    if (s->names != Py_None) {
        int keep = PySet_Contains(s->names, name);
        if (keep < 0) return -1;
        if (!keep) {
            Py_CLEAR(s->body);
            Py_CLEAR(s->name);
            return 0;
        }
    }
    PyObject *text = s->body;
    if (PyList_Check(text)) {
        text = PyUnicode_Join(s->newline, text);
        if (!text) return -1;
        Py_SETREF(s->body, text);
    }
    PyObject *fields[] = {name, text, s->id, s->retry};
    *out = PyObject_Vectorcall(s->make, fields, 4, NULL);
    Py_CLEAR(s->body);
    Py_CLEAR(s->name);
    return *out ? 1 : -1;
}

/* A malformed non-decimal field is ignored, even after a long digit run. */
static int set_retry(Reader *s, const char *p, Py_ssize_t n) {
    if (!n) return 0;
    while (n && *p == '0') { ++p; --n; }
    unsigned long long x = 0;
    for (Py_ssize_t i = 0; i < n; ++i) {
        if (p[i] < '0' || p[i] > '9') return 0;
        if (i < 18) x = x * 10 + (unsigned)(p[i] - '0');
    }
    if (n > 18) {
        PyErr_SetString(s->limit, "retry exceeds 18 significant digits");
        return -1;
    }
    PyObject *value = PyLong_FromUnsignedLongLong(x);
    if (!value) return -1;
    Py_SETREF(s->retry, value);
    return 0;
}

static int field(Reader *s, const char *p, Py_ssize_t n, PyObject **out) {
    if (!n) return dispatch(s, out);
    s->used += n;
    const char *colon = memchr(p, ':', (size_t)n);
    Py_ssize_t k = colon ? colon - p : n;
    Py_ssize_t start = colon ? k + 1 : n;
    if (start < n && p[start] == ' ') ++start;
    const char *v = p + start;
    Py_ssize_t len = n - start;
    int data = k == 4 && !memcmp(p, "data", 4);
    int name = k == 5 && !memcmp(p, "event", 5);
    int id = k == 2 && !memcmp(p, "id", 2);
    int retry = k == 5 && !memcmp(p, "retry", 5);
    if (!data && !name && !id && !retry) {
        /* Validate comments and unknown field names too. */
        PyObject *line = PyUnicode_DecodeUTF8(p, n, s->errors);
        if (!line) return -1;
        Py_DECREF(line);
        return 0;
    }
    PyObject *text = PyUnicode_DecodeUTF8(v, len, s->errors);
    if (!text) return -1;
    if (data) return add_data(s, text);
    if (name) {
        Py_XSETREF(s->name, text);
    } else if (id && !memchr(v, '\0', (size_t)len)) {
        Py_SETREF(s->id, text);
    } else {
        Py_DECREF(text);
        if (retry) return set_retry(s, v, len);
    }
    return 0;
}

/* A batch invocation collects events. A lazy invocation stops on the first
 * event and returns its byte cursor, before looking at any later record. */
static PyObject *scan(Reader *s, const char *p, Py_ssize_t size, Py_ssize_t pos, int lazy) {
    PyObject *list = lazy ? NULL : PyList_New(0);
    if (!lazy && !list) return NULL;
    if (s->cr && pos < size) {
        if (p[pos] == '\n') ++pos;
        s->cr = 0;
    }
    if (s->first && pos < size) {
        const char *bom = "\xef\xbb\xbf";
        Py_ssize_t need = 3 - s->tail_size, span = size - pos;
        Py_ssize_t k = span < need ? span : need;
        if (k > 0 && !memcmp(p + pos, bom + s->tail_size, (size_t)k)) {
            if (k < need) {
                if (stash(s, p + pos, k) < 0) goto fail;
                pos += k;
                goto done;
            }
            pos += k;
            s->tail_size = 0;
        }
        s->first = 0;
    }
    int lf = !lazy && !memchr(p + pos, '\r', (size_t)(size - pos));
    while (pos < size) {
        Py_ssize_t start = pos;
        if (lf) {
            const char *q = memchr(p + start, '\n', (size_t)(size - start));
            pos = q ? q - p : size;
        } else {
            while (pos < size && p[pos] != '\n' && p[pos] != '\r') ++pos;
        }
        Py_ssize_t n = pos - start;
        if (bounds(s, n) < 0) goto fail;
        if (pos == size) {
            if (stash(s, p + start, n) < 0) goto fail;
            break;
        }
        const char *line = p + start;
        if (s->tail_size) {
            if (stash(s, line, n) < 0) goto fail;
            line = s->tail;
            n = s->tail_size;
            s->tail_size = 0;
        }
        if (p[pos++] == '\r') {
            if (pos == size) s->cr = 1;
            else if (p[pos] == '\n') ++pos;
        }
        PyObject *event = NULL;
        int status = field(s, line, n, &event);
        if (status < 0) goto fail;
        if (status > 0) {
            if (lazy) return Py_BuildValue("Nn", event, pos);
            int err = PyList_Append(list, event);
            Py_DECREF(event);
            if (err < 0) goto fail;
        }
    }
done:
    if (lazy) return Py_BuildValue("On", Py_None, pos);
    return list;
fail:
    Py_XDECREF(list);
    return NULL;
}

static Reader *reader(PyObject *handle) {
    Reader *s = PyCapsule_GetPointer(handle, CAPSULE);
    if (s && s->running) {
        PyErr_SetString(PyExc_RuntimeError, "recursive stream use");
        return NULL;
    }
    return s;
}

static PyObject *push(PyObject *module, PyObject *args) {
    (void)module;
    PyObject *handle, *chunk;
    Py_ssize_t pos = 0;
    int lazy = 0;
    if (!PyArg_ParseTuple(args, "OO!|np:push", &handle, &PyBytes_Type, &chunk, &pos, &lazy))
        return NULL;
    Reader *s = reader(handle);
    if (!s) return NULL;
    if (pos < 0 || pos > PyBytes_GET_SIZE(chunk)) {
        PyErr_SetString(PyExc_ValueError, "cursor outside chunk");
        return NULL;
    }
    s->running = 1;
    PyObject *out = scan(s, PyBytes_AS_STRING(chunk), PyBytes_GET_SIZE(chunk), pos, lazy);
    s->running = 0;
    return out;
}

static PyObject *finish(PyObject *module, PyObject *handle) {
    (void)module;
    Reader *s = reader(handle);
    if (!s || bounds(s, 0) < 0) return NULL;
    if (s->tail_size) {
        PyObject *text = PyUnicode_DecodeUTF8(s->tail, s->tail_size, s->errors);
        if (!text) return NULL;
        Py_DECREF(text);
    }
    Py_RETURN_NONE;
}

static PyObject *metadata(PyObject *module, PyObject *handle) {
    (void)module;
    Reader *s = reader(handle);
    return s ? PyTuple_Pack(2, s->id, s->retry) : NULL;
}

static PyMethodDef methods[] = {
    {"create", create, METH_VARARGS, NULL},
    {"push", push, METH_VARARGS, NULL},
    {"finish", finish, METH_O, NULL},
    {"metadata", metadata, METH_O, NULL},
    {NULL, NULL, 0, NULL}
};
static struct PyModuleDef module = {
    PyModuleDef_HEAD_INIT, "_sse_fast", NULL, -1, methods, NULL, NULL, NULL, NULL
};
PyMODINIT_FUNC PyInit__sse_fast(void) { return PyModule_Create(&module); }
