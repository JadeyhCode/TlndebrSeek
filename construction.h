/* construction.h — v0.09f 第一刀：**构式（Construction）只读表示 + 显式定义**
 *
 * 首版只给构式一个显式落点：
 *   `[构式:<名>]` 普通标记，槽位 `[槽:<变量>]` 用普通边连到构式节点；
 *   `::construct define <名> <槽...>` 定义；`::construct stats/<名>` 查看；
 *   不自动归纳、不做模式匹配/变量替换/合一；这些留给 f 后续轮次。
 * 标记随图存盘；`AIP_NOCONSTRUCT=1` 消融；不改语义路径。
 */
#ifndef CONSTRUCTION_H
#define CONSTRUCTION_H

#include "token.h"
#include <time.h>
#include <sys/stat.h>

static inline int construct_enabled(void) {
    const char *off = getenv("AIP_NOCONSTRUCT");
    return !(off && off[0]);
}

static inline size_t construct_count(TokenPool *p) {
    size_t n = 0;
    if (!p) return 0;
    for (size_t i = 0; i < p->count; ++i) {
        Token *t = p->tokens[i];
        if (t && t->name && strncmp(t->name, "[构式:", 8) == 0) n++;
    }
    return n;
}

/* §11.4 嵌套深度：槽名若本身是已定义构式，算一层嵌套；循环/超限在 define 前拒绝。 */
static inline int construct_depth_of(TokenPool *p, const char *name, char seen[][64], int nseen) {
    if (!p || !name || !*name) return 0;
    for (int i = 0; i < nseen; ++i) if (!strcmp(seen[i], name)) return -1;
    char nm[128];
    snprintf(nm, sizeof nm, "[构式:%.80s]", name);
    Token *cn = pool_find(p, nm);
    if (!cn) return 0;
    if (nseen < 32) snprintf(seen[nseen], 64, "%.63s", name);
    int maxsub = 0;
    for (size_t i = 0; i < cn->count; ++i) {
        const AssocEntry *e = &token_assocs_ro(cn)[i];
        if (!e->main || !e->main->name || strncmp(e->main->name, "[槽:", 5) != 0) continue;
        const char *b = e->main->name + 5;
        size_t bl = strlen(b);
        if (bl && b[bl - 1] == ']') bl--;
        char sub[64];
        snprintf(sub, sizeof sub, "%.*s", (int)bl, b);
        int d = construct_depth_of(p, sub, seen, nseen + 1);
        if (d < 0) return -1;
        if (d > maxsub) maxsub = d;
    }
    return maxsub + 1;
}

static inline void construct_define(TokenPool *p, const char *name, char slots[][64], int ns) {
    if (!p || !name || !*name || ns <= 0 || !construct_enabled()) return;
    long dmax = aip_policy_int("construct_max_depth", 2);
    char seen[32][64]; int nseen = 0;
    int maxsub = 0;
    for (int i = 0; i < ns; ++i) {
        if (!strcmp(slots[i], name)) {
            printf("[构式] 拒绝定义 %s：槽「%s」指向自身（循环，降级：不产生构式）\n", name, slots[i]);
            return;
        }
        int d = construct_depth_of(p, slots[i], seen, nseen);
        if (d < 0) {
            printf("[构式] 拒绝定义 %s：槽「%s」形成循环嵌套（降级：不产生构式）\n", name, slots[i]);
            return;
        }
        if (d > maxsub) maxsub = d;
    }
    int depth = maxsub + 1;
    if (dmax > 0 && depth > dmax) {
        printf("[构式] 拒绝定义 %s：嵌套深度 %d 超过 construct_max_depth=%ld（降级：不产生构式）\n",
               name, depth, dmax);
        return;
    }
    char nm[128];
    snprintf(nm, sizeof nm, "[构式:%.80s]", name);
    Token *cn = pool_token_intern(p, nm);
    if (!cn) return;
    cn->birth_tick = 0; cn->last_touch_tick = 0; cn->next_seq = 0;
    for (int i = 0; i < ns; ++i) {
        if (!slots[i][0]) continue;
        char sm[96];
        snprintf(sm, sizeof sm, "[槽:%.40s]", slots[i]);
        Token *sn = pool_token_intern(p, sm);
        if (!sn) continue;
        sn->birth_tick = 0; sn->last_touch_tick = 0;
        int dup = 0;
        for (size_t j = 0; j < cn->count; ++j)
            if (token_assocs_ro(cn)[j].main == sn) dup = 1;
        if (!dup && token_add_assoc_ex(cn, sn, NULL) == 0) {
            AssocEntry *e = &token_assocs(cn)[cn->count - 1];
            e->role = ASSOC_ROLE_NONE; e->hits = 1;
            e->birth_tick = 0; e->last_touch_tick = 0; e->n_tset = 0;
        }
    }
    printf("[构式] 定义 %s，槽位 %d 个（嵌套深度 %d）\n", nm, ns, depth);
}

/* §11.2 只读模式匹配：槽位按定义顺序对词；长度不符/词不在图里就明确降级，不猜。 */
static inline void construct_match(TokenPool *p, const char *name, char words[][64], int nw) {
    if (!p || !name || !*name) return;
    char nm[128];
    snprintf(nm, sizeof nm, "[构式:%.80s]", name);
    Token *cn = pool_find(p, nm);
    if (!cn) { printf("[构式] 匹配失败：没有「%s」\n", name); return; }
    char slots[32][64];
    int ns = 0;
    for (size_t i = 0; i < cn->count && ns < 32; ++i) {
        const AssocEntry *e = &token_assocs_ro(cn)[i];
        if (!e->main || !e->main->name || strncmp(e->main->name, "[槽:", 5) != 0) continue;
        const char *b = e->main->name + 5;
        size_t bl = strlen(b);
        if (bl && b[bl - 1] == ']') bl--;
        snprintf(slots[ns++], sizeof slots[ns], "%.*s", (int)bl, b);
    }
    if (nw != ns) {
        printf("[构式] 匹配失败：%s 需要 %d 个槽，输入 %d 个词（降级：不猜）\n",
               name, ns, nw);
        return;
    }
    printf("[构式] 匹配 %s：", name);
    for (int i = 0; i < ns; ++i) {
        char canon[128]; int changed = 0;
        Token *w = concept_boundary_word(p, words[i], canon, sizeof canon, &changed);
        if (!w) {
            printf("\n[构式] 匹配失败：槽「%s」的词「%s」不在图里（降级：不猜）\n",
                   slots[i], words[i]);
            return;
        }
        printf("%s%s=%s(概念#%u)", i ? " " : "", slots[i], w->name, concept_of_token(w));
    }
    printf("\n");
}

/* §11.3 变量替换 / 合一产物（只读）：每个槽变量绑定到词形+概念 id；失败不产物。 */
static inline void construct_unify(TokenPool *p, const char *name, char words[][64], int nw) {
    if (!p || !name || !*name) return;
    char nm[128];
    snprintf(nm, sizeof nm, "[构式:%.80s]", name);
    Token *cn = pool_find(p, nm);
    if (!cn) { printf("[构式] 合一失败：没有「%s」，未产出结果\n", name); return; }
    char slots[32][64];
    int ns = 0;
    for (size_t i = 0; i < cn->count && ns < 32; ++i) {
        const AssocEntry *e = &token_assocs_ro(cn)[i];
        if (!e->main || !e->main->name || strncmp(e->main->name, "[槽:", 5) != 0) continue;
        const char *b = e->main->name + 5;
        size_t bl = strlen(b);
        if (bl && b[bl - 1] == ']') bl--;
        snprintf(slots[ns++], sizeof slots[ns], "%.*s", (int)bl, b);
    }
    if (nw != ns) {
        printf("[构式] 合一失败：%s 需要 %d 个槽，输入 %d 个词（未产出结果）\n", name, ns, nw);
        return;
    }
    Token *wt[32];
    for (int i = 0; i < ns; ++i) {
        char canon[128]; int changed = 0;
        wt[i] = concept_boundary_word(p, words[i], canon, sizeof canon, &changed);
        if (!wt[i]) {
            printf("[构式] 合一失败：槽「%s」的词「%s」不在图里（未产出结果）\n",
                   slots[i], words[i]);
            return;
        }
    }
    printf("[构式] 合一 %s：\n", name);
    for (int i = 0; i < ns; ++i)
        printf("  %s => %s (概念#%u, 词形#%u)\n", slots[i], wt[i]->name,
               concept_of_token(wt[i]), wt[i]->lexeme_id);
    printf("  合一完成：%d/%d 变量已绑定（只读产物，不写图）\n", ns, ns);
}

/* §11.5 子图替换的只读模拟：把槽变量绑定成词形节点，描述替换后的子图；
 * 只输出节点/边，不写图。失败不产物。 */
static inline void construct_subgraph(TokenPool *p, const char *name, char words[][64], int nw) {
    if (!p || !name || !*name) return;
    char nm[128];
    snprintf(nm, sizeof nm, "[构式:%.80s]", name);
    Token *cn = pool_find(p, nm);
    if (!cn) { printf("[子图] 失败：没有「%s」，未产出子图\n", name); return; }
    char slots[32][64];
    int ns = 0;
    for (size_t i = 0; i < cn->count && ns < 32; ++i) {
        const AssocEntry *e = &token_assocs_ro(cn)[i];
        if (!e->main || !e->main->name || strncmp(e->main->name, "[槽:", 5) != 0) continue;
        const char *b = e->main->name + 5;
        size_t bl = strlen(b);
        if (bl && b[bl - 1] == ']') bl--;
        snprintf(slots[ns++], sizeof slots[ns], "%.*s", (int)bl, b);
    }
    if (nw != ns) {
        printf("[子图] 失败：%s 需要 %d 个槽，输入 %d 个词（未产出子图）\n", name, ns, nw);
        return;
    }
    Token *wt[32];
    for (int i = 0; i < ns; ++i) {
        char canon[128]; int changed = 0;
        wt[i] = concept_boundary_word(p, words[i], canon, sizeof canon, &changed);
        if (!wt[i]) {
            printf("[子图] 失败：槽「%s」的词「%s」不在图里（未产出子图）\n", slots[i], words[i]);
            return;
        }
    }
    printf("[子图] %s：槽=%d 节点=%d 边=%d（只读模拟，不写图）\n", name, ns, ns + 1, ns);
    printf("  节点：%s", nm);
    for (int i = 0; i < ns; ++i)
        printf(" · %s=%s(概念#%u, 词形#%u)", slots[i], wt[i]->name,
               concept_of_token(wt[i]), wt[i]->lexeme_id);
    printf("\n");
    for (int i = 0; i < ns; ++i)
        printf("  边%d：%s -[%s]-> %s(概念#%u)\n", i + 1, nm, slots[i], wt[i]->name,
               concept_of_token(wt[i]));
}

/* §11.6 语料自动提构式（只读候选）：按关系边统计“槽位模式”频次。
 * 候选不写图、不定义构式；阈值 construct_induce_min，默认 2。 */
typedef struct { RelId id; uint32_t n; char name[64]; char ex[160]; } IndCand;

static int ind_cmp(const void *a, const void *b) {
    const IndCand *x = (const IndCand *)a, *y = (const IndCand *)b;
    if (x->n != y->n) return x->n > y->n ? -1 : 1;
    return strcmp(x->name, y->name);
}

static inline void construct_induce(AI *ai, int want) {
    if (!ai || !ai->pool) return;
    if (!construct_enabled()) { printf("[构式] 关（AIP_NOCONSTRUCT=1；不提候选）\n"); return; }
    TokenPool *p = ai->pool;
    IndCand c[128]; size_t nc = 0;
    memset(c, 0, sizeof c);
    for (size_t i = 0; i < p->count; ++i) {
        Token *a = p->tokens[i];
        if (!a) continue;
        for (size_t j = 0; j < a->count; ++j) {
            const AssocEntry *e = &token_assocs_ro(a)[j];
            if (!e->main) continue;
            RelId ids[16]; int ni = 0;
            if (e->rel) for (int b = 0; b < 9; ++b) if (e->rel & (1u << b)) ids[ni++] = (RelId)(b + 1);
            if (e->dyn) ids[ni++] = (RelId)e->dyn;
            for (int k = 0; k < ni; ++k) {
                const char *nm = NULL;
                const RelDef *rd = rel_by_id(ids[k]);
                if (rd) nm = rd->name;
                else nm = rel_dyn_name(ai, ids[k]);
                if (!nm) continue;
                size_t q = 0;
                for (; q < nc; ++q) if (!strcmp(c[q].name, nm)) break;
                if (q == nc && nc < 128) {
                    c[nc].id = ids[k];
                    snprintf(c[nc].name, sizeof c[nc].name, "%.60s", nm);
                    snprintf(c[nc].ex, sizeof c[nc].ex, "%.40s -[%.40s]-> %.40s",
                             a->name ? a->name : "?", nm, e->main->name ? e->main->name : "?");
                    nc++;
                }
                if (q < nc) c[q].n++;
            }
        }
    }
    long minf = aip_policy_int("construct_induce_min", 2);
    size_t out = 0;
    qsort(c, nc, sizeof c[0], ind_cmp);
    if (want <= 0) want = 8;
    printf("[构式] 自动提候选（只读，不写图；阈值 construct_induce_min=%ld）：\n", minf);
    for (size_t i = 0; i < nc && out < (size_t)want; ++i) {
        if ((long)c[i].n < minf) continue;
        out++;
        printf("  候选%zu：%s 频次=%u 例：%s\n", out, c[i].name, c[i].n, c[i].ex);
    }
    if (!out) printf("  （没有达到阈值的候选）\n");
    printf("  共 %zu 条候选；转正式构式留给后续轮次\n", out);
}

/* §11.7 候选转正式构式：显式 adopt，带频次证据 + `_t/construct.tsv`，幂等。 */
static inline uint32_t construct_rel_freq(AI *ai, const char *rel, char *ex, size_t excap) {
    if (!ai || !ai->pool || !rel || !*rel) return 0;
    TokenPool *p = ai->pool;
    uint32_t n = 0;
    for (size_t i = 0; i < p->count; ++i) {
        Token *a = p->tokens[i];
        if (!a) continue;
        for (size_t j = 0; j < a->count; ++j) {
            const AssocEntry *e = &token_assocs_ro(a)[j];
            if (!e->main) continue;
            int hit = 0;
            if (e->rel) for (int b = 0; b < 9; ++b) {
                if (!(e->rel & (1u << b))) continue;
                const RelDef *rd = rel_by_id((RelId)(b + 1));
                if (rd && !strcmp(rd->name, rel)) hit = 1;
            }
            if (e->dyn) {
                const char *dn = rel_dyn_name(ai, (RelId)e->dyn);
                if (dn && !strcmp(dn, rel)) hit = 1;
            }
            if (!hit) continue;
            if (n == 0 && ex && excap)
                snprintf(ex, excap, "%.40s -[%.40s]-> %.40s", a->name ? a->name : "?",
                         rel, e->main->name ? e->main->name : "?");
            n++;
        }
    }
    return n;
}

static inline void construct_adopt(AI *ai, const char *rel) {
    if (!ai || !ai->pool || !rel || !*rel) return;
    if (!construct_enabled()) { printf("[构式] 关（AIP_NOCONSTRUCT=1；不 adopt）\n"); return; }
    const char *off = getenv("AIP_NOADOPT");
    if (off && off[0]) { printf("[构式] adopt 关（AIP_NOADOPT=1）\n"); return; }
    char nm[128];
    snprintf(nm, sizeof nm, "[构式:%.80s]", rel);
    if (pool_find(ai->pool, nm)) {
        printf("[构式] %s 已是正式构式（adopt 幂等）\n", rel);
        return;
    }
    long minf = aip_policy_int("construct_induce_min", 2);
    char ex[160] = {0};
    uint32_t freq = construct_rel_freq(ai, rel, ex, sizeof ex);
    if ((long)freq < minf || freq == 0) {
        printf("[构式] adopt 失败：%s 频次=%u 低于阈值 %ld（不写图）\n", rel, freq, minf);
        return;
    }
    char slots[2][64];
    snprintf(slots[0], sizeof slots[0], "主语");
    snprintf(slots[1], sizeof slots[1], "宾语");
    construct_define(ai->pool, rel, slots, 2);
    Token *cn = pool_find(ai->pool, nm);
    if (!cn) return;
    char ev[180];
    snprintf(ev, sizeof ev, "[证据:构式:%.60s:%u]", rel, freq);
    Token *en = pool_token_intern(ai->pool, ev);
    if (en) {
        en->birth_tick = 0; en->last_touch_tick = 0;
        if (token_add_assoc_ex(cn, en, NULL) == 0) {
            AssocEntry *e = &token_assocs(cn)[cn->count - 1];
            e->role = ASSOC_ROLE_NONE; e->hits = 1;
            e->birth_tick = 0; e->last_touch_tick = 0; e->n_tset = 0;
        }
    }
    mkdir("_t", 0755);
    FILE *f = fopen("_t/construct.tsv", "ab");
    if (f) {
        fprintf(f, "%ld\tadopt\t%s\t%u\t%s\n", (long)time(NULL), rel, freq, ex[0] ? ex : "-");
        fclose(f);
    }
    printf("[构式] adopt %s：槽[主语,宾语]，证据频次=%u，日志 _t/construct.tsv\n", rel, freq);
}

/* §11.8 合一执行/回滚：应用写普通标记 `[应用:<构式>:<n>]` + 绑定边；
 * 回滚写 `[应用:<构式>:!]`，该构式之后的应用一律拒绝。只写普通标记，不改语义图。 */
static inline int construct_rolled_back(TokenPool *p, const char *name) {
    char nm[128];
    snprintf(nm, sizeof nm, "[应用:%.80s:!]", name);
    return p && pool_find(p, nm) != NULL;
}

static inline void construct_applied(TokenPool *p, const char *name) {
    if (!p || !name) return;
    char pre[128];
    snprintf(pre, sizeof pre, "[应用:%.80s:", name);
    size_t n = 0, roll = 0;
    for (size_t i = 0; i < p->count; ++i) {
        Token *t = p->tokens[i];
        if (!t || !t->name || strncmp(t->name, pre, strlen(pre)) != 0) continue;
        const char *b = t->name + strlen(pre);
        if (*b == '!') roll++;
        else n++;
    }
    int rb = construct_rolled_back(p, name);
    printf("[构式] %s 的合一应用：%zu 条生效 / %zu 条回滚%s\n", name,
           rb ? 0 : n, roll, rb ? "（该构式已回滚）" : "");
}

static inline void construct_apply(AI *ai, const char *name, char words[][64], int nw) {
    if (!ai || !ai->pool || !name || !*name) return;
    if (!construct_enabled()) { printf("[构式] 关（AIP_NOCONSTRUCT=1；不执行）\n"); return; }
    const char *off = getenv("AIP_NOAPPLY");
    if (off && off[0]) { printf("[构式] apply 关（AIP_NOAPPLY=1）\n"); return; }
    TokenPool *p = ai->pool;
    char nm[128];
    snprintf(nm, sizeof nm, "[构式:%.80s]", name);
    Token *cn = pool_find(p, nm);
    if (!cn) { printf("[构式] apply 失败：没有「%s」\n", name); return; }
    if (construct_rolled_back(p, name)) { printf("[构式] apply 拒绝：%s 已回滚（不重写）\n", name); return; }
    char slots[32][64];
    int ns = 0;
    for (size_t i = 0; i < cn->count && ns < 32; ++i) {
        const AssocEntry *e = &token_assocs_ro(cn)[i];
        if (!e->main || !e->main->name || strncmp(e->main->name, "[槽:", 5) != 0) continue;
        const char *b = e->main->name + 5;
        size_t bl = strlen(b);
        if (bl && b[bl - 1] == ']') bl--;
        snprintf(slots[ns++], sizeof slots[ns], "%.*s", (int)bl, b);
    }
    if (nw != ns) { printf("[构式] apply 失败：需要 %d 个槽，输入 %d 个词（不写图）\n", ns, nw); return; }
    Token *wt[32];
    for (int i = 0; i < ns; ++i) {
        char canon[128]; int changed = 0;
        wt[i] = concept_boundary_word(p, words[i], canon, sizeof canon, &changed);
        if (!wt[i]) { printf("[构式] apply 失败：词「%s」不在图里（不写图）\n", words[i]); return; }
    }
    size_t n = 0;
    char pre[128];
    snprintf(pre, sizeof pre, "[应用:%.80s:", name);
    for (size_t i = 0; i < p->count; ++i) {
        Token *t = p->tokens[i];
        if (t && t->name && strncmp(t->name, pre, strlen(pre)) == 0) n++;
    }
    char am[160];
    snprintf(am, sizeof am, "[应用:%.80s:%zu]", name, n + 1);
    Token *an = pool_token_intern(p, am);
    if (!an) return;
    an->birth_tick = 0; an->last_touch_tick = 0; an->next_seq = 0;
    for (int i = 0; i < ns; ++i) {
        int dup = 0;
        for (size_t j = 0; j < an->count; ++j) if (token_assocs_ro(an)[j].main == wt[i]) dup = 1;
        if (!dup && token_add_assoc_ex(an, wt[i], NULL) == 0) {
            AssocEntry *e = &token_assocs(an)[an->count - 1];
            e->role = ASSOC_ROLE_NONE; e->hits = 1;
            e->birth_tick = 0; e->last_touch_tick = 0; e->n_tset = 0;
        }
    }
    mkdir("_t", 0755);
    FILE *f = fopen("_t/construct.tsv", "ab");
    if (f) {
        fprintf(f, "%ld\tapply\t%.60s\t%d\t%s\n", (long)time(NULL), name, ns,
                name);
        fclose(f);
    }
    printf("[构式] apply %s ⇒ %s（%d 条绑定边，普通标记，不写语义图）\n", name, am, ns);
}

static inline void construct_rollback(TokenPool *p, const char *name) {
    if (!p || !name || !*name) return;
    if (!construct_enabled()) { printf("[构式] 关（AIP_NOCONSTRUCT=1；不回滚）\n"); return; }
    const char *off = getenv("AIP_NOAPPLY");
    if (off && off[0]) { printf("[构式] rollback 关（AIP_NOAPPLY=1）\n"); return; }
    char nm[128];
    snprintf(nm, sizeof nm, "[应用:%.80s:!]", name);
    Token *t = pool_token_intern(p, nm);
    if (!t) return;
    t->birth_tick = 0; t->last_touch_tick = 0;
    mkdir("_t", 0755);
    FILE *f = fopen("_t/construct.tsv", "ab");
    if (f) { fprintf(f, "%ld\trollback\t%.60s\t0\t-\n", (long)time(NULL), name); fclose(f); }
    printf("[构式] rollback %s ⇒ %s（后续 apply 拒绝）\n", name, nm);
}

static inline void construct_evidence(TokenPool *p, const char *name) {
    if (!p || !name) return;
    char nm[128];
    snprintf(nm, sizeof nm, "[构式:%.80s]", name);
    Token *cn = pool_find(p, nm);
    if (!cn) { printf("[构式] 没有「%s」\n", name); return; }
    printf("[构式] %s 的证据：", name);
    int any = 0;
    for (size_t i = 0; i < cn->count; ++i) {
        const AssocEntry *e = &token_assocs_ro(cn)[i];
        if (!e->main || !e->main->name || strncmp(e->main->name, "[证据:", 8) != 0) continue;
        printf("%s%s", any ? " " : "", e->main->name);
        any = 1;
    }
    if (!any) printf("-");
    printf("\n");
}

/* §11.9 f 线收尾：构式不变量审计（只读，不修）。 */
static inline void construct_audit(AI *ai) {
    if (!ai || !ai->pool) return;
    TokenPool *p = ai->pool;
    size_t cn = 0, slots = 0, apps = 0;
    size_t bad_noslot = 0, bad_slot = 0, bad_cycle = 0, bad_depth = 0, bad_app = 0;
    long dmax = aip_policy_int("construct_max_depth", 2);
    for (size_t i = 0; i < p->count; ++i) {
        Token *t = p->tokens[i];
        if (!t || !t->name || strncmp(t->name, "[构式:", 8) != 0) continue;
        cn++;
        const char *nm = t->name + 8;
        size_t nl = strlen(nm);
        if (nl && nm[nl - 1] == ']') nl--;
        char name[96];
        snprintf(name, sizeof name, "%.*s", (int)nl, nm);
        size_t ns = 0;
        for (size_t j = 0; j < t->count; ++j) {
            const AssocEntry *e = &token_assocs_ro(t)[j];
            if (!e->main || !e->main->name) { bad_slot++; continue; }
            if (strncmp(e->main->name, "[槽:", 5) == 0) {
                ns++; slots++;
                const char *b = e->main->name + 5;
                size_t bl = strlen(b);
                if (bl <= 1 || b[bl - 1] != ']') bad_slot++;
            } else if (strncmp(e->main->name, "[证据:", 8) == 0) {
                /* 证据标记本身不校验频次，只要求在图中 */
            }
        }
        if (!ns) bad_noslot++;
        char seen[32][64]; int nseen = 0;
        int d = construct_depth_of(p, name, seen, nseen);
        if (d < 0) bad_cycle++;
        else if (dmax > 0 && d > dmax) bad_depth++;
        char pre[128];
        snprintf(pre, sizeof pre, "[应用:%.80s:", name);
        int roll = 0;
        for (size_t k = 0; k < p->count; ++k) {
            Token *at = p->tokens[k];
            if (!at || !at->name || strncmp(at->name, pre, strlen(pre)) != 0) continue;
            const char *b = at->name + strlen(pre);
            if (*b == '!') { roll++; continue; }
            apps++;
            if (at->count == 0) bad_app++;
        }
        if (roll > 1) bad_app++;
    }
    size_t bad = bad_noslot + bad_slot + bad_cycle + bad_depth + bad_app;
    printf("[构式审计] 构式=%zu 槽=%zu 应用=%zu ｜ 无槽=%zu 槽非法=%zu 循环=%zu 深度超限=%zu 应用非法=%zu ⇒ **违规=%zu**\n",
           cn, slots, apps, bad_noslot, bad_slot, bad_cycle, bad_depth, bad_app, bad);
}

static inline void construct_cmd(AI *ai, const char *arg) {
    TokenPool *p = ai ? ai->pool : NULL;
    if (!p) return;
    if (!construct_enabled()) { printf("[构式] 关（AIP_NOCONSTRUCT=1；语义路径不变）\n"); return; }
    if (strncmp(arg, "apply ", 6) == 0 || strncmp(arg, "rollback ", 9) == 0 ||
        strncmp(arg, "applied ", 8) == 0) {
        int is_apply = strncmp(arg, "apply ", 6) == 0;
        int is_rb = strncmp(arg, "rollback ", 9) == 0;
        const char *rest = arg + (is_apply ? 6 : is_rb ? 9 : 8);
        if (!is_apply && !is_rb) { construct_applied(p, rest); return; }
        char buf[512];
        snprintf(buf, sizeof buf, "%s", rest);
        char words[32][64]; int nw = 0;
        char *saveptr = NULL;
        char *name = strtok_r(buf, " ", &saveptr);
        if (!name) { printf("[构式] 用法：::construct apply <名> <词...> | rollback <名>\n"); return; }
        if (is_rb) { construct_rollback(p, name); return; }
        char *w = NULL;
        while ((w = strtok_r(NULL, " ", &saveptr)) != NULL && nw < 32)
            snprintf(words[nw++], sizeof words[nw], "%s", w);
        construct_apply(ai, name, words, nw);
        return;
    }
    if (strncmp(arg, "evidence ", 9) == 0) { construct_evidence(p, arg + 9); return; }
    if (strncmp(arg, "adopt ", 6) == 0) { construct_adopt(ai, arg + 6); return; }
    if (strncmp(arg, "induce", 6) == 0 && (arg[6] == 0 || arg[6] == ' ')) {
        int want = (arg[6] == ' ') ? atoi(arg + 7) : 0;
        construct_induce(ai, want);
        return;
    }
    if (!arg || !arg[0] || strcmp(arg, "audit") == 0) {
        if (arg && strcmp(arg, "audit") == 0) { construct_audit(ai); return; }
    }
    if (!arg || !arg[0] || strcmp(arg, "stats") == 0) {
        printf("[构式] 已定义 %zu 条（标记随图存盘；首版不自动归纳/不合一）\n", construct_count(p));
        return;
    }
    if (strncmp(arg, "depth ", 6) == 0) {
        char seen[32][64]; int nseen = 0;
        int d = construct_depth_of(p, arg + 6, seen, nseen);
        if (d < 0) printf("[构式] %s 的嵌套深度：循环/非法\n", arg + 6);
        else printf("[构式] %s 的嵌套深度=%d（上限 %ld）\n", arg + 6, d,
                    aip_policy_int("construct_max_depth", 2));
        return;
    }
    if (strncmp(arg, "subgraph ", 9) == 0) {
        char buf[512];
        snprintf(buf, sizeof buf, "%s", arg + 9);
        char words[32][64];
        int nw = 0;
        char *saveptr = NULL;
        char *name = strtok_r(buf, " ", &saveptr);
        if (!name) { printf("[子图] 用法：::construct subgraph <名> <词...>\n"); return; }
        char *w = NULL;
        while ((w = strtok_r(NULL, " ", &saveptr)) != NULL && nw < 32)
            snprintf(words[nw++], sizeof words[nw], "%s", w);
        construct_subgraph(p, name, words, nw);
        return;
    }
    if (strncmp(arg, "unify ", 6) == 0) {
        char buf[512];
        snprintf(buf, sizeof buf, "%s", arg + 6);
        char words[32][64];
        int nw = 0;
        char *saveptr = NULL;
        char *name = strtok_r(buf, " ", &saveptr);
        if (!name) { printf("[构式] 用法：::construct unify <名> <词...>\n"); return; }
        char *w = NULL;
        while ((w = strtok_r(NULL, " ", &saveptr)) != NULL && nw < 32)
            snprintf(words[nw++], sizeof words[nw], "%s", w);
        construct_unify(p, name, words, nw);
        return;
    }
    if (strncmp(arg, "match ", 6) == 0) {
        char buf[512];
        snprintf(buf, sizeof buf, "%s", arg + 6);
        char words[32][64];
        int nw = 0;
        char *saveptr = NULL;
        char *name = strtok_r(buf, " ", &saveptr);
        if (!name) { printf("[构式] 用法：::construct match <名> <词...>\n"); return; }
        char *w = NULL;
        while ((w = strtok_r(NULL, " ", &saveptr)) != NULL && nw < 32)
            snprintf(words[nw++], sizeof words[nw], "%s", w);
        construct_match(p, name, words, nw);
        return;
    }
    if (strncmp(arg, "define ", 7) == 0) {
        char buf[512];
        snprintf(buf, sizeof buf, "%s", arg + 7);
        char *saveptr = NULL;
        char *name = strtok_r(buf, " ", &saveptr);
        if (!name) { printf("[构式] 用法：::construct define <名> <槽...>\n"); return; }
        char slots[32][64];
        int ns = 0;
        char *tok = NULL;
        while ((tok = strtok_r(NULL, " ", &saveptr)) != NULL && ns < 32)
            snprintf(slots[ns++], sizeof slots[ns], "%s", tok);
        construct_define(p, name, slots, ns);
        return;
    }
    char nm[128];
    snprintf(nm, sizeof nm, "[构式:%s]", arg);
    Token *cn = pool_find(p, nm);
    if (!cn) { printf("[构式] 没有「%s」\n", arg); return; }
    printf("[构式] %s：", arg);
    int any = 0;
    for (size_t i = 0; i < cn->count; ++i) {
        const AssocEntry *e = &token_assocs_ro(cn)[i];
        if (!e->main || !e->main->name || strncmp(e->main->name, "[槽:", 5) != 0) continue;
        const char *b = e->main->name + 5;
        size_t bl = strlen(b);
        if (bl && b[bl - 1] == ']') bl--;
        printf("%s%.*s", any ? " " : "", (int)bl, b);
        any = 1;
    }
    if (!any) printf("-");
    printf("\n");
}

#endif /* CONSTRUCTION_H */
