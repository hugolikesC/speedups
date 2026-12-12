/* Compact UTF-8 JSON snapshots from exact, insertion-ordered dictionaries.
   Each successful call owns only the validated scalar tokens and last reply. */
#define PY_SSIZE_T_CLEAN
#include <Python.h>
#include <stdint.h>
#include <string.h>

#if PY_VERSION_HEX < 0x030A0000 || defined(Py_GIL_DISABLED)
#error "_fastobjects requires GIL-enabled CPython 3.10 or later"
#endif

/* The prefix belongs to a position, independent of its current contents.
   Opening brace or comma before each key, colon before each value. */
typedef struct {
    PyObject *item;             /* Owned, exact and previously validated. */
    Py_ssize_t width;           /* Includes the one-byte prefix. */
    long long number;           /* Valid if item is an exact integer. */
} Token;

typedef struct {
    Token *slot;
    PyObject *item;             /* Borrowed for this call only. */
    Py_ssize_t keep;            /* Bytes of unchanged tokens before this edit. */
    Py_ssize_t width;
    union {
        struct { const char *data; Py_ssize_t n; } text;
        long long number;
        unsigned char small[64];
    } u;
    char prefix;
    enum { EDIT_TEXT, EDIT_ESCAPED, EDIT_INTEGER, EDIT_LITERAL, EDIT_LOCAL } kind;
} Edit;

typedef struct {
    PyObject_HEAD
    Token *tokens;
    Edit *work;
    Py_ssize_t used, capacity;
    PyObject *previous;
} Writer;

static int too_large(void)
{
    PyErr_SetString(PyExc_OverflowError, "JSON output too large");
    return -1;
}

static int reserve(Writer *w, Py_ssize_t want)
{
    if (want <= w->capacity)
        return 0;
    size_t limit = (size_t)PY_SSIZE_T_MAX / sizeof(Edit);
    size_t cap = (size_t)w->capacity + (size_t)w->capacity / 2;
    if (cap < (size_t)want || cap > limit)
        cap = (size_t)want;
    if (cap > limit || cap > (size_t)PY_SSIZE_T_MAX / sizeof(Token))
        return too_large();

    /* Grow disposable scratch first. A failure on the second allocation
       leaves the old token table and all of its strong references intact. */
    Edit *work = PyMem_Realloc(w->work, cap * sizeof(Edit));
    if (work == NULL)
        goto error;
    w->work = work;
    Token *slots = PyMem_Realloc(w->tokens, cap * sizeof(Token));
    if (slots == NULL)
        goto error;
    w->tokens = slots;
    for (size_t i = (size_t)w->capacity; i < cap; i++)
        slots[i] = (Token){0};
    w->capacity = (Py_ssize_t)cap;
    return 0;
error:
    PyErr_NoMemory();
    return -1;
}

/* A byte below 32 or equal to quote/backslash underflows a subtraction
   and sets its high bit. Mask off non-ASCII lanes. Without a hit there
   is no borrow. With a hit, adjacent lanes may also be marked, so use
   this only to decide whether an eight-byte block needs a closer look. */
static inline int special_word(const unsigned char *p)
{
    uint64_t x;
    const uint64_t ones = UINT64_C(0x0101010101010101);
    memcpy(&x, p, sizeof x);
    uint64_t hits = (x - 32 * ones) | ((x ^ (34 * ones)) - ones)
                                    | ((x ^ (92 * ones)) - ones);
    return (hits & ~x & (128 * ones)) != 0;
}

/* Extra bytes beyond the original UTF-8 byte, with zeros for plain text. */
static const unsigned char expansion[256] = {
    5, 5, 5, 5, 5, 5, 5, 5, 1, 1, 1, 5, 1, 1, 5, 5,
    5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5,
    ['"'] = 1, ['\\'] = 1
};

static const char short_escape[256] = {
    [8] = 'b', [9] = 't', [10] = 'n', [12] = 'f', [13] = 'r',
    ['"'] = '"', ['\\'] = '\\'
};

/* Encode short non-ASCII strings inside the edit to avoid allocating
   a UTF-8 cache on each fresh string. Each character produces at most
   four bytes here. Six-byte escapes and surrogates take the general path. */
#if PY_VERSION_HEX >= 0x030C0000
static inline int short_utf8(Edit *e, PyObject *item)
{
    Py_ssize_t n = PyUnicode_GET_LENGTH(item);
    if ((size_t)n > sizeof(e->u.small) / 4)
        return 0;
    int kind = PyUnicode_KIND(item);
    const void *data = PyUnicode_DATA(item);
    unsigned char *out = e->u.small;
    for (Py_ssize_t i = 0; i < n; i++) {
        Py_UCS4 c = PyUnicode_READ(kind, data, i);
        if (c < 128) {
            if (expansion[c]) {
                if (!short_escape[c])
                    return 0;
                *out++ = '\\';
                c = (unsigned char)short_escape[c];
            }
            *out++ = (unsigned char)c;
            continue;
        }
        if (c < 0x800) {
            *out++ = 0xc0 | (c >> 6);
        } else {
            if (c < 0x10000) {
                if (c >= 0xd800 && c <= 0xdfff)
                    return 0;
                *out++ = 0xe0 | (c >> 12);
            } else {
                *out++ = 0xf0 | (c >> 18);
                *out++ = 0x80 | ((c >> 12) & 63);
            }
            *out++ = 0x80 | ((c >> 6) & 63);
        }
        *out++ = 0x80 | (c & 63);
    }
    e->kind = EDIT_LOCAL;
    e->width = 3 + (out - e->u.small);
    return 1;
}
#endif

static inline int measure_text(Edit *e, PyObject *item)
{
    Py_ssize_t n;
    const char *data;
#if PY_VERSION_HEX >= 0x030C0000
    if (PyUnicode_IS_ASCII(item)) {
        data = (const char *)PyUnicode_1BYTE_DATA(item);
        n = PyUnicode_GET_LENGTH(item);
    } else if (short_utf8(e, item)) {
        return 0;
    } else
#endif
    {
        data = PyUnicode_AsUTF8AndSize(item, &n);
    }
    if (data == NULL)           /* Strict UTF-8 rejects surrogate code points. */
        return -1;
    if (n > PY_SSIZE_T_MAX - 3)
        return too_large();
    e->u.text.data = data;
    e->u.text.n = n;
    Py_ssize_t width = n + 3;   /* Prefix and both double quotes. */
    const unsigned char *p = (const unsigned char *)data, *end = p + n;
    while (end - p >= 8) {
        if (special_word(p)) {
            Py_ssize_t extra = 0;
            for (unsigned j = 0; j < 8; j++)
                extra += expansion[p[j]];
            if (width > PY_SSIZE_T_MAX - extra)
                return too_large();
            width += extra;
        }
        p += 8;
    }
    while (p < end) {
        Py_ssize_t extra = expansion[*p++];
        if (width > PY_SSIZE_T_MAX - extra)
            return too_large();
        width += extra;
    }
    e->kind = width == n + 3 ? EDIT_TEXT : EDIT_ESCAPED;
    e->width = width;
    return 0;
}

static void escape(unsigned char *dst, const unsigned char *p, Py_ssize_t n)
{
    static const char hex[] = "0123456789abcdef";
    const unsigned char *end = p + n;
    while (p < end) {
        if (end - p >= 8 && !special_word(p)) {
            memcpy(dst, p, 8);
            dst += 8;
            p += 8;
            continue;
        }
        const unsigned char *stop = end - p >= 8 ? p + 8 : end;
        do {
            unsigned c = *p++;
            if (!expansion[c]) {
                *dst++ = (unsigned char)c;
            } else if (short_escape[c]) {
                *dst++ = '\\';
                *dst++ = short_escape[c];
            } else {
                memcpy(dst, "\\u00", 4);
                dst[4] = hex[c >> 4];
                dst[5] = hex[c & 15];
                dst += 6;
            }
        } while (p < stop);
    }
}

/* Form the magnitude in unsigned arithmetic, including for INT64_MIN. */
static inline uint64_t magnitude(long long n)
{
    return n < 0 ? UINT64_C(0) - (uint64_t)n : (uint64_t)n;
}

static inline Py_ssize_t digits(long long n)
{
    uint64_t x = magnitude(n);
    Py_ssize_t width = n < 0;
    while (x >= 10000) {
        width += 4;
        x /= 10000;
    }
    return width + (x < 100 ? 1 + (x >= 10) : 3 + (x >= 1000));
}

static inline void decimal(char *end, long long n)
{
    static const char pairs[] =
        "0001020304050607080910111213141516171819"
        "2021222324252627282930313233343536373839"
        "4041424344454647484950515253545556575859"
        "6061626364656667686970717273747576777879"
        "8081828384858687888990919293949596979899";
    uint64_t x = magnitude(n);
    while (x >= 100) {
        end -= 2;
        memcpy(end, pairs + 2 * (x % 100), 2);
        x /= 100;
    }
    if (x < 10) {
        *--end = (char)('0' + x);
    } else {
        end -= 2;
        memcpy(end, pairs + 2 * x, 2);
    }
    if (n < 0)
        *--end = '-';
}

static inline char *emit(char *dst, const Edit *e)
{
    char *end = dst + e->width;
    *dst++ = e->prefix;
    if (e->kind == EDIT_INTEGER) {
        decimal(end, e->u.number);
        e->slot->number = e->u.number;
    } else if (e->kind == EDIT_LITERAL) {
        memcpy(dst, e->u.text.data, (size_t)(e->width - 1));
    } else {
        *dst++ = '"';
        if (e->kind == EDIT_TEXT)
            memcpy(dst, e->u.text.data, (size_t)e->u.text.n);
        else if (e->kind == EDIT_LOCAL)
            memcpy(dst, e->u.small, (size_t)(e->width - 3));
        else
            escape((unsigned char *)dst, (const unsigned char *)e->u.text.data,
                   e->u.text.n);
        end[-1] = '"';
    }
    return end;
}

typedef struct {
    Edit *next;
    Py_ssize_t keep, size;
} Plan;

static inline int plan_one(Plan *plan, Token *slot, PyObject *item, char prefix)
{
    Edit *e = plan->next;
    PyObject *old = slot->item;

    /* Identity misses reach here. Only exact strings can be compared.
       Before 3.12 an incoming string can still have legacy storage. */
    if (PyUnicode_CheckExact(item)) {
        if (old && PyUnicode_CheckExact(old)) {
#if PY_VERSION_HEX >= 0x030C0000
            Py_ssize_t n = PyUnicode_GET_LENGTH(item);
            if (n == PyUnicode_GET_LENGTH(old) &&
                PyUnicode_KIND(item) == PyUnicode_KIND(old) &&
                !memcmp(PyUnicode_DATA(item), PyUnicode_DATA(old),
                        (size_t)n * PyUnicode_KIND(item)))
                goto same;
#else
            int equal = PyObject_RichCompareBool(item, old, Py_EQ);
            if (equal < 0)
                return -1;
            if (equal)
                goto same;
#endif
        }
        if (measure_text(e, item) < 0)
            return -1;
    } else if (prefix != ':') {
        PyErr_SetString(PyExc_TypeError, "expected a plain string key");
        return -1;
    } else if (PyLong_CheckExact(item)) {
        int overflow = 0;
        long long x = PyLong_AsLongLongAndOverflow(item, &overflow);
        if (x == -1 && PyErr_Occurred())
            return -1;
        if (overflow || x < INT64_MIN || x > INT64_MAX) {
            PyErr_SetString(PyExc_ValueError, "expected a signed 64-bit integer");
            return -1;
        }
        if (old && PyLong_CheckExact(old) && x == slot->number)
            goto same;
        e->u.number = x;
        e->width = 1 + digits(x);
        e->kind = EDIT_INTEGER;
    } else if (item == Py_None || item == Py_True || item == Py_False) {
        e->u.text.data = item == Py_None ? "null" : item == Py_True ? "true" : "false";
        e->width = item == Py_False ? 6 : 5;
        e->kind = EDIT_LITERAL;
    } else {
        PyErr_SetString(PyExc_TypeError, "unsupported JSON scalar");
        return -1;
    }
    /* keep is a span within the previous bytes. Charge it once, along
       with this replacement, without forming an unchecked sum. */
    if (PY_SSIZE_T_MAX - plan->size - plan->keep < e->width)
        return too_large();
    plan->size += plan->keep + e->width;
    e->keep = plan->keep;
    e->slot = slot;
    e->item = item;
    e->prefix = prefix;
    plan->keep = 0;
    plan->next++;
    return 0;
same:
    plan->keep += slot->width;
    return 0;
}

static void trim(Writer *w, Py_ssize_t n)
{
    for (Py_ssize_t i = n; i < w->used; i++) {
        Py_CLEAR(w->tokens[i].item);
        w->tokens[i].width = 0;
    }
    w->used = n;
}

static PyObject *encode(PyObject *self, PyObject *record)
{
    Writer *w = (Writer *)self;
    if (!PyDict_CheckExact(record)) {
        PyErr_SetString(PyExc_TypeError, "expected a plain dictionary");
        return NULL;
    }
    Py_ssize_t n = PyDict_Size(record);
    if (n > PY_SSIZE_T_MAX / 2) {
        too_large();
        return NULL;
    }
    Py_ssize_t needed = n * 2;
    if (reserve(w, needed) < 0)
        return NULL;

    /* The first key supplies the opening brace unless the record is empty.
       Every position is checked, even when the caller reuses its dict. */
    Plan plan = {w->work, 0, n ? 1 : 2};
    Py_ssize_t pos = 0, i = 0;
    PyObject *key, *value;
    while (PyDict_Next(record, &pos, &key, &value)) {
        /* At most one edit per token. A pointer hit is safe because the
           slot owns the previously validated immutable scalar. */
        Token *pair = &w->tokens[i];
        if (pair[0].item == key)
            plan.keep += pair[0].width;
        else if (plan_one(&plan, pair, key, i ? ',' : '{') < 0)
            return NULL;
        if (pair[1].item == value)
            plan.keep += pair[1].width;
        else if (plan_one(&plan, pair + 1, value, ':') < 0)
            return NULL;
        i += 2;
    }
    if (w->previous && plan.next == w->work && needed == w->used)
        return Py_NewRef(w->previous);
    if (plan.keep > PY_SSIZE_T_MAX - plan.size) {
        too_large();
        return NULL;
    }
    PyObject *answer = PyBytes_FromStringAndSize(NULL, plan.size + plan.keep);
    if (answer == NULL)
        return NULL;

    /* Everything below is infallible. Copy unchanged runs and commit only
       the changed tokens. A shortened dictionary leaves an unused suffix. */
    const char *src = w->previous ? PyBytes_AS_STRING(w->previous) : "";
    char *dst = PyBytes_AS_STRING(answer);
    if (!n)
        *dst++ = '{';
    for (Edit *e = w->work; e != plan.next; e++) {
        if (e->keep) {
            memcpy(dst, src, (size_t)e->keep);
            src += e->keep;
            dst += e->keep;
        }
        Token *slot = e->slot;
        src += slot->width;
        dst = emit(dst, e);
        Py_XSETREF(slot->item, Py_NewRef(e->item));
        slot->width = e->width;
    }
    if (plan.keep) {
        memcpy(dst, src, (size_t)plan.keep);
        dst += plan.keep;
    }
    *dst = '}';
    trim(w, needed);
    Py_XSETREF(w->previous, Py_NewRef(answer));
    return answer;
}

static void release(Writer *w)
{
    trim(w, 0);
    Py_CLEAR(w->previous);
    PyMem_Free(w->tokens);
    PyMem_Free(w->work);
    w->tokens = NULL;
    w->work = NULL;
    w->capacity = 0;
}

static PyObject *clear(PyObject *self, PyObject *unused)
{
    (void)unused;
    release((Writer *)self);
    Py_RETURN_NONE;
}

static void destroy(PyObject *self)
{
    release((Writer *)self);
    PyObject_Del(self);
}

static PyMethodDef methods[] = {
    {"encode", encode, METH_O, "Return one complete compact UTF-8 JSON object."},
    {"clear", clear, METH_NOARGS, "Release the saved snapshot and all scratch storage."},
    {NULL, NULL, 0, NULL}
};

/* Only immutable plain scalars and bytes are owned. No cycles are possible. */
static PyTypeObject writer_type = {
    PyVarObject_HEAD_INIT(NULL, 0)
    .tp_name = "_fastobjects.Writer",
    .tp_basicsize = sizeof(Writer),
    .tp_flags = Py_TPFLAGS_DEFAULT | Py_TPFLAGS_DISALLOW_INSTANTIATION,
    .tp_dealloc = destroy,
    .tp_methods = methods,
};

static PyObject *make(PyObject *module, PyObject *unused)
{
    (void)module;
    (void)unused;
    Writer *w = PyObject_New(Writer, &writer_type);
    if (w == NULL)
        return NULL;
    w->tokens = NULL;
    w->work = NULL;
    w->previous = NULL;
    w->used = w->capacity = 0;
    return (PyObject *)w;
}

static PyMethodDef functions[] = {
    {"make", make, METH_NOARGS, "Create an independent JSON object writer."},
    {NULL, NULL, 0, NULL}
};

static struct PyModuleDef module = {
    PyModuleDef_HEAD_INIT,
    .m_name = "_fastobjects",
    .m_doc = "Checked flat JSON snapshots in dictionary insertion order.",
    .m_size = 0,
    .m_methods = functions,
};

PyMODINIT_FUNC PyInit__fastobjects(void)
{
    if (PyType_Ready(&writer_type) < 0)
        return NULL;
    return PyModule_Create(&module);
}
