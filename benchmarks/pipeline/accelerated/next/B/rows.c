/* Checked scalar JSON rows for regular CPython 3.10+, with a fixed label order. */
#define PY_SSIZE_T_CLEAN
#include <Python.h>
#include <limits.h>
#include <string.h>

#if PY_VERSION_HEX < 0x030A0000 || defined(Py_GIL_DISABLED)
#error "_fastrows needs a GIL-enabled CPython build, version 3.10 or later"
#endif

typedef struct {
    Py_ssize_t index;       /* Original tuple position in this sorted row. */
    Py_ssize_t prefix;      /* Bytes from the last payload to this payload. */
    Py_ssize_t length;      /* Prior payload size, ignored after clear(). */
} Field;

typedef struct {
    Field *field;
    Py_ssize_t offset;      /* Start of the payload in the old reply. */
    Py_ssize_t length;
    const char *data;       /* Points into owner, integer or the literal null. */
    PyObject *owner;
    char integer[20];       /* Includes space for the minus in -10**18. */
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
    }
}

static int quoted(Rows *r, PyObject *text, Patch *p)
{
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

/* Return whether label a follows b, or -1 on error. A duplicate must
   meet its equal either during run detection or at a merge of two runs. */
static int label_after(PyObject *names, Py_ssize_t a, Py_ssize_t b)
{
    int cmp = PyUnicode_Compare(PyTuple_GET_ITEM(names, a),
                               PyTuple_GET_ITEM(names, b));
    if (cmp < 0 && PyErr_Occurred())
        return -1;
    if (!cmp) {
        PyErr_SetString(PyExc_ValueError, "duplicate label");
        return -1;
    }
    return cmp > 0;
}

static Py_ssize_t common_prefix(PyObject *names, Py_ssize_t n)
{
    PyObject *first = PyTuple_GET_ITEM(names, 0);
    Py_ssize_t limit = PyUnicode_GET_LENGTH(first);
    for (Py_ssize_t i = 1; i < n && limit; i++) {
        PyObject *s = PyTuple_GET_ITEM(names, i);
        Py_ssize_t len = PyUnicode_GET_LENGTH(s);
        if (limit > len)
            limit = len;
        /* Use native bytes only for equality at the same code unit width. */
        if (PyUnicode_KIND(s) == PyUnicode_KIND(first) &&
            !memcmp(PyUnicode_DATA(first), PyUnicode_DATA(s),
                    (size_t)limit * PyUnicode_KIND(s)))
            continue;
        Py_ssize_t j = 0;
        while (j < limit && PyUnicode_READ_CHAR(first, j) == PyUnicode_READ_CHAR(s, j))
            j++;
        limit = j;
    }
    return limit;
}

/* Keep the first varying code point and as many seven-bit digits as fit.
   Stop at a saturated digit. Truncation and zero padding can tie but can
   never invert two strings. Ties always use the original Python names. */
static Py_ssize_t label_key(PyObject *s, Py_ssize_t start)
{
    Py_ssize_t n = PyUnicode_GET_LENGTH(s);
    if (start == n)
        return 0;
    int shift = (int)(sizeof(Py_ssize_t) * CHAR_BIT) - 1 - 21;
    size_t key = (size_t)PyUnicode_READ_CHAR(s, start) << shift;
    for (Py_ssize_t j = start + 1; j < n && shift >= 7; j++) {
        Py_UCS4 c = PyUnicode_READ_CHAR(s, j);
        shift -= 7;
        key |= (size_t)(c < 127 ? c : 127) << shift;
        if (c >= 127)
            break;
    }
    return (Py_ssize_t)key;
}

static int label_order(Rows *r, PyObject *names)
{
    Py_ssize_t n = r->width;
    Field *f = r->fields;
    /* Invalid classes take precedence over any duplicate names. */
    for (Py_ssize_t i = 0; i < n; i++) {
        PyObject *name = PyTuple_GET_ITEM(names, i);
        if (!PyUnicode_CheckExact(name)) {
            PyErr_SetString(PyExc_TypeError, "labels must be plain strings");
            return -1;
        }
#if PY_VERSION_HEX < 0x030C0000
        /* Prepare legacy strings before using the Unicode access macros. */
        if (PyUnicode_GetLength(name) < 0)
            return -1;
#endif
        f[i].index = i;
    }

    /* Store exclusive endpoints in unused integer slots. No owners or
       borrowed Python references are placed in the scratch space. */
    Patch *runs = r->work;
    Py_ssize_t count = 0;
    for (Py_ssize_t lo = 0, hi; lo < n; lo = hi) {
        hi = lo + 1;
        if (hi < n) {
            int asc = label_after(names, hi, lo);
            if (asc < 0)
                return -1;
            while (++hi < n) {
                int step = label_after(names, hi, hi - 1);
                if (step < 0)
                    return -1;
                if (step != asc)
                    break;
            }
            if (!asc) {
                for (Py_ssize_t i = lo; i < hi; i++)
                    f[i].index = lo + (hi - 1 - i);
            }
        }
        runs[count++].length = hi;
    }

    /* For few runs leave every zero-initialized key tied. For many,
       prepare one key per original tuple position to speed up merging. */
    if (count >= 16) {
        Py_ssize_t start = common_prefix(names, n);
        for (Py_ssize_t i = 0; i < n; i++)
            f[i].length = label_key(PyTuple_GET_ITEM(names, i), start);
    }

    /* Merge adjacent runs. Save just the left half in prefix slots.
       Output cannot overtake the right cursor while left items remain. */
    while (count > 1) {
        Py_ssize_t lo = 0, used = 0;
        for (Py_ssize_t j = 1; j < count; j += 2) {
            Py_ssize_t mid = runs[j - 1].length, hi = runs[j].length;
            Py_ssize_t a = lo, b = mid, k = lo;
            for (Py_ssize_t i = lo; i < mid; i++)
                f[i].prefix = f[i].index;
            while (a < mid && b < hi) {
                Py_ssize_t x = f[a].prefix, y = f[b].index;
                Py_ssize_t kx = f[x].length, ky = f[y].length;
                int right = kx != ky ? kx > ky : label_after(names, x, y);
                if (right < 0)
                    return -1;
                f[k++].index = right ? y : x;
                a += !right;
                b += right;
            }
            while (a < mid)
                f[k++].index = f[a++].prefix;
            runs[used++].length = hi;
            lo = hi;
        }
        if (count & 1)
            runs[used++].length = n;
        count = used;
    }
    return 0;
}

/* Sort by raw code points before escaping. Distinct inputs can produce
   identical ASCII JSON spellings, so keep their original tuple indices. */
static int layout(Rows *r, PyObject *names)
{
    Py_ssize_t size = 3;  /* Trailing ]] and LF, or [] and LF. */
    int result = -1;
    if (label_order(r, names) < 0)
        goto done;
    for (Py_ssize_t i = 0; i < r->width; i++) {
        Field *f = &r->fields[i];
        PyObject *name = PyTuple_GET_ITEM(names, f->index);
        f->length = 0;  /* Done using the temporary key. */
        if (quoted(r, name, &r->work[i]) < 0)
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
        memcpy(out, p->data, p->length);
        out += p->length;
        *out++ = ',';
    }
    memcpy(out, r->width ? "]]\n" : "[]\n", 3);
    result = 0;
done:
    discard(r->work, r->width);  /* Initially zero-filled, including on error. */
    return result;
}

/* Called only for values in [-10**18, 10**18], so negation is safe. */
static void decimal(long long n, Patch *p)
{
    unsigned long long mag = (unsigned long long)(n < 0 ? -n : n);
    char *end = p->integer + sizeof(p->integer);
    char *s = end;
    do {
        *--s = (char)('0' + mag % 10);
        mag /= 10;
    } while (mag);
    if (n < 0)
        *--s = '-';
    p->data = s;
    p->length = end - s;
}

/* Return 0 for an unchanged scalar, 1 for a replacement, -1 for an error.
   Pointer equality is only against a previously validated, immutable scalar.
   Never invoke a user-defined comparison or conversion during validation. */
static int prepare(Rows *r, PyObject *value, PyObject *old, Patch *p)
{
    if (old == value)
        return 0;
    /* An exact match with the old type limits equality to a plain int or str. */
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
    if (PyLong_CheckExact(value)) {
        int overflow = 0;
        long long n = PyLong_AsLongLongAndOverflow(value, &overflow);
        if (n == -1 && PyErr_Occurred())
            return -1;
        if (overflow || n < -1000000000000000000LL || n > 1000000000000000000LL) {
            PyErr_SetString(PyExc_ValueError, "integer outside [-10**18, 10**18]");
            return -1;
        }
        decimal(n, p);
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
    /* pos traverses the existing source. Its prefixes and old lengths
       sum to the source size less the three-byte tail. Check the NEW size
       independently, before allocating or writing any part of the reply. */
    Py_ssize_t size = PyBytes_GET_SIZE(r->layout), pos = 0, count = 0;
    PyObject *answer = NULL;
    for (Py_ssize_t i = 0; i < r->width; i++) {
        Field *f = &r->fields[i];
        PyObject *value = PyTuple_GET_ITEM(values, f->index);
        PyObject *old = prior ? PyTuple_GET_ITEM(prior, f->index) : NULL;
        Py_ssize_t length = prior ? f->length : 0;
        pos += f->prefix;
        Patch *p = &r->work[count];
        int changed = prepare(r, value, old, p);
        if (changed < 0) {
            /* A failed escape can still own a temporary Python string. */
            Py_CLEAR(p->owner);
            goto done;
        }
        if (changed) {
            p->field = f;
            p->offset = pos;
            count++;
        }
        if (grow(&size, changed ? p->length : length) < 0)
            goto done;
        pos += length;
    }
    if (!count)
        return Py_NewRef(source);

    answer = PyBytes_FromStringAndSize(NULL, size);
    if (!answer)
        goto done;

    /* No fallible operations remain. The runs between consecutive patches
       consist solely of unchanged payloads and fixed punctuation/labels.
       On the first call source is the bare layout, with zero old lengths. */
    const char *src = PyBytes_AS_STRING(source);
    char *dst = PyBytes_AS_STRING(answer);
    Py_ssize_t read = 0;
    for (Py_ssize_t j = 0; j < count; j++) {
        Patch *p = &r->work[j];
        Py_ssize_t keep = p->offset - read;
        memcpy(dst, src + read, keep);
        dst += keep;
        memcpy(dst, p->data, p->length);
        dst += p->length;
        read = p->offset + (prior ? p->field->length : 0);
        p->field->length = p->length;
    }
    memcpy(dst, src + read, PyBytes_GET_SIZE(source) - read);
    Py_XSETREF(r->previous, Py_NewRef(values));
    Py_XSETREF(r->reply, Py_NewRef(answer));
done:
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

static PyObject *make(PyObject *module, PyObject *names)
{
    (void)module;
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
    if (!r->quote || layout(r, names) < 0) {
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
    .m_size = 0,
    .m_methods = functions,
};

PyMODINIT_FUNC PyInit__fastrows(void)
{
    if (PyType_Ready(&writer_type) < 0)
        return NULL;
    return PyModule_Create(&module);
}
