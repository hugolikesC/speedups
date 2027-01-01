/* macOS launcher. Only the embedded compiler is JavaScript.
   The external rule file is a string argument, never evaluated as code. */
#include <JavaScriptCore/JavaScript.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "compiler.inc"

enum { RULE_BYTES = 131072 };

static JSValueRef stringArg(JSContextRef ctx, const char *s) {
    JSStringRef str = JSStringCreateWithUTF8CString(s);
    JSValueRef value = JSValueMakeString(ctx, str);
    JSStringRelease(str);
    return value;
}

static int writeValue(JSContextRef ctx, JSValueRef value, FILE *dest) {
    JSStringRef string = JSValueToStringCopy(ctx, value, NULL);
    if (!string) return 1;
    char result[4096];
    size_t size = JSStringGetUTF8CString(string, result, sizeof result);
    JSStringRelease(string);
    if (!size || size >= sizeof result) return 1;
    return fprintf(dest, "%s\n", result) < 0 || fflush(dest) == EOF;
}

static int runFile(const char *source, const char *seed, const char *ticks) {
    JSGlobalContextRef ctx = JSGlobalContextCreate(NULL);
    JSValueRef error = NULL;
    JSStringRef script = JSStringCreateWithUTF8CString((const char *)compiler_js);
    JSValueRef compiled = JSEvaluateScript(ctx, script, NULL, NULL, 1, &error);
    JSStringRelease(script);
    int rc = 1;
    if (!error && compiled && JSValueIsObject(ctx, compiled)) {
        JSObjectRef entry = JSValueToObject(ctx, compiled, &error);
        if (!error && entry && JSObjectIsFunction(ctx, entry)) {
            JSValueRef args[3];
            args[0] = stringArg(ctx, source);
            args[1] = stringArg(ctx, seed);
            args[2] = stringArg(ctx, ticks);
            JSValueRef result = JSObjectCallAsFunction(ctx, entry, NULL, 3, args, &error);
            if (!error && result) rc = writeValue(ctx, result, stdout);
        }
    }
    if (error) writeValue(ctx, error, stderr);
    JSGlobalContextRelease(ctx);
    return rc;
}

int main(int argc, char **argv) {
    if (argc != 4) {
        fputs("usage: stepfile RULES SEED TICKS\n", stderr);
        return 2;
    }
    for (int j = 2; j < 4; ++j) {
        size_t n = strlen(argv[j]);
        if (!n || n > 20 || strspn(argv[j], "-0123456789") != n) {
            fputs("expected decimal arguments\n", stderr);
            return 2;
        }
    }
    FILE *f = fopen(argv[1], "rb");
    if (!f) { perror("rule file"); return 2; }
    static char raw[RULE_BYTES + 1];
    size_t n = fread(raw, 1, sizeof raw, f);
    int ok = !ferror(f) && n > 0 && n <= RULE_BYTES && !memchr(raw, 0, n);
    if (fclose(f) || !ok) {
        fputs("expected 1 to 131072 bytes of text without NUL\n", stderr);
        return 2;
    }
    for (size_t i=0; i<n; ++i) {
        if ((unsigned char)raw[i] > 127) {
            fputs("rule files must contain ASCII text\n", stderr);
            return 2;
        }
    }
    raw[n] = 0;
    return runFile(raw, argv[2], argv[3]);
}
