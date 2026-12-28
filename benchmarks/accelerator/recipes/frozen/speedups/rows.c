/* Checked scalar JSON rows for regular CPython 3.10+, with a fixed label order. */
#define PY_SSIZE_T_CLEAN
#include <Python.h>
#include <stdint.h>
#include <string.h>

#if PY_VERSION_HEX < 0x030A0000 || defined(Py_GIL_DISABLED)
#error "_fastrows needs a GIL-enabled CPython build, version 3.10 or later"
#endif

typedef struct {
    Py_ssize_t index;       /* Original tuple position in this sorted row. */
    Py_ssize_t prefix;      /* Bytes from the last payload to this payload. */
    Py_ssize_t length;      /* Prior payload size, ignored after clear(). */
    long long number;      /* Valid only if the prior value is an exact int. */
} Field;

typedef struct {
    Field *field;
    Py_ssize_t offset;      /* Start of the payload in the old reply. */
    Py_ssize_t length;
    const char *data;       /* Quoted, raw ASCII or null. NULL means integer. */
    PyObject *owner;
    long long number;       /* Uncommitted integer, rendered directly into the result. */
    unsigned char direct;  /* Safe borrowed ASCII, still needs enclosing quotes. */
} Patch;

typedef struct {
    PyObject_HEAD
    Py_ssize_t width;
    Field *fields;
    Patch *work;           /* Scratch. No Python references between calls. */
    PyObject *quote;       /* Bound json.JSONEncoder().encode method. */
    PyObject *layout;      /* Constant ASCII bytes with empty payload slots. */
    PyObject *previous;    /* Exact tuple of validated, immutable scalars. */
    PyObject *reply;       /* Fully assembled, never modified once published. */
    int plain;             /* Standard encoder, allow direct ASCII. */
    int busy;
} Rows;

static int grow(Py_ssize_t *total, Py_ssize_t size)
{
    if (size > PY_SSIZE_T_MAX - *total) {
        PyErr_SetString(PyExc_OverflowError, "JSON reply is too large");
        return -1;
    }
    *total += size;
    return 0;
}

static void discard(Patch *work, Py_ssize_t count)
{
    for (Py_ssize_t i = 0; i < count; i++) {
        Py_CLEAR(work[i].owner);
        work[i].data = NULL;
        work[i].direct = 0;
    }
}

/* Each input lane is at most 127. The additions below are at most
   127 + 127, so no carry can reach another lane. No alignment or native
   byte order is assumed. */
static inline int safe_word(const Py_UCS1 *s)
{
    const uint64_t ones = UINT64_C(0x0101010101010101);
    const uint64_t high = ones * 128;
    uint64_t x;
    memcpy(&x, s, sizeof(x));
    uint64_t ok = (x + ones * 96)                /* byte >= 32 */
                & ~(x + ones)                    /* byte != DEL */
                & ((x ^ (ones * 34)) + ones * 127)  /* not quote */
                & ((x ^ (ones * 92)) + ones * 127); /* not backslash */
    return (ok & high) == high;
}

static inline int safe_ascii(const Py_UCS1 *s, Py_ssize_t n)
{
    if (n < 8) {
        for (Py_ssize_t i = 0; i < n; ++i) {
            unsigned c = s[i];
            if (c - 32u >= 95u || c == '"' || c == '\\')
                return 0;
        }
        return 1;
    }
    /* The last word may overlap its predecessor. All loads stay in bounds. */
    const Py_UCS1 *last = s + (n - 8);
    for (; s < last; s += 8) {
        if (!safe_word(s))
            return 0;
    }
    return safe_word(last);
}

/* A direct patch borrows immutable one-byte data held by the input tuple
   (or by the labels and positions while constructing the layout). Length
   includes both quotes even though they are added only at copy time. */
static inline char *emit(char *dst, const Patch *p)
{
    if (p->direct) {
        dst[0] = '"';
        memcpy(dst + 1, p->data, (size_t)(p->length - 2));
        dst[p->length - 1] = '"';
    } else {
        memcpy(dst, p->data, (size_t)p->length);
    }
    return dst + p->length;
}

static int quoted(Rows *r, PyObject *text, Patch *p)
{
    if (r->plain && PyUnicode_IS_READY(text) && PyUnicode_IS_ASCII(text)) {
        const Py_UCS1 *s = PyUnicode_1BYTE_DATA(text);
        Py_ssize_t n = PyUnicode_GET_LENGTH(text);
        if (safe_ascii(s, n)) {
            if (n > PY_SSIZE_T_MAX - 2) {
                PyErr_SetString(PyExc_OverflowError, "JSON reply is too large");
                return -1;
            }
            p->direct = 1;
            p->data = (const char *)s;
            p->length = n + 2;
            return 0;
        }
    }
    p->owner = PyObject_CallOneArg(r->quote, text);
    if (!p->owner)
        return -1;
    if (!PyUnicode_CheckExact(p->owner)) {
        PyErr_SetString(PyExc_TypeError, "JSON encoder did not return a string");
        return -1;
    }
    p->data = PyUnicode_AsUTF8AndSize(p->owner, &p->length);
    if (!p->data)
        return -1;
    if (PyUnicode_GetLength(p->owner) != p->length) {
        PyErr_SetString(PyExc_ValueError, "expected an ASCII JSON string");
        return -1;
    }
    return 0;
}

/* Sorted labels are escaped after sorting. Two distinct Python names can
   have identical JSON source spellings. Keep one slot for each original. */
static int layout(Rows *r, PyObject *names)
{
    PyObject *positions = PyDict_New(), *labels = NULL;
    Py_ssize_t size = 3;  /* Trailing ]] and LF, or [] and LF. */
    int result = -1;
    if (!positions)
        return -1;
    for (Py_ssize_t i = 0; i < r->width; i++) {
        PyObject *name = PyTuple_GET_ITEM(names, i);
        if (!PyUnicode_CheckExact(name)) {
            PyErr_SetString(PyExc_TypeError, "labels must be plain strings");
            goto done;
        }
        PyObject *index = PyLong_FromSsize_t(i);
        if (!index)
            goto done;
        int rc = PyDict_SetItem(positions, name, index);
        Py_DECREF(index);
        if (rc < 0)
            goto done;
    }
    if (PyDict_Size(positions) != r->width) {
        PyErr_SetString(PyExc_ValueError, "duplicate label");
        goto done;
    }
    labels = PySequence_List(names);
    if (!labels || PyList_Sort(labels) < 0)
        goto done;
    for (Py_ssize_t i = 0; i < r->width; i++) {
        PyObject *name = PyList_GET_ITEM(labels, i);
        PyObject *index = PyDict_GetItemWithError(positions, name);
        if (!index)
            goto done;  /* Every exact label is in positions. */
        Field *f = &r->fields[i];
        f->index = PyLong_AsSsize_t(index);
        if (f->index < 0 || quoted(r, name, &r->work[i]) < 0)
            goto done;
        f->prefix = i ? 4 : 3;
        if (grow(&f->prefix, r->work[i].length) < 0 || grow(&size, f->prefix) < 0)
            goto done;
    }
    r->layout = PyBytes_FromStringAndSize(NULL, size);
    if (!r->layout)
        goto done;
    char *out = PyBytes_AS_STRING(r->layout);
    for (Py_ssize_t i = 0; i < r->width; i++) {
        Patch *p = &r->work[i];
        memcpy(out, i ? "],[" : "[[", i ? 3 : 2);
        out += i ? 3 : 2;
        out = emit(out, p);
        *out++ = ',';
    }
    memcpy(out, r->width ? "]]\n" : "[]\n", 3);
    result = 0;
done:
    discard(r->work, r->width);  /* Initially zero-filled, including on error. */
    Py_XDECREF(labels);
    Py_DECREF(positions);
    return result;
}

/* Both helpers receive only [-10**18, 10**18]. Negation is safe.
   Compute the exact width before allocating. Most short numbers need
   no divisions here and at most one division when written. */
static inline Py_ssize_t decimal_size(long long n)
{
    unsigned long long v = (unsigned long long)(n < 0 ? -n : n);
    Py_ssize_t size = n < 0;
    while (v >= 10000) {
        size += 4;
        v /= 10000;
    }
    return size + (v < 100 ? 1 + (v >= 10) : 3 + (v >= 1000));
}

static inline void write_number(char *dst, Patch *p)
{
    static const char pairs[] =
        "0001020304050607080910111213141516171819"
        "2021222324252627282930313233343536373839"
        "4041424344454647484950515253545556575859"
        "6061626364656667686970717273747576777879"
        "8081828384858687888990919293949596979899";
    long long n = p->number;
    unsigned long long v = (unsigned long long)(n < 0 ? -n : n);
    char *end = dst + p->length;
    p->field->number = n;
    if (n < 0)
        *dst = '-';
    while (v >= 100) {
        end -= 2;
        memcpy(end, pairs + 2 * (v % 100), 2);
        v /= 100;
    }
    if (v < 10)
        end[-1] = (char)('0' + v);
    else
        memcpy(end - 2, pairs + 2 * v, 2);
}

/* Return 0 for an unchanged scalar, 1 for a replacement, -1 for an error.
   Pointer equality is only against a previously validated, immutable scalar.
   Never invoke a user-defined comparison or conversion during validation. */
static int prepare(Rows *r, PyObject *value, PyObject *old, Field *f, Patch *p)
{
    if (old == value)
        return 0;
    if (PyLong_CheckExact(value)) {
        int overflow = 0;
        long long n = PyLong_AsLongLongAndOverflow(value, &overflow);
        if (n == -1 && PyErr_Occurred())
            return -1;
        if (overflow || n < -1000000000000000000LL || n > 1000000000000000000LL) {
            PyErr_SetString(PyExc_ValueError, "integer outside [-10**18, 10**18]");
            return -1;
        }
        if (old && PyLong_CheckExact(old) && n == f->number)
            return 0;
        p->number = n;
        p->length = decimal_size(n);
        p->data = NULL;
        return 1;
    }
    /* Matching the old type now limits equality to a plain str. */
    if (old && Py_TYPE(value) == Py_TYPE(old)) {
        int equal = PyObject_RichCompareBool(value, old, Py_EQ);
        if (equal != 0)
            return equal < 0 ? -1 : 0;
    }
    if (value == Py_None) {
        p->data = "null";
        p->length = 4;
        return 1;
    }
    if (PyUnicode_CheckExact(value))
        return quoted(r, value, p) < 0 ? -1 : 1;
    PyErr_SetString(PyExc_TypeError, "expected a plain integer, plain string or None");
    return -1;
}

static PyObject *assemble(Rows *r, PyObject *values)
{
    PyObject *prior = r->previous;
    PyObject *source = prior ? r->reply : r->layout;
    /* pos follows source offsets. For resized fields, subtract old spans
       and count new bytes separately to avoid transient size overflow. */
    Py_ssize_t size = PyBytes_GET_SIZE(source), added = 0, pos = 0, count = 0;
    PyObject *answer = NULL;
    int fragments = 0;
    for (Py_ssize_t i = 0; i < r->width; i++) {
        Field *f = &r->fields[i];
        PyObject *value = PyTuple_GET_ITEM(values, f->index);
        PyObject *old = prior ? PyTuple_GET_ITEM(prior, f->index) : NULL;
        Py_ssize_t length = prior ? f->length : 0;
        pos += f->prefix;
        Patch *p = &r->work[count];
        int changed = prepare(r, value, old, f, p);
        if (changed < 0) {
            /* A failed escape can still own a temporary Python string. */
            discard(p, 1);
            goto done;
        }
        if (changed) {
            fragments |= p->data != NULL;
            p->field = f;
            p->offset = pos;
            count++;
            if (p->length != length) {
                size -= length;
                if (grow(&added, p->length) < 0)
                    goto done;
            }
        }
        pos += length;
    }
    if (!count)
        return Py_NewRef(source);

    if (grow(&size, added) < 0)
        goto done;
    answer = PyBytes_FromStringAndSize(NULL, size);
    if (!answer)
        goto done;

    /* No fallible operations remain. The runs between consecutive patches
       consist solely of unchanged payloads and fixed punctuation/labels.
       On the first call source is the bare layout, with zero old lengths. */
    const char *src = PyBytes_AS_STRING(source);
    char *dst = PyBytes_AS_STRING(answer);
    if (!added && !fragments) {
        /* Each integer has positive width, so added == 0 means EVERY
           replacement preserves its old offset and width. A zero net
           size change alone would not suffice. */
        memcpy(dst, src, size);
        for (Py_ssize_t j = 0; j < count; j++)
            write_number(dst + r->work[j].offset, &r->work[j]);
    }
    else {
        Py_ssize_t read = 0;
        for (Py_ssize_t j = 0; j < count; j++) {
            Patch *p = &r->work[j];
            Py_ssize_t keep = p->offset - read;
            memcpy(dst, src + read, keep);
            dst += keep;
            if (p->data) {
                dst = emit(dst, p);
            } else {
                write_number(dst, p);
                dst += p->length;
            }
            read = p->offset + (prior ? p->field->length : 0);
            p->field->length = p->length;
        }
        memcpy(dst, src + read, PyBytes_GET_SIZE(source) - read);
    }
    Py_XSETREF(r->previous, Py_NewRef(values));
    Py_XSETREF(r->reply, Py_NewRef(answer));
done:
    if (fragments)
        discard(r->work, count);
    return answer;
}

static PyObject *encode(PyObject *self, PyObject *values)
{
    Rows *r = (Rows *)self;
    if (r->busy || !r->layout || !r->quote) {
        PyErr_SetString(PyExc_RuntimeError, "writer unavailable or already in use");
        return NULL;
    }
    if (!PyTuple_CheckExact(values)) {
        PyErr_SetString(PyExc_TypeError, "values must be a plain tuple");
        return NULL;
    }
    if (PyTuple_GET_SIZE(values) != r->width) {
        PyErr_SetString(PyExc_ValueError, "expected one value per name");
        return NULL;
    }
    if (values == r->previous)
        return Py_NewRef(r->reply);
    r->busy = 1;
    PyObject *answer = assemble(r, values);
    r->busy = 0;
    return answer;
}

static PyObject *reset(PyObject *self, PyObject *unused)
{
    (void)unused;
    Rows *r = (Rows *)self;
    if (r->busy) {
        PyErr_SetString(PyExc_RuntimeError, "writer already in use");
        return NULL;
    }
    Py_CLEAR(r->previous);
    Py_CLEAR(r->reply);
    Py_RETURN_NONE;
}

static int visit_rows(PyObject *self, visitproc visit, void *arg)
{
    Rows *r = (Rows *)self;
    Py_VISIT(r->quote);
    Py_VISIT(r->layout);
    Py_VISIT(r->previous);
    Py_VISIT(r->reply);
    return 0;
}

static int release(PyObject *self)
{
    Rows *r = (Rows *)self;
    Py_CLEAR(r->quote);
    Py_CLEAR(r->layout);
    Py_CLEAR(r->previous);
    Py_CLEAR(r->reply);
    return 0;
}

static void destroy(PyObject *self)
{
    PyObject_GC_UnTrack(self);
    Rows *r = (Rows *)self;
    release(self);
    PyMem_Free(r->fields);
    PyMem_Free(r->work);
    PyObject_GC_Del(self);
}

static PyMethodDef instance_methods[] = {
    {"encode", encode, METH_O, "Encode one exact tuple of checked scalar values."},
    {"clear", reset, METH_NOARGS, "Forget the previous tuple and answer, retaining the labels."},
    {NULL, NULL, 0, NULL}
};

static PyTypeObject writer_type = {
    PyVarObject_HEAD_INIT(NULL, 0)
    .tp_name = "_fastrows.Writer",
    .tp_basicsize = sizeof(Rows),
    .tp_flags = Py_TPFLAGS_DEFAULT | Py_TPFLAGS_HAVE_GC | Py_TPFLAGS_DISALLOW_INSTANTIATION,
    .tp_traverse = visit_rows,
    .tp_clear = release,
    .tp_dealloc = destroy,
    .tp_methods = instance_methods,
};

static PyObject *get_quote(void)
{
    PyObject *module = PyImport_ImportModule("json");
    if (!module)
        return NULL;
    PyObject *cls = PyObject_GetAttrString(module, "JSONEncoder");
    Py_DECREF(module);
    if (!cls)
        return NULL;
    PyObject *encoder = PyObject_CallNoArgs(cls);
    Py_DECREF(cls);
    if (!encoder)
        return NULL;
    PyObject *quote = PyObject_GetAttrString(encoder, "encode");
    Py_DECREF(encoder);
    return quote;
}

/* Accept the first json.encoder implementation, and keep its identity in
   the module. A writer with a replacement encode method must still dispatch
   that method, even on ordinary ASCII. This also keeps imports lazy. */
typedef struct {
    PyObject *encode;
} EncoderState;

static int regular_encoder(PyObject *module, PyObject *quote)
{
    if (!PyMethod_Check(quote))
        return 0;
    PyObject *function = PyMethod_GET_FUNCTION(quote);
    if (!PyFunction_Check(function))
        return 0;
    EncoderState *state = PyModule_GetState(module);
    if (!state)
        return 0;
    if (!state->encode) {
        PyObject *origin = PyDict_GetItemString(PyImport_GetModuleDict(), "json.encoder");
        if (!origin)
            return PyErr_Occurred() ? -1 : 0;
        if (!PyModule_Check(origin) || PyFunction_GetGlobals(function) != PyModule_GetDict(origin))
            return 0;
        state->encode = Py_NewRef(function);
    }
    return state->encode == function;
}

static int visit_module(PyObject *module, visitproc visit, void *arg)
{
    EncoderState *state = PyModule_GetState(module);
    if (state)
        Py_VISIT(state->encode);
    return 0;
}

static int clear_module(PyObject *module)
{
    EncoderState *state = PyModule_GetState(module);
    if (state)
        Py_CLEAR(state->encode);
    return 0;
}

static void free_module(void *module)
{
    (void)clear_module((PyObject *)module);
}

static PyObject *make(PyObject *module, PyObject *names)
{
    if (!PyTuple_CheckExact(names)) {
        PyErr_SetString(PyExc_TypeError, "names must be a plain tuple");
        return NULL;
    }
    Py_ssize_t n = PyTuple_GET_SIZE(names);
    if ((size_t)n > (size_t)PY_SSIZE_T_MAX / sizeof(Field) ||
        (size_t)n > (size_t)PY_SSIZE_T_MAX / sizeof(Patch))
        return PyErr_NoMemory();
    Rows *r = PyObject_GC_New(Rows, &writer_type);
    if (!r)
        return NULL;
    r->width = n;
    r->busy = 1;
    r->quote = r->layout = r->previous = r->reply = NULL;
    r->fields = n ? PyMem_Calloc((size_t)n, sizeof(Field)) : NULL;
    r->work = n ? PyMem_Calloc((size_t)n, sizeof(Patch)) : NULL;
    PyObject_GC_Track(r);
    if (n && (!r->fields || !r->work)) {
        Py_DECREF(r);
        return PyErr_NoMemory();
    }
    r->quote = get_quote();
    r->plain = r->quote ? regular_encoder(module, r->quote) : -1;
    if (r->plain < 0 || layout(r, names) < 0) {
        Py_DECREF(r);
        return NULL;
    }
    r->busy = 0;
    return (PyObject *)r;
}

static PyMethodDef functions[] = {
    {"make", make, METH_O, "Prepare one writer for a fixed, distinct tuple of string labels."},
    {NULL, NULL, 0, NULL}
};

static struct PyModuleDef module = {
    PyModuleDef_HEAD_INIT,
    .m_name = "_fastrows",
    .m_doc = "Optional checked JSON writer for fixed labels.",
    .m_size = sizeof(EncoderState),
    .m_traverse = visit_module,
    .m_clear = clear_module,
    .m_free = free_module,
    .m_methods = functions,
};

PyMODINIT_FUNC PyInit__fastrows(void)
{
    if (PyType_Ready(&writer_type) < 0)
        return NULL;
    return PyModule_Create(&module);
}
