/* schema_io.h — §7.119 P2 schema 持久化（不改模型格式：schema 落成普通谓词事实）
 *
 * 保存（`::schema save`）：
 *   关系schema(名字, flags, inv, dim, card, evidence, neg)
 *   关系schema别名(别名, 指向)
 *   关系schema角色(名字, 序号, 角色)
 *   关系schema约束(名字, 序号, 编码)
 *   关系schema效果(名字, 序号, 编码)
 *   关系schema注解(名字, 编码)
 * 装载：启动时若图里有这些事实 ⇒ **优先读图**（覆盖文件 schema）；否则沿用文件。
 * `AIP_NOSCHEMA=1` 仍然整块关闭（图/文件都不读）。
 * 参数里不能有逗号/括号 ⇒ cons/post/attrs 用 %2C/%28/%29 编码。
 */
#ifndef SCHEMA_IO_H
#define SCHEMA_IO_H

#include "pred.h"

static inline void schema_enc(const char *in, char *out, size_t cap) {
    size_t o = 0;
    for (const char *p = in ? in : ""; *p && o + 4 < cap; ++p) {
        if (*p == '%') { memcpy(out + o, "%25", 3); o += 3; }
        else if (*p == ',') { memcpy(out + o, "%2C", 3); o += 3; }
        else if (*p == '(') { memcpy(out + o, "%28", 3); o += 3; }
        else if (*p == ')') { memcpy(out + o, "%29", 3); o += 3; }
        else out[o++] = *p;
    }
    out[o] = 0;
}

static inline void schema_dec(const char *in, char *out, size_t cap) {
    size_t o = 0;
    for (const char *p = in ? in : ""; *p && o + 1 < cap; ) {
        if (p[0] == '%' && p[1] && p[2]) {
            if (!strncmp(p, "%2C", 3)) { out[o++] = ','; p += 3; continue; }
            if (!strncmp(p, "%28", 3)) { out[o++] = '('; p += 3; continue; }
            if (!strncmp(p, "%29", 3)) { out[o++] = ')'; p += 3; continue; }
            if (!strncmp(p, "%25", 3)) { out[o++] = '%'; p += 3; continue; }
        }
        out[o++] = *p++;
    }
    out[o] = 0;
}

static inline const char *schema_card_name(uint8_t c) {
    return c == REL_CARD_SINGLE ? "single" : c == REL_CARD_MULTI ? "multi" : "any";
}
static inline const char *schema_ev_name(uint8_t e) {
    return e == REL_EV_AXIOM ? "axiom" : e == REL_EV_INFERRED ? "inferred" : "observed";
}

static inline int schema_save_graph(AI *ai) {
    if (!ai || !ai->pool) return 0;
    int n = 0, aliases = 0, extras = 0;
    for (size_t i = 0; i < rel_schema_count(); ++i) {
        const RelSchema *s = rel_schema_at(i);
        if (!s || s->illegal) continue;
        if (s->alias[0]) {
            char *a[2] = { (char *)s->name, (char *)s->alias };
            if (pred_make_fact(ai, "关系schema别名", a, 2)) { aliases++; }
            continue;
        }
        char fl[160] = {0};
        for (uint32_t b = 1; b <= RELB_DEFEASIBLE; b <<= 1) {
            if (!(s->flags & b) || b == RELB_EQUIV) continue;
            size_t o = strlen(fl);
            snprintf(fl + o, sizeof fl - o, "%s%s", o ? "," : "", rel_schema_flag_name(b));
        }
        char inv[REL_SCHEMA_NAME] = "-", dim[REL_SCHEMA_NAME] = "-", neg[REL_SCHEMA_NAME] = "-";
        if (s->inv_name[0]) snprintf(inv, sizeof inv, "%s", s->inv_name);
        if (s->dim) { const char *dn = rel_schema_dim_name(s->dim); if (dn) snprintf(dim, sizeof dim, "%s", dn); }
        if (s->neg[0]) snprintf(neg, sizeof neg, "%s", s->neg);
        char flags[16]; snprintf(flags, sizeof flags, "%u", (unsigned)s->flags);
        char *a[7] = { (char *)s->name, flags, inv, dim,
                       (char *)schema_card_name(s->card), (char *)schema_ev_name(s->evidence), neg };
        if (pred_make_fact(ai, "关系schema", a, 7)) {
            n++;
            for (uint8_t r = 0; r < s->n_roles; ++r) {
                char idx[8]; snprintf(idx, sizeof idx, "%u", (unsigned)r);
                char *ra[3] = { (char *)s->name, idx, (char *)s->roles[r] };
                if (pred_make_fact(ai, "关系schema角色", ra, 3)) extras++;
            }
            for (uint8_t r = 0; r < REL_SCHEMA_ROLES; ++r) {
                char idx[8]; snprintf(idx, sizeof idx, "%u", (unsigned)r);
                if (s->cons[r][0]) {
                    char enc[256]; schema_enc(s->cons[r], enc, sizeof enc);
                    char *ca[3] = { (char *)s->name, idx, enc };
                    if (pred_make_fact(ai, "关系schema约束", ca, 3)) extras++;
                }
                if (s->post[r][0]) {
                    char enc[320]; schema_enc(s->post[r], enc, sizeof enc);
                    char *pa[3] = { (char *)s->name, idx, enc };
                    if (pred_make_fact(ai, "关系schema效果", pa, 3)) extras++;
                }
            }
            if (s->attrs[0]) {
                char enc[256]; schema_enc(s->attrs, enc, sizeof enc);
                char *xa[2] = { (char *)s->name, enc };
                if (pred_make_fact(ai, "关系schema注解", xa, 2)) extras++;
            }
        }
    }
    return n + aliases + extras;
}

/* 图里有没有 schema 事实（只看基表，避免半截） */
static inline int schema_graph_present(AI *ai) {
    if (!ai || !ai->pool) return 0;
    char names[32][64];
    size_t n = pred_list_names(ai, names, 32);
    for (size_t i = 0; i < n; ++i) if (!strcmp(names[i], "关系schema")) return 1;
    return 0;
}

/* 从图装载（返回成功行数；0=失败/无事实）。调用方负责在失败时恢复文件 schema。 */
static inline size_t schema_load_graph(AI *ai) {
    if (!ai || !ai->pool || !schema_graph_present(ai)) return 0;
    rel_schema_begin_graph();
    RelSchemaHooks hk = { rel_schema_core_id_cb, rel_schema_core_inv_cb };
    Token *base[REL_SCHEMA_MAX];
    size_t nb = pred_instances(ai, "关系schema", base, REL_SCHEMA_MAX);
    for (size_t i = 0; i < nb; ++i) {
        Token *b = base[i];
        int ok = 0;
        if (pred_arity(ai, b, &ok) != 7 || !ok) continue;
        Token *nm = pred_arg(ai, b, 1), *fl = pred_arg(ai, b, 2), *iv = pred_arg(ai, b, 3);
        Token *di = pred_arg(ai, b, 4), *ca = pred_arg(ai, b, 5), *ev = pred_arg(ai, b, 6);
        Token *ng = pred_arg(ai, b, 7);
        if (!nm || !fl) continue;
        unsigned flags = (unsigned)strtoul(fl->name, NULL, 10);
        char fl2[160] = {0};
        for (uint32_t bit = 1; bit <= RELB_DEFEASIBLE; bit <<= 1) {
            if (!(flags & bit) || bit == RELB_EQUIV) continue;
            size_t fo = strlen(fl2);
            snprintf(fl2 + fo, sizeof fl2 - fo, "%s%s", fo ? "," : "", rel_schema_flag_name(bit));
        }
        char row[640];
        size_t o = (size_t)snprintf(row, sizeof row, "%s | %s", nm->name, fl2);
        if (iv && strcmp(iv->name, "-")) o += (size_t)snprintf(row + o, sizeof row - o, " | inv=%s", iv->name);
        if (di && strcmp(di->name, "-")) o += (size_t)snprintf(row + o, sizeof row - o, " | dim=%s", di->name);
        if (ca) o += (size_t)snprintf(row + o, sizeof row - o, " | card=%s", ca->name);
        if (ev) o += (size_t)snprintf(row + o, sizeof row - o, " | evidence=%s", ev->name);
        if (ng && strcmp(ng->name, "-")) o += (size_t)snprintf(row + o, sizeof row - o, " | neg=%s", ng->name);
        /* 角色/约束/效果/注解：按名字聚合 */
        Token *tmp[256];
        size_t nt = pred_instances(ai, "关系schema角色", tmp, 256);
        char roles[256] = {0};
        for (size_t k = 0; k < nt; ++k) {
            int ok2 = 0;
            if (pred_arity(ai, tmp[k], &ok2) != 3 || !ok2) continue;
            Token *n2 = pred_arg(ai, tmp[k], 1), *ix = pred_arg(ai, tmp[k], 2), *rv = pred_arg(ai, tmp[k], 3);
            if (!n2 || strcmp(n2->name, nm->name) || !rv) continue;
            size_t ro = strlen(roles);
            snprintf(roles + ro, sizeof roles - ro, "%s%s", ro ? "," : "", rv->name);
            (void)ix;
        }
        if (roles[0]) o += (size_t)snprintf(row + o, sizeof row - o, " | roles=%s", roles);
        const char *kinds[2] = { "关系schema约束", "关系schema效果" };
        const char *keys[2] = { "cons", "post" };
        for (int kk = 0; kk < 2; ++kk) {
            size_t nn = pred_instances(ai, kinds[kk], tmp, 256);
            char vals[3][320] = {{0}};
            int have = 0;
            for (size_t k = 0; k < nn; ++k) {
                int ok2 = 0;
                if (pred_arity(ai, tmp[k], &ok2) != 3 || !ok2) continue;
                Token *n2 = pred_arg(ai, tmp[k], 1), *ix = pred_arg(ai, tmp[k], 2), *vv = pred_arg(ai, tmp[k], 3);
                if (!n2 || !ix || !vv || strcmp(n2->name, nm->name)) continue;
                unsigned idx = (unsigned)strtoul(ix->name, NULL, 10);
                if (idx >= 3) continue;
                schema_dec(vv->name, vals[idx], sizeof vals[idx]);
                have = 1;
            }
            if (have) {
                o += (size_t)snprintf(row + o, sizeof row - o, " | %s=", keys[kk]);
                int first = 1;
                for (int q = 0; q < 3; ++q) if (vals[q][0])
                    o += (size_t)snprintf(row + o, sizeof row - o, "%s%s", first ? "" : ",", vals[q]), first = 0;
            }
        }
        size_t na = pred_instances(ai, "关系schema注解", tmp, 256);
        for (size_t k = 0; k < na; ++k) {
            int ok2 = 0;
            if (pred_arity(ai, tmp[k], &ok2) != 2 || !ok2) continue;
            Token *n2 = pred_arg(ai, tmp[k], 1), *vv = pred_arg(ai, tmp[k], 2);
            if (!n2 || !vv || strcmp(n2->name, nm->name)) continue;
            char at[256]; schema_dec(vv->name, at, sizeof at);
            o += (size_t)snprintf(row + o, sizeof row - o, " | %s", at);
        }
        char copy[640]; snprintf(copy, sizeof copy, "%s", row);
        if (!rel_schema_parse_line("图schema", (int)i + 1, copy, &hk))
            fprintf(stderr, "[schema] 装载失败行：%s\n", row);
    }
    /* 别名 */
    Token *al[64];
    size_t nal = pred_instances(ai, "关系schema别名", al, 64);
    for (size_t i = 0; i < nal; ++i) {
        int ok = 0;
        if (pred_arity(ai, al[i], &ok) != 2 || !ok) continue;
        Token *a = pred_arg(ai, al[i], 1), *b = pred_arg(ai, al[i], 2);
        if (!a || !b) continue;
        char row[128];
        snprintf(row, sizeof row, "%s | alias=%s", a->name, b->name);
        if (!rel_schema_parse_line("图schema", (int)i + 1, row, &hk))
            fprintf(stderr, "[schema] 装载失败别名行：%s\n", row);
    }
    rel_schema_end_graph();
    return rel_schema_count();
}

static inline int schema_cmd(AI *ai, const char *arg) {
    const char *p = arg ? arg : "";
    while (*p == ' ') p++;
    if (!strncmp(p, "save", 4)) {
        int n = schema_save_graph(ai);
        printf("[schema] 已把 %zu 行 schema 落成图事实（%d 条谓词事实；不改模型版本）\n",
               rel_schema_count(), n);
        return 1;
    }
    if (!strncmp(p, "load", 4)) {
        size_t n = schema_load_graph(ai);
        printf("[schema] 从图装载 %zu 行%s\n", n, n ? "" : "（图里没有 schema 事实）");
        return 1;
    }
    printf("[schema] %zu 行；图事实：%s；AIP_NOSCHEMA=%s；用法 save|load\n",
           rel_schema_count(), schema_graph_present(ai) ? "有" : "无",
           getenv("AIP_NOSCHEMA") ? getenv("AIP_NOSCHEMA") : "0");
    return 1;
}

#endif /* SCHEMA_IO_H */
