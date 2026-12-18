#include <stdlib.h>
#include "world.h"
#include "print.h"
#include "art.h"
#include "render.h"

const char *bosses[6]={"LEVIATHAN","MANDRAGORA","IRON MAW","DECEIVER","ECLIPSE","HELION"};
static int valid,hp,bombs,charge,weapon,level,combo,last_tint;
static long score;
void reset_hud(void)
{
    valid=last_tint=0;
}
static void hud(int demo)
{
    int i;
    static const char *guns[]={"WIDE","BEAM","SEEK"};
    if(!valid){
        box(frame,0,0,320,16,1);
        box(frame,0,14,320,1,13);
        box(frame,0,15,320,1,9);
        for(i=0;i<3;i++) box(frame,3+i*3,3,2,8,44+i);
        display(68,3,"X");
        display(90,3,"HP");
        display(159,3,"B");
        display(251,3,"LV");
        display(282,3,demo?"DEMO":"ST");
        if(!demo) number(300,3,2,g.stage+1);
        box(frame,182,3,35,8,13);
        box(frame,183,4,33,6,1);
    }
    if(!valid || g.score!=score){
        box(frame,14,2,50,11,1);
        score=g.score;number(14,3,8,score);
    }
    if(!valid || g.combo!=combo){
        combo=g.combo;box(frame,75,3,7,9,1);number(75,3,1,combo?combo:1);
    }
    if(!valid || g.hp!=hp){
        hp=g.hp;
        for(i=0;i<6;i++){
            box(frame,106+8*i,3,7,8,i<hp?(hp<2?5:60):13);
            box(frame,106+8*i,4,6,2,i<hp?(hp<2?38:62):9);
        }
    }
    if(!valid || g.bombs!=bombs){
        box(frame,168,3,8,9,1);bombs=g.bombs;number(168,3,1,bombs);
    }
    if(!valid || g.charge!=charge){
        charge=g.charge;box(frame,184,5,32,4,1);box(frame,184,5,charge,4,8);
    }
    if(!valid || g.level!=level || g.weapon!=weapon){
        level=g.level;weapon=g.weapon;box(frame,223,3,25,9,1);
        display(223,3,guns[weapon]);box(frame,265,3,7,9,1);number(265,3,1,level);
        box(frame,223,12,48,1,weapon==WIDE?4:weapon==LASER?3:10);
    }
    if(g.t<FIELD){
        int end=g.t*5/36;
        box(frame,0,14,end,1,6);
        box(frame,end,14,2,1,3);
    }
    valid=1;
}

/* Foreground droplets, ash and stars advance faster than the map. */
static void drift(void)
{
    int i;
    for(i=0;i<18;i++){
        int x=(i*139+47)%320;
        int y=17+(((unsigned)g.t*(2+(i&3))+i*71)%181);
        Page p=frame+y*320u+x;
        *p=(i&1)?15:14;
        if(i&2) p[320]=g.stage==5?7:13;
        if(g.stage>=4) p[640]=25;
    }
}
static void beam(int x)
{
    int y,w;
    if(g.beam>=20){
        unsigned color=(g.beam&4)?5:7;
        if((unsigned)(x-1)<319){
            unsigned __far *p;
            unsigned pair=color*257;
            y=HUD_ROWS+(g.t&7);
            p=(unsigned __far *)(frame+y*320u+x-1);
            for(;y<=196;y+=8,p+=1280)
                p[0]=p[160]=p[320]=p[480]=pair;
        }else y=HUD_ROWS+(g.t&7);
        for(;y<199;y+=8) box(frame,x-1,y,2,4,color);
        return;
    }
    w=S_RAIL+(g.t&1);
    place(w,x,62);place(w,x,154);
}
static void nova(void)
{
    int i,j,x,y,r;
    if(g.bomb>14){
        int spread=(45-g.bomb)*7;
        for(i=-1;i<=1;i+=2){
            x=g.bx+spread*i;
            if((unsigned)x<320){
                place(S_RAIL+(g.t&1),x,62);
                place(S_RAIL+(g.t&1),x,154);
                place(S_BOOM+(g.bomb/2)%5,x,42+((g.bomb*29)%130));
            }
        }
    }
    for(j=0;j<2;j++){
        r=(45-g.bomb)*8-j*52;
        if(r<0) break;
        for(i=0;i<64;i+=2){
            x=g.bx+wave[i]*r/32;y=g.by+wave[(i+16)&63]*r/32;
            if((unsigned)x>=320 || y<16 || y>200) continue;
            place(j?S_SPARK:S_GEM,x,y);
        }
    }
}
static void actors(void)
{
    int i,x,y;
    if(g.stage<4){
        if(!g.death) place(S_SHADE+6,g.x+9,g.y+9);
        for(i=0;i<g.nf;i++){
            Foe *e=&g.foe[i];
            if(e->kind!=GUN)
                place(e->kind==BOSS?S_SHADE+g.stage:S_SHADE+7+e->kind,e->x+8,e->y+10);
        }
    }
    for(i=0;i<g.nf;i++){
        Foe *e=&g.foe[i];
        x=e->x;y=e->y;
        if(e->kind==BOSS){
            if(g.fall){x+=wave[g.fall*7&63]/7;y+=g.fall/3;}
            place(S_BOSS0+g.stage,x,y);
            place(S_CORE+((g.t>>2)&1),x,y);
            if(e->flash) place(S_SPARK,x,y);
        }else{
            place((g.stage==1 || g.stage==5?S_ENEMY1:g.stage==2 || g.stage==4?S_ENEMY2:S_ENEMY)+e->kind,x,y);
            if(e->flash==3) place(S_SPARK,x,y);
        }
    }
    for(i=0;i<g.nd;i++){
        Drop *d=&g.drop[i];
        place(S_ITEM+d->kind,d->x,d->y);
        if((d->age&31)<4) place(S_SPARK+1,d->x+5,d->y-5);
    }
    for(i=0;i<g.nx;i++){
        Fx *p=&g.fx[i];
        place(p->kind==2?S_GEM:p->kind?S_SPARK+p->age/2:S_BOOM+p->age/2,p->x,p->y);
    }
    if(g.beam){
        beam(g.beamx-g.beamgap);
        if(g.beamgap) beam(g.beamx+g.beamgap);
    }
    if(g.bomb) nova();
}
static void shots(int half)
{
    int i,x,y;
    for(i=0;i<g.ns;i++){
        Shot *s=&g.shot[i];
        x=s->x;y=s->y;
        if(half){x+=s->vx/2;y-=s->kind==LASER?5:s->kind==3?2:4;}
        if(s->kind==LASER) place(S_TRAIL,x,y+16);
        if(s->kind==PLASMA && (unsigned)x<319 && y>16 && y<180){
            Page glow=frame+(y+5)*320u+x;
            *glow=101;glow[320]=100;glow[640]=99;glow[1280]=98;
        }
        place(s->kind==3?S_MISSILE:S_SHOT+s->kind,x,y);
    }
}
static void ship(int x,int y)
{
    int i;
    if(!g.death && g.y>0){
        place(S_TRAIL+1,x,y+20+(g.t&1));
        place(S_JET+(g.t&1),x,y+12);
        if(g.inv && g.fall==0){
            for(i=0;i<64;i+=8)
                place(S_SPARK+2,x+wave[(i+g.t)&63]/2,y+wave[(i+16+g.t)&63]/2);
        }
        if(g.missiles){
            int d=(g.focus?13:18)+wave[(g.t>>1)&63]/12;
            place(S_POD,x-d,y+4);place(S_POD,x+d,y+4);
        }
        place(S_PLAYER+(g.bank<0?1:g.bank>0?2:0),x,y);
        if(g.focus && y>=20){
            box(frame,x-2,y-2,5,5,1);box(frame,x-1,y-1,3,3,4);
            frame[320u*y+x]=2;
        }
    }
}
static void balls(int half)
{
    int i;
    for(i=0;i<g.nb;i++){
        Ball *b=&g.ball[i];
        if(half) place(S_BULLET+b->kind,(b->x+b->vx/2)>>4,(b->y+b->vy/2)>>4);
        else place(S_BULLET+b->kind,b->x>>4,b->y>>4);
    }
}
static void signals(void)
{
    static const char *items[]={"WIDE SHOT","LASER","PLASMA","BOMB +1","ARMOR +1","MEDAL","MISSILE"};
    if(g.fall) return;
    if(g.t>FIELD-72 && g.t<FIELD){
        box(frame,44,75,232,39,1);
        box(frame,44,75,232,2,5);
        box(frame,44,112,232,2,5);
        if(g.t&8){
            display(60,91,">>>"); display(243,91,"<<<");
        }
        display(121,83,"W A R N I N G");
        display(132,99,bosses[g.stage]);
    }else if(g.bossmax){
        int w=(int)(g.foe[0].hp*294L/g.bossmax);
        /* The third lamp lights on the very tick HELION becomes vulnerable. */
        if(g.stage==5 && g.foe[0].age<62){
            int i,age=g.foe[0].age;
            box(frame,236,25,81,13,1);
            display(239,27,"OSPAGGI");
            for(i=1;i<=3;i++){
                int t=age-15*i;
                box(frame,276+i*10,28,8,7,t<0?13:t<6?2:4);
            }
        }
        box(frame,11,17,298,5,1);
        box(frame,13,18,w,3,36);box(frame,13,18,w,1,38);
    }
    if(g.notice_t){
        int x=g.x-25,y=g.y-28-(36-g.notice_t)/3;
        if(y<28) y=g.y+20;
        if(x<3)x=3;
        if(x>258)x=258;
        display(x,y,items[g.notice]);
    }
}
/* The world clock stays at 35 Hz. Only the presentation advances
 * half a tick, with no extra hits, spawns, RNG, inputs or audio steps. */
static int smooth;
static void foreground(void)
{
    int i;
    int load=g.ns+g.nb;
    smooth=g.death || g.fall ? 0 : load>28 || g.bomb ? 1 : 2;
    if(smooth<2) shots(0);
    if(smooth){
        patches_reset();
        patch_save(g.x-28,g.y-22,56,56);
        if(smooth==2){
            for(i=0;i<g.ns;i++){
                Shot *s=&g.shot[i];
                if(s->kind==LASER) patch_save(s->x-4,s->y-15,8,41);
                else patch_save(s->x-6,s->y-10,16,20);
            }
            for(i=0;i<g.nb;i++){
                Ball *b=&g.ball[i];
                patch_save((b->x>>4)-7,(b->y>>4)-7,16,15);
            }
        }
    }
    if(smooth==2) shots(0);
    ship(g.x,g.y);
    balls(0);
}

int between(int key)
{
    Page save;
    int x,y;
    if(!smooth) return 0;
    flight_path(key,&x,&y);
    if(x==g.x && y==g.y && (smooth<2 || !(g.ns+g.nb))) return 0;
    save=frame;frame=base;
    if(smooth==2) shots(1);
    ship((g.x+x)/2,(g.y+y)/2);
    balls(smooth==2);
    signals();
    frame=save;
    return 1;
}
int render(int demo,int interpolate,unsigned start)
{
    int light=g.bomb>40?16:g.bomb>33?6:g.fall>=54 && g.fall<61?21:0;
    if(!scroll_frame(g.t+g.fall*3,interpolate,start)) return 0;
    if(light!=last_tint){tint(light);last_tint=light;}
    drift();actors();foreground();signals();hud(demo);
    return 1;
}
