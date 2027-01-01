/* Include the parent validator, exact token type and three original methods. */
#include "../convergence.c"

typedef void NextKernel(unsigned, unsigned, const uint8_t *const[],
                        unsigned, const uint8_t[], const uint8_t *const[],
                        const unsigned[], uint8_t[]);

/* Only an immutable ticket returned by the unchanged validator can enter here.
   All views point into objects owned by that ticket for the entire call. */
static PyObject *next_call(PyObject *token, NextKernel *fn) {
    if (Py_TYPE(token) != &TicketType) {
        PyErr_SetString(PyExc_TypeError, "expected validate(table, histories)");
        return NULL;
    }
    Ticket *ticket = (Ticket *)token;
    PyObject *rows = ticket->rows, *histories = ticket->histories;
    unsigned S = (unsigned)LENGTH(AT(rows, 0));
    unsigned A = (unsigned)COUNT(rows);
    unsigned H = (unsigned)COUNT(histories);
    const uint8_t *table[256], *events[128];
    uint8_t start[128], result[128];
    unsigned lengths[128];
    for (unsigned e = 0; e < A; ++e)
        table[e] = DATA(AT(rows, e));
    for (unsigned h = 0; h < H; ++h) {
        PyObject *entry = AT(histories, h), *stream = AT(entry, 1);
        start[h] = (uint8_t)PyLong_AsLong(AT(entry, 0));
        events[h] = DATA(stream);
        lengths[h] = (unsigned)LENGTH(stream);
    }
    memset(result, 255, sizeof result);
    fn(S, A, table, H, start, events, lengths, result);
    PyObject *output = PyTuple_New(H);
    if (!output) return NULL;
    for (unsigned h = 0; h < H; ++h) {
        PyObject *item = PyLong_FromLong(result[h]);
        if (!item) {
            Py_DECREF(output);
            return NULL;
        }
        PyTuple_SET_ITEM(output, h, item);
    }
    return output;
}

#define REGISTER(code)                                                    \
    extern NextKernel next_kernel_##code;                                 \
    static PyObject *call_##code(PyObject *self, PyObject *token) {        \
        (void)self;                                                       \
        return next_call(token, next_kernel_##code);                       \
    }
#include "registry.h"
#undef REGISTER

static PyMethodDef next_methods[] = {
#define REGISTER(code) {#code, call_##code, METH_O, "Compute all final states."},
#include "registry.h"
#undef REGISTER
    {NULL, NULL, 0, NULL}
};

static struct PyModuleDef next_module = {
    PyModuleDef_HEAD_INIT,
    .m_name = "_nextconvergence",
    .m_size = -1,
    .m_methods = methods
};

PyMODINIT_FUNC PyInit__nextconvergence(void) {
    if (PyType_Ready(&TicketType) < 0) return NULL;
    PyObject *m = PyModule_Create(&next_module);
    if (!m) return NULL;
    if (PyModule_AddFunctions(m, next_methods) < 0) {
        Py_DECREF(m);
        return NULL;
    }
    return m;
}
