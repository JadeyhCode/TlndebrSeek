/* gmigrate.h — v0.10 图迁移：旧 Token/AssocEntry 图 → 统一类型视图的盘点/校验
 *
 * 先做**只读**盘点：不复制节点、不删除旧边；确认每个知识边都能映射到
 * (Term, RelId, Term) 并且两端有名字。后续 apply 才考虑写迁移标记。
 * `::gmigrate scan|verify`；`AIP_NOGMIGRATE=1` 消融。
 */
#ifndef AIP_GMIGRATE_H
#define AIP_GMIGRATE_H

#include <stdio.h>
#include <string.h>
#include <stdlib.h>

typedef struct {
    size_t nodes, edges, knowledge, dyn_edges, concept_rows, construct_rows;
    size_t unmapped, bad_target;
} GmigrateStats;

static inline int gmigrate_enabled(void) {
    const char *e = getenv("AIP_NOGMIGRATE");
    return !(e && *e && strcmp(e, "0") != 0);
}

static inline GmigrateStats gmigrate_scan(TokenPool *p) {
    GmigrateStats s; memset(&s, 0, sizeof s);
    if (!p) return s;
    s.nodes = p->count;
    s.concept_rows = gcore_concept_count(p);
    s.construct_rows = construct_count(p);
    for (size_t i = 0; i < p->count; ++i) {
        Token *t = p->tokens[i];
        if (!t) continue;
        for (size_t j = 0; j < t->count; ++j) {
            const AssocEntry *e = &token_assocs_ro(t)[j];
            s.edges++;
            if (!edge_is_knowledge(e)) continue;
            s.knowledge++;
            if (e->dyn) s.dyn_edges++;
            if (!e->main || !e->main->name || !t->name) s.bad_target++;
            else {
                int mapped = 0;
                if (e->dyn) mapped = 1;
                else for (RelId r = 1; r <= REL_CORE_MAX; ++r)
                    if (rel_edge_is(e, r, NULL)) { mapped = 1; break; }
                if (!mapped) s.unmapped++;
            }
        }
    }
    return s;
}

static inline void gmigrate_cmd(TokenPool *p, const char *arg) {
    if (!gmigrate_enabled()) { printf("[gmigrate] 关（AIP_NOGMIGRATE=1）\n"); return; }
    if (!arg || strcmp(arg, "scan") == 0) {
        GmigrateStats s = gmigrate_scan(p);
        printf("[gmigrate] scan nodes=%zu edges=%zu knowledge=%zu dyn=%zu concept=%zu construct=%zu unmapped=%zu bad_target=%zu\n",
               s.nodes, s.edges, s.knowledge, s.dyn_edges, s.concept_rows, s.construct_rows,
               s.unmapped, s.bad_target);
        return;
    }
    if (strcmp(arg, "verify") == 0) {
        GmigrateStats s = gmigrate_scan(p);
        int ok = (s.unmapped == 0 && s.bad_target == 0);
        printf("[gmigrate] verify=%d knowledge=%zu unmapped=%zu bad_target=%zu\n",
               ok, s.knowledge, s.unmapped, s.bad_target);
        return;
    }
    if (strcmp(arg, "stats") == 0) {
        GmigrateStats s = gmigrate_scan(p);
        printf("[gmigrate] nodes=%zu edges=%zu knowledge=%zu\n", s.nodes, s.edges, s.knowledge);
        return;
    }
    printf("[gmigrate] 用法：scan|verify|stats\n");
}

#endif
