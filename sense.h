/* sense.h — v0.09d 第二刀：**Sense 显式记录**（只读派生）
 *
 * 首版：一个概念一个默认 Sense（label = 概念名，id = 概念根 id）。
 * 多义/歧义拆分留给后续轮次；Utterance 与 realizes/denotes 边还没做。
 * 不写存档、不改 MODEL_VERSION；`AIP_NOSENSE=1` 消融。
 */
#ifndef SENSE_H
#define SENSE_H

#include "concept.h"

typedef struct {
    ConceptId concept;
    uint32_t  sense_id;
    char      label[64];
} SenseRow;

typedef struct SenseTable {
    SenseRow *rows;
    size_t    n, cap;
} SenseTable;

static inline SenseTable *sense_table(TokenPool *p) {
    if (!p) return NULL;
    if (!p->senses) {
        SenseTable *st = (SenseTable *)calloc(1, sizeof *st);
        if (!st) return NULL;
        p->senses = st;
    }
    return (SenseTable *)p->senses;
}

static inline SenseRow *sense_ensure(TokenPool *p, ConceptId cid) {
    if (!p || !cid) return NULL;
    SenseTable *st = sense_table(p);
    if (!st) return NULL;
    ConceptTable *ct = p->concepts ? (ConceptTable *)p->concepts : NULL;
    ConceptId root = ct ? concept_root(ct, cid) : cid;
    for (size_t i = 0; i < st->n; ++i)
        if (st->rows[i].sense_id == root) return &st->rows[i];
    if (st->n == st->cap) {
        size_t ncap = st->cap ? st->cap * 2 : 64;
        SenseRow *nr = (SenseRow *)realloc(st->rows, ncap * sizeof *nr);
        if (!nr) return NULL;
        st->rows = nr;
        st->cap = ncap;
    }
    SenseRow *r = &st->rows[st->n++];
    r->concept = root;
    r->sense_id = root;
    const char *nm = ct ? concept_name(p, root) : NULL;
    snprintf(r->label, sizeof r->label, "%s", nm ? nm : "?");
    return r;
}

static inline void sense_sync(TokenPool *p) {
    if (!p) return;
    concept_scan_all(p);
    for (size_t i = 0; i < p->count; ++i) {
        Token *t = p->tokens[i];
        if (t && t->concept_id) sense_ensure(p, t->concept_id);
    }
}

static inline int sense_enabled(void) {
    const char *off = getenv("AIP_NOSENSE");
    return !(off && off[0]);
}

static inline void sense_cmd(TokenPool *p, const char *arg) {
    if (!p) return;
    if (!sense_enabled()) {
        printf("[义项] 关（AIP_NOSENSE=1；语义路径本来就不读 sense）\n");
        return;
    }
    sense_sync(p);
    SenseTable *st = sense_table(p);
    if (!st) { printf("[义项] 表分配失败\n"); return; }
    if (!arg || !arg[0] || strcmp(arg, "stats") == 0) {
        printf("[义项] Sense %zu（首版一概念一 sense；多义拆分留给后续）\n", st->n);
        return;
    }
    char canon[128];
    int changed = 0;
    Token *t = concept_boundary_word(p, arg, canon, sizeof canon, &changed);
    if (!t) { printf("[义项] 图里没有「%s」\n", arg); return; }
    ConceptId cid = concept_of_token(t);
    SenseRow *r = sense_ensure(p, cid);
    if (!r) { printf("[义项] 表分配失败\n"); return; }
    printf("[义项] %s ⇒ Sense #%u · 概念 #%u · 标签=%s\n",
           arg, r->sense_id, r->concept, r->label);
}

#endif /* SENSE_H */
