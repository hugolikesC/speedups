/* Compact UTF-8 JSON for one flat, insertion-ordered dictionary at a time. */
#define PY_SSIZE_T_CLEAN
#include <Python.h>
#include <stdint.h>
#include <string.h>

#if PY_VERSION_HEX < 0x030A0000 || defined(Py_GIL_DISABLED)
#error "_fastobjects requires GIL-enabled CPython 3.10 or newer"
#endif

typedef struct {
    PyObject *key, *value;         /* Owned immutable scalars, never the dict. */
    Py_ssize_t start, keylen, vallen;  /* Locations in the published bytes. */
} Field;

typedef struct {
    const char *data;
    Py_ssize_t length, size;       /* Source bytes and final encoded bytes. */
} Part;

typedef struct {
    PyObject *key, *value;         /* Borrowed. Null key means no positional change. */
    Part name, body;
    size_t *bucket;                /* Update after a permutation succeeds. */
    char digits[20];
} Plan;

typedef struct {
    Field old;
    Plan next;
} Cell;

_Static_assert(sizeof(Cell) <= 136 && sizeof(size_t) <= 8, "unexpected storage size");

typedef struct {
    PyObject_HEAD
    Cell *cells;
    Py_ssize_t count, capacity;
    size_t *index;                 /* Hash tag and position + 1. Zero is empty. */
    size_t slots, mask;            /* A zero mask means the index is cold. */
    PyObject *reply;
    int busy;
} Writer;

static int add_size(Py_ssize_t *total, Py_ssize_t extra)
{
    if (extra > PY_SSIZE_T_MAX - *total) {
        PyErr_SetString(PyExc_OverflowError, "JSON object too large");
        return -1;
    }
    *total += extra;
    return 0;
}

/* UTF-8 has no non-ASCII sequence containing an ASCII byte. */
static const unsigned char escape[256] = {
    'u', 'u', 'u', 'u', 'u', 'u', 'u', 'u',
    'b', 't', 'n', 'u', 'f', 'r', 'u', 'u',
    'u', 'u', 'u', 'u', 'u', 'u', 'u', 'u',
    'u', 'u', 'u', 'u', 'u', 'u', 'u', 'u',
    ['"'] = '"', ['\\'] = '\\'
};

static int text_part(Part *part, PyObject *text)
{
    Py_ssize_t n;
    const char *s = PyUnicode_AsUTF8AndSize(text, &n);
    if (!s)
        return -1;                 /* Includes surrogates, even adjacent ones. */
    Py_ssize_t size = n;
    if (add_size(&size, 2) < 0)
        return -1;
    for (Py_ssize_t i = 0; i < n; i++) {
        unsigned char c = escape[(unsigned char)s[i]];
        if (c && add_size(&size, c == 'u' ? 5 : 1) < 0)
            return -1;
    }
    *part = (Part){s, n, size};
    return 0;
}

static int value_part(Plan *p)
{
    PyObject *v = p->value;
    if (PyUnicode_CheckExact(v))
        return text_part(&p->body, v);
    if (v == Py_None)
        p->body = (Part){"null", 4, 4};
    else if (v == Py_True)
        p->body = (Part){"true", 4, 4};
    else if (v == Py_False)
        p->body = (Part){"false", 5, 5};
    else if (PyLong_CheckExact(v)) {
        int overflow = 0;
        long long x = PyLong_AsLongLongAndOverflow(v, &overflow);
        if (x == -1 && PyErr_Occurred())
            return -1;
        if (overflow || x < INT64_MIN || x > INT64_MAX) {
            PyErr_SetString(PyExc_ValueError, "integer outside signed 64-bit range");
            return -1;
        }
        /* Subtract in unsigned arithmetic, including for INT64_MIN. */
        uint64_t mag = x < 0 ? UINT64_C(0) - (uint64_t)x : (uint64_t)x;
        char *end = p->digits + sizeof(p->digits), *s = end;
        do {
            *--s = (char)('0' + mag % 10);
            mag /= 10;
        } while (mag);
        if (x < 0)
            *--s = '-';
        p->body = (Part){s, end - s, end - s};
    } else {
        PyErr_SetString(PyExc_TypeError, "expected a plain str, int, bool or None");
        return -1;
    }
    return 0;
}

static char *emit(char *dst, const Part *p)
{
    Py_ssize_t n = p->length;
    if (p->size == n) {            /* Already encoded. */
        memcpy(dst, p->data, n);
        return dst + n;
    }
    *dst++ = '"';
    if (p->size == n + 2) {
        memcpy(dst, p->data, n);
        dst += n;
    } else {
        static const char hex[] = "0123456789abcdef";
        for (Py_ssize_t i = 0; i < n; i++) {
            unsigned char byte = (unsigned char)p->data[i];
            unsigned char code = escape[byte];
            if (!code) {
                *dst++ = p->data[i];
                continue;
            }
            *dst++ = '\\';
            *dst++ = (char)code;
            if (code == 'u') {
                *dst++ = '0';
                *dst++ = '0';
                *dst++ = hex[byte >> 4];
                *dst++ = hex[byte & 15];
            }
        }
    }
    *dst++ = '"';
    return dst;
}

static int reserve(Writer *w, Py_ssize_t n)
{
    if (n <= w->capacity)
        return 0;
    Py_ssize_t limit = PY_SSIZE_T_MAX / (Py_ssize_t)sizeof(Cell);
    if (n > limit) {
        PyErr_NoMemory();
        return -1;
    }
    Py_ssize_t cap = n / 4 <= limit - n ? n + n / 4 : n;
    Cell *cells = PyMem_Realloc(w->cells, (size_t)cap * sizeof(Cell));
    if (!cells) {
        PyErr_NoMemory();
        return -1;
    }
    w->cells = cells;
    w->capacity = cap;
    return 0;
}

/* Positional hits require no table. Build it only on a misplaced key.
   A long collision cluster may cost a hit, never a wrong association. */
enum { PROBES = 8 };

static int build_index(Writer *w)
{
    size_t slots = 4;
    while (slots < 2 * (size_t)w->count)
        slots *= 2;                /* count <= PY_SSIZE_T_MAX / sizeof(Cell) */
    if (slots > w->slots) {
        size_t *map = PyMem_Realloc(w->index, slots * sizeof(*map));
        if (!map) {
            PyErr_NoMemory();
            return -1;
        }
        w->index = map;
        w->slots = slots;
    }
    memset(w->index, 0, slots * sizeof(*w->index));
    for (Py_ssize_t i = 0; i < w->count; i++) {
        Py_hash_t h = PyObject_Hash(w->cells[i].old.key);
        if (h == -1)
            return -1;
        for (size_t j = 0; j < PROBES; j++) {
            size_t b = ((size_t)h + j) & (slots - 1);
            if (!w->index[b]) {
                /* At half load, the position fits in the low mask bits. */
                w->index[b] = ((size_t)h & ~(slots - 1)) | (size_t)(i + 1);
                break;
            }
        }
    }
    w->mask = slots - 1;
    return 0;
}

/* old is a validated scalar. Matching its exact type excludes subclasses,
   foreign comparisons and equality of True and 1 or False and 0. */
static int same(PyObject *v, PyObject *old)
{
    if (v == old)
        return 1;
    return Py_TYPE(v) == Py_TYPE(old) ? PyObject_RichCompareBool(v, old, Py_EQ) : 0;
}

static Field *find_key(Writer *w, Plan *p, Py_ssize_t i)
{
    if (i < w->count && !w->mask) {
        Field *f = &w->cells[i].old;
        int eq = same(p->key, f->key);
        if (eq < 0)
            return NULL;
        if (eq)
            return f;
    }
    if (!w->mask && build_index(w) < 0)
        return NULL;
    Py_hash_t h = PyObject_Hash(p->key);
    if (h == -1)
        return NULL;
    for (size_t j = 0; j < PROBES; j++) {
        size_t *slot = &w->index[((size_t)h + j) & w->mask];
        if (!*slot)
            break;
        if (((*slot ^ (size_t)h) & ~w->mask) != 0)
            continue;
        Field *f = &w->cells[(*slot & w->mask) - 1].old;
        int eq = same(p->key, f->key);
        if (eq < 0)
            return NULL;
        if (eq) {
            p->bucket = slot;
            return f;
        }
    }
    return NULL;
}

static void drop_tail(Writer *w, Py_ssize_t n)
{
    while (w->count > n) {
        Field *f = &w->cells[--w->count].old;
        Py_DECREF(f->key);
        Py_DECREF(f->value);
    }
}

static PyObject *assemble(Writer *w, PyObject *record)
{
    Py_ssize_t n = PyDict_Size(record);
    if (n < 0 || reserve(w, n) < 0)
        return NULL;
    Py_ssize_t pos = 0, prefix = 0, copied = 1;
    PyObject *k, *v;
    /* The dictionary itself can be edited in place. Only compare entries. */
    while (prefix < n) {
        if (!PyDict_Next(record, &pos, &k, &v))
            goto changed;
        if (prefix >= w->count)
            break;
        Field *f = &w->cells[prefix].old;
        if (k != f->key || v != f->value) {
            int eq = same(k, f->key);
            if (eq > 0)
                eq = same(v, f->value);
            if (eq < 0)
                return NULL;
            if (!eq)
                break;
        }
        prefix++;
    }
    if (prefix == n && n == w->count && w->reply)
        return Py_NewRef(w->reply);
    const char *src = w->reply ? PyBytes_AS_STRING(w->reply) : NULL;
    if (prefix) {
        Field *last = &w->cells[prefix - 1].old;
        copied = last->start + last->keylen + 1 + last->vallen;
    }
    Py_ssize_t size = copied + 1;  /* Both braces included. */
    int keep_index = n == w->count;
    /* The prefix scan already fetched the first differing pair. */
    for (Py_ssize_t i = prefix; i < n; i++) {
        if (i != prefix && !PyDict_Next(record, &pos, &k, &v))
            goto changed;
        if (!PyUnicode_CheckExact(k)) {
            PyErr_SetString(PyExc_TypeError, "keys must be plain strings");
            return NULL;
        }
        Plan *p = &w->cells[i].next;
        Field *f = i < w->count ? &w->cells[i].old : NULL;
        if (f && k == f->key && v == f->value) {
            p->key = NULL;
            if (add_size(&size, f->keylen + f->vallen + 1 + (i != 0)) < 0)
                return NULL;
            continue;
        }
        p->key = k;
        p->value = v;
        p->bucket = NULL;
        if (!f || k != f->key)
            f = prefix < w->count ? find_key(w, p, i) : NULL;
        int reuse = 0;
        if (f) {
            p->name = (Part){src + f->start, f->keylen, f->keylen};
            reuse = same(v, f->value);
            if (reuse < 0)
                return NULL;
            if (reuse)
                p->body = (Part){NULL, 0, f->vallen}; /* Copy the whole pair. */
        } else {
            if (PyErr_Occurred() || text_part(&p->name, k) < 0)
                return NULL;
            keep_index = 0;
        }
        if (!reuse && value_part(p) < 0)
            return NULL;
        if (add_size(&size, i ? 2 : 1) < 0 || add_size(&size, p->name.size) < 0 ||
            add_size(&size, p->body.size) < 0)
            return NULL;
    }

    PyObject *answer = PyBytes_FromStringAndSize(NULL, size);
    if (!answer)
        return NULL;
    /* All validation and fallible operations are complete. Each plan reads
       from the live record, its own digits, literals or the old reply. */
    char *base = PyBytes_AS_STRING(answer);
    if (prefix)
        memcpy(base, src, copied);
    else
        *base = '{';
    char *out = base + copied;
    for (Py_ssize_t i = prefix; i < n;) {
        Plan *p = &w->cells[i].next;
        Field *f = &w->cells[i].old;
        if (!p->key) {
            /* Copy a run of unchanged pairs with the commas between them.
               The output may have shifted, so translate every saved offset. */
            Py_ssize_t begin = f->start - (i != 0);
            Py_ssize_t shift = (out - base) - begin, end;
            do {
                f = &w->cells[i].old;
                end = f->start + f->keylen + 1 + f->vallen;
                f->start += shift;
                i++;
            } while (i < n && !w->cells[i].next.key);
            memcpy(out, src + begin, end - begin);
            out += end - begin;
            continue;
        }
        if (i)
            *out++ = ',';
        f->start = out - base;
        f->keylen = p->name.size;
        f->vallen = p->body.size;
        if (!p->body.data) {
            Py_ssize_t len = f->keylen + 1 + f->vallen;
            memcpy(out, p->name.data, len);
            out += len;
        } else {
            out = emit(out, &p->name);
            *out++ = ':';
            out = emit(out, &p->body);
        }
        if (i >= w->count) {
            f->key = Py_NewRef(p->key);
            f->value = Py_NewRef(p->value);
        } else {
            if (f->key != p->key)
                Py_SETREF(f->key, Py_NewRef(p->key));
            if (f->value != p->value)
                Py_SETREF(f->value, Py_NewRef(p->value));
        }
        /* At equal widths, a hit for every distinct key proves a permutation.
           Each moved key then owns one distinct slot to retarget. */
        if (keep_index && p->bucket)
            *p->bucket = (*p->bucket & ~w->mask) | (size_t)(i + 1);
        i++;
    }
    *out = '}';
    drop_tail(w, n);
    w->count = n;
    if (!keep_index)
        w->mask = 0;
    Py_XSETREF(w->reply, Py_NewRef(answer));
    return answer;
changed:
    PyErr_SetString(PyExc_RuntimeError, "record changed during encoding");
    return NULL;
}

static PyObject *encode(PyObject *self, PyObject *record)
{
    Writer *w = (Writer *)self;
    if (w->busy) {
        PyErr_SetString(PyExc_RuntimeError, "writer is busy");
        return NULL;
    }
    if (!PyDict_CheckExact(record)) {
        PyErr_SetString(PyExc_TypeError, "record must be a plain dict");
        return NULL;
    }
    w->busy = 1;
    PyObject *answer = assemble(w, record);
    w->busy = 0;
    return answer;
}

static void release(Writer *w)
{
    drop_tail(w, 0);
    Py_CLEAR(w->reply);
    PyMem_Free(w->cells);
    PyMem_Free(w->index);
    w->cells = NULL;
    w->index = NULL;
    w->capacity = 0;
    w->slots = w->mask = 0;
}

static PyObject *clear(PyObject *self, PyObject *unused)
{
    (void)unused;
    Writer *w = (Writer *)self;
    if (w->busy) {
        PyErr_SetString(PyExc_RuntimeError, "writer is busy");
        return NULL;
    }
    release(w);
    Py_RETURN_NONE;
}

static void destroy(PyObject *self)
{
    release((Writer *)self);
    PyObject_Del(self);
}

static PyMethodDef methods[] = {
    {"encode", encode, METH_O, "Encode one checked, flat dict in insertion order."},
    {"clear", clear, METH_NOARGS, "Release the snapshot and scratch storage."},
    {NULL, NULL, 0, NULL}
};

static PyTypeObject writer_type = {
    PyVarObject_HEAD_INIT(NULL, 0)
    .tp_name = "_fastobjects.Writer",
    .tp_basicsize = sizeof(Writer),
    .tp_flags = Py_TPFLAGS_DEFAULT | Py_TPFLAGS_DISALLOW_INSTANTIATION,
    .tp_methods = methods,
    .tp_dealloc = destroy,
};

static PyObject *make(PyObject *module, PyObject *unused)
{
    (void)module;
    (void)unused;
    Writer *w = PyObject_New(Writer, &writer_type);
    if (!w)
        return NULL;
    w->cells = NULL;
    w->count = w->capacity = 0;
    w->index = NULL;
    w->slots = w->mask = 0;
    w->reply = NULL;
    w->busy = 0;
    return (PyObject *)w;
}

static PyMethodDef functions[] = {
    {"make", make, METH_NOARGS, "Create an independent JSON writer."},
    {NULL, NULL, 0, NULL}
};

static struct PyModuleDef module = {
    PyModuleDef_HEAD_INIT,
    .m_name = "_fastobjects",
    .m_doc = "Checked compact UTF-8 objects with reusable field locations.",
    .m_size = 0,
    .m_methods = functions,
};

PyMODINIT_FUNC PyInit__fastobjects(void)
{
    if (PyType_Ready(&writer_type) < 0)
        return NULL;
    return PyModule_Create(&module);
}
