/* concept.h — v0.09c 脚手架：**概念层与词形层分离**（第一刀，只读派生）
 *
 * 目标（c 线后续轮次逐步落地）：
 *   · `ConceptId` 与 `LexemeId` 分开；关系/ schema 只在**边界**查名，核内不比字符串；
 *   · 证据树引用 ID，而不是 `Token*`；
 *   · 旧档按“词节点 → concept + lexeme”迁移，不重训。
 *
 * 本轮（§8.1）只做**最小、可回退**的一层：
 *   · 给每个 `Token` 一个概念 id 与词形 id（惰性、只进内存、不写存档）；
 *   · 一个概念先按**精确名字**分配（同义词合并留给后续轮次）；
 *   · `::concept` 只读查看。语义路径**完全不变**。
 *
 * 为什么先做这个：Form/concept 一旦混在核内，use–mention 与字符级都会返工；
 * 先把“概念身份”独立出来，后面 d（语言对象）、e（字符）才有落点。
 */
#ifndef CONCEPT_H
#define CONCEPT_H

#include "adapter.h"
#include "token.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef uint32_t ConceptId;
typedef uint32_t LexemeId;

typedef struct {
    char     *name;      /* 概念名（首轮 = 精确词形名） */
    ConceptId id;        /* 从 1 开始；0 = 未分配 */
} ConceptRow;

typedef struct ConceptTable {
    ConceptRow *rows;
    size_t      n, cap;
    ConceptId   next_id;
} ConceptTable;

static inline ConceptTable *concept_table(TokenPool *p) {
    if (!p) return NULL;
    if (!p->concepts) {
        ConceptTable *ct = (ConceptTable *)calloc(1, sizeof *ct);
        if (!ct) return NULL;
        p->concepts = ct;
    }
    return (ConceptTable *)p->concepts;
}

static inline ConceptId concept_find_name(const ConceptTable *ct, const char *name) {
    if (!ct || !name) return 0;
    for (size_t i = 0; i < ct->n; ++i)
        if (ct->rows[i].name && strcmp(ct->rows[i].name, name) == 0)
            return ct->rows[i].id;
    return 0;
}

static inline ConceptId concept_add_name(ConceptTable *ct, const char *name) {
    if (!ct || !name || !name[0]) return 0;
    if (ct->n == ct->cap) {
        size_t ncap = ct->cap ? ct->cap * 2 : 64;
        ConceptRow *nr = (ConceptRow *)realloc(ct->rows, ncap * sizeof *nr);
        if (!nr) return 0;
        ct->rows = nr;
        ct->cap = ncap;
    }
    char *dup = (char *)malloc(strlen(name) + 1);
    if (!dup) return 0;
    memcpy(dup, name, strlen(name) + 1);
    if (ct->next_id == 0) ct->next_id = 1;
    ct->rows[ct->n].name = dup;
    ct->rows[ct->n].id = ct->next_id;
    ct->n++;
    return ct->next_id++;
}

/* 分配（幂等）：概念按名字，词形 = token id + 1（首轮词形身份就是符号节点） */
static inline void concept_assign(Token *t) {
    if (!t || !t->owner || !t->name) return;
    if (t->concept_id) return;
    ConceptTable *ct = concept_table(t->owner);
    if (!ct) return;
    ConceptId cid = concept_find_name(ct, t->name);
    if (!cid) cid = concept_add_name(ct, t->name);
    t->concept_id = cid;
    t->lexeme_id = t->id + 1;
}

static inline ConceptId concept_of_token(Token *t) {
    concept_assign(t);
    return t ? t->concept_id : 0;
}

static inline LexemeId lexeme_of_token(Token *t) {
    concept_assign(t);
    return t ? t->lexeme_id : 0;
}

static inline const char *concept_name(const TokenPool *p, ConceptId cid) {
    const ConceptTable *ct = p ? (const ConceptTable *)p->concepts : NULL;
    if (!ct || !cid) return NULL;
    for (size_t i = 0; i < ct->n; ++i)
        if (ct->rows[i].id == cid) return ct->rows[i].name;
    return NULL;
}

/* 全表扫描：保证 id 分配按 token 顺序确定（存读后同名同 id，可复核） */
static inline void concept_scan_all(TokenPool *p) {
    if (!p) return;
    for (size_t i = 0; i < p->count; ++i)
        concept_assign(p->tokens[i]);
}

/* §8.2 **名字查表的边界口**：概念层只在这里碰字符串。
 * 同义/词缀归一属于适配器（`adapter_syn=0` 可回退）；核内语义路径不调这个口子。
 * 返回归一后的 Token（不存在则 NULL），canon 缓冲写归一结果，changed 报是否改过。 */
static inline Token *concept_boundary_word(TokenPool *p, const char *name,
                                           char *canon, size_t cap, int *changed_out) {
    if (changed_out) *changed_out = 0;
    if (!p || !name || !name[0] || !canon || cap == 0) return NULL;
    int changed = 0;
    if (aip_policy_int("adapter_syn", 1))
        changed = aip_apply_syn(NULL, name, canon, cap);
    else
        snprintf(canon, cap, "%s", name);
    if (changed_out) *changed_out = changed;
    return pool_find(p, canon);
}

/* 只读命令：::concept / ::concept stats / ::concept <词> */
static inline void concept_cmd(TokenPool *p, const char *arg) {
    if (!p) return;
    if (getenv("AIP_NOCONCEPT") && getenv("AIP_NOCONCEPT")[0]) {
        printf("[概念] 关（AIP_NOCONCEPT=1；语义路径本来就不读概念 id，答案不受影响）\n");
        return;
    }
    concept_scan_all(p);
    ConceptTable *ct = concept_table(p);
    if (!ct) { printf("[概念] 表分配失败\n"); return; }
    if (!arg || !arg[0] || strcmp(arg, "stats") == 0) {
        printf("[概念] 概念 %zu / 词形 %zu（概念按精确名字；同义词合并留给 c 线后续轮次）\n",
               ct->n, p->count);
        printf("        id 只进内存、不写存档；语义/关系路径完全不变\n");
        return;
    }
    char canon[128];
    int changed = 0;
    Token *t = concept_boundary_word(p, arg, canon, sizeof canon, &changed);
    if (!t) { printf("[概念] 图里没有「%s」\n", arg); return; }
    concept_assign(t);
    if (changed && strcmp(arg, t->name) != 0)
        printf("[概念] %s ⇒ 概念 #%u · 词形 #%u（适配器归一到 %s）\n",
               arg, t->concept_id, t->lexeme_id, t->name);
    else
        printf("[概念] %s ⇒ 概念 #%u · 词形 #%u\n", t->name, t->concept_id, t->lexeme_id);
}

#endif /* CONCEPT_H */
