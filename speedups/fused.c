/* Fused score -> post -> optional position ranking on exact Python ints.
   C11, public full CPython API. Each module has its own two heap types. */
#define PY_SSIZE_T_CLEAN
#include <Python.h>
#include <stddef.h>
#include <stdint.h>

#if PY_VERSION_HEX < 0x030A0000 || defined(Py_GIL_DISABLED)
#error "_fused requires regular GIL-enabled CPython 3.10+"
#endif
#if PY_VERSION_HEX < 0x030C0000
#include <structmember.h>
#define Py_T_PYSSIZET T_PYSSIZET
#define Py_READONLY READONLY
#endif

typedef Py_ssize_t Size;
typedef struct {
    PyObject *table, *ring;       /* dict and list own their references */
    Size head;
} Cache;

typedef struct {
    PyObject_HEAD
    PyObject *score, *post, *reader_type;
    PyObject *names;              /* field name -> fixed index. NULL in plain mode */
    PyObject **values;            /* owned exact integers */
    Size fields, k, capacity;
    Cache source, downstream;
    PyObject *previous_items, *previous_reply;
    Size inputs, evaluations, posts;
    int busy, has_frame, replayed, adaptive, bypassed;
} Program;

typedef struct {
    PyObject *source, *downstream; /* pending admissions, including within-frame hits */
    Size evaluations, posts;
    int direct;
} Frame;

typedef struct {
    Size index;
    PyObject *old;                /* takes ownership during the transaction */
} Undo;

typedef struct {
    Program *program;
    PyThreadState *thread;
    PyObject *first;              /* first read index, borrowed from program->names */
    PyObject *deps;               /* owned dict only when multiple fields were read */
    int failed, direct;
} View;

typedef struct {
    PyObject_HEAD
    vectorcallfunc call;
    View *view;                   /* non-NULL for the duration of just one score */
} Reader;

typedef struct {
    PyObject *program_type, *reader_type;
} ModuleState;

enum { SHORT = 32 };

static int integer(PyObject *value, const char *what)
{
    if (PyLong_CheckExact(value)) return 0;
    PyErr_Format(PyExc_TypeError, "%s must be a plain int", what);
    return -1;
}

static int limit(PyObject *value, int positive, Size *result)
{
    if (integer(value, positive ? "k" : "capacity") < 0) return -1;
    int overflow = 0;
    long long n = PyLong_AsLongLongAndOverflow(value, &overflow);
    if (n == -1 && PyErr_Occurred()) return -1;
    if (overflow < 0 || (!overflow && n < positive)) {
        PyErr_SetString(PyExc_ValueError, positive ? "k must be positive"
                                                 : "capacity must be nonnegative");
        return -1;
    }
    if (overflow || n > PY_SSIZE_T_MAX) {
        if (positive) {
            PyErr_SetString(PyExc_ValueError, "k exceeds any possible frame length");
            return -1;
        }
        *result = PY_SSIZE_T_MAX;  /* no Python dict can exceed this limit */
    } else {
        *result = (Size)n;
    }
    return 0;
}

static int field_name(PyObject *name)
{
    if (!PyUnicode_CheckExact(name)) {
        PyErr_SetString(PyExc_TypeError, "field names must be plain strings");
        return -1;
    }
    Size length = PyUnicode_GetLength(name);
    if (length < 0) return -1;
    if (length) return 0;
    PyErr_SetString(PyExc_ValueError, "field names must be nonempty");
    return -1;
}

static PyObject *field_index(Program *p, PyObject *name)
{
    if (field_name(name) < 0) return NULL;
    PyObject *id = p->names ? PyDict_GetItemWithError(p->names, name) : NULL;
    if (!id && !PyErr_Occurred()) PyErr_SetObject(PyExc_KeyError, name);
    return id;
}

/* No caller-owned dict is retained. Every field name and value is immutable. */
static int init_fields(Program *p, PyObject *initial)
{
    if (initial == Py_None) return 0;
    if (!PyDict_CheckExact(initial)) {
        PyErr_SetString(PyExc_TypeError, "initial must be a plain dict or None");
        return -1;
    }
    p->names = PyDict_New();
    if (!p->names) return -1;
    Size count = PyDict_Size(initial);
    if (!count) return 0;
    if ((size_t)count > (size_t)PY_SSIZE_T_MAX / sizeof(*p->values)) goto memory;
    p->values = PyMem_Malloc((size_t)count * sizeof(*p->values));
    if (!p->values) goto memory;
    PyObject *name, *value;
    Size pos = 0;
    while (PyDict_Next(initial, &pos, &name, &value)) {
        if (field_name(name) < 0 || integer(value, "field value") < 0) return -1;
        if (p->fields >= count) {
            PyErr_SetString(PyExc_RuntimeError, "initial changed during construction");
            return -1;
        }
        PyObject *id = PyLong_FromSsize_t(p->fields);
        if (!id) return -1;
        int ok = PyDict_SetItem(p->names, name, id);
        Py_DECREF(id);
        if (ok < 0) return -1;
        p->values[p->fields++] = Py_NewRef(value);
    }
    return 0;
memory:
    PyErr_NoMemory();
    return -1;
}

static int stage_fields(Program *p, PyObject *changes, Undo *undo, Size space, Size *used)
{
    PyObject *name, *value;
    Size pos = 0;
    while (PyDict_Next(changes, &pos, &name, &value)) {
        PyObject *id = field_index(p, name);
        if (!id || integer(value, "field value") < 0) return -1;
        Size index = PyLong_AsSsize_t(id);
        if (index < 0) return -1;
        PyObject *previous = p->values[index];
        if (previous == value) continue;
        int same = PyObject_RichCompareBool(previous, value, Py_EQ);
        if (same < 0) return -1;
        if (same) continue;
        if (*used >= space) {
            PyErr_SetString(PyExc_RuntimeError, "changes modified during validation");
            return -1;
        }
        undo[(*used)++] = (Undo){index, previous};
        p->values[index] = Py_NewRef(value);
    }
    return 0;
}

static void finish_fields(Program *p, Undo *undo, Size used, int success)
{
    while (used) {
        Undo item = undo[--used];
        if (success) Py_DECREF(item.old);
        else Py_SETREF(p->values[item.index], item.old);
    }
}

/* A read handle never owns the program. Revoke its only stack pointer
   immediately after the callback, including on failure. Escaped handles
   are never reactivated, even for a later key in the very same batch. */
static PyObject *read_field(PyObject *self, PyObject *const *args,
                            size_t nargsf, PyObject *names)
{
    View *v = ((Reader *)self)->view;
    if (!v || v->thread != PyThreadState_Get()) {
        PyErr_SetString(PyExc_RuntimeError, "read is only valid inside its score callback");
        return NULL;
    }
    if (v->failed) {
        PyErr_SetString(PyExc_RuntimeError, "an earlier read failed");
        return NULL;
    }
    Size n = PyVectorcall_NARGS(nargsf);
    Size kw = names ? PyTuple_GET_SIZE(names) : 0;
    if (!(n == 1 && !kw) && !(n == 0 && kw == 1 &&
            PyUnicode_CheckExact(PyTuple_GET_ITEM(names, 0)) &&
            PyUnicode_CompareWithASCIIString(PyTuple_GET_ITEM(names, 0), "field_name") == 0)) {
        /* Argument binding fails before a read, as in Python. */
        PyErr_SetString(PyExc_TypeError, "read expects a single field name");
        return NULL;
    }
    Program *p = v->program;
    PyObject *id = field_index(p, args[0]);
    if (!id) goto failed;
    Size index = PyLong_AsSsize_t(id);
    if (index < 0) goto failed;
    PyObject *value = p->values[index];
    if (!v->direct) {
        if (!v->first) v->first = id;
        else if (v->first != id) {
            if (!v->deps) {
                v->deps = PyDict_New();
                if (!v->deps) goto failed;
                Size first = PyLong_AsSsize_t(v->first);
                if (first < 0 || PyDict_SetItem(v->deps, v->first, p->values[first]) < 0)
                    goto failed;
            }
            if (PyDict_SetItem(v->deps, id, value) < 0) goto failed;
        }
    }
    return Py_NewRef(value);
failed:
    v->failed = 1;
    return NULL;
}

static PyObject *watched_score(Program *p, PyObject *key, View *view)
{
    Reader *reader = PyObject_New(Reader, (PyTypeObject *)p->reader_type);
    if (!reader) return NULL;
    view->program = p;
    view->thread = PyThreadState_Get();
    reader->call = read_field;
    reader->view = view;
    PyObject *args[] = {key, (PyObject *)reader};
    PyObject *raw = PyObject_Vectorcall(p->score, args, 2, NULL);
    reader->view = NULL;
    Py_DECREF(reader);
    if (raw && view->failed) {
        Py_DECREF(raw);
        PyErr_SetString(PyExc_RuntimeError, "score suppressed an invalid read");
        return NULL;
    }
    return raw;
}

static void reader_dealloc(PyObject *self)
{
    PyTypeObject *type = Py_TYPE(self);
    PyObject_Free(self);
    Py_DECREF(type);
}

static PyMemberDef reader_members[] = {
    {"__vectorcalloffset__", Py_T_PYSSIZET, offsetof(Reader, call), Py_READONLY, NULL},
    {NULL, 0, 0, 0, NULL}
};

static PyType_Slot reader_slots[] = {
    {Py_tp_dealloc, reader_dealloc},
    {Py_tp_call, PyVectorcall_Call},
    {Py_tp_members, reader_members},
    {0, NULL}
};

static PyType_Spec reader_spec = {
    .name = "speedups._fused.Read",
    .basicsize = sizeof(Reader),
    .flags = Py_TPFLAGS_DEFAULT | Py_TPFLAGS_DISALLOW_INSTANTIATION |
             Py_TPFLAGS_IMMUTABLETYPE | Py_TPFLAGS_HAVE_VECTORCALL,
    .slots = reader_slots
};

static void forget(Cache *cache)
{
    Py_CLEAR(cache->table);
    Py_CLEAR(cache->ring);
    cache->head = 0;
}

static void forget_results(Program *p)
{
    forget(&p->source);
    forget(&p->downstream);
    Py_CLEAR(p->previous_items);
    Py_CLEAR(p->previous_reply);
}

/* Unpublished misses are private to this frame. Keep the persistent dict
   untouched while any score or post can still fail. */
static int stage(PyObject **pending, PyObject *key, PyObject *value)
{
    if (!*pending) {
        *pending = PyDict_New();
        if (!*pending) return -1;
    }
    return PyDict_SetItem(*pending, key, value);
}

/* FIFO admission. A refresh normally keeps its slot. A full batch of
   distinct misses replaces the previous generation in one pass. Both
   the dict and the ring grow only as far as actually admitted keys. */
static int publish(Cache *cache, PyObject *pending, Size capacity)
{
    if (!pending) return 0;
    Size count = PyDict_Size(pending);
    if (!cache->table || count >= capacity) {
        forget(cache);
        if (count <= capacity) {
            cache->ring = PyDict_Keys(pending);
            if (!cache->ring) return -1;
            cache->table = Py_NewRef(pending);
            return 0;
        }
        cache->table = PyDict_New();
        if (!cache->table) return -1;
        cache->ring = PyList_New(0);
        if (!cache->ring) return -1;
    }
    Size pos = 0, skip = count > capacity ? count - capacity : 0;
    PyObject *key, *entry;
    while (PyDict_Next(pending, &pos, &key, &entry)) {
        if (skip) {
            --skip;
            continue;
        }
        if (PyDict_SetItem(cache->table, key, entry) < 0) return -1;
        Size used = PyList_GET_SIZE(cache->ring);
        if (PyDict_Size(cache->table) == used) continue;
        if (used < capacity) {
            if (PyList_Append(cache->ring, key) < 0) return -1;
        } else {
            PyObject *old = PyList_GET_ITEM(cache->ring, cache->head);
            if (PyDict_DelItem(cache->table, old) < 0) return -1;
            if (PyList_SetItem(cache->ring, cache->head, Py_NewRef(key)) < 0) return -1;
            if (++cache->head == used) cache->head = 0;
        }
    }
    return 0;
}

static int unchanged(Program *p, PyObject *id, PyObject *observed)
{
    Size i = PyLong_AsSsize_t(id);
    if (i < 0) return -1;
    PyObject *current = p->values[i];
    return current == observed ? 1 : PyObject_RichCompareBool(current, observed, Py_EQ);
}

/* The source entry is the final integer, (final, index, observed), or
   (final, {index: observed}). Raw scores live only in the post cache. */
static int fresh(Program *p, PyObject *entry)
{
    if (PyTuple_GET_SIZE(entry) == 3)
        return unchanged(p, PyTuple_GET_ITEM(entry, 1), PyTuple_GET_ITEM(entry, 2));
    PyObject *deps = PyTuple_GET_ITEM(entry, 1);
    PyObject *id, *value;
    Size pos = 0;
    while (PyDict_Next(deps, &pos, &id, &value)) {
        int ok = unchanged(p, id, value);
        if (ok <= 0) return ok;
    }
    return 1;
}

static int save_entry(Program *p, Frame *frame, View *v, PyObject *key, PyObject *result)
{
    if (!v->first) return stage(&frame->source, key, result);
    PyObject *entry;
    if (v->deps) {
        entry = PyTuple_Pack(2, result, v->deps);
    } else {
        Size id = PyLong_AsSsize_t(v->first);
        if (id < 0) return -1;
        entry = PyTuple_Pack(3, result, v->first, p->values[id]);
    }
    if (!entry) return -1;
    int rc = stage(&frame->source, key, entry);
    Py_DECREF(entry);
    return rc;
}

/* Return an owned final integer on every successful path. */
static PyObject *post_value(Program *p, Frame *frame, PyObject *score)
{
    if (!frame->direct) {
        PyObject *hit = NULL;
        if (frame->downstream) {
            hit = PyDict_GetItemWithError(frame->downstream, score);
            if (hit) return Py_NewRef(hit);
            if (PyErr_Occurred()) return NULL;
        }
        if (p->downstream.table) {
            hit = PyDict_GetItemWithError(p->downstream.table, score);
            if (hit) return Py_NewRef(hit);
            if (PyErr_Occurred()) return NULL;
        }
    }
    ++frame->posts;
    PyObject *result = PyObject_CallOneArg(p->post, score);
    if (!result) return NULL;
    if (integer(result, "post result") < 0 ||
        (!frame->direct && stage(&frame->downstream, score, result) < 0)) {
        Py_DECREF(result);
        return NULL;
    }
    return result;
}

static PyObject *evaluate(Program *p, Frame *frame, PyObject *key)
{
    if (frame->source) {
        PyObject *entry = PyDict_GetItemWithError(frame->source, key);
        if (entry) return Py_NewRef(PyLong_CheckExact(entry) ? entry : PyTuple_GET_ITEM(entry, 0));
        if (PyErr_Occurred()) return NULL;
    }
    if (!frame->direct && p->source.table) {
        PyObject *entry = PyDict_GetItemWithError(p->source.table, key);
        if (entry) {
            if (PyLong_CheckExact(entry)) return Py_NewRef(entry);
            int ok = fresh(p, entry);
            if (ok < 0) return NULL;
            if (ok) return Py_NewRef(PyTuple_GET_ITEM(entry, 0));
        } else if (PyErr_Occurred()) return NULL;
    }

    View view = {0};
    view.direct = frame->direct;
    ++frame->evaluations;
    PyObject *raw = p->names ? watched_score(p, key, &view) : PyObject_CallOneArg(p->score, key);
    PyObject *result = NULL;
    if (raw && integer(raw, "score result") == 0) {
        result = post_value(p, frame, raw);
        if (result && !frame->direct && save_entry(p, frame, &view, key, result) < 0)
            Py_CLEAR(result);
    }
    Py_XDECREF(raw);
    Py_XDECREF(view.deps);
    return result;
}

/* Keep the worst selected position at the root of a k-entry heap. All
   comparisons are between exact arbitrary-width integers. One comparison
   suffices because the later position loses an equal-score tie. */
typedef struct {
    PyObject *value;
    Size pos;
} Winner;

static int worse(Winner a, Winner b)
{
    return PyObject_RichCompareBool(a.value, b.value, a.pos > b.pos ? Py_LE : Py_LT);
}

static void swap(Winner *a, Winner *b)
{
    Winner tmp = *a;
    *a = *b;
    *b = tmp;
}

static int sift(Winner *heap, Size n, Size i)
{
    while (i < n / 2) {
        Size child = 2*i + 1;
        if (child + 1 < n) {
            int next = worse(heap[child+1], heap[child]);
            if (next < 0) return -1;
            child += next;
        }
        int descend = worse(heap[child], heap[i]);
        if (descend <= 0) return descend;
        swap(&heap[i], &heap[child]);
        i = child;
    }
    return 0;
}

static PyObject *ranked(Program *p, Frame *frame, PyObject *items, Size n)
{
    Size k = p->k, used = 0;
    Winner local[SHORT], *heap = local;
    if (k > SHORT) {
        if ((size_t)k > (size_t)PY_SSIZE_T_MAX / sizeof(*heap)) return PyErr_NoMemory();
        heap = PyMem_Malloc((size_t)k * sizeof(*heap));
        if (!heap) return PyErr_NoMemory();
    }
    PyObject *out = NULL;
    for (; used < k; ++used) {
        PyObject *value = evaluate(p, frame, PyTuple_GET_ITEM(items, used));
        if (!value) goto done;
        heap[used] = (Winner){value, used};
    }
    for (Size i = k/2; i > 0; --i)
        if (sift(heap, k, i-1) < 0) goto done;
    for (Size i = k; i < n; ++i) {
        PyObject *value = evaluate(p, frame, PyTuple_GET_ITEM(items, i));
        if (!value) goto done;
        int beats = PyObject_RichCompareBool(value, heap[0].value, Py_GT);
        if (beats <= 0) {
            Py_DECREF(value);
            if (beats < 0) goto done;
            continue;
        }
        Py_DECREF(heap[0].value);
        heap[0] = (Winner){value, i};
        if (sift(heap, k, 0) < 0) goto done;
    }
    for (Size end = k-1; end > 0; --end) {
        swap(heap, heap+end);
        if (sift(heap, end, 0) < 0) goto done;
    }
    out = PyTuple_New(k);
    if (!out) goto done;
    for (Size i = 0; i < k; ++i) {
        PyObject *id = PyLong_FromSsize_t(heap[i].pos);
        if (!id) {
            Py_CLEAR(out);
            goto done;
        }
        PyTuple_SET_ITEM(out, i, id);
    }
done:
    for (Size i = 0; i < used; ++i) Py_DECREF(heap[i].value);
    if (heap != local) PyMem_Free(heap);
    return out;
}

static PyObject *mapped(Program *p, Frame *frame, PyObject *items, Size n)
{
    /* Hold references in untracked scratch until the last Python callback.
       Never call arbitrary Python with a partly initialized output tuple. */
    PyObject *local[SHORT], **values = local, *out = NULL;
    if (n > SHORT) {
        if ((size_t)n > (size_t)PY_SSIZE_T_MAX / sizeof(*values)) return PyErr_NoMemory();
        values = PyMem_Malloc((size_t)n * sizeof(*values));
        if (!values) return PyErr_NoMemory();
    }
    Size used = 0;
    for (; used < n; ++used) {
        values[used] = evaluate(p, frame, PyTuple_GET_ITEM(items, used));
        if (!values[used]) goto done;
    }
    out = PyTuple_New(n);
    if (!out) goto done;
    for (Size i = 0; i < n; ++i) PyTuple_SET_ITEM(out, i, values[i]);
    used = 0;
done:
    for (Size i = 0; i < used; ++i) Py_DECREF(values[i]);
    if (values != local) PyMem_Free(values);
    return out;
}

/* When nearly every input missed on the preceding frame, sample this
   frame before deciding whether to pay admission costs. A false prediction
   changes work only. Every bypass evaluates the complete requested result.
   The next regular trial is at most four frames away. */
static int bypass(Program *p, PyObject *items, Size n)
{
    if (!p->adaptive || !p->capacity || !p->source.table ||
        p->bypassed >= 3 || n < 64 || p->inputs < 32 ||
        p->evaluations < p->inputs - p->inputs / 4 ||
        p->posts < p->inputs / 3)
        return 0;
    PyObject *sample = PySet_New(NULL);
    if (!sample) return -1;
    int hits = 0, result = -1;
    for (Size i = 0; i < 16; ++i) {
        PyObject *key = PyTuple_GET_ITEM(items, (n / 16) * i);
        if (PySet_Add(sample, key) < 0) goto done;
        PyObject *entry = PyDict_GetItemWithError(p->source.table, key);
        if (entry) {
            int valid = PyLong_CheckExact(entry) ? 1 : fresh(p, entry);
            if (valid < 0) goto done;
            hits += valid;
        } else if (PyErr_Occurred()) goto done;
        if (hits >= 2 || PySet_GET_SIZE(sample) + 1 < i + 1) {
            result = 0;
            goto done;
        }
    }
    result = 1;
done:
    Py_DECREF(sample);
    return result;
}

static PyObject *apply(PyObject *self, PyObject *const *args, Size argc)
{
    Program *p = (Program *)self;
    if (p->busy || !p->score) {
        PyErr_SetString(PyExc_RuntimeError, "program is already in use");
        return NULL;
    }
    if (argc != 2 || !PyTuple_CheckExact(args[0]) || !PyDict_CheckExact(args[1])) {
        PyErr_SetString(PyExc_TypeError, "expected a plain tuple of items and a plain dict of changes");
        return NULL;
    }
    PyObject *items = args[0], *changes = args[1];
    Size n = PyTuple_GET_SIZE(items), edits = PyDict_Size(changes);
    if (p->k > n) {
        PyErr_SetString(PyExc_ValueError, "k exceeds this frame's length");
        return NULL;
    }
    /* Identity with a previously validated immutable tuple is sufficient.
       Every other input must pass type checks before even value equality. */
    if (items != p->previous_items) {
        for (Size i = 0; i < n; ++i)
            if (integer(PyTuple_GET_ITEM(items, i), "item") < 0) return NULL;
    }
    if (Py_EnterRecursiveCall(" while applying an integer program")) return NULL;
    p->busy = 1;
    Frame frame = {0};
    Undo local[SHORT], *undo = local;
    Size used = 0;
    PyObject *out = NULL;
    if (edits > SHORT) {
        if ((size_t)edits > (size_t)PY_SSIZE_T_MAX / sizeof(*undo)) {
            PyErr_NoMemory();
            goto done;
        }
        undo = PyMem_Malloc((size_t)edits * sizeof(*undo));
        if (!undo) {
            PyErr_NoMemory();
            goto done;
        }
    }
    if (stage_fields(p, changes, undo, edits, &used) < 0) goto done;
    if (!used && p->previous_items && n == PyTuple_GET_SIZE(p->previous_items)) {
        int same = PyObject_RichCompareBool(p->previous_items, items, Py_EQ);
        if (same < 0) goto done;
        if (same) {
            out = Py_NewRef(p->previous_reply);
            p->evaluations = p->posts = 0;
            p->replayed = 1;
            p->bypassed = 0;
            goto done;
        }
    }
    frame.direct = p->capacity ? bypass(p, items, n) : 1;
    if (frame.direct < 0) goto done;
    out = p->k ? ranked(p, &frame, items, n) : mapped(p, &frame, items, n);
    if (!out) goto done;
    /* Retain an ordered frame only if all its distinct keys will be in
       the source cache. Either no eviction is possible, or all n keys
       are distinct misses forming exactly the new full cache. */
    Size prior = p->source.table ? PyDict_Size(p->source.table) : 0;
    Size added = frame.source ? PyDict_Size(frame.source) : 0;
    int keep = !frame.direct && n && n <= p->capacity &&
               (added <= p->capacity - prior || added == p->capacity);
    if (publish(&p->source, frame.source, p->capacity) < 0 ||
        publish(&p->downstream, frame.downstream, p->capacity) < 0) {
        /* Allocation failure in either publication cannot leave half an
           admission visible on a future call. Roll back every field too. */
        forget_results(p);
        Py_CLEAR(out);
        goto done;
    }
    Py_XSETREF(p->previous_items, keep ? Py_NewRef(items) : NULL);
    Py_XSETREF(p->previous_reply, keep ? Py_NewRef(out) : NULL);
    p->inputs = n;
    p->evaluations = frame.evaluations;
    p->posts = frame.posts;
    p->has_frame = 1;
    p->bypassed = p->capacity && frame.direct ? p->bypassed + 1 : 0;
    p->replayed = 0;
done:
    finish_fields(p, undo, used, out != NULL);
    if (undo != local) PyMem_Free(undo);
    Py_XDECREF(frame.source);
    Py_XDECREF(frame.downstream);
    p->busy = 0;
    Py_LeaveRecursiveCall();
    return out;
}

static PyObject *clear(PyObject *self, PyObject *unused)
{
    (void)unused;
    Program *p = (Program *)self;
    if (p->busy || !p->score) {
        PyErr_SetString(PyExc_RuntimeError, "program is already in use");
        return NULL;
    }
    forget_results(p);
    p->has_frame = p->replayed = p->bypassed = 0;
    p->inputs = p->evaluations = p->posts = 0;
    Py_RETURN_NONE;
}

/* Copy only on explicit inspection. Never reveal staged field changes. */
static PyObject *snapshot(PyObject *self, PyObject *unused)
{
    (void)unused;
    Program *p = (Program *)self;
    if (p->busy || !p->score) {
        PyErr_SetString(PyExc_RuntimeError, "program is already in use");
        return NULL;
    }
    if (!p->names) Py_RETURN_NONE;
    p->busy = 1;
    PyObject *out = PyDict_New();
    if (out) {
        Size pos = 0;
        PyObject *name, *id;
        while (PyDict_Next(p->names, &pos, &name, &id)) {
            /* init_fields assigns immutable indices in [0, p->fields). */
            Size i = PyLong_AsSsize_t(id);
            if (i < 0 || PyDict_SetItem(out, name, p->values[i]) < 0) {
                Py_CLEAR(out);
                break;
            }
        }
    }
    p->busy = 0;
    return out;
}

static PyObject *stats(PyObject *self, PyObject *unused)
{
    (void)unused;
    Program *p = (Program *)self;
    const char *mode = !p->has_frame ? "empty" : p->replayed ? "replay" :
                       p->capacity && !p->bypassed ? "reuse" : "direct";
    return Py_BuildValue("(nnns)", p->inputs, p->evaluations, p->posts, mode);
}

static int program_traverse(PyObject *self, visitproc visit, void *arg)
{
    Program *p = (Program *)self;
    Py_VISIT((PyObject *)Py_TYPE(self));
    Py_VISIT(p->score);
    Py_VISIT(p->post);
    Py_VISIT(p->reader_type);
    Py_VISIT(p->names);
    Py_VISIT(p->previous_items);
    Py_VISIT(p->previous_reply);
    Py_VISIT(p->source.table);
    Py_VISIT(p->source.ring);
    Py_VISIT(p->downstream.table);
    Py_VISIT(p->downstream.ring);
    /* p->values contains only exact, non-container Python ints. */
    return 0;
}

static int program_release(PyObject *self)
{
    Program *p = (Program *)self;
    p->busy = 1;
    forget_results(p);
    Py_CLEAR(p->names);
    while (p->fields) Py_DECREF(p->values[--p->fields]);
    PyMem_Free(p->values);
    p->values = NULL;
    Py_CLEAR(p->reader_type);
    Py_CLEAR(p->score);
    Py_CLEAR(p->post);
    return 0;
}

static void program_dealloc(PyObject *self)
{
    PyTypeObject *type = Py_TYPE(self);
    PyObject_GC_UnTrack(self);
    program_release(self);
    PyObject_GC_Del(self);
    Py_DECREF(type);
}

static PyMethodDef program_methods[] = {
    {"apply", (PyCFunction)(void (*)(void))apply, METH_FASTCALL, "Evaluate a complete frame."},
    {"clear", clear, METH_NOARGS, "Forget derived results, preserving field values."},
    {"fields", snapshot, METH_NOARGS, "Copy current fields outside an active call."},
    {"stats", stats, METH_NOARGS, "Last successful input, score and post counts and mode."},
    {NULL, NULL, 0, NULL}
};

static PyType_Slot program_slots[] = {
    {Py_tp_dealloc, program_dealloc},
    {Py_tp_traverse, program_traverse},
    {Py_tp_clear, program_release},
    {Py_tp_methods, program_methods},
    {0, NULL}
};

static PyType_Spec program_spec = {
    .name = "speedups._fused.Program",
    .basicsize = sizeof(Program),
    .flags = Py_TPFLAGS_DEFAULT | Py_TPFLAGS_HAVE_GC |
             Py_TPFLAGS_IMMUTABLETYPE | Py_TPFLAGS_DISALLOW_INSTANTIATION,
    .slots = program_slots
};

static PyObject *make(PyObject *module, PyObject *args)
{
    PyObject *score, *post, *initial, *k, *capacity, *adaptive = Py_False;
    if (!PyArg_UnpackTuple(args, "make", 5, 6, &score, &post, &initial, &k, &capacity, &adaptive))
        return NULL;
    if (!PyBool_Check(adaptive)) {
        PyErr_SetString(PyExc_TypeError, "adaptive must be a boolean");
        return NULL;
    }
    if (!PyCallable_Check(score) || !PyCallable_Check(post)) {
        PyErr_SetString(PyExc_TypeError, "score and post must be callable");
        return NULL;
    }
    Size count = 0, cap;
    if ((k != Py_None && limit(k, 1, &count) < 0) || limit(capacity, 0, &cap) < 0)
        return NULL;
    ModuleState *state = PyModule_GetState(module);
    if (!state || !state->program_type || !state->reader_type) {
        PyErr_SetString(PyExc_RuntimeError, "extension type state is unavailable");
        return NULL;
    }
    /* Generic allocation zeroes the slots and tracks this GC-enabled type. */
    Program *p = (Program *)PyType_GenericAlloc((PyTypeObject *)state->program_type, 0);
    if (!p) return NULL;
    p->score = Py_NewRef(score);
    p->post = Py_NewRef(post);
    p->reader_type = Py_NewRef(state->reader_type);
    p->k = count;
    p->capacity = cap;
    p->adaptive = adaptive == Py_True;
    if (init_fields(p, initial) < 0) {
        Py_DECREF(p);
        return NULL;
    }
    return (PyObject *)p;
}

static PyMethodDef module_methods[] = {
    {"make", make, METH_VARARGS, "Create a checked integer program."},
    {NULL, NULL, 0, NULL}
};

static int initialize(PyObject *module)
{
    ModuleState *state = PyModule_GetState(module);
    PyObject *reader = PyType_FromSpec(&reader_spec);
    if (!reader) return -1;
    PyObject *program = PyType_FromSpec(&program_spec);
    if (!program) {
        Py_DECREF(reader);
        return -1;
    }
    Py_XSETREF(state->reader_type, reader);
    Py_XSETREF(state->program_type, program);
    return 0;
}

static int module_traverse(PyObject *module, visitproc visit, void *arg)
{
    ModuleState *state = PyModule_GetState(module);
    if (state) {
        Py_VISIT(state->program_type);
        Py_VISIT(state->reader_type);
    }
    return 0;
}

static int module_clear(PyObject *module)
{
    ModuleState *state = PyModule_GetState(module);
    if (state) {
        Py_CLEAR(state->program_type);
        Py_CLEAR(state->reader_type);
    }
    return 0;
}

static void module_free(void *module)
{
    module_clear((PyObject *)module);
}

static PyModuleDef_Slot module_slots[] = {
    {Py_mod_exec, initialize},
#if PY_VERSION_HEX >= 0x030C0000
    {Py_mod_multiple_interpreters, Py_MOD_PER_INTERPRETER_GIL_SUPPORTED},
#endif
    {0, NULL}
};

static struct PyModuleDef module = {
    PyModuleDef_HEAD_INIT,
    .m_name = "_fused",
    .m_doc = "Checked integer programs with bounded dependency-aware reuse.",
    .m_size = sizeof(ModuleState),
    .m_methods = module_methods,
    .m_slots = module_slots,
    .m_traverse = module_traverse,
    .m_clear = module_clear,
    .m_free = module_free,
};

PyMODINIT_FUNC PyInit__fused(void)
{
    return PyModuleDef_Init(&module);
}
