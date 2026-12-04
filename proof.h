/* proof.h — v0.10a 第四刀：证明/反驳/unknown（只读，不改旧行为）
 *
 * 只做“证明对象”的最小表示与确定性哈希：
 *   ::gproof make <目标> = <步1> ; <步2> ; ...
 *   ::gproof refute <目标> = <理由>
 *   ::gproof unknown <理由>
 * 不接入旧推理器；接入留给 search/irmodal。
 * `AIP_NOPROOF=1` 消融。
 */
#ifndef AIP_PROOF_H
#define AIP_PROOF_H

#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

#define PROOF_MAX_STEPS 8
#define PROOF_TEXT_MAX  256

typedef enum { GPROOF_PROVED = 0, GPROOF_REFUTED, GPROOF_UNKNOWN } GProofStatus;

typedef struct {
    GProofStatus status;
    int          nsteps;
    char         goal[PROOF_TEXT_MAX];
    char         reason[PROOF_TEXT_MAX];
    char         steps[PROOF_MAX_STEPS][PROOF_TEXT_MAX];
} GProof;

static inline int proof_enabled(void) {
    const char *e = getenv("AIP_NOPROOF");
    return !(e && *e && strcmp(e, "0") != 0);
}

static inline const char *proof_status_name(GProofStatus s) {
    switch (s) {
    case GPROOF_PROVED: return "proved";
    case GPROOF_REFUTED: return "refuted";
    case GPROOF_UNKNOWN: return "unknown";
    default: return "?";
    }
}

static inline void proof_copy(char *dst, size_t cap, const char *src) {
    if (!dst || cap == 0) return;
    if (!src) { dst[0] = 0; return; }
    size_t n = strlen(src);
    if (n >= cap) n = cap - 1;
    memcpy(dst, src, n); dst[n] = 0;
}

/* 确定性 FNV-1a：目标 + 每步（顺序敏感）。 */
static inline uint64_t proof_hash(const GProof *p) {
    uint64_t h = 1469598103934665603ULL;
    if (!p) return h;
    const unsigned char *s = (const unsigned char *)p->goal;
    while (*s) { h ^= *s++; h *= 1099511628211ULL; }
    for (int i = 0; i < p->nsteps; ++i) {
        h ^= 0xFF; h *= 1099511628211ULL;
        s = (const unsigned char *)p->steps[i];
        while (*s) { h ^= *s++; h *= 1099511628211ULL; }
    }
    return h;
}

static inline int proof_add_step(GProof *p, const char *step) {
    if (!p || !step || !*step || p->nsteps >= PROOF_MAX_STEPS) return 0;
    proof_copy(p->steps[p->nsteps], PROOF_TEXT_MAX, step);
    p->nsteps++;
    return 1;
}

/* 把 `a ; b ; c` 拆步（去掉每步首尾空格）。 */
static inline int proof_parse_steps(GProof *p, const char *text) {
    if (!p || !text) return 0;
    const char *s = text;
    while (*s && p->nsteps < PROOF_MAX_STEPS) {
        while (*s == ' ' || *s == '\t' || *s == ';') s++;
        if (!*s) break;
        const char *e = strchr(s, ';');
        size_t n = e ? (size_t)(e - s) : strlen(s);
        while (n > 0 && (s[n-1] == ' ' || s[n-1] == '\t')) n--;
        if (n == 0) { s = e ? e + 1 : s + strlen(s); continue; }
        char buf[PROOF_TEXT_MAX];
        if (n >= sizeof buf) n = sizeof buf - 1;
        memcpy(buf, s, n); buf[n] = 0;
        proof_add_step(p, buf);
        s = e ? e + 1 : s + strlen(s);
    }
    return p->nsteps;
}

static inline void proof_print(const GProof *p) {
    if (!p) return;
    printf("[gproof] status=%s steps=%d goal=%s hash=%016llx",
           proof_status_name(p->status), p->nsteps, p->goal,
           (unsigned long long)proof_hash(p));
    if (p->status != GPROOF_PROVED && p->reason[0]) printf(" reason=%s", p->reason);
    printf("\n");
    for (int i = 0; i < p->nsteps; ++i) printf("[gproof] step %d: %s\n", i + 1, p->steps[i]);
}

static inline void proof_cmd(const char *arg) {
    if (!proof_enabled()) { printf("[gproof] 关（AIP_NOPROOF=1）\n"); return; }
    if (!arg || !*arg) {
        printf("[gproof] 用法：::gproof make <目标> = <步1> ; <步2> | refute <目标> = <理由> | unknown <理由>\n");
        return;
    }
    GProof p; memset(&p, 0, sizeof p);
    if (strncmp(arg, "make ", 5) == 0) {
        const char *eq = strchr(arg + 5, '=');
        if (!eq) { printf("[gproof] 缺 `= <步...>`\n"); return; }
        char goal[PROOF_TEXT_MAX]; size_t n = (size_t)(eq - (arg + 5));
        while (n > 0 && (arg[5 + n - 1] == ' ')) n--;
        if (n >= sizeof goal) n = sizeof goal - 1;
        memcpy(goal, arg + 5, n); goal[n] = 0;
        proof_copy(p.goal, sizeof p.goal, goal);
        proof_parse_steps(&p, eq + 1);
        if (p.nsteps <= 0) { p.status = GPROOF_UNKNOWN; proof_copy(p.reason, sizeof p.reason, "没有证明步"); }
        else p.status = GPROOF_PROVED;
        proof_print(&p);
        return;
    }
    if (strncmp(arg, "refute ", 7) == 0) {
        const char *eq = strchr(arg + 7, '=');
        if (!eq) { printf("[gproof] 缺 `= <理由>`\n"); return; }
        size_t n = (size_t)(eq - (arg + 7));
        while (n > 0 && arg[7 + n - 1] == ' ') n--;
        if (n >= sizeof p.goal) n = sizeof p.goal - 1;
        memcpy(p.goal, arg + 7, n); p.goal[n] = 0;
        const char *r = eq + 1; while (*r == ' ') r++;
        proof_copy(p.reason, sizeof p.reason, r);
        p.status = GPROOF_REFUTED;
        proof_print(&p); return;
    }
    if (strncmp(arg, "unknown ", 8) == 0) {
        const char *r = arg + 8; while (*r == ' ') r++;
        proof_copy(p.reason, sizeof p.reason, r);
        p.status = GPROOF_UNKNOWN;
        proof_print(&p); return;
    }
    printf("[gproof] 用法：make/refute/unknown\n");
}

#endif
