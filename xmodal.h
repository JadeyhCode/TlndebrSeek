/* xmodal.h — v0.10e 第一刀：跨模态 Form/证据登记（内存内，只读图）
 *
 * Form 以 (modality, surface) 标识；同一 Concept 可由多模态 evidence 支持。
 * 核只认“Form→Concept”表，不写模态分支；冲突/单模态只影响 verify，不覆盖概念。
 * `AIP_NOXMODAL=1` 消融。
 */
#ifndef AIP_XMODAL_H
#define AIP_XMODAL_H

#include <stdio.h>
#include <string.h>
#include <stdlib.h>

#define GX_MAX 64
#define GX_NAME 64

typedef enum { GX_TEXT = 0, GX_VISION, GX_AUDIO, GX_ACTION, GX_CODE, GX_MOD_COUNT } GxMod;

static inline const char *gx_mod_name(GxMod m) {
    switch (m) {
    case GX_TEXT: return "text";
    case GX_VISION: return "vision";
    case GX_AUDIO: return "audio";
    case GX_ACTION: return "action";
    case GX_CODE: return "code";
    default: return "?";
    }
}
static inline int gx_mod_from(const char *s) {
    for (int m = 0; m < (int)GX_MOD_COUNT; ++m)
        if (strcmp(s, gx_mod_name((GxMod)m)) == 0) return m;
    return -1;
}

typedef struct { GxMod mod; char form[GX_NAME], concept[GX_NAME]; } GxForm;
typedef struct { GxForm f[GX_MAX]; int n; } GxStore;
static GxStore g_gx;

static inline int xmodal_enabled(void) {
    const char *e = getenv("AIP_NOXMODAL");
    return !(e && *e && strcmp(e, "0") != 0);
}

static inline int gx_add(GxMod mod, const char *form, const char *concept) {
    if (!form || !*form || !concept || !*concept || g_gx.n >= GX_MAX) return 0;
    GxForm *f = &g_gx.f[g_gx.n++];
    f->mod = mod;
    snprintf(f->form, GX_NAME, "%s", form);
    snprintf(f->concept, GX_NAME, "%s", concept);
    return 1;
}

static inline int gx_has_modality(const char *concept, GxMod mod) {
    for (int i = 0; i < g_gx.n; ++i)
        if (g_gx.f[i].mod == mod && strcmp(g_gx.f[i].concept, concept) == 0) return 1;
    return 0;
}

/* 同一 (modality, form) 被登记到多个 concept => 冲突。 */
static inline int gx_conflict(const char *concept) {
    for (int i = 0; i < g_gx.n; ++i) {
        if (strcmp(g_gx.f[i].concept, concept) != 0) continue;
        for (int j = 0; j < g_gx.n; ++j) {
            if (j == i || g_gx.f[j].mod != g_gx.f[i].mod) continue;
            if (strcmp(g_gx.f[j].form, g_gx.f[i].form) == 0 &&
                strcmp(g_gx.f[j].concept, g_gx.f[i].concept) != 0) return 1;
        }
    }
    return 0;
}

static inline int gx_modalities(const char *concept) {
    int seen[GX_MOD_COUNT] = {0}, n = 0;
    for (int i = 0; i < g_gx.n; ++i)
        if (strcmp(g_gx.f[i].concept, concept) == 0 && !seen[g_gx.f[i].mod]) {
            seen[g_gx.f[i].mod] = 1; n++;
        }
    return n;
}

static inline double gx_confidence(const char *concept) {
    int m = gx_modalities(concept);
    if (m <= 0) return 0.0;
    double c = 1.0 - 0.65 / (double)m;
    if (gx_conflict(concept)) c *= 0.5;
    return c;
}

static inline void xmodal_cmd(const char *arg) {
    if (!xmodal_enabled()) { printf("[gxmodal] 关（AIP_NOXMODAL=1）\n"); return; }
    if (!arg || !*arg) {
        printf("[gxmodal] 用法：add|verify|evidence|list|stats|del\n");
        return;
    }
    if (strncmp(arg, "add ", 4) == 0) {
        char m[GX_NAME], f[GX_NAME], c[GX_NAME];
        if (sscanf(arg + 4, "%63s %63s %63s", m, f, c) != 3) { printf("[gxmodal] 用法：add <mod> <form> <concept>\n"); return; }
        int mi = gx_mod_from(m);
        if (mi < 0) { printf("[gxmodal] 未知模态：%s\n", m); return; }
        if (!gx_add((GxMod)mi, f, c)) { printf("[gxmodal] 拒绝（满/空）\n"); return; }
        printf("[gxmodal] added %s %s => %s\n", m, f, c); return;
    }
    if (strncmp(arg, "verify ", 7) == 0) {
        const char *c = arg + 7;
        if (gx_conflict(c)) { printf("[gxmodal] verify=0 reason=conflict concept=%s\n", c); return; }
        if (gx_modalities(c) >= 2) { printf("[gxmodal] verify=1 modalities=%d concept=%s\n", gx_modalities(c), c); return; }
        printf("[gxmodal] verify=0 reason=one_modality modalities=%d concept=%s\n", gx_modalities(c), c);
        return;
    }
    if (strcmp(arg, "list") == 0) {
        for (int i = 0; i < g_gx.n; ++i)
            printf("[gxmodal] %s %s => %s\n", gx_mod_name(g_gx.f[i].mod), g_gx.f[i].form, g_gx.f[i].concept);
        printf("[gxmodal] forms=%d\n", g_gx.n); return;
    }
    if (strncmp(arg, "evidence ", 9) == 0) {
        const char *c = arg + 9;
        printf("[gxmodal] concept=%s modalities=%d conflict=%d confidence=%.2f\n",
               c, gx_modalities(c), gx_conflict(c), gx_confidence(c));
        return;
    }
    if (strcmp(arg, "stats") == 0) { printf("[gxmodal] forms=%d\n", g_gx.n); return; }
    if (strncmp(arg, "del ", 4) == 0) {
        int mi = gx_mod_from(arg + 4);
        if (mi < 0) { printf("[gxmodal] 未知模态\n"); return; }
        int w = 0;
        for (int i = 0; i < g_gx.n; ++i) {
            if (g_gx.f[i].mod == (GxMod)mi) continue;
            g_gx.f[w++] = g_gx.f[i];
        }
        g_gx.n = w;
        printf("[gxmodal] del=%s forms=%d\n", gx_mod_name((GxMod)mi), w); return;
    }
    printf("[gxmodal] 未知子命令\n");
}

#endif
