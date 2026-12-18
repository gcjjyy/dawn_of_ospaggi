#include <stdio.h>
#include <stddef.h>
#include "world.h"
#include "record.h"

Record record;
int save_error;

static unsigned check(Record *p)
{
    unsigned i,c=0x45da;
    unsigned char *a=(unsigned char *)p;
    for(i=0;i<offsetof(Record,checksum);i++) c=c*31u+a[i];
    return c;
}
static int read_one(const char *name)
{
    Record p;
    FILE *f=fopen(name,"rb");
    int ok;
    if(!f) return 0;
    ok=fread(&p,1,sizeof p,f)==sizeof p;
    fclose(f);
    if(!ok || check(&p)!=p.checksum || p.stage>STAGES ||
       p.diff<DIFF_VERY_EASY || p.diff>DIFF_VERY_HARD ||
       p.gun>2 || p.level>4 || p.missiles>2 || p.hp>6 || p.bombs>5 ||
       (p.stage && (!p.hp || !p.level || p.stage<2)) || p.charge>31 || p.score<0 || p.best<0) return 0;
    record=p;return 1;
}
void read_record(void)
{
    if(!read_one("DAWN.SAV")) read_one("DAWN.BAK");
}
void restore(void)
{
    g.score=record.score;g.hp=record.hp;g.bombs=record.bombs;
    g.weapon=record.gun;g.level=record.level;
    g.missiles=record.missiles;g.charge=record.charge;
}
void save_record(int next)
{
    int ok;
    FILE *f;
    if(g.score>record.best) record.best=g.score;
    else if(!next) return;
    if(next){
        record.stage=(unsigned char)next;
        record.score=g.score;record.diff=(signed char)g.diff;
        record.gun=(unsigned char)g.weapon;record.level=(unsigned char)g.level;
        record.missiles=(unsigned char)g.missiles;
        record.hp=(unsigned char)g.hp;record.bombs=(unsigned char)g.bombs;
        record.charge=(unsigned char)g.charge;
    }
    record.checksum=check(&record);
    save_error=1;
    f=fopen("DAWN.NEW","wb");
    if(!f) return;
    ok=fwrite(&record,1,sizeof record,f)==sizeof record;
    if(fclose(f) || !ok) return;
    f=fopen("DAWN.SAV","rb");
    if(f){
        fclose(f);
        remove("DAWN.BAK");
        if(rename("DAWN.SAV","DAWN.BAK")) return;
    }
    if(!rename("DAWN.NEW","DAWN.SAV")) save_error=0;
}
