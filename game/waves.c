#include <stdlib.h>
#include "world.h"
#include "audio.h"

const signed char wave[64]={
0,3,6,9,12,15,18,20,23,25,27,28,30,31,31,32,
32,32,31,31,30,28,27,25,23,20,18,15,12,9,6,3,
0,-3,-6,-9,-12,-15,-18,-20,-23,-25,-27,-28,-30,-31,-31,-32,
-32,-32,-31,-31,-30,-28,-27,-25,-23,-20,-18,-15,-12,-9,-6,-3};
const unsigned char radius[9]={8,10,7,16,10,8,17,28,42};

/* 24 sorties per route. Negative signs mirror a formation across the river.
 * Sorties 10 to 13 are the sentinel engagement, 24 is the approach. */
static const signed char routes[6][24]={
 { 1,-1, 2, 3,-4, 5,-2, 6, 7, 9,0, 0,0, 4, 8,-3, 6,10, 1,-7,11,-5, 8,0},
 {-2, 4,-5, 1, 8, 3,12,-6,10, 9,0,-1,0, 5,12,-4, 7,-8, 6, 3,13, 2,-7,0},
 { 3, 6,-1, 7,11, 2,-6, 5,13, 9,0, 4,0,11,-7, 6,14, 8, 3,10,-6,13, 5,0},
 { 4,10,-4, 8,12, 5,14,-3, 2, 9,1, 0,0,10,-2, 8,12,-4,14,11, 7,-8,13,0},
 { 5,12, 6,-8,13,-5, 7,11,14, 9,0,12,0, 8,15, 3,11,-7,10,14,-5,12,15,0},
 { 8,-7,11,10,-6,13,14,-5,15, 9,4,-1,0,15,12,14,-8,13, 6,11,-7,14,15,0}
};

static void spawn(int kind,int x,int y,int vx,int mode,int loot)
{
    static const int life[]={3,6,2,25,11,5,37,220,610};
    Foe *e;
    int hp;
    if(g.nf==MAXFOE) return;
    e=&g.foe[g.nf++];
    e->kind=kind;
    e->base=e->x=x; e->y=y;
    e->vx=vx; e->vy=0;
    e->age=e->flash=0; e->mode=mode; e->loot=loot;
    hp=life[kind];
    if(kind>=GUARD){
        hp+=(kind==BOSS?138:23)*g.stage;
        hp=hp/5*(4+g.diff);
        if(kind==BOSS) g.bossmax=hp;
    }else if(kind>=BOMBER) hp+=g.diff+g.stage/2;
    e->hp=hp;
    g.made++;
}

void formation(void)
{
    int block=(g.t-1)/96,f=(g.t-1)%96,n,d,side,c,k;
    if(g.t==FIELD-72){
        g.nf=g.nb=0;
        sfx(S_DANGER);
    }
    if(g.t==FIELD){ spawn(BOSS,160,-19,0,0,-1); return; }
    if(g.t>=FIELD) return;
    n=routes[g.stage][block];
    d=n<0?-1:1;
    side=d==1?0:320;
    c=80+((block*31+g.stage*51)%160);
    k=f/14;
    /* Late flanking pairs punish camping behind a column of missiles.
     * Lighter escort traffic leaves the opening and miniboss readable. */
    if(g.diff!=DIFF_VERY_EASY && block>=2 && block<23 && (block<9 || block>12) &&
       ((block+g.stage)%2==0 || g.diff>=DIFF_HARD) && f==61){
        spawn(DART,0,50,3,0,-1);
        spawn(DART,320,50,-3,0,-1);
    }
    if(block==12 && (f==0 || f==26 || f==52)){
        spawn(DRONE,42+f,8,0,1,-1);
        spawn(DRONE,278-f,8,0,-1,-1);
    }
    switch(abs(n)){
    case 1: /* staggered incoming flight */
        if(!(f%14) && k<6){
            spawn(DRONE,side+d*(68+k*35),8,0,d,k==3?MEDAL:-1);
            if(k==1 || k==4) spawn(FIGHTER,side+d*285,0,-2*d,0,-1);
        }
        break;
    case 2:
        if(!f || f==40){
            spawn(FIGHTER,58,9,2,1,-1);
            spawn(FIGHTER,262,9,-2,-1,-1);
        }
        if(f==23) spawn(BOMBER,160,4,0,0,block%3);
        break;
    case 3:
        if(!f) spawn(BOMBER,c,4,0,0,ROCKET);
        if(f==18 || f==52){
            spawn(DRONE,c-49,10,0,-1,-1);
            spawn(DRONE,c+49,10,0,1,-1);
        }
        break;
    case 4:
        if(!(f%10) && f<80) spawn(DART,side,28+f/2,d*4,0,f==30?MEDAL:-1);
        break;
    case 5:
        if(!f) for(k=-2;k<=2;k++) spawn(MINE,160+55*k,7-abs(k)*9,0,k,k? -1:MEDAL);
        if(f==59) spawn(FIGHTER,side+35*d,8,d*2,1,-1);
        break;
    case 6:
        if(!f || f==42){
            spawn(GUN,f?93:35,5,0,0,f?MEDAL:-1);
            spawn(GUN,f?227:285,5,0,0,-1);
        }
        if(f==24) spawn(FIGHTER,160,4,d,1,-1);
        break;
    case 7:
        if(!f) spawn(ELITE,c,1,d,0,block<9?NUKE:ARMOR);
        if(f==33 || f==52 || f==71) spawn(DART,side,22,d*3,0,-1);
        break;
    case 8:
        if(!f || f==26 || f==52){
            spawn(FIGHTER,34,8,2,1,-1);
            spawn(FIGHTER,286,8,-2,-1, f==26?MEDAL:-1);
        }
        break;
    case 9: if(!f) spawn(GUARD,160,-7,0,0,ARMOR); break;
    case 10:
        if(!(f%18) && f<90){
            spawn(DART,0,22+f/2,3,0,-1);
            spawn(DART,320,22+f/2,-3,0,-1);
        }
        break;
    case 11:
        if(!f){
            spawn(BOMBER,77,5,0,0,ROCKET);
            spawn(BOMBER,243,5,0,0,block%3);
        }
        if(f==49) for(k=-1;k<=1;k++) spawn(DRONE,160+k*30,8,0,1,-1);
        break;
    case 12:
        if(!(f%12)) spawn(MINE,42+((f*7)%244),8,0,k,f==24?MEDAL:-1);
        break;
    case 13:
        if(f<60 && !(f%20)){
            spawn(GUN,44+f,4,0,0,-1);
            spawn(GUN,276-f,4,0,0,-1);
        }
        if(!f) spawn(ELITE,160,-1,1,0,NUKE);
        break;
    case 14:
        if(f<76 && !(f%12)) spawn(FIGHTER,side+26*d,7,3*d,1,f==36?MEDAL:-1);
        break;
    case 15:
        if(!f){
            spawn(ELITE,72,0,1,0,ROCKET);
            spawn(ELITE,248,0,-1,0,MEDAL);
        }
        break;
    }
    /* Supply flights cross the central lane independently of kill count. */
    if(f==60 && (block==0 || block==4 || block==7 || block==13 || block==17 || block==21))
        scatter(c,22,(g.stage+block)%3);
    if(block==22 && f==70) scatter(160,22,NUKE);
}

static void aim(int x,int y,int count,int speed)
{
    int dx=g.x-x,dy=g.y-y,a=abs(dx),b=abs(dy),len,i,vx,vy;
    len=a>b?a+b/2:b+a/2;
    if(len<24) return;
    vx=dx*speed/len; vy=dy*speed/len;
    for(i=1-count;i<count;i+=2)
        emit(x,y,vx+vy*i/5,vy-vx*i/5,0);
}

static void ring(int x,int y,int offset,int stride,int speed,int kind)
{
    int i;
    for(i=0;i<64;i+=stride)
        emit(x,y,wave[(i+offset)&63]*speed/32,wave[(i+offset+16)&63]*speed/32,kind);
}

static void fan(int x,int y,int n,int offset,int speed)
{
    int i;
    for(i=-n;i<=n;i++)
        emit(x,y,wave[(offset+3*i)&63]*speed/32,wave[(offset+3*i+16)&63]*speed/32,1);
}

/* A beam locks to the player's lane before firing. The two-rail version
 * leaves a safe slot right down the middle, including at the edge. */
static void lock(int y,int gap)
{
    g.beam=52;
    g.beamx=g.x; g.beamy=y; g.beamgap=gap;
    sfx(S_DANGER);
}

static void attack(Foe *e)
{
    int a=e->age-51,p,s,x,y,q;
    if(a<0){e->y+=2;return;}
    g.phase=p=e->hp>g.bossmax*2/3?0:e->hp>g.bossmax/3?1:2;
    s=27+4*g.diff+p*3;
    q=wave[(a/(g.stage==3?2:3))&63];
    x=e->x=160+q*(g.stage==2?2:3);
    y=e->y=61+wave[((a>>1)+16)&63]/3;
    switch(g.stage){
    case 0: /* Broadside, flak, then the carrier's center cannon */
        if(!(a%43)) fan(x,y+14,2+p,0,s);
        if(a%64==21) aim(x+(a&64?31:-31),y+10,1+p,42);
        if(p && a%166==83) lock(16,0);
        break;
    case 1: /* Twin pollen spirals */
        if(!(a%18)){
            ring(x-25,y,a/3,16,s,1);
            ring(x+25,y,64-a/3,16,s,0);
        }
        if(p && a%55==21) fan(x,y,1+p,0,s+10);
        break;
    case 2: /* Siege rails and staggered turrets */
        if(!(a%120)) lock(16,30);
        if(!(a%36)) aim(x+(a&32?32:-32),y+12,3,s+9);
        if(p && a%66==21) ring(x,y,a,8,26,2);
        break;
    case 3: /* Swoop, then a crossing curtain */
        e->y=y+=((32-wave[(a>>1)&63])*p)/2;
        if(!(a%24)) fan(x,y,2+p,-q/4,s);
        if(a%43==20) aim(x,y,2+p,47);
        if(p==2 && a%144==84) lock(16,0);
        break;
    case 4: /* Staggered volleys converge on the flagship */
        if(!(a%24)) {
            fan(x-30,y+8,p+1,5,s);
            fan(x+30,y+8,p+1,-5,s);
        }
        if(a%40==12) aim(x,y,3,44);
        if(a%137==90) lock(16,p?36:0);
        break;
    case 5:
        if(!(a%22)) ring(x,y,a/4,p==2?4:8,s,1);
        if(a%31==7) fan(x,y+10,p+2,q/5,s+6);
        if(a%115==50) lock(16,p==1?0:41);
        if(p && a%50==20) aim(x,y,3,49);
        break;
    }
}

void advance(void)
{
    int i=0,a,x,y,s=26+g.stage+g.diff*4;
    Foe *e;
    while(i<g.nf){
        e=&g.foe[i];
        if(e->kind==BOSS && e->age>=29000) e->age=51;
        a=++e->age; x=e->x; y=e->y;
        if(e->flash) e->flash--;
        switch(e->kind){
        case DRONE:
            e->y+=2; e->x=e->base+wave[a&63]*e->mode/2;
            if(a==29 && (g.diff>=DIFF_HARD || ((e->base+g.stage)&1))) aim(x,y,1,s);
            break;
        case FIGHTER:
            e->x+=e->vx;
            if(a==58) e->vx=-e->vx;
            e->y+=a<70?1:3;
            if(a==36 || (a==63 && g.stage>=2)) aim(x,y,1,s+4);
            break;
        case DART:
            e->x+=e->vx; e->y+=1;
            if(a==30 && g.diff>=DIFF_NORMAL) emit(x,y,e->vx*3,s,1);
            break;
        case BOMBER:
        case ELITE:
            if(a<52 || a>123) e->y+=a>123?2:1;
            e->x=e->base+wave[(a>>1)&63]*(e->vx?1:2)/2;
            if(a==50 || a==107) aim(x,y,e->kind==ELITE?3:1,s+4);
            if(a==76) fan(x,y,e->kind==ELITE?3:2,0,s);
            break;
        case GUN:
            ++e->y;
            if(a==34 || a==76 || a==115) aim(x,y,a==76?2:1,s+3);
            break;
        case MINE:
            e->y++;
            e->x=e->base+wave[(a+10*e->mode)&63]/2;
            if(a==75){ring(x,y,e->mode*3,8,s-5,1);burst(x,y,0);e->y=250;}
            break;
        case GUARD:
            if(a<64) ++e->y;
            else if(a>315) e->y-=3;
            else{
                e->x=160+wave[(a/3)&63]*3;
                if(!(a%41)) fan(x,y+8,2+g.stage/2,0,s);
                if(a%35==21) aim(x,y,1+g.stage/2,s+5);
                if(a==187 && g.stage>1) lock(16,0);
            }
            break;
        case BOSS: attack(e); break;
        }
        if(e->x<-30 || e->x>350 || e->y>226 || e->y<-38)
            *e=g.foe[--g.nf];
        else i++;
    }
}
