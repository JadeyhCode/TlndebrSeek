/* semantic_audit.h — v0.09g 收尾：**语义/生成表示的组合审计**（只读）
 * 检查 quant/neg/dim/realize/linear/discourse/score 普通标记的结构完整性；
 * 不修、不推理、不接生成；`AIP_NOSEMANTICAUDIT=1` 消融。
 */
#ifndef SEMANTIC_AUDIT_H
#define SEMANTIC_AUDIT_H
#include "token.h"
static inline int semaudit_enabled(void) {
    const char *off = getenv("AIP_NOSEMANTICAUDIT");
    return !(off && off[0]);
}
static inline void semaudit(TokenPool *p) {
    if (!p) return;
    size_t qn=0,nn=0,dn=0,rn=0,ln=0,cn=0,sn=0;
    size_t bad=0;
    for (size_t i=0;i<p->count;++i) {
        Token *t=p->tokens[i];
        if(!t||!t->name) continue;
        if(!strncmp(t->name,"[量:",5)){qn++;int ok=0;for(size_t j=0;j<t->count;++j){const AssocEntry*e=&token_assocs_ro(t)[j];if(e->main&&e->main->name&&!strncmp(e->main->name,"[域:",5))ok=1;}if(!ok)bad++;}
        else if(!strncmp(t->name,"[否:",5)){nn++;int ok=0;for(size_t j=0;j<t->count;++j){const AssocEntry*e=&token_assocs_ro(t)[j];if(e->main&&e->main->name&&!strncmp(e->main->name,"[否域:",8))ok=1;}if(!ok)bad++;}
        else if(!strncmp(t->name,"[时:",5)){dn++;int ok=0;for(size_t j=0;j<t->count;++j){const AssocEntry*e=&token_assocs_ro(t)[j];if(e->main&&e->main->name&&!strncmp(e->main->name,"[时值:",8))ok=1;}if(!ok)bad++;}
        else if(!strncmp(t->name,"[比:",5)){dn++;int l=0,r=0;for(size_t j=0;j<t->count;++j){const AssocEntry*e=&token_assocs_ro(t)[j];if(!e->main||!e->main->name)continue;if(!strncmp(e->main->name,"[比左:",8))l=1;if(!strncmp(e->main->name,"[比右:",8))r=1;}if(!(l&&r))bad++;}
        else if(!strncmp(t->name,"[模板:",8)){rn++;int ok=0;for(size_t j=0;j<t->count;++j){const AssocEntry*e=&token_assocs_ro(t)[j];if(e->main&&e->main->name&&!strncmp(e->main->name,"[文:",5))ok=1;}if(!ok)bad++;}
        else if(!strncmp(t->name,"[线性:",8)){ln++;if(strlen(t->name)<=9)bad++;}
        else if(!strncmp(t->name,"[话系:",8)){cn++;size_t k=0;for(size_t j=0;j<t->count;++j){const AssocEntry*e=&token_assocs_ro(t)[j];if(e->main&&e->main->name&&!strncmp(e->main->name,"[话:",5))k++;}if(k!=2)bad++;}
        else if(!strncmp(t->name,"[分:",5)){sn++;const char*c=strrchr(t->name,':');int v=c?atoi(c+1):-1;if(v<0||v>100)bad++;}
    }
    printf("[语义审计] 量词=%zu 否定=%zu 维度=%zu 模板=%zu 线性=%zu 话语=%zu 评分=%zu ⇒ **违规=%zu**\n",
           qn,nn,dn,rn,ln,cn,sn,bad);
}
static inline void semaudit_cmd(TokenPool *p) {
    if (!semaudit_enabled()) { printf("[语义审计] 关（AIP_NOSEMANTICAUDIT=1）\n"); return; }
    semaudit(p);
}
#endif
