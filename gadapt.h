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

static inline const GAdapt *gadapt_by_name(const char *name) {
    static const GAdapt text = { "text", gadapt_encode_text, gadapt_decode_text };
    if (name && strcmp(name, "text") == 0) return &text;
    return NULL;
}

static inline void gadapt_cmd(const char *arg) {
    if (!gadapt_enabled()) { printf("[gadapt] 关（AIP_NOGADAPT=1）\n"); return; }
    if (!arg || !*arg) {
        printf("[gadapt] 用法：::gadapt encode <文本> | ::gadapt decode <词...>\n");
        return;
    }
    if (strcmp(arg, "encode") == 0) { printf("[gadapt] encode=0 reason=empty\n"); return; }
    if (strcmp(arg, "decode") == 0) { printf("[gadapt] decode=0 reason=empty\n"); return; }
    if (strncmp(arg, "encode ", 7) == 0) {
        GAdaptPatch p;
        int n = gadapt_encode_text(arg + 7, &p);
        if (n <= 0) { printf("[gadapt] encode=0 reason=empty_or_too_long\n"); return; }
        printf("[gadapt] adapter=text encode=%d confidence=%.2f tokens=", n, p.confidence);
        for (int i = 0; i < p.n; ++i) { if (i) printf(","); printf("%s", p.tok[i]); }
        printf("\n");
        return;
    }
    if (strncmp(arg, "decode ", 7) == 0) {
        GAdaptPatch p; memset(&p, 0, sizeof p);
        int n = gadapt_split(arg + 7, p.tok, GAD_MAX_TOK);
        if (n <= 0) { printf("[gadapt] decode=0 reason=empty\n"); return; }
        p.n = n;
        char out[GAD_OUT_MAX];
        if (!gadapt_decode_text(&p, out, sizeof out)) { printf("[gadapt] decode=0 reason=too_long\n"); return; }
        printf("[gadapt] adapter=text decode=%d out=%s\n", n, out);
        return;
    }
    printf("[gadapt] 用法：encode/decode\n");
}

#endif
