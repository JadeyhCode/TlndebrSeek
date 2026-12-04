/* gcore.h — v0.10a 第一刀：通用骨架的统一类型层（只读，不改旧行为）
 *
 * 目标：v0.10 的推理机只认“节点/边/模式/行为/证据/证明”这些通用类型，
 * 领域知识全部作为数据。本刀只做**类型标签 + 只读计数 + 引用**，不迁移旧结构。
 *
 * 约束：
 *   - 不改任何旧头文件/模型格式/命令行为；
 *   - 只读派生，不写存档；
 *   - `AIP_NOGCORE=1` 消融时 `::gcore` 只报“关”，不扫描。
 */
#ifndef AIP_GCORE_H
#define AIP_GCORE_H

#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

typedef enum {
    GCORE_CONCEPT = 0,
    GCORE_RELATION,
    GCORE_TERM,
    GCORE_PATTERN,
    GCORE_BEHAVIOR,
    GCORE_CONTEXT,
    GCORE_EVIDENCE,
    GCORE_PROOF,
    GCORE_KIND_COUNT
} GcoreKind;

/* 统一引用：kind + 该 kind 命名空间里的 1 基 id。
 * 现在只用于 `::gcore ref` 与套件自测；旧结构 id 仍各用各的。 */
typedef struct {
    uint8_t  kind;
    uint32_t id;
} GcoreRef;

static inline int gcore_enabled(void) {
    const char *e = getenv("AIP_NOGCORE");
    return !(e && *e && strcmp(e, "0") != 0);
}

static inline const char *gcore_kind_name(GcoreKind k) {
    switch (k) {
    case GCORE_CONCEPT:  return "concept";
    case GCORE_RELATION: return "relation";
    case GCORE_TERM:     return "term";
    case GCORE_PATTERN:  return "pattern";
    case GCORE_BEHAVIOR: return "behavior";
    case GCORE_CONTEXT:  return "context";
    case GCORE_EVIDENCE: return "evidence";
    case GCORE_PROOF:    return "proof";
    default:             return "?";
    }
}

static inline int gcore_kind_from_name(const char *s) {
    if (!s) return -1;
    for (int k = 0; k < (int)GCORE_KIND_COUNT; ++k)
        if (strcmp(s, gcore_kind_name((GcoreKind)k)) == 0) return k;
    return -1;
}

static inline GcoreRef gcore_ref_make(GcoreKind k, uint32_t id) {
    GcoreRef r; r.kind = (uint8_t)k; r.id = id; return r;
}

static inline int gcore_ref_valid(GcoreRef r) {
    return r.kind < (uint8_t)GCORE_KIND_COUNT && r.id > 0;
}

static inline int gcore_ref_eq(GcoreRef a, GcoreRef b) {
    return a.kind == b.kind && a.id == b.id;
}

/* 只读计数：每种通用类型当前能映射到多少个已有对象。
 * 这不是迁移，只是给 v0.10a 一个可核对的“骨架视图”。 */
typedef struct {
    size_t concept, relation, term, pattern, behavior, context, evidence, proof;
} GcoreCounts;

static inline size_t gcore_concept_count(TokenPool *p) {
    if (!p || !p->concepts) return 0;
    return ((ConceptTable *)p->concepts)->n;
}
static inline size_t gcore_lexeme_count(TokenPool *p) {
    if (!p || !p->lexemes) return 0;
    return ((LexemeTable *)p->lexemes)->n;
}
static inline size_t gcore_sense_count(TokenPool *p) {
    if (!p || !p->senses) return 0;
    return ((SenseTable *)p->senses)->n;
}
static inline size_t gcore_utter_count(TokenPool *p) {
    if (!p || !p->utters) return 0;
    return ((UtteranceTable *)p->utters)->n;
}
static inline size_t gcore_form_count(TokenPool *p) {
    if (!p || !p->forms) return 0;
    return ((CharFormTable *)p->forms)->n;
}

static inline GcoreCounts gcore_scan(TokenPool *p) {
    GcoreCounts c; memset(&c, 0, sizeof c);
    c.concept  = gcore_concept_count(p);
    c.relation = rel_schema_count();
    c.term     = p ? p->count : 0;
    c.pattern  = construct_count(p);
    /* behavior/context/evidence/proof 还没有统一存储：如实报 0。 */
    return c;
}

static inline void gcore_cmd(TokenPool *p, const char *arg) {
    if (!gcore_enabled()) {
        printf("[gcore] 关（AIP_NOGCORE=1；不扫描）\n");
        return;
    }
    if (!arg || !*arg || strcmp(arg, "stats") == 0) {
        GcoreCounts c = gcore_scan(p);
        printf("[gcore] kinds=%d concept=%zu relation=%zu term=%zu pattern=%zu behavior=%zu context=%zu evidence=%zu proof=%zu\n",
               (int)GCORE_KIND_COUNT, c.concept, c.relation, c.term, c.pattern,
               c.behavior, c.context, c.evidence, c.proof);
        printf("[gcore] 只读派生：不迁移旧结构、不写存档；behavior/context/evidence/proof 尚无统一存储（如实报 0）\n");
        return;
    }
    if (strcmp(arg, "kinds") == 0) {
        printf("[gcore]");
        for (int k = 0; k < (int)GCORE_KIND_COUNT; ++k) printf(" %d=%s", k, gcore_kind_name((GcoreKind)k));
        printf("\n");
        return;
    }
    if (strncmp(arg, "ref ", 4) == 0) {
        char kind[32]; unsigned id = 0;
        if (sscanf(arg + 4, "%31s %u", kind, &id) != 2) {
            printf("[gcore] 用法：::gcore ref <kind> <id>\n");
            return;
        }
        int k = gcore_kind_from_name(kind);
        if (k < 0) { printf("[gcore] 未知 kind：%s\n", kind); return; }
        GcoreRef r = gcore_ref_make((GcoreKind)k, id);
        printf("[gcore] ref %s#%u valid=%d\n", gcore_kind_name((GcoreKind)k), id, gcore_ref_valid(r));
        return;
    }
    printf("[gcore] 用法：::gcore stats|kinds|ref <kind> <id>\n");
}

#endif
