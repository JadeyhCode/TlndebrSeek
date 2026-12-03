/* releasetags.h — v0.09i 第八刀：**发布标签清单（只读）**
 * `::releasetags [gitdir]` 读 `.git/packed-refs` 与 `.git/refs/tags`，列 V* 标签；
 * 不执行 git、不改仓库；`AIP_NORELEASETAGS=1` 消融。
 */
#ifndef RELEASETAGS_H
#define RELEASETAGS_H
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <dirent.h>
static inline int releasetags_enabled(void){const char*o=getenv("AIP_NORELEASETAGS");return !(o&&o[0]);}
static inline void releasetags_cmd(const char*gitdir){
    if(!releasetags_enabled()){printf("[标签] 关（AIP_NORELEASETAGS=1）\n");return;}
    if(!gitdir||!*gitdir)gitdir=".git";
    char path[512];size_t n=0;
    snprintf(path,sizeof path,"%s/packed-refs",gitdir);
    FILE*f=fopen(path,"rb");
    if(f){char line[512];while(fgets(line,sizeof line,f)){char*p=strstr(line,"refs/tags/");if(!p)continue;p+=10;char*e=p;while(*e&&*e!='\n'&&*e!='\r')e++;*e=0;if(p[0]=='V'&&n<128){printf("%s%s",n?" ":"",p);n++;}}fclose(f);}
    snprintf(path,sizeof path,"%s/refs/tags",gitdir);
    DIR*d=opendir(path);
    if(d){struct dirent*de;while((de=readdir(d))&&n<128){if(de->d_name[0]!='V')continue;printf("%s%s",n?" ":"",de->d_name);n++;}closedir(d);}
    if(!n){printf("[标签] %s：没有 V* 标签\n",gitdir);return;}
    printf("\n[标签] %s：共 %zu 个 V* 标签（只读；当前 AIP_VERSION=%s）\n",gitdir,n,AIP_VERSION);
}
#endif
