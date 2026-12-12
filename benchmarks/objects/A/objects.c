/* Stateless flat JSON objects for GIL-enabled CPython 3.10 and later. */
#define PY_SSIZE_T_CLEAN
#include <Python.h>
#include <stdint.h>
#include <string.h>

#if PY_VERSION_HEX < 0x030A0000 || defined(Py_GIL_DISABLED)
#error "_fastobjects requires GIL-enabled CPython 3.10 or later"
#endif

typedef unsigned char Byte;

typedef struct {
    Byte *start;
    Byte *end;
    Byte local[2048];
} Buffer;

/* Reserve n bytes plus a small fixed allowance. The old buffer remains
   owned by b on failure. Only the fresh cursor survives a relocation. */
static Byte *grow(Buffer *b, Byte *out, Py_ssize_t n, Py_ssize_t extra)
{
    Py_ssize_t used = out - b->start;
    Py_ssize_t cap = b->end - b->start;
    if (n > PY_SSIZE_T_MAX - extra - used) {
        PyErr_SetString(PyExc_OverflowError, "JSON object too large");
        return NULL;
    }
    Py_ssize_t need = used + n + extra;
    if (cap <= PY_SSIZE_T_MAX / 2 && need < 2 * cap)
        need = 2 * cap;

    Byte *base;
    if (b->start == b->local) {
        base = PyMem_Malloc((size_t)need);
        if (base)
            memcpy(base, b->local, (size_t)used);
    } else {
        base = PyMem_Realloc(b->start, (size_t)need);
    }
    if (!base) {
        PyErr_NoMemory();
        return NULL;
    }
    b->start = base;
    b->end = base + need;
    return base + used;
}

/* Only ASCII bytes can require escaping in already validated UTF-8. */
static const Byte escape[256] = {
    'u','u','u','u','u','u','u','u', 'b','t','n','u','f','r','u','u',
    'u','u','u','u','u','u','u','u', 'u','u','u','u','u','u','u','u',
    ['"'] = '"', ['\\'] = '\\'
};

/* Underflow within a byte detects controls or equality after XOR. The
   least significant matching byte has no incoming borrow. High input
   bytes are masked out. We only need to know if any byte matches. */
static inline int needs_escape(uint64_t word)
{
    const uint64_t ones = UINT64_C(0x0101010101010101);
    uint64_t hit = (word - 0x20 * ones) |
                   ((word ^ (0x22 * ones)) - ones) |
                   ((word ^ (0x5c * ones)) - ones);
    return (hit & ~word & (0x80 * ones)) != 0;
}

/* The caller has at least eight bytes on each side. memcpy permits
   unaligned inputs and keeps byte order independent of the host. */
static inline int copy_plain8(Byte *out, const Byte *s)
{
    uint64_t word;
    memcpy(&word, s, 8);
    if (needs_escape(word))
        return 0;
    memcpy(out, &word, 8);
    return 1;
}

/* A key can be followed by a colon, a 20-byte integer and a comma.
   Keep that space available after every quoted string. */
enum { SPARE = 1 + 20 + 1 };

/* One input byte takes at most six bytes. */
static inline Byte *put_byte(Byte *out, Byte c)
{
    Byte tag = escape[c];
    if (!tag) {
        *out++ = c;
        return out;
    }
    *out++ = '\\';
    *out++ = tag;
    if (tag == 'u') {
        *out++ = '0';
        *out++ = '0';
        *out++ = (Byte)('0' + (c >> 4));
        *out++ = (Byte)"0123456789abcdef"[c & 15];
    }
    return out;
}

/* Finish a quoted string from the first suspect byte or block. Reserve
   the remaining raw length plus five possible extra bytes per byte in
   this chunk, the closing quote and the scalar allowance. */
static Byte *escaped(Buffer *b, Byte *out, const Byte *s, Py_ssize_t n)
{
    do {
        Py_ssize_t count = n > 16 ? 16 : n;
        Py_ssize_t stop = n - count;
        Py_ssize_t extra = 5 * count + 1 + SPARE;
        if (n > b->end - out - extra) {
            out = grow(b, out, n, extra);
            if (!out)
                return NULL;
        }
        while (n > stop) {
            out = put_byte(out, *s++);
            n--;
        }
        while (n >= 8 && copy_plain8(out, s)) {
            s += 8;
            n -= 8;
            out += 8;
        }
    } while (n);
    *out++ = '"';
    return out;
}

/* Return NULL for a non-scalar. Byte-sized characters are always valid. */
static inline Byte *put_scalar(Byte *out, Py_UCS4 c)
{
    if (c < 0x80)
        return put_byte(out, (Byte)c);
    if (c < 0x800) {
        *out++ = (Byte)(0xc0 | (c >> 6));
    } else {
        if (c < 0x10000) {
            if (c >= 0xd800 && c <= 0xdfff)
                return NULL;
            *out++ = (Byte)(0xe0 | (c >> 12));
        } else {
            if (c > 0x10ffff)
                return NULL;
            *out++ = (Byte)(0xf0 | (c >> 18));
            *out++ = (Byte)(0x80 | ((c >> 12) & 63));
        }
        *out++ = (Byte)(0x80 | ((c >> 6) & 63));
    }
    *out++ = (Byte)(0x80 | (c & 63));
    return out;
}

/* Avoid allocating a UTF-8 view for short, newly created strings.
   The bound keeps the six-byte worst-case reserve small. */
enum { SHORT_LIMIT = 16 };

static Byte *short_text(Buffer *b, Byte *out, PyObject *text, Py_ssize_t n)
{
    if (6 * n > b->end - out - (2 + SPARE)) {
        out = grow(b, out, 6 * n, 2 + SPARE);
        if (!out)
            return NULL;
    }
    *out++ = '"';
    /* Select the source width once per string. */
    if (PyUnicode_KIND(text) == PyUnicode_1BYTE_KIND) {
        const Py_UCS1 *s = PyUnicode_1BYTE_DATA(text);
        for (Py_ssize_t i = 0; i < n; i++)
            out = put_scalar(out, s[i]);
    } else if (PyUnicode_KIND(text) == PyUnicode_2BYTE_KIND) {
        const Py_UCS2 *s = PyUnicode_2BYTE_DATA(text);
        for (Py_ssize_t i = 0; i < n; i++) {
            out = put_scalar(out, s[i]);
            if (!out)
                break;
        }
    } else {
        const Py_UCS4 *s = PyUnicode_4BYTE_DATA(text);
        for (Py_ssize_t i = 0; i < n; i++) {
            out = put_scalar(out, s[i]);
            if (!out)
                break;
        }
    }
    if (!out) {
        PyErr_SetString(PyExc_ValueError, "invalid Unicode scalar");
        return NULL;
    }
    *out++ = '"';
    return out;
}

static Byte *quote(Buffer *b, Byte *out, PyObject *text)
{
    Py_ssize_t n;
    const Byte *s;
    /* Compact ASCII is already valid UTF-8. For longer Unicode strings
       or legacy representations, let CPython do strict conversion. */
    if (PyUnicode_IS_COMPACT_ASCII(text)) {
        n = PyUnicode_GET_LENGTH(text);
        s = PyUnicode_1BYTE_DATA(text);
    } else if (PyUnicode_IS_COMPACT(text) &&
               PyUnicode_GET_LENGTH(text) <= SHORT_LIMIT) {
        return short_text(b, out, text, PyUnicode_GET_LENGTH(text));
    } else {
        s = (const Byte *)PyUnicode_AsUTF8AndSize(text, &n);
        if (!s)
            return NULL;
    }
    if (n > b->end - out - (2 + SPARE)) {
        out = grow(b, out, n, 2 + SPARE);
        if (!out)
            return NULL;
    }
    *out++ = '"';
    while (n >= 8) {
        if (!copy_plain8(out, s))
            return escaped(b, out, s, n);
        s += 8;
        n -= 8;
        out += 8;
    }
    if (n >= 4) {
        /* Two overlapping four-byte windows cover a 4..7 byte tail.
           Both writes agree in the overlap. Neither reads past the end. */
        uint32_t first, last;
        memcpy(&first, s, 4);
        memcpy(&last, s + n - 4, 4);
        if (needs_escape(((uint64_t)first << 32) | last))
            return escaped(b, out, s, n);
        memcpy(out, &first, 4);
        memcpy(out + n - 4, &last, 4);
        out += n;
    } else {
        while (n) {
            Byte c = *s;
            if (escape[c])
                return escaped(b, out, s, n);
            *out++ = c;
            s++;
            n--;
        }
    }
    *out++ = '"';
    return out;
}

static const char pairs[] =
    "00010203040506070809" "10111213141516171819" "20212223242526272829"
    "30313233343536373839" "40414243444546474849" "50515253545556575859"
    "60616263646566676869" "70717273747576777879" "80818283848586878889"
    "90919293949596979899";

static inline Byte *pair(Byte *out, unsigned n)
{
    memcpy(out, pairs + 2 * n, 2);
    return out + 2;
}

/* Unsigned subtraction also handles -2**63. At most 19 magnitude digits
   means at most four zero-padded groups after the leading group. */
static Byte *integer(Byte *out, long long value)
{
    uint64_t n = (uint64_t)value;
    if (value < 0) {
        *out++ = '-';
        n = 0 - n;
    }
    uint16_t tail[4];
    unsigned count = 0;
    while (n >= 10000) {
        tail[count++] = (uint16_t)(n % 10000);
        n /= 10000;
    }
    unsigned head = (unsigned)n;
    if (head >= 100) {
        unsigned first = head / 100;
        if (first < 10)
            *out++ = (Byte)('0' + first);
        else
            out = pair(out, first);
        out = pair(out, head % 100);
    } else if (head >= 10) {
        out = pair(out, head);
    } else {
        *out++ = (Byte)('0' + head);
    }
    while (count) {
        unsigned part = tail[--count];
        out = pair(out, part / 100);
        out = pair(out, part % 100);
    }
    return out;
}

static PyObject *encode(PyObject *self, PyObject *record)
{
    (void)self;
    if (!PyDict_CheckExact(record)) {
        PyErr_SetString(PyExc_TypeError, "expected a plain dict");
        return NULL;
    }
    Buffer b;
    b.start = b.local;
    b.end = b.local + sizeof(b.local);
    Byte *out = b.start;
    *out++ = '{';
    PyObject *result = NULL, *key, *value;
    Py_ssize_t pos = 0;
    while (PyDict_Next(record, &pos, &key, &value)) {
        if (!PyUnicode_CheckExact(key)) {
            PyErr_SetString(PyExc_TypeError, "expected a plain string key");
            goto done;
        }
        out = quote(&b, out, key);
        if (!out)
            goto done;
        *out++ = ':';
        if (PyUnicode_CheckExact(value)) {
            out = quote(&b, out, value);
            if (!out)
                goto done;
        } else if (PyLong_CheckExact(value)) {
            int overflow = 0;
            long long n = PyLong_AsLongLongAndOverflow(value, &overflow);
            if (n == -1 && PyErr_Occurred())
                goto done;
            if (overflow || n < INT64_MIN || n > INT64_MAX) {
                PyErr_SetString(PyExc_ValueError, "integer outside the signed 64-bit range");
                goto done;
            }
            out = integer(out, n);
        } else if (value == Py_None) {
            memcpy(out, "null", 4);
            out += 4;
        } else if (value == Py_True) {
            memcpy(out, "true", 4);
            out += 4;
        } else if (value == Py_False) {
            memcpy(out, "false", 5);
            out += 5;
        } else {
            PyErr_SetString(PyExc_TypeError, "expected a plain str, int, bool or None");
            goto done;
        }
        *out++ = ',';
    }
    if (out == b.start + 1)
        *out++ = '}';
    else
        out[-1] = '}';
    result = PyBytes_FromStringAndSize((const char *)b.start, out - b.start);
done:
    if (b.start != b.local)
        PyMem_Free(b.start);
    return result;
}

static PyObject *clear(PyObject *self, PyObject *unused)
{
    (void)self;
    (void)unused;
    Py_RETURN_NONE;
}

static PyMethodDef methods[] = {
    {"encode", encode, METH_O, "Encode one flat dict as compact UTF-8 JSON."},
    {"clear", clear, METH_NOARGS, "No state is retained between calls."},
    {NULL, NULL, 0, NULL}
};

static PyTypeObject writer = {
    PyVarObject_HEAD_INIT(NULL, 0)
    .tp_name = "_fastobjects.Writer",
    .tp_basicsize = sizeof(PyObject),
    .tp_flags = Py_TPFLAGS_DEFAULT | Py_TPFLAGS_DISALLOW_INSTANTIATION,
    .tp_methods = methods
};

static PyObject *make(PyObject *module, PyObject *unused)
{
    (void)module;
    (void)unused;
    return PyObject_New(PyObject, &writer);
}

static PyMethodDef functions[] = {
    {"make", make, METH_NOARGS, "Create a stateless JSON object writer."},
    {NULL, NULL, 0, NULL}
};

static struct PyModuleDef module = {
    PyModuleDef_HEAD_INIT,
    .m_name = "_fastobjects",
    .m_size = 0,
    .m_methods = functions
};

PyMODINIT_FUNC PyInit__fastobjects(void)
{
    if (PyType_Ready(&writer) < 0)
        return NULL;
    return PyModule_Create(&module);
}
