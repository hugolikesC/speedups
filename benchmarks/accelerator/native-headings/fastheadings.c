/* Scan exact Python strings without transcoding or splitting them into lines. */
#define PY_SSIZE_T_CLEAN
#include <Python.h>
#include <string.h>

#ifdef Py_GIL_DISABLED
#error "Use a regular GIL-enabled CPython build"
#endif

static inline int
space_tab(Py_UCS4 c)
{
    return c == ' ' || c == '\t';
}

static inline Py_ssize_t
line_end(const void *data, int kind, Py_ssize_t pos, Py_ssize_t n)
{
    if (kind == PyUnicode_1BYTE_KIND) {
        const Py_UCS1 *s = data;
        const Py_UCS1 *hit = memchr(s + pos, '\n', (size_t)(n - pos));
        return hit ? hit - s : n;
    }
    if (kind == PyUnicode_2BYTE_KIND) {
        const Py_UCS2 *s = data;
        while (pos < n && s[pos] != '\n') ++pos;
    } else {
        const Py_UCS4 *s = data;
        while (pos < n && s[pos] != '\n') ++pos;
    }
    return pos;
}

static int
append_heading(PyObject *rows, PyObject *text, Py_ssize_t level,
               Py_ssize_t start, Py_ssize_t end)
{
    PyObject *number = PyLong_FromSsize_t(level);
    if (!number) return -1;
    PyObject *title = PyUnicode_Substring(text, start, end);
    if (!title) {
        Py_DECREF(number);
        return -1;
    }
    PyObject *pair = PyTuple_Pack(2, number, title);
    Py_DECREF(number);
    Py_DECREF(title);
    if (!pair) return -1;
    int status = PyList_Append(rows, pair);
    Py_DECREF(pair);
    return status;
}

static PyObject *
scan(PyObject *text)
{
    if (!PyUnicode_CheckExact(text)) {
        PyErr_SetString(PyExc_TypeError, "each page must be a plain str");
        return NULL;
    }
#if PY_VERSION_HEX < 0x030C0000
    if (PyUnicode_READY(text) < 0) return NULL;
#endif
    const int kind = PyUnicode_KIND(text);
    const void *data = PyUnicode_DATA(text);
    const Py_ssize_t n = PyUnicode_GET_LENGTH(text);
    PyObject *rows = NULL;
    Py_UCS4 fence = 0;
    Py_ssize_t width = 0, pos = 0;
#define AT(i) PyUnicode_READ(kind, data, (i))
    while (pos < n) {
        Py_ssize_t i = pos;
        Py_ssize_t end = line_end(data, kind, pos, n);
        pos = end < n ? end + 1 : n;
        Py_ssize_t start = i;
        while (i < end && i - start < 3 && AT(i) == ' ') ++i;
        if (i == end) continue;
        Py_UCS4 c = AT(i);
        start = i;
        if (c == '#') {
            if (fence) continue;
            do ++i; while (i < end && i - start < 6 && AT(i) == '#');
            if (i < end && !space_tab(AT(i))) continue;
            Py_ssize_t level = i - start;
            while (i < end && space_tab(AT(i))) ++i;
            while (i < end && space_tab(AT(end - 1))) --end;
            Py_ssize_t cut = end;
            while (i < cut && AT(cut - 1) == '#') --cut;
            if (cut < end && (cut == i || space_tab(AT(cut - 1)))) {
                end = cut;
                while (i < end && space_tab(AT(end - 1))) --end;
            }
            if (!rows && !(rows = PyList_New(0))) return NULL;
            if (append_heading(rows, text, level, i, end) < 0) {
                Py_DECREF(rows);
                return NULL;
            }
        } else if (c == 96 || c == '~') {  /* 96 is a backtick. */
            if (fence && fence != c) continue;
            do ++i; while (i < end && AT(i) == c);
            if (fence) {
                if (i - start < width) continue;
                while (i < end && space_tab(AT(i))) ++i;
                if (i == end) fence = 0;
            } else if (i - start >= 3) {
                fence = c;
                width = i - start;
            }
        }
    }
#undef AT
    if (!rows) return PyTuple_New(0);
    PyObject *answer = PyList_AsTuple(rows);
    Py_DECREF(rows);
    return answer;
}

static PyObject *
headings(PyObject *self, PyObject *text)
{
    (void)self;
    return scan(text);
}

static PyObject *
batch(PyObject *self, PyObject *pages)
{
    (void)self;
    if (!PyTuple_CheckExact(pages)) {
        PyErr_SetString(PyExc_TypeError, "pages must be a plain tuple");
        return NULL;
    }
    Py_ssize_t n = PyTuple_GET_SIZE(pages);
    PyObject *answer = PyTuple_New(n);
    if (!answer) return NULL;
    for (Py_ssize_t i = 0; i < n; ++i) {
        PyObject *rows = scan(PyTuple_GET_ITEM(pages, i));
        if (!rows) {
            Py_DECREF(answer);
            return NULL;
        }
        PyTuple_SET_ITEM(answer, i, rows);
    }
    return answer;
}

static PyMethodDef methods[] = {
    {"headings", headings, METH_O, "headings(text, /) -> tuple of (level, title) pairs"},
    {"batch", batch, METH_O, "batch(pages, /) -> tuple of page results"},
    {NULL, NULL, 0, NULL}
};
static PyModuleDef_Slot slots[] = {{0, NULL}};
static struct PyModuleDef definition = {
    PyModuleDef_HEAD_INIT, "_fastheadings", "Scan in-memory heading lines.", 0,
    methods, slots, NULL, NULL, NULL
};
PyMODINIT_FUNC PyInit__fastheadings(void)
{
    return PyModuleDef_Init(&definition);
}
