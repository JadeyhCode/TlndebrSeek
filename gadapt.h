/* gadapt.h — v0.10a 第六刀：统一适配器接口（文本先行，只读）
 *
 * 接口：encode(raw) -> 词序列 + 置信度；decode(tokens) -> surface。
 * 这是“模态中立”的占位实现：文本适配器只做空格切分/拼回，不引入语言规则。
 * 将来的视觉/动作/代码适配器都实现同一对函数，核只调接口。
 * `AIP_NOGADAPT=1` 消融。
 */
#ifndef AIP_GADAPT_H
#define AIP_GADAPT_H

#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <stdint.h>

#define GAD_MAX_TOK 16
#define GAD_TOK_MAX 64
#define GAD_OUT_MAX 512

typedef struct {
    int   n;
    char  tok[GAD_MAX_TOK][GAD_TOK_MAX];
    float confidence;
} GAdaptPatch;

typedef struct {
    const char *name;
    int (*encode)(const char *raw, GAdaptPatch *out);
    int (*decode)(const GAdaptPatch *p, char *out, size_t cap);
} GAdapt;

static inline int gadapt_enabled(void) {
    const char *e = getenv("AIP_NOGADAPT");
    return !(e && *e && strcmp(e, "0") != 0);
}

static inline int gadapt_split(const char *s, char out[][GAD_TOK_MAX], int max) {
    int n = 0;
    if (!s) return 0;
    while (*s && n < max) {
        while (*s == ' ' || *s == '\t') s++;
        if (!*s) break;
        int k = 0;
        while (*s && *s != ' ' && *s != '\t' && k < GAD_TOK_MAX - 1) out[n][k++] = *s++;
        out[n][k] = 0;
        if (k) n++;
    }
    if (*s && n >= max) return -1;   /* 超过上限：拒绝，不截断 */
    return n;
}

static inline int gadapt_split_commas(const char *s, char out[][GAD_TOK_MAX], int max) {
    int n = 0;
    if (!s) return 0;
    while (*s && n < max) {
        while (*s == ',' || *s == ' ' || *s == '\t') s++;
        if (!*s) break;
        int k = 0;
        while (*s && *s != ',' && *s != ' ' && *s != '\t' && k < GAD_TOK_MAX - 1) out[n][k++] = *s++;
        out[n][k] = 0;
        if (k) n++;
    }
    if (*s && n >= max) return -1;
    return n;
}

static inline int gadapt_encode_text(const char *raw, GAdaptPatch *out) {
    if (!out) return 0;
    memset(out, 0, sizeof *out);
    int n = gadapt_split(raw, out->tok, GAD_MAX_TOK);
    if (n < 0 || n == 0) return 0;
    out->n = n;
    out->confidence = 1.0f;
    return n;
}

static inline int gadapt_decode_text(const GAdaptPatch *p, char *out, size_t cap) {
    if (!p || !out || cap == 0 || p->n <= 0) return 0;
    size_t used = 0;
    out[0] = 0;
    for (int i = 0; i < p->n; ++i) {
        size_t n = strlen(p->tok[i]);
        if (used + (i ? 1 : 0) + n + 1 > cap) return 0;
        if (i) out[used++] = ' ';
        memcpy(out + used, p->tok[i], n); used += n;
    }
    out[used] = 0;
    return p->n;
}

/* chars：按 UTF-8 码点切/拼；用于“同一 surface、不同适配器”的模态中立自测。 */
static inline int gadapt_encode_chars(const char *raw, GAdaptPatch *out) {
    if (!out) return 0;
    memset(out, 0, sizeof *out);
    if (!raw || !*raw) return 0;
    const unsigned char *s = (const unsigned char *)raw;
    int n = 0;
    while (*s && n < GAD_MAX_TOK) {
        int len = 1;
        if ((*s & 0x80) == 0) len = 1;
        else if ((*s & 0xE0) == 0xC0) len = 2;
        else if ((*s & 0xF0) == 0xE0) len = 3;
        else if ((*s & 0xF8) == 0xF0) len = 4;
        if (len <= 0 || len > 4) return 0;
        for (int i = 0; i < len; ++i) if (!s[i]) return 0;
        memcpy(out->tok[n], s, (size_t)len); out->tok[n][len] = 0;
        n++; s += len;
    }
    if (*s) return 0;   /* 超过上限 */
    out->n = n; out->confidence = 1.0f;
    return n;
}

static inline int gadapt_decode_chars(const GAdaptPatch *p, char *out, size_t cap) {
    if (!p || !out || cap == 0) return 0;
    size_t used = 0; out[0] = 0;
    for (int i = 0; i < p->n; ++i) {
        size_t n = strlen(p->tok[i]);
        if (used + (i ? 1 : 0) + n + 1 > cap) return 0;
        if (i) out[used++] = ' ';
        memcpy(out + used, p->tok[i], n); used += n;
    }
    out[used] = 0;
    return p->n;
}

/* v0.10：语言适配器的解析入口（由 adapter.h 注册；核只调这里）。
 * out 实际指向 AdapterRelParse，gadapt 不解释其内容。 */
typedef int (*GAdaptRelParseFn)(void *ai, const char *text, void *out);
static GAdaptRelParseFn g_ga_rel_parse = NULL;
static inline void gadapt_set_rel_parser(GAdaptRelParseFn f) { g_ga_rel_parse = f; }
static inline int gadapt_parse_relation(void *ai, const char *text, void *out) {
    return g_ga_rel_parse ? g_ga_rel_parse(ai, text, out) : 0;
}

static inline const GAdapt *gadapt_by_name(const char *name) {
    static const GAdapt text = { "text", gadapt_encode_text, gadapt_decode_text };
    static const GAdapt chars = { "chars", gadapt_encode_chars, gadapt_decode_chars };
    if (!name || strcmp(name, "text") == 0) return &text;
    if (strcmp(name, "chars") == 0) return &chars;
    return NULL;
}

static inline void gadapt_cmd(const char *arg) {
    if (!gadapt_enabled()) { printf("[gadapt] 关（AIP_NOGADAPT=1）\n"); return; }
    if (arg && strcmp(arg, "check") == 0) {
        const char *names[2] = { "text", "chars" };
        int ok = 1;
        for (int i = 0; i < 2; ++i) {
            const GAdapt *a = gadapt_by_name(names[i]);
            GAdaptPatch p; char out[GAD_OUT_MAX];
            int n = a ? a->encode("a b", &p) : 0;
            int d = (n > 0) ? a->decode(&p, out, sizeof out) : 0;
            int pass = (n > 0 && d > 0 && strstr(out, "a") && strstr(out, "b"));
            printf("[gadapt] adapter=%s roundtrip=%d n=%d out=%s\n", names[i], pass, n, d ? out : "-");
            if (!pass) ok = 0;
        }
        printf("[gadapt] check=%d adapters=2 core_modality_branches=0\n", ok);
        return;
    }
    if (!arg || !*arg) {
        printf("[gadapt] 用法：::gadapt check | encode [text|chars] <文本> | decode [text|chars] <词...>\n");
        return;
    }
    char buf[1024]; snprintf(buf, sizeof buf, "%s", arg);
    char *p = buf; while (*p == ' ') p++;
    int enc = 0;
    if (strncmp(p, "encode", 6) == 0) { enc = 1; p += 6; }
    else if (strncmp(p, "decode", 6) == 0) { enc = 0; p += 6; }
    else { printf("[gadapt] 用法：encode/decode\n"); return; }
    while (*p == ' ') p++;
    char adapter[16] = "text";
    if (strncmp(p, "text ", 5) == 0) { snprintf(adapter, sizeof adapter, "text"); p += 5; }
    else if (strncmp(p, "chars ", 6) == 0) { snprintf(adapter, sizeof adapter, "chars"); p += 6; }
    const GAdapt *a = gadapt_by_name(adapter);
    if (!a) { printf("[gadapt] 未知适配器：%s\n", adapter); return; }
    if (!*p) { printf("[gadapt] %s=0 reason=empty\n", enc ? "encode" : "decode"); return; }
    if (enc) {
        GAdaptPatch patch;
        int n = a->encode(p, &patch);
        if (n <= 0) { printf("[gadapt] encode=0 reason=empty_or_too_long\n"); return; }
        printf("[gadapt] adapter=%s encode=%d confidence=%.2f tokens=", a->name, n, patch.confidence);
        for (int i = 0; i < patch.n; ++i) { if (i) printf(","); printf("%s", patch.tok[i]); }
        printf("\n");
        return;
    }
    GAdaptPatch patch; memset(&patch, 0, sizeof patch);
    int n = (strcmp(a->name, "chars") == 0)
              ? gadapt_split_commas(p, patch.tok, GAD_MAX_TOK)
              : gadapt_split(p, patch.tok, GAD_MAX_TOK);
    if (n <= 0) { printf("[gadapt] decode=0 reason=empty\n"); return; }
    patch.n = n;
    char out[GAD_OUT_MAX];
    if (!a->decode(&patch, out, sizeof out)) { printf("[gadapt] decode=0 reason=too_long\n"); return; }
    printf("[gadapt] adapter=%s decode=%d out=%s\n", a->name, n, out);
}

#endif
