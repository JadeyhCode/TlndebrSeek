/* episode.h — v0.09h 第一刀：**episode 显式记录与检索键**
 * `[集:<id>]` 普通标记；`[集项:<词>]` 普通边表示片段内容。
 * `::episode set <id> <项...>`、show、stats；只读记录，不压缩；`AIP_NOEPISODE=1` 消融。
 */
#ifndef EPISODE_H
#define EPISODE_H
#include "token.h"
static inline int episode_enabled(void) { const char *o=getenv("AIP_NOEPISODE"); return !(o&&o[0]); }
static inline void episode_set(TokenPool *p,const char *id,char items[][64],int n){
    if(!p||!episode_enabled()||!id||!*id||n<=0)return;
    char nm[96]; snprintf(nm,sizeof nm,"[集:%.60s]",id);
    Token *e=pool_token_intern(p,nm); if(!e)return;
    e->birth_tick=0;e->last_touch_tick=0;e->next_seq=0;
    for(int i=0;i<n;++i){char im[96];snprintf(im,sizeof im,"[集项:%.60s]",items[i]);Token *t=pool_token_intern(p,im);if(!t)continue;
        t->birth_tick=0;t->last_touch_tick=0;int dup=0;for(size_t j=0;j<e->count;++j)if(token_assocs_ro(e)[j].main==t)dup=1;
        if(!dup&&token_add_assoc_ex(e,t,NULL)==0){AssocEntry*x=&token_assocs(e)[e->count-1];x->role=ASSOC_ROLE_NONE;x->hits=1;x->birth_tick=0;x->last_touch_tick=0;x->n_tset=0;}}
    printf("[集] 记录 %s，%d 项（普通标记，不压缩）\n",id,n);
}
static inline void episode_find(TokenPool *p,const char *item){
    if(!p||!item||!*item)return;
    char want[96]; snprintf(want,sizeof want,"[集项:%.60s]",item);
    size_t hits=0;
    printf("[集] 检索 %s：",item);
    for(size_t i=0;i<p->count;++i){Token*e=p->tokens[i];if(!e||!e->name||strncmp(e->name,"[集:",5))continue;
        int hit=0;for(size_t j=0;j<e->count;++j){const AssocEntry*x=&token_assocs_ro(e)[j];if(x->main&&x->main->name&&!strcmp(x->main->name,want))hit=1;}
        if(hit){const char*id=e->name+5;size_t il=strlen(id);if(il&&id[il-1]==']')il--;printf("%s%.*s",hits?" ":"",(int)il,id);hits++;}}
    if(!hits)printf("-（0 命中）");else printf("（%zu 命中）",hits);
    printf("\n");
}
static inline int episode_has(Token *e,const char *item){char want[96];snprintf(want,sizeof want,"[集项:%.60s]",item);for(size_t j=0;j<e->count;++j){const AssocEntry*x=&token_assocs_ro(e)[j];if(x->main&&x->main->name&&!strcmp(x->main->name,want))return 1;}return 0;}
static inline void episode_support(TokenPool*p,const char*aa,const char*bb){
    if(!p||!aa) return;
    size_t sup=0,ca=0,cb=0,ne=0;
    for(size_t i=0;i<p->count;++i){
        Token*e=p->tokens[i];
        if(!e||!e->name||strncmp(e->name,"[集:",5))continue;
        ne++;
        int a=episode_has(e,aa),b=bb?episode_has(e,bb):0;
        if(bb){if(a&&b)sup++;else if(a)ca++;else if(b)cb++;}
        else if(a)sup++;
    }
    if(bb)printf("[集] 支持 %s+%s：support=%zu 反例A=%zu 反例B=%zu 总=%zu\n",aa,bb,sup,ca,cb,ne);
    else printf("[集] 支持 %s：support=%zu 反例A=0 反例B=0 总=%zu\n",aa,sup,ne);
}
static inline void episode_index(TokenPool*p,int prune){
    if(!p) return;
    char keys[128][32];size_t cnt[128]={0},nk=0;char items[256][64];size_t ni=0;
    for(size_t i=0;i<p->count;++i){Token*e=p->tokens[i];if(!e||!e->name||strncmp(e->name,"[集:",5))continue;
        for(size_t j=0;j<e->count;++j){const AssocEntry*x=&token_assocs_ro(e)[j];if(!x->main||!x->main->name||strncmp(x->main->name,"[集项:",8))continue;
            const char*b=x->main->name+8;size_t bl=strlen(b);if(bl&&b[bl-1]==']')bl--;char it[64];snprintf(it,sizeof it,"%.*s",(int)bl,b);
            int dup=0;for(size_t k=0;k<ni;++k)if(!strcmp(items[k],it))dup=1;if(dup||ni>=256)continue;snprintf(items[ni++],sizeof items[ni],"%s",it);
            for(size_t q=0;q+1<strlen(it);++q){char mk[32];snprintf(mk,sizeof mk,"[合:%02x%02x]",(unsigned char)it[q],(unsigned char)it[q+1]);
                if(!pool_find(p,mk)) continue;
                size_t kk=0;
                for(;kk<nk;++kk) if(!strcmp(keys[kk],mk)) break;
                if(kk==nk&&nk<128) snprintf(keys[nk++],sizeof keys[nk],"%s",mk);
                if(kk<nk) cnt[kk]++;
                break;}
        }}
    size_t one=0;for(size_t k=0;k<nk;++k)if(cnt[k]==1)one++;
    printf("[集] %s：键=%zu 项=%zu 唯一键桶=%zu 可剪枝=%zu（只读索引）\n",prune?"prune":"index",nk,ni,nk,one);
}
static inline void episode_audit(TokenPool*p){
    if(!p) return;
    size_t ne=0,ni=0,bad=0;
    for(size_t i=0;i<p->count;++i){Token*e=p->tokens[i];if(!e||!e->name||strncmp(e->name,"[集:",5))continue;ne++;size_t k=0;
        for(size_t j=0;j<e->count;++j){const AssocEntry*x=&token_assocs_ro(e)[j];if(!x->main||!x->main->name||strncmp(x->main->name,"[集项:",8))continue;k++;const char*b=x->main->name+8;size_t bl=strlen(b);if(bl<=1||b[bl-1]!=']')bad++;}
        ni+=k;if(k==0)bad++;}
    printf("[集] 审计：episode=%zu 项=%zu ⇒ **违规=%zu**\n",ne,ni,bad);
}
static inline void episode_cmd(TokenPool *p,const char *arg){
    if(!p) return;
    if(!episode_enabled()){printf("[集] 关（AIP_NOEPISODE=1）\n");return;}
    if(!arg||!arg[0]||!strcmp(arg,"stats")||!strcmp(arg,"yield")){
        size_t ne=0,items=0,uniq=0;char seen[256][64];
        for(size_t i=0;i<p->count;++i){Token*e=p->tokens[i];if(!e||!e->name||strncmp(e->name,"[集:",5))continue;ne++;
            for(size_t j=0;j<e->count;++j){const AssocEntry*x=&token_assocs_ro(e)[j];if(!x->main||!x->main->name||strncmp(x->main->name,"[集项:",8))continue;items++;
                const char*b=x->main->name+8;size_t bl=strlen(b);if(bl&&b[bl-1]==']')bl--;char tmp[64];snprintf(tmp,sizeof tmp,"%.*s",(int)bl,b);
                int f=0;for(size_t k=0;k<uniq;++k)if(!strcmp(seen[k],tmp))f=1;if(!f&&uniq<256)snprintf(seen[uniq++],sizeof seen[uniq],"%s",tmp);}}
        printf("[集] episode=%zu 项=%zu 唯一=%zu 可压缩=%zu（只读记录，不压缩）\n",ne,items,uniq,items-uniq);
        return;
    }
    if(strncmp(arg,"set ",4)==0){char buf[512];snprintf(buf,sizeof buf,"%s",arg+4);char *sv=NULL;char *id=strtok_r(buf," ",&sv);if(!id){printf("[集] 用法：::episode set <id> <项...>\n");return;}char it[32][64];int n=0;char *w;while((w=strtok_r(NULL," ",&sv))&&n<32)snprintf(it[n++],sizeof it[n],"%s",w);episode_set(p,id,it,n);return;}
    if(!strcmp(arg,"audit")){episode_audit(p);return;}
    if(!strcmp(arg,"index")||!strcmp(arg,"prune")){episode_index(p,!strcmp(arg,"prune"));return;}
    if(strncmp(arg,"support ",8)==0){char a[64]={0},b[64]={0};int n=sscanf(arg+8,"%63s %63s",a,b);if(n<1){printf("[集] 用法：::episode support <项> [项]\n");return;}episode_support(p,a,n>=2?b:NULL);return;}
    if(strncmp(arg,"find ",5)==0){episode_find(p,arg+5);return;}
    if(strncmp(arg,"show ",5)==0){char nm[96];snprintf(nm,sizeof nm,"[集:%.60s]",arg+5);Token*e=pool_find(p,nm);if(!e){printf("[集] 没有 %s\n",arg+5);return;}printf("[集] %s：",arg+5);int any=0;for(size_t i=0;i<e->count;++i){const AssocEntry*x=&token_assocs_ro(e)[i];if(!x->main||!x->main->name||strncmp(x->main->name,"[集项:",8))continue;const char*b=x->main->name+8;size_t bl=strlen(b);if(bl&&b[bl-1]==']')bl--;printf("%s%.*s",any?" ":"",(int)bl,b);any=1;}if(!any)printf("-");printf("\n");return;}
    printf("[集] 用法：::episode set/show/stats\n");
}
#endif
