/* Trusted LF-terminated TSV with int64 and compact JSON string-pair fields. */
#define PY_SSIZE_T_CLEAN
#include <Python.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

typedef struct {
    const char *line, *label;
    Py_ssize_t size;
    union {
        uint64_t number;
        PyObject *folded;
    } key;
} Row;

static PyObject *
malformed(void)
{
    PyErr_SetString(PyExc_ValueError, "invalid ranking input");
    return NULL;
}

/* Map signed integer order onto unsigned order, including INT64_MIN. */
static int
parse(Row *r, const char *start, const char *lf)
{
    int negative = start < lf && *start == '-';
    const char *digits = start + negative, *p = digits;
    uint64_t magnitude = 0, sign = UINT64_C(1) << 63;
    while (p < lf && *p >= '0' && *p <= '9') {
        if (p - digits == 19)
            return -1;
        magnitude = magnitude * 10 + (unsigned)(*p++ - '0');
    }
    if (p == digits || magnitude > sign - (uint64_t)!negative ||
        (*digits == '0' && (negative || p - digits > 1)) ||
        lf - p < 3 || p[0] != '\t' || p[1] != '[' || p[2] != '"')
        return -1;
    r->key.number = negative ? sign - magnitude : sign + magnitude;
    r->line = start;
    r->label = p + 3;
    r->size = lf - start + 1;
    return 0;
}

/* Read exactly four hex digits. The caller checks that all four exist. */
static int
hex4(const char *p)
{
    int value = 0;
    for (int i = 0; i < 4; ++i) {
        unsigned c = (unsigned char)p[i];
        int digit;
        if (c >= '0' && c <= '9')
            digit = (int)c - '0';
        else if ((c | 32) >= 'a' && (c | 32) <= 'f')
            digit = (int)(c | 32) - 'a' + 10;
        else
            return -1;
        value = value * 16 + digit;
    }
    return value;
}

/* Expand JSON escapes into a private UTF-8 buffer. Each escape produces
   fewer bytes than it consumes. An escaped zero remains a literal byte. */
static PyObject *
unescape(const char *p, const char *end)
{
    char *buffer = PyMem_Malloc((size_t)(end - p));
    if (buffer == NULL)
        return PyErr_NoMemory();
    char *to = buffer;
    while (p < end) {
        char ch = *p++;
        if (ch != '\\') {
            *to++ = ch;
            continue;
        }
        if (p == end)
            goto bad;
        ch = *p++;
        if (ch != 'u') {
            static const char names[] = "\"\\/bfnrt", values[] = "\"\\/\b\f\n\r\t";
            const char *match = memchr(names, ch, sizeof(names) - 1);
            if (!match)
                goto bad;
            *to++ = values[match - names];
            continue;
        }
        if (end - p < 4)
            goto bad;
        int code = hex4(p);
        p += 4;
        if (code < 0 || (code >= 0xdc00 && code <= 0xdfff))
            goto bad;
        if (code >= 0xd800 && code <= 0xdbff) {
            if (end - p < 6 || p[0] != '\\' || p[1] != 'u')
                goto bad;
            int low = hex4(p + 2);
            if (low < 0xdc00 || low > 0xdfff)
                goto bad;
            p += 6;
            code = 0x10000 + (code - 0xd800) * 1024 + low - 0xdc00;
        }
        if (code < 0x80) {
            *to++ = (char)code;
        } else {
            if (code < 0x800) {
                *to++ = (char)(0xc0 | (code >> 6));
            } else {
                if (code < 0x10000) {
                    *to++ = (char)(0xe0 | (code >> 12));
                } else {
                    *to++ = (char)(0xf0 | (code >> 18));
                    *to++ = (char)(0x80 | ((code >> 12) & 63));
                }
                *to++ = (char)(0x80 | ((code >> 6) & 63));
            }
            *to++ = (char)(0x80 | (code & 63));
        }
    }
    PyObject *text = PyUnicode_DecodeUTF8(buffer, to - buffer, "strict");
    PyMem_Free(buffer);
    return text;
bad:
    PyMem_Free(buffer);
    return malformed();
}

static PyObject *
fold(const Row *r, PyObject *method)
{
    const char *p = r->label, *end = r->line + r->size - 1;
    int escaped = 0;
    while (p < end && *p != '"') {
        if (*p == '\\') {
            escaped = 1;
            ++p;
            if (p == end)
                return malformed();
        }
        ++p;
    }
    if (end - p < 3 || p[1] != ',' || p[2] != '"')
        return malformed();
    PyObject *text = escaped ? unescape(r->label, p)
                             : PyUnicode_DecodeUTF8(r->label, p - r->label, "strict");
    if (text == NULL)
        return NULL;
    PyObject *key = PyObject_CallMethodNoArgs(text, method);
    Py_DECREF(text);
    return key;
}

/* The input spans all belong to one byte array. Start positions resolve
   equal folded labels in original order even on an unstable system sort. */
static int
compare(const void *aa, const void *bb)
{
    const Row *a = aa, *b = bb;
    int order = PyUnicode_Compare(a->key.folded, b->key.folded);
    return order ? order : (a->line > b->line) - (a->line < b->line);
}

static int
resolve(Row *group, Py_ssize_t n, Py_ssize_t need, PyObject *method)
{
    Py_ssize_t count = 0;
    for (; count < n; ++count) {
        if ((count & 4095) == 4095 && PyErr_CheckSignals() < 0)
            break;
        PyObject *key = fold(group + count, method);
        if (!key)
            break;
        group[count].key.folded = key;
    }
    if (count == n) {
        if (need == 1 || n == 2) {
            Py_ssize_t best = 0;
            for (Py_ssize_t i = 1; i < n; ++i) {
                if (compare(group + i, group + best) < 0)
                    best = i;
            }
            Row tmp = group[0];
            group[0] = group[best];
            group[best] = tmp;
        } else {
            qsort(group, (size_t)n, sizeof(Row), compare);
        }
    }
    for (Py_ssize_t i = 0; i < count; ++i)
        Py_DECREF(group[i].key.folded);
    return count == n && !PyErr_Occurred() ? 0 : -1;
}

/* Stable passes from low to high byte. Subtracting the smallest key keeps
   the number of passes proportional to the width of the observed range. */
static Row *
order(Row *in, Row *out, Py_ssize_t n, uint64_t low, uint64_t high)
{
    uint64_t span = high - low;
    for (unsigned shift = 0; span; shift += 8, span >>= 8) {
        Py_ssize_t slots[256] = {0};
        for (Py_ssize_t i = 0; i < n; ++i)
            ++slots[((in[i].key.number - low) >> shift) & 255];
        Py_ssize_t pos = 0;
        for (int d = 0; d < 256; ++d) {
            Py_ssize_t amount = slots[d];
            slots[d] = pos;
            pos += amount;
        }
        for (Py_ssize_t i = 0; i < n; ++i) {
            unsigned d = (unsigned)((in[i].key.number - low) >> shift) & 255;
            out[slots[d]++] = in[i];
        }
        Row *tmp = in;
        in = out;
        out = tmp;
    }
    return in;
}

static PyObject *
run(PyObject *data, Py_ssize_t k)
{
    const char *start = PyBytes_AS_STRING(data);
    Py_ssize_t size = PyBytes_GET_SIZE(data);
    if (size == 0 || k == 0)
        return PyBytes_FromStringAndSize("", 0);
    if (start[size - 1] != '\n')
        return malformed();
    Py_ssize_t n = 0;
    for (Py_ssize_t i = 0; i < size; ++i)
        n += start[i] == '\n';
    if (k > n)
        k = n;
    if ((size_t)n > (size_t)PY_SSIZE_T_MAX / (2 * sizeof(Row)))
        return PyErr_NoMemory();
    Row *storage = PyMem_Malloc((size_t)n * 2 * sizeof(Row));
    if (!storage)
        return PyErr_NoMemory();
    PyObject *result = NULL, *method = NULL;
    const char *p = start, *end = start + size;
    uint64_t low = UINT64_MAX, high = 0;
    for (Py_ssize_t i = 0; i < n; ++i) {
        const char *lf = memchr(p, '\n', (size_t)(end - p));
        if (!lf || parse(storage + i, p, lf) < 0) {
            malformed();
            goto done;
        }
        uint64_t v = storage[i].key.number;
        if (v < low)
            low = v;
        if (v > high)
            high = v;
        p = lf + 1;
    }
    Row *rows = storage;
    if (k == 1) {
        Py_ssize_t kept = 0;
        for (Py_ssize_t i = 0; i < n; ++i) {
            if (rows[i].key.number == low)
                rows[kept++] = rows[i];
        }
        n = kept;
    } else {
        rows = order(storage, storage + n, n, low, high);
    }
    for (Py_ssize_t i = 0; i < k; ) {
        if ((i & 4095) == 0 && PyErr_CheckSignals() < 0)
            goto done;
        Py_ssize_t j = i + 1;
        while (j < n && rows[j].key.number == rows[i].key.number)
            ++j;
        if (j - i > 1) {
            if (!method)
                method = PyUnicode_FromString("casefold");
            if (!method || resolve(rows + i, j - i, k - i, method) < 0)
                goto done;
        }
        i = j;
    }
    Py_ssize_t used = 0;
    for (Py_ssize_t i = 0; i < k; ++i)
        used += rows[i].size;
    result = PyBytes_FromStringAndSize(NULL, used);
    if (result) {
        char *dst = PyBytes_AS_STRING(result);
        for (Py_ssize_t i = 0; i < k; ++i) {
            memcpy(dst, rows[i].line, (size_t)rows[i].size);
            dst += rows[i].size;
        }
    }
done:
    Py_XDECREF(method);
    PyMem_Free(storage);
    return result;
}

static PyObject *
rank(PyObject *module, PyObject *args, PyObject *kwargs)
{
    (void)module;
    static char *names[] = {"data", "limit", NULL};
    PyObject *data, *limit = Py_None;
    if (!PyArg_ParseTupleAndKeywords(args, kwargs, "O|O:rank", names, &data, &limit))
        return NULL;
    if (!PyBytes_CheckExact(data)) {
        PyErr_SetString(PyExc_TypeError, "data must be plain bytes");
        return NULL;
    }
    Py_ssize_t k = PY_SSIZE_T_MAX;
    if (limit != Py_None) {
        if (!PyLong_CheckExact(limit)) {
            PyErr_SetString(PyExc_TypeError, "limit must be None or an exact integer");
            return NULL;
        }
        k = PyNumber_AsSsize_t(limit, NULL);
        if (k < 0) {
            if (!PyErr_Occurred())
                PyErr_SetString(PyExc_ValueError, "limit must be nonnegative");
            return NULL;
        }
    }
    if (Py_EnterRecursiveCall(" in rankfile.rank"))
        return NULL;
    Py_INCREF(data);
    PyObject *answer = run(data, k);
    Py_DECREF(data);
    Py_LeaveRecursiveCall();
    return answer;
}

static PyMethodDef methods[] = {
    {"rank", (PyCFunction)(void (*)(void))rank, METH_VARARGS | METH_KEYWORDS,
     "rank(data, limit=None)\nReturn the first rows of trusted compact ranking data."},
    {NULL, NULL, 0, NULL}
};

static struct PyModuleDef module = {
    PyModuleDef_HEAD_INIT,
    .m_name = "rankfile",
    .m_doc = "Stable ordering of trusted integer and JSON rows.",
    .m_size = 0,
    .m_methods = methods
};

PyMODINIT_FUNC
PyInit_rankfile(void)
{
    return PyModule_Create(&module);
}
