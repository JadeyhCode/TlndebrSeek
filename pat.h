/* pat.h — v0.10a 第二刀：通用子图模式（只读匹配，不改旧行为）
 *
 * 语法（最小版）：
 *   ?x   变量（同名必须绑定同一个词）
 *   _    通配一个词
 *   其他  字面词
 * 例：`猫 ?r 鱼` 匹配 `猫 吃 鱼`，绑定 r=吃；
 *     `?x 属于 ?x` 在 `猫 属于 猫` 上成立，在 `猫 属于 狗` 上失败。
 *
 * 只做**线性模式**（一句话的 slot 序列）；子图替换留给 rw.h。
 * `AIP_NOPAT=1` 消融。
 */
#ifndef AIP_PAT_H
#define AIP_PAT_H

#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

#define PAT_MAX_ITEMS 12
#define PAT_MAX_VARS  12
#define PAT_WORD_MAX  64

typedef enum { PAT_LIT = 0, PAT_VAR, PAT_WILD } PatKind;

typedef struct {
    PatKind kind;
    char    text[PAT_WORD_MAX];   /* 字面词或变量名 */
} PatItem;

typedef struct {
    int     n;
    PatItem items[PAT_MAX_ITEMS];
} Pat;

typedef struct {
    int  n;
    char var[PAT_MAX_VARS][PAT_WORD_MAX];
    char val[PAT_MAX_VARS][PAT_WORD_MAX];
} PatBind;

static inline int pat_enabled(void) {
    const char *e = getenv("AIP_NOPAT");
    return !(e && *e && strcmp(e, "0") != 0);
}

/* 按空格切；返回词数。 */
static inline int pat_split(const char *s, char out[][PAT_WORD_MAX], int max) {
    int n = 0;
    if (!s) return 0;
    while (*s && n < max) {
        while (*s == ' ' || *s == '\t') s++;
        if (!*s) break;
        int k = 0;
        while (*s && *s != ' ' && *s != '\t' && k < PAT_WORD_MAX - 1) out[n][k++] = *s++;
        out[n][k] = 0;
        if (k > 0) n++;
    }
    return n;
}

static inline int pat_parse(const char *text, Pat *p) {
    if (!p) return 0;
    memset(p, 0, sizeof *p);
    char w[PAT_MAX_ITEMS][PAT_WORD_MAX];
    int n = pat_split(text, w, PAT_MAX_ITEMS);
    for (int i = 0; i < n; ++i) {
        PatItem *it = &p->items[i];
        if (w[i][0] == '?' && w[i][1]) {
            it->kind = PAT_VAR;
            snprintf(it->text, sizeof it->text, "%s", w[i] + 1);
        } else if (strcmp(w[i], "_") == 0) {
            it->kind = PAT_WILD;
        } else {
            it->kind = PAT_LIT;
            snprintf(it->text, sizeof it->text, "%s", w[i]);
        }
    }
    p->n = n;
    return n;
}

static inline const char *pat_bind_get(const PatBind *b, const char *var) {
    if (!b || !var) return NULL;
    for (int i = 0; i < b->n; ++i)
        if (strcmp(b->var[i], var) == 0) return b->val[i];
    return NULL;
}

static inline int pat_bind_put(PatBind *b, const char *var, const char *val) {
    if (!b || !var || !val) return 0;
    for (int i = 0; i < b->n; ++i) {
        if (strcmp(b->var[i], var) == 0)
            return strcmp(b->val[i], val) == 0;   /* 同名必须同值 */
    }
    if (b->n >= PAT_MAX_VARS) return 0;
    size_t vn = strlen(var); if (vn >= PAT_WORD_MAX) vn = PAT_WORD_MAX - 1;
    memcpy(b->var[b->n], var, vn); b->var[b->n][vn] = 0;
    size_t vv = strlen(val); if (vv >= PAT_WORD_MAX) vv = PAT_WORD_MAX - 1;
    memcpy(b->val[b->n], val, vv); b->val[b->n][vv] = 0;
    b->n++;
    return 1;
}

/* 线性匹配：模式与句子等长；变量一致；通配跳过；字面相等。 */
static inline int pat_match(const Pat *p, const char *sentence, PatBind *out) {
    if (!p || !sentence || p->n <= 0) return 0;
    char w[PAT_MAX_ITEMS][PAT_WORD_MAX];
    int n = pat_split(sentence, w, PAT_MAX_ITEMS);
    if (n != p->n) return 0;
    PatBind b; memset(&b, 0, sizeof b);
    for (int i = 0; i < n; ++i) {
        const PatItem *it = &p->items[i];
        if (it->kind == PAT_WILD) continue;
        if (it->kind == PAT_LIT) {
            if (strcmp(it->text, w[i]) != 0) return 0;
            continue;
        }
        if (!pat_bind_put(&b, it->text, w[i])) return 0;
    }
    if (out) *out = b;
    return 1;
}

static inline void pat_print_bind(const PatBind *b) {
    for (int i = 0; i < b->n; ++i) {
        if (i) printf(" ");
        printf("%s=%s", b->var[i], b->val[i]);
    }
}

static inline void pat_cmd(const char *arg) {
    if (!pat_enabled()) { printf("[gpat] 关（AIP_NOPAT=1）\n"); return; }
    if (!arg || !*arg) {
        printf("[gpat] 用法：::gpat parse <模式> | ::gpat match <模式> = <句子>\n");
        return;
    }
    if (strncmp(arg, "parse ", 6) == 0) {
        Pat p; pat_parse(arg + 6, &p);
        printf("[gpat] n=%d", p.n);
        for (int i = 0; i < p.n; ++i) {
            const char *k = p.items[i].kind == PAT_VAR ? "var" :
                            p.items[i].kind == PAT_WILD ? "wild" : "lit";
            printf(" %d=%s:%s", i + 1, k, p.items[i].text);
        }
        printf("\n");
        return;
    }
    if (strncmp(arg, "match ", 6) == 0) {
        const char *eq = strstr(arg + 6, " = ");
        if (!eq) { printf("[gpat] 用法：::gpat match <模式> = <句子>\n"); return; }
        char pat[256]; size_t plen = (size_t)(eq - (arg + 6));
        if (plen >= sizeof pat) plen = sizeof pat - 1;
        memcpy(pat, arg + 6, plen); pat[plen] = 0;
        Pat p; pat_parse(pat, &p);
        PatBind b; memset(&b, 0, sizeof b);
        int ok = pat_match(&p, eq + 3, &b);
        printf("[gpat] match=%d", ok);
        if (ok) { printf(" "); pat_print_bind(&b); }
        printf("\n");
        return;
    }
    printf("[gpat] 用法：::gpat parse <模式> | ::gpat match <模式> = <句子>\n");
}

#endif
