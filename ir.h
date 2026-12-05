/* ir.h — §7.097 P4：**IR 边界**（原子/过程/声明/证据/问题 + text→IR 适配器）。
 *
 * 这一版只做**只读对照**：把一句话解析成 IR 原子，再回写成规范文本；
 * 不改变现有理解路径、不写图。目标是先把“核只吃 IR”的边界划出来，
 * 后续再把 english/词表/共现统计移到适配器侧。
 *
 * 结构：
 *   IrAtom{kind, a, rel, b, neg, q, cmd, note}
 *   kind = REL（陈述关系）/ QUERY（关系问句）/ CMD（元命令）/ UNKNOWN（适配器接不住）
 */
#ifndef IR_H
#define IR_H

#include <stdio.h>
#include <string.h>
#include <ctype.h>
#include <time.h>
#include <sys/stat.h>

typedef enum { IR_UNKNOWN = 0, IR_REL, IR_QUERY, IR_CMD } IrKind;

typedef struct {
    IrKind kind;
    char   a[64];
    char   rel[40];
    char   b[64];
    int    neg;
    int    q;
    RelId  rid;          /* §7.099 关系 id（0=没解析出来） */
    int    evidence;     /* 0=未知 1=直接事实 2=推导 3=推测 */
    char   cmd[256];
    char   note[128];
} IrAtom;
static inline int ir_solve(AI *ai, const IrAtom *at, int *truth, int *ev);

#include "irhook.h"   /* v0.10 迁移钩子：IR 已把语言解析成原子 */

static inline const char *ir_kind_name(IrKind k) {
    switch (k) {
        case IR_REL:   return "REL";
        case IR_QUERY: return "QUERY";
        case IR_CMD:   return "CMD";
        default:       return "UNKNOWN";
    }
}

/* text → IR（只读；不改图）。返回 1 = 产出了非 UNKNOWN 原子。 */
static inline int ir_from_text(AI *ai, const char *text, IrAtom *out) {
    if (!ai || !text || !out) return 0;
    memset(out, 0, sizeof *out);
    const char *p = text;
    while (*p == ' ' || *p == '\t') p++;
    if (!*p) { snprintf(out->note, sizeof out->note, "空输入"); return 0; }
    if (p[0] == ':' && p[1] == ':') {
        out->kind = IR_CMD;
        snprintf(out->cmd, sizeof out->cmd, "%s", p);
        return 1;
    }
    size_t n = 0;
    char **words = adapter_tokenize(ai, p, &n);
    if (!words || n < 3) {
        if (words) ai_free_words(words, n);
        out->kind = IR_UNKNOWN;
        snprintf(out->note, sizeof out->note, "分词不足 3 个词，适配器不接");
        return 0;
    }
    char jbuf[512];
    const char *aw = NULL, *bw = NULL, *rw = NULL;
    RelId rid = 0;
    int neg = 0, isq = 0;
    int ok = adapter_rel_parse(ai, words, n, jbuf, sizeof jbuf, &aw, &rid, &neg, &bw, &isq, &rw, 0);
    if (ok && aw && bw && rid) {
        out->kind = isq ? IR_QUERY : IR_REL;
        snprintf(out->a, sizeof out->a, "%s", aw);
        snprintf(out->b, sizeof out->b, "%s", bw);
        const char *rn = rel_name_of(ai, rid);
        snprintf(out->rel, sizeof out->rel, "%s", rn ? rn : "?");
        out->neg = neg;
        out->q = isq;
        out->rid = rid;
    } else {
        out->kind = IR_UNKNOWN;
        snprintf(out->note, sizeof out->note, "关系解析没接住（可降到语言适配器）");
    }
    ai_free_words(words, n);
    return out->kind != IR_UNKNOWN;
}

/* IR → 规范文本（回写；用于对照与证据）。 */
static inline void ir_render(const IrAtom *at, char *buf, size_t cap) {
    if (!at || !buf || !cap) return;
    switch (at->kind) {
        case IR_CMD:
            snprintf(buf, cap, "%s", at->cmd);
            break;
        case IR_REL:
        case IR_QUERY:
            snprintf(buf, cap, "%s %s%s %s%s", at->a, at->neg ? "不 " : "",
                     at->rel, at->b, at->q ? " 吗" : "");
            break;
        default:
            snprintf(buf, cap, "（UNKNOWN：%s）", at->note);
            break;
    }
}

/* §7.101 前置统计（进程内计数 + 命中账本）：tries=非命令输入、rewrites=实际回写、
 * unknown=适配器接不住、same=回写后与原文相同、cmds=命令跳过。 */
/* 默认档：§7.152 起默认 3（核心关系语义直接吃 IR）；回退用 `-DIR_FRONT_DEFAULT=0` 重编 */
#ifndef IR_FRONT_DEFAULT
#define IR_FRONT_DEFAULT 3   /* §7.152 默认切 3：核心陈述/问句/否定/传递直接吃 IR；文本模板层仍钉 0 */
#endif
typedef struct { size_t tries, rewrites, unknown, same, cmds, gray, gray_skip, direct; } IrFrontStats;
static IrFrontStats g_irf;

/* §7.100 IR 前置（受控开关）：把能解析的句子回写成规范文本再送进现有管线。
 * 只做“文本等价替换”，不改变管线内部；UNKNOWN/CMD 原样透传。 */
/* 直答/直写也要更新注意力预算与焦点，否则 ::att 看不到这一轮（attention 组） */
static inline void ir_attention_touch(AI *ai, const IrAtom *at) {
    if (!ai || !at) return;
    Token *A = pool_find(ai->pool, at->a);
    Token *B = pool_find(ai->pool, at->b);
    if (A) ai_focus_push(ai, A, 1.0f);
    if (B) ai_focus_push(ai, B, 1.0f);
    /* §7.135 直答/直写也要走思维循环（::delib/::think 的“每轮想”） */
    {
        char *words[5];
        size_t n = 0;
        words[n++] = (char *)at->a;
        if (at->neg) words[n++] = (char *)"不";
        words[n++] = (char *)at->rel;
        words[n++] = (char *)at->b;
        if (at->q) words[n++] = (char *)"吗";
        ai_learn_causal(ai, words, n);   /* 上一轮答复词 × 这一轮输入词（与文本同） */
        think_run(ai, words, n);
        think_settle(ai);
        micro_drain_queue(ai);   /* 与文本回合一样：把思维提议的沉淀真正应用 */
    }
    agent_attention_update(ai);
}

/* 直答后把答复分词写进 last_output（下一轮 ai_learn_causal 用它配协变） */
static inline void ir_last_output_from_answer(AI *ai, const char *answer) {
    if (!ai || !answer || !answer[0]) return;
    size_t n = 0;
    char **ws = adapter_tokenize(ai, answer, &n);
    if (!ws) return;
    Token *toks[64];
    size_t m = 0;
    for (size_t i = 0; i < n && m < 64; ++i) {
        if (!ws[i] || !ws[i][0]) continue;
        Token *t = pool_token_intern(ai->pool, ws[i]);
        if (t) toks[m++] = t;
    }
    ai_free_words(ws, n);
    if (m) ai_set_last_output(ai, toks, m);
}

static inline int ir_front_observe(AI *ai, const char *in, char *out, size_t cap) {
    if (!ai || !in || !out || !cap || !*in) return 0;
    if (in[0] == ':') { g_irf.cmds++; return 0; }
    if (ai->rel_off) return 0;   /* ::relinfer off：关系层整块关（IR 不越权） */
    if (getenv("AIP_NODATA") && getenv("AIP_NODATA")[0])
        return 0;                 /* 数据消融测量的是文本/数据路径，IR 直答不得绕过 */
    if (ai->der_style != DER_STYLE_PLAIN) return 0;   /* 非默认说法风格：投影层交给文本，四档说法才留链 */
    {
        /* 语气尾词（呢/吧/啊/么）不只是标点：policy 可把“问句尾词”换成它们，
         * 那时文本好奇心队列/问句层要接手 —— IR 不抢 */
        size_t L = strlen(in);
        if (L >= 3) {
            const char *t = in + L - 3;
            if (!strcmp(t, "呢") || !strcmp(t, "吧") || !strcmp(t, "啊") || !strcmp(t, "么"))
                return 0;
        }
    }
    /* 英文字面量归英语适配器管：IR 只处理中文关系句，别把 `cat can fly` 当陈述学 */
    if (en_ascii_only(in)) return 0;
    /* 假设/反事实句归假设层（`如果 猫 属于 鸟`），IR 不抢 */
    if (!strncmp(in, "如果", 6) || !strncmp(in, "假设", 6) ||
        !strncmp(in, "假如", 6) || !strncmp(in, "要是", 6)) return 0;
    /* 假设层活着时，问句要走假设感知的文本路径（直答只看图，会看不见假设） */
    if (ai->hypo.depth > 0) return 0;
    /* 引导语（我说/你觉得/据说…）后面常是“教学型问句”，文本管线要剥壳再学；IR 不抢 */
    for (size_t li = 0; li < g_lead_n; ++li) {
        size_t ll = strlen(g_lead[li].w);
        if (ll && !strncmp(in, g_lead[li].w, ll)) return 0;
    }
    if (!aip_policy_int("ir_adapter", 1)) return 0;
    long mode = aip_policy_int("ir_front", IR_FRONT_DEFAULT);
    if (!mode) return 0;
    g_irf.tries++;
    IrAtom at;
    if (!ir_from_text(ai, in, &at) || (at.kind != IR_REL && at.kind != IR_QUERY)) {
        g_irf.unknown++;
        return 0;
    }
    /* §7.106 灰度（mode=2）：只对**核心关系**的 REL/QUERY 生效；动态/无 schema 谓语透传。
     * 这样默认值可以从 0→2→1 分两步走，出问题先回落 2 或 0。 */
    if (mode == 2 && at.rid >= REL_DYN_BASE) {
        g_irf.gray_skip++;
        return 0;
    }
    if (mode == 2) g_irf.gray++;
    ir_render(&at, out, cap);
    /* §7.120 路径 3：**直接吃 IR 回答**（只对核心关系、肯定问句、真值为真）。
     * 其它情况一律回退原文，交给文本管线——这是“核吃 IR”的第一小步，不是默认切换。 */
    if (mode == 3 && at.kind == IR_REL && at.rid && at.rid < REL_DYN_BASE) {
        /* 开放问句（`他属于什么`）不带 吗，但也不能当陈述学掉 ⇒ 交给文本管线拒答 */
        if (ai_token_has_question_word(at.a) || ai_token_has_question_word(at.b)) return 0;
        /* 虚词守卫：与文本学习同一判据（`猫 属于 很` 不许学） */
        {
            char *sa[1] = { (char *)at.a }, *sb[1] = { (char *)at.b };
            if (!agent_nat_side_ok(ai, sa, 0, 1) || !agent_nat_side_ok(ai, sb, 0, 1)) return 0;
            if (fr_is_func(at.a) || fr_is_func(at.b)) return 0;   /* `猫 属于 很` 不学 */
        }
        /* §7.124/§7.126 新词也直接建池写边；§7.126 外壳对齐文本：
         * 新词/新事实 ⇒ `记下 了 ：`（新词附“当场造”）；已有同一事实 ⇒ `我 知道 ：`。 */
        Token *A = at.a[0] ? pool_find(ai->pool, at.a) : NULL;
        Token *B = at.b[0] ? pool_find(ai->pool, at.b) : NULL;
        int newa = (A == NULL), newb = (B == NULL);
        if (!A && at.a[0]) A = pool_token_intern(ai->pool, at.a);
        if (!B && at.b[0]) B = pool_token_intern(ai->pool, at.b);
        if (A && B) {
            int had = at.neg ? rel_direct_neg(A, at.rid, B) : rel_direct(A, at.rid, B);
            /* §7.127 独占关系的冲突提示：文本路径会在写新对象时提示旧对象，这里对齐 */
            const char *other = NULL;
            Token *other_tok = NULL;
            if (!had && !at.neg && at.rid < REL_DYN_BASE && rel_is_excl(ai, at.rid)) {
                uint16_t bit = (uint16_t)(1u << (at.rid - 1));
                for (size_t ei = 0; ei < A->count; ++ei) {
                    const AssocEntry *e = &token_assocs_ro(A)[ei];
                    if (!e->main || e->main == B || e->nrel || !(e->rel & bit)) continue;
                    /* 与 rel_excl_witness 同规则：旧值和新值有 属于 包含关系 ⇒ 不算冲突
                     * （猫 属于 动物 后再学 猫 属于 鱼，鱼 属于 动物 ⇒ 不提示） */
                    Proof ipf;
                    memset(&ipf, 0, sizeof ipf);
                    rel_solve_go(ai, e->main, REL_IS_A, B, 0, &ipf, 1, NULL, 0);
                    if (ipf.status > 0) continue;
                    memset(&ipf, 0, sizeof ipf);
                    rel_solve_go(ai, B, REL_IS_A, e->main, 0, &ipf, 1, NULL, 0);
                    if (ipf.status > 0) continue;
                    other = e->main->name;
                    other_tok = e->main;
                    break;
                }
            }
            const RelDef *rdef = rel_by_id(at.rid);
            const char *rshow = (at.neg && rdef && rdef->neg) ? rdef->neg : at.rel;
            int rc = ai_write_rel(ai, A, B, at.rid, at.neg ? 1 : 0, AI_WSRC_RELATION);
            if (rc == 0) aip_note_fact(ai, at.a, at.rel, at.b);   /* $A/$W/$O + 反过来呢 */
            if (rc == 0) {
                /* 感知共现照记（与文本同一写入口；写入账里的“感知”档） */
                Token *rt = pool_find(ai->pool, at.rel);
                if (rt && rt != A) {
                    adapter_observe_pair(ai, A, rt);
                    adapter_observe_perception(ai, A, rt);
                }
                if (rt && rt != B) {
                    adapter_observe_pair(ai, rt, B);
                    adapter_observe_perception(ai, rt, B);
                }
            }
            if (rc == 0 && g_obs_revised) {
                /* §7.139 观测改口：后说的极性替换先说的；留 [修正:…] 标记（受审通道） */
                ModIntent in;
                memset(&in, 0, sizeof in);
                in.type = MOD_ADD_TOKEN;
                in.target = A;
                agent_revise_name(in.name, sizeof in.name, at.a, at.neg, at.rel, at.b);
                snprintf(in.source, sizeof in.source, "来源:更正");
                (void)mod_propose(&micro_of(ai)->queue, &in);
                micro_drain_queue(ai);
                ai->n_revised++;
                snprintf(out, cap, "改 过来 了 ： %s %s%s %s（你 先前 说 的 是 反 的）",
                         at.a, at.neg ? "" : "", rshow, at.b);
                g_last_src = AI_SRC_RELATION;
                ir_attention_touch(ai, &at);
                g_irf.direct++;
                g_irf.rewrites++;
                return 2;
            }
            if (rc == 0) {
                agent_teach_mark(ai, A, at.rid, B, at.neg ? 1 : 0);   /* 与文本学习同：留教学标记/改口锚 */
                if (A->name && strlen(A->name) < sizeof ai->last_subject)
                    snprintf(ai->last_subject, sizeof ai->last_subject, "%s", A->name);
                if (had)
                    snprintf(out, cap, "我 知道 ： %s %s%s %s", at.a, at.neg ? "" : "", rshow, at.b);
                else if (other) {
                    snprintf(out, cap,
                             "记下 了 ： %s %s %s（另外 我 这 儿 还 记 着 %s %s %s —— 跟 它 冲突 ； "
                             "要 我 改 掉 旧 的 吗 ？ 说「对」就改）",
                             at.a, at.rel, at.b, at.a, at.rel, other);
                } else {
                    (void)newa; (void)newb;
                    snprintf(out, cap, "记下 了 ： %s %s%s %s", at.a, at.neg ? "" : "", rshow, at.b);
                }
                if (other_tok) {
                    agent_note_conflict(ai, A, at.rid, B, other_tok);
                    if (agent_conflict_ask_on(ai)) agent_retract_arm(ai, A, other_tok, at.rid);
                }
                g_last_src = AI_SRC_RELATION;
                ir_attention_touch(ai, &at);
                g_irf.direct++;
                g_irf.rewrites++;
                return 2;
            }
        }
    }
    if (mode == 3 && at.kind == IR_QUERY && at.rid && at.rid < REL_DYN_BASE) {
        Token *A = pool_find(ai->pool, at.a), *B = pool_find(ai->pool, at.b);
        if (A && B) {
            /* v0.10：统一图并行路径接管直接边；未命中继续旧直答。 */
            if (g_ir_bridge) {
                char *br = g_ir_bridge(ai, at.a, (unsigned)at.rid, at.neg, at.b);
                if (br) {
                    snprintf(out, cap, "%s", br);
                    free(br);
                    int fact_neg_bridge = (strstr(out, "不 ") == out) ? 1 : 0;
                    if (!ai->last_subject[0]) aip_note_fact(ai, at.a, at.rel, at.b);
                    agent_askback_arm(ai, A, at.rid, at.neg ? 1 : 0, B, 0, 2, fact_neg_bridge);
                    ai->last_q_rid = at.rid;
                    ai->last_q_neg = at.neg ? 1 : 0;
                    { size_t qbl = strlen(at.b); if (qbl >= sizeof ai->last_q_b) qbl = sizeof ai->last_q_b - 1;
                      memcpy(ai->last_q_b, at.b, qbl); ai->last_q_b[qbl] = 0; }
                    g_last_src = AI_SRC_RELATION;
                    ir_attention_touch(ai, &at);
                    g_irf.direct++;
                    g_irf.rewrites++;
                    return 2;
                }
            }
            int dpos = 0, dneg = 0;
            int pos = rel_direct_as(A, at.rid, B, &dpos);
            int neg = rel_direct_neg_as(A, at.rid, B, &dneg);
            const char *pm = dpos == 1 ? "·记" : dpos == 2 ? "·猜" : "";
            const char *nm = dneg == 1 ? "·记" : dneg == 2 ? "·猜" : "";
            /* 命中“推出来沉淀”的缓存 ⇒ 交给文本求解器：缓存复用/被新观测或新推理
             * 推翻时要当场改口/撤缓存/报两条规则打架，这些都在 rel_solve 那条路上。 */
            if ((pos && dpos) || (neg && dneg)) return 0;
            int other_pos = 0;
            if (rel_is_excl(ai, at.rid)) {
                uint16_t bit = (uint16_t)(1u << (at.rid - 1));
                for (size_t ei = 0; ei < A->count; ++ei) {
                    const AssocEntry *e = &token_assocs_ro(A)[ei];
                    if (e->main && e->main != B && !e->nrel && (e->rel & bit)) { other_pos = 1; break; }
                }
            }
            const char *mark = (rel_is_excl(ai, at.rid) && other_pos) ? "·独占" : "";
            int fact_neg = -1;
            if (at.neg) {
                if (neg) { snprintf(out, cap, "对 ， %s -[不 %s%s]-> %s", at.a, at.rel, nm, at.b); fact_neg = 1; }
                else if (pos) { snprintf(out, cap, "不 对 ， %s -[%s%s]-> %s", at.a, at.rel, pm, at.b); fact_neg = 0; }
                else return 0;
            } else {
                if (pos) { snprintf(out, cap, "对 ， %s -[%s%s]-> %s", at.a, at.rel, pm, at.b); fact_neg = 0; }
                else if (neg) { snprintf(out, cap, "不 对 ， %s -[不 %s%s%s]-> %s", at.a, at.rel, nm, mark, at.b); fact_neg = 1; }
                else {
                    /* §7.123 传递/继承推出来的真值：给链（最多 3 跳），与文本路径同形 */
                    Proof pf; memset(&pf, 0, sizeof pf);
                    rel_solve(ai, A, at.rid, B, 0, &pf);
                    /* 正反都能推 ⇒ 交给文本求解器报“互相矛盾的依据”，IR 不抢答 */
                    if (pf.status == 1) {
                        Proof pfn; memset(&pfn, 0, sizeof pfn);
                        rel_solve(ai, A, at.rid, B, 1, &pfn);
                        if (pfn.status != 0) return 0;
                    }
                    if (pf.status == 1 && pf.n >= 2) {
                        int inherit = (pf.n >= 3 && at.rid != REL_IS_A &&
                                       pf.step[1].rel == REL_IS_A &&
                                       pf.step[pf.n - 1].rel == at.rid);
                        size_t o = (size_t)snprintf(out, cap, "对 ， ");
                        size_t hops = 0;
                        for (size_t i = 1; i < pf.n && hops < 3; ++i, ++hops) {
                            const char *fr = pf.step[i-1].tok && pf.step[i-1].tok->name
                                                 ? pf.step[i-1].tok->name : "?";
                            const char *to = pf.step[i].tok && pf.step[i].tok->name
                                                 ? pf.step[i].tok->name : "?";
                            const char *rn = pf.step[i].rel ? rel_name_of(ai, pf.step[i].rel) : "?";
                            o += (size_t)snprintf(out + o, cap - o, "%s%s -[%s%s]-> %s",
                                                  hops ? " ； " : "", fr, rn,
                                                  hops ? "" : (inherit ? "·继承" : "·传递"), to);
                        }
                        fact_neg = 0;
                        /* 给 ::der 留同一份结构化链（文本路径由 agent 记录，直答自己补） */
                        {
                            Derivation *d = &ai->last_der;
                            der_from_proof(ai, d, A, at.rid, B, &pf);
                            d->has_claim = 1;
                            der_conclude(d, pf.status, 85);
                            ai->n_der++;
                            (void)der_verify(ai, d);
                        }
                        agent_askback_arm(ai, A, at.rid, at.neg ? 1 : 0, B, 0, 2, fact_neg);
                        g_last_src = AI_SRC_RELATION;
                        ir_attention_touch(ai, &at);
                        g_irf.direct++;
                        g_irf.rewrites++;
                        return 2;
                    }
                    return 0;
                }
            }
            /* 指代优先跟**陈述主语**：已有主语时，问句不覆盖（pronoun 套件钉的就是这条）；
             * 没有主语（开局就是问句）才用问句主语兜底（bucketload/pron 用）。 */
            if (fact_neg >= 0 && !ai->last_subject[0]) aip_note_fact(ai, at.a, at.rel, at.b);
            if (fact_neg >= 0)
                agent_askback_arm(ai, A, at.rid, at.neg ? 1 : 0, B, 0, 2, fact_neg);
            ai->last_q_rid = at.rid;
            ai->last_q_neg = at.neg ? 1 : 0;
            {
                size_t qbl = strlen(at.b);
                if (qbl >= sizeof ai->last_q_b) qbl = sizeof ai->last_q_b - 1;
                memcpy(ai->last_q_b, at.b, qbl);
                ai->last_q_b[qbl] = 0;
            }
            g_last_src = AI_SRC_RELATION;
            ir_attention_touch(ai, &at);
            g_irf.direct++;
            g_irf.rewrites++;
            return 2;
        }
    }
    if (!strcmp(in, out)) { g_irf.same++; return 0; }
    g_irf.rewrites++;
    if (getenv("AIP_IRFRONT_DBG"))
        fprintf(stderr, "[irfront] %s => %s\n", in, out);
    mkdir("_t", 0755);
    FILE *f = fopen("_t/ir_front_stats.tsv", "ab");
    if (f) { fprintf(f, "%ld\t%s\t%s\n", (long)time(NULL), in, out); fclose(f); }
    return 1;
}

extern const char *g_aip_model_path;   /* main.c 里设置；给 `::irfront ab` 建临时脑用 */

static inline int irfront_ab_cmd(AI *ai, const char *path) {
    (void)ai;
    if (!path || !*path) { printf("[IR A/B] 用法：::irfront ab <文件>（一行一句，最多 200 行）\n"); return 1; }
    FILE *f = fopen(path, "r");
    if (!f) { printf("[IR A/B] 打不开文件：%s\n", path); return 1; }
    Agent *A = agent_new(NULL, NULL, NULL);
    Agent *B = agent_new(NULL, NULL, NULL);
    if (!A || !B || !g_aip_model_path) {
        if (A) agent_free(A);
        if (B) agent_free(B);
        fclose(f);
        printf("[IR A/B] 临时脑建不起来（缺模型路径？）\n");
        return 1;
    }
    AI *na = ai_load_file(g_aip_model_path);
    AI *nb = ai_load_file(g_aip_model_path);
    if (!na || !nb) {
        if (na) ai_free(na);
        if (nb) ai_free(nb);
        agent_free(A); agent_free(B); fclose(f);
        printf("[IR A/B] 模型加载失败：%s\n", g_aip_model_path);
        return 1;
    }
    ai_free(A->brain); A->brain = na;
    ai_free(B->brain); B->brain = nb;
    char line[512];
    int n = 0, cmp = 0, changed = 0, skipped = 0;
    double t0 = 0, t1 = 0;
    mkdir("_t", 0755);
    FILE *led = fopen("_t/ir_front_ab.tsv", "wb");
    while (fgets(line, sizeof line, f) && n < 200) {
        size_t l = strlen(line);
        while (l && (line[l-1] == '\n' || line[l-1] == '\r')) line[--l] = 0;
        if (!l || line[0] == '#') continue;
        n++;
        if (line[0] == ':') { skipped++; continue; }
        IrAtom at; char canon[512];
        int has_canon = ir_from_text(B->brain, line, &at) &&
                        (at.kind == IR_REL || at.kind == IR_QUERY);
        if (has_canon) ir_render(&at, canon, sizeof canon);
        else snprintf(canon, sizeof canon, "%s", line);
        char oa[1024] = {0}, ob[1024] = {0};
        clock_t c0 = clock();
        (void)agent_step(A, line, oa, sizeof oa);
        clock_t c1 = clock();
        (void)agent_step(B, canon, ob, sizeof ob);
        clock_t c2 = clock();
        t0 += (double)(c1 - c0) / CLOCKS_PER_SEC;
        t1 += (double)(c2 - c1) / CLOCKS_PER_SEC;
        cmp++;
        int diff = strcmp(oa, ob) != 0;
        if (diff) changed++;
        if (led) fprintf(led, "%d\t%s\t%s\t%s\t%s\t%s\n", n, line, canon, oa, ob,
                         diff ? "差异" : "一致");
    }
    if (led) fclose(led);
    fclose(f);
    agent_free(A); agent_free(B);
    printf("[IR A/B] 比较 %d 句（跳过命令 %d）：差异 %d 句 ｜ 临时脑耗时 %.2fs / %.2fs\n",
           cmp, skipped, changed, t0, t1);
    printf("          账本：_t/ir_front_ab.tsv（每句 原文/规范文本/两侧答复/是否差异）\n");
    return 1;
}

static inline int irfront_cmd(AI *ai, const char *arg) {
    (void)ai;
    const char *p = arg ? arg : "";
    while (*p == ' ') p++;
    if (!strncmp(p, "reset", 5)) {
        memset(&g_irf, 0, sizeof g_irf);
        remove("_t/ir_front_stats.tsv");
        printf("[IR前置] 统计与命中账本已清零\n");
        return 1;
    }
    if (!strncmp(p, "ab", 2)) {
        const char *q = p + 2;
        while (*q == ' ') q++;
        return irfront_ab_cmd(ai, q);
    }
    if (!strncmp(p, "gray-report", 11)) {
        long mode = aip_policy_int("ir_front", IR_FRONT_DEFAULT);
        printf("[IR灰度] 模式=%ld（0=关 1=全开 2=灰度）｜ 尝试 %zu，灰度命中 %zu，灰度透传 %zu，回写 %zu，UNKNOWN %zu\n",
               mode, g_irf.tries, g_irf.gray, g_irf.gray_skip, g_irf.rewrites, g_irf.unknown);
        if (mode != 2) {
            printf("[IR灰度] 当前不是灰度模式（ir_front=2 才统计灰度）\n");
        } else if (g_irf.tries) {
            printf("[IR灰度] 命中率 %.1f%%，动态/无 schema 透传率 %.1f%%；差异仍需 ::irfront ab 实测\n",
                   100.0 * (double)g_irf.gray / (double)g_irf.tries,
                   100.0 * (double)g_irf.gray_skip / (double)g_irf.tries);
        }
        return 1;
    }
    if (!strncmp(p, "summary", 7)) {
        /* §7.102 汇总命中账本（只读）：条数 / 去重原文 / 最近样例 */
        FILE *f = fopen("_t/ir_front_stats.tsv", "r");
        if (!f) { printf("[IR前置] 还没有命中记录（_t/ir_front_stats.tsv 不存在）\n"); return 1; }
        char line[512];
        size_t rows = 0, uniq = 0;
        static char seen[64][256];
        char last[3][512]; size_t nl = 0;
        while (fgets(line, sizeof line, f)) {
            size_t n = strlen(line);
            while (n && (line[n-1] == '\n' || line[n-1] == '\r')) line[--n] = 0;
            if (!n) continue;
            rows++;
            const char *c1 = strchr(line, '\t');
            const char *c2 = c1 ? strchr(c1 + 1, '\t') : NULL;
            if (c1 && c2) {
                char orig[256];
                size_t ol = (size_t)(c2 - c1 - 1);
                if (ol >= sizeof orig) ol = sizeof orig - 1;
                memcpy(orig, c1 + 1, ol); orig[ol] = 0;
                int dup = 0;
                for (size_t i = 0; i < uniq; ++i) if (!strcmp(seen[i], orig)) { dup = 1; break; }
                if (!dup && uniq < 64) snprintf(seen[uniq++], sizeof seen[0], "%s", orig);
            }
            snprintf(last[nl % 3], sizeof last[0], "%s", line);
            nl++;
        }
        fclose(f);
        printf("[IR前置] 命中账本：%zu 条，去重原文 %zu 条\n", rows, uniq);
        for (size_t i = 0; i < uniq && i < 3; ++i) printf("  原文：%s\n", seen[i]);
        if (nl) printf("  最近：%s\n", last[(nl - 1) % 3]);
        return 1;
    }
    printf("[IR前置] 开关：ir_adapter=%ld ir_front=%ld（0=关 1=全开 2=灰度：仅核心关系）\n",
           aip_policy_int("ir_adapter", 1), aip_policy_int("ir_front", IR_FRONT_DEFAULT));
    printf("[IR前置] 本进程：尝试 %zu，回写 %zu，UNKNOWN %zu，原样 %zu，命令跳过 %zu，灰度命中 %zu，灰度透传 %zu，直接答 %zu\n",
           g_irf.tries, g_irf.rewrites, g_irf.unknown, g_irf.same, g_irf.cmds,
           g_irf.gray, g_irf.gray_skip, g_irf.direct);
    printf("          命中账本：_t/ir_front_stats.tsv（有回写才追加）\n");
    return 1;
}

/* `::ir <文本>`：只读对照，不喂给理解管线，也不写图。 */
static inline int ir_cmd(AI *ai, const char *arg) {
    if (!arg || !*arg) {
        printf("[IR] 用法：::ir <一句话|::命令>（只读；text→IR→规范文本）\n");
        return 1;
    }
    long on = aip_policy_int("ir_adapter", 1);
    if (!on) {
        printf("[IR] 适配器关（ir_adapter=0）：保持旧行为，直接走分词/理解\n");
        return 1;
    }
    IrAtom at;
    int ok = ir_from_text(ai, arg, &at);
    char back[512];
    ir_render(&at, back, sizeof back);
    printf("[IR] kind=%s", ir_kind_name(at.kind));
    if (at.kind == IR_CMD) printf(" cmd=%s", at.cmd);
    if (at.kind == IR_REL || at.kind == IR_QUERY)
        printf(" a=%s rel=%s b=%s neg=%d q=%d", at.a, at.rel, at.b, at.neg, at.q);
    if (at.kind == IR_UNKNOWN) printf(" note=%s", at.note);
    printf("\n[IR→文本] %s\n", back);
    if (!ok) return 0;
    return 1;
}

/* §7.098 只读双跑对照：原文 → IR → 规范文本 → IR，再对同一关系问题做只读求解，
 * 比较两边的原子与真值。**不写图、不改理解管线**。 */
static inline int ir_atom_equal(const IrAtom *x, const IrAtom *y) {
    if (!x || !y || x->kind != y->kind) return 0;
    if (x->kind == IR_CMD) return !strcmp(x->cmd, y->cmd);
    if (x->kind == IR_REL || x->kind == IR_QUERY)
        return !strcmp(x->a, y->a) && !strcmp(x->rel, y->rel) && !strcmp(x->b, y->b)
               && x->neg == y->neg && x->q == y->q;
    return 1;
}

/* 只读求解：0=能解（truth 带回 +1/-1/0），1=缺词/缺关系（未知），2=结构不对 */
static inline int ir_solve(AI *ai, const IrAtom *at, int *truth, int *ev) {
    if (truth) *truth = 0;
    if (ev) *ev = 0;
    if (!ai || !at || (at->kind != IR_REL && at->kind != IR_QUERY)) return 2;
    Token *a = pool_find(ai->pool, at->a);
    Token *b = pool_find(ai->pool, at->b);
    if (!a || !b) return 1;
    RelId rid = rel_id_of(ai, at->rel, 0);
    if (!rid) return 1;
    Proof pf;
    memset(&pf, 0, sizeof pf);
    rel_solve(ai, a, rid, b, at->neg ? 1 : 0, &pf);
    if (truth) *truth = pf.status;
    if (ev) {
        int direct = at->neg ? rel_direct_neg(a, rid, b) : rel_direct(a, rid, b);
        *ev = direct ? 1 : (pf.guessed ? 3 : (pf.status != 0 ? 2 : 0));
    }
    return 0;
}

static inline int irparity_cmd(AI *ai, const char *arg) {
    if (!arg || !*arg) {
        printf("[IR对照] 用法：::irparity <一句话>（原文 vs IR 回写；只读）\n");
        return 1;
    }
    long on = aip_policy_int("ir_adapter", 1);
    if (!on) {
        printf("[IR对照] 适配器关（ir_adapter=0）：不做 IR 中转\n");
        return 1;
    }
    IrAtom x;
    (void)ir_from_text(ai, arg, &x);
    char back[512];
    ir_render(&x, back, sizeof back);
    IrAtom y;
    (void)ir_from_text(ai, back, &y);
    int same = ir_atom_equal(&x, &y);
    int tx = 0, ty = 0, ex = 0, ey = 0;
    int rx = ir_solve(ai, &x, &tx, &ex);
    int ry = ir_solve(ai, &y, &ty, &ey);
    static const char *EVN[4] = {"未知", "直接", "推导", "推测"};
    printf("[IR对照] 原文 → %s ｜ 回写 → %s\n", back, ir_kind_name(y.kind));
    printf("[IR对照] 原子一致=%s", same ? "是" : "否");
    if (x.kind == IR_REL || x.kind == IR_QUERY)
        printf(" ｜ 只读真值：原文=%s(%s) / 回写=%s(%s)",
               rx ? "未知" : (tx > 0 ? "成立" : (tx < 0 ? "不成立" : "未知")), EVN[ex & 3],
               ry ? "未知" : (ty > 0 ? "成立" : (ty < 0 ? "不成立" : "未知")), EVN[ey & 3]);
    printf("\n");
    /* §7.099 不一致原因分类 + 迁移账本（默认只记不一致；`ir_migrate_all=1` 全记） */
    const char *reason = "none";
    if (x.kind != y.kind) reason = "kind";
    else if (x.kind == IR_REL || x.kind == IR_QUERY) {
        if (!strcmp(x.a, y.a) == 0) reason = "a";
        else if (!strcmp(x.rel, y.rel) == 0) reason = "rel";
        else if (!strcmp(x.b, y.b) == 0) reason = "b";
        else if (x.neg != y.neg) reason = "neg";
        else if (x.q != y.q) reason = "q";
        else if (rx != ry || tx != ty) reason = "truth";
    }
    int mismatch = same ? 0 : 1;
    if (mismatch || aip_policy_int("ir_migrate_all", 0)) {
        mkdir("_t", 0755);
        FILE *f = fopen("_t/ir_migration.tsv", "ab");
        if (f) {
            fprintf(f, "%ld\t%s\t%s\t%s\t%s\t%s\t%s\n", (long)time(NULL),
                    mismatch ? "MISMATCH" : "ok", reason, x.kind == IR_CMD ? x.cmd : back,
                    mismatch ? "≠" : "=", EVN[ex & 3], EVN[ey & 3]);
            fclose(f);
        }
        printf("[IR对照] 迁移账本：%s（reason=%s）\n", mismatch ? "已记不一致" : "已记一致", reason);
    }
    if (x.kind == IR_REL || x.kind == IR_QUERY)
        printf("[IR对照] 结论：%s\n",
               (same && rx == ry && tx == ty) ? "一致（可安全走 IR）" : "不一致（迁移清单 +1）");
    else
        printf("[IR对照] 结论：%s\n", same ? "一致（非关系原子）" : "不一致");
    return 1;
}

#endif /* IR_H */
