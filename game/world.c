#include <stdlib.h>
#include <string.h>
#include "world.h"
#include "audio.h"

World g;

static int clamp(int v,int lo,int hi)
{
    return v<lo?lo:v>hi?hi:v;
}
void revive(void)
{
    g.hp=g.diff==DIFF_VERY_EASY?6:6-g.diff;
    g.inv=105;
    g.death=g.nb=g.beam=g.combo=g.chain=0;
    g.x=160; g.y=165;
    g.level=3;g.missiles=1;
    g.bombs=g.diff==DIFF_VERY_EASY?4:3;
    g.score=0;
}
void launch(int stage,int diff,int carry)
{
    int level=g.level,gun=g.weapon,missiles=g.missiles,hp=g.hp,bombs=g.bombs,charge=g.charge;
    long score=g.score;
    memset(&g,0,sizeof g);
    g.stage=stage; g.diff=diff;
    revive();
    g.inv=52;
    if(carry){
        g.weapon=gun;g.level=level;g.missiles=missiles;
        g.hp=clamp(hp+1,diff==DIFF_VERY_HARD?3:4,6);g.bombs=clamp(bombs+1,2,5);
        g.score=score;g.charge=charge;
    }else{
        g.level=stage?3:2;g.missiles=stage?1:0;
    }
}

void burst(int x,int y,int kind)
{
    int i,n=kind?1:4;
    for(i=0;i<n && g.nx<MAXFX;i++){
        Fx *p=&g.fx[g.nx++];
        p->x=x;p->y=y;p->age=0;
        p->kind=i?2:kind;
        p->vx=wave[(g.t+21*i)&63]/10;
        p->vy=wave[(g.t+21*i+16)&63]/10;
    }
}
void scatter(int x,int y,int item)
{
    Drop *d;
    if(g.nd>=MAXDROP || item<0) return;
    d=&g.drop[g.nd++];
    d->x=clamp(x,13,306); d->y=y;
    d->kind=item; d->age=0;
}
void emit(int x,int y,int vx,int vy,int kind)
{
    Ball *b;
    if(g.nb==MAXBALL || g.bomb || y>195) return;
    if(g.diff<=DIFF_EASY && g.nb>=(g.diff==DIFF_EASY?26:16)) return;
    b=&g.ball[g.nb++];
    b->x=x*16; b->y=y*16; b->kind=kind;
    b->vx=vx; b->vy=vy; b->graze=0;
}

static void note(int n)
{
    g.notice=n; g.notice_t=36;
}
static void energy(int n)
{
    g.charge+=n;
    if(g.charge>=32){
        g.charge-=32;
        if(g.bombs<5) g.bombs++;
        else g.score+=5000;
        note(NUKE);sfx(S_POWER);
    }
}
static void pickup(int item)
{
    switch(item){
    case MEDAL:
        g.score+=500L*(g.combo+1);
        g.medals++; energy(4);
        break;
    case NUKE: g.bombs=clamp(g.bombs+1,1,5);break;
    case ARMOR:g.hp=clamp(g.hp+1,1,6);g.inv=48;break;
    case ROCKET:g.missiles=clamp(g.missiles+1,1,2);break;
    default:
        g.weapon=item;
        if(g.level<4) g.level++;
        else g.score+=1500;
    }
    g.score+=250;
    note(item);
    sfx(S_POWER);
}
static void drops(void)
{
    int i=0,dx,dy;
    while(i<g.nd){
        Drop *d=&g.drop[i];
        dx=g.x-d->x;dy=g.y-d->y;
        d->age++;
        if(abs(dx)<15 && abs(dy)<15){
            pickup(d->kind);
            *d=g.drop[--g.nd];continue;
        }
        if(d->y>209){*d=g.drop[--g.nd];continue;}
        if(d->kind<=PLASMA && !(d->age%52)) d->kind=(d->kind+1)%3;
        if(abs(dx)+abs(dy)<(d->kind==MEDAL?94:40)){
            d->x+=clamp(dx,-4,4); d->y+=clamp(dy,-4,4);
        }else{
            d->y+=d->age<10?-1:1;
            if(!(d->age&1)) d->x=clamp(d->x+((d->age&32)?1:-1),10,309);
        }
        ++i;
    }
}

static void fire(int x,int vx,int kind,int power)
{
    Shot *p;
    if(g.ns==MAXSHOT) return;
    p=&g.shot[g.ns++];
    p->x=g.x+x; p->y=g.y-(kind==3?0:10);
    p->vx=vx; p->kind=kind; p->power=power;
}
int flight_path(int key,int *x,int *y)
{
    int h=((key&GO_R)!=0)-((key&GO_L)!=0),v=((key&GO_D)!=0)-((key&GO_U)!=0);
    int rate=(key&FOCUS)?2:(h && v?3:4);
    *x=clamp(g.x+h*rate,12,307);
    *y=clamp(g.y+v*rate,29,185);
    return h;
}

static void pilot(int key)
{
    int l=g.level,k;
    g.focus=(key&FOCUS)!=0;
    g.bank=flight_path(key,&g.x,&g.y);
    if((key&BOMB) && !g.bomb && g.bombs){
        g.bombs--;
        g.bomb=45; g.inv=70;g.bx=g.x;g.by=g.y;
        for(k=0;k<g.nb && k<8;k++)
            burst(g.ball[k].x>>4,g.ball[k].y>>4,1);
        g.score+=g.nb*50;
        g.nb=g.beam=0;
        sfx(S_BOMB);
    }
    if(g.reload) g.reload--;
    if(g.homing) g.homing--;
    if(!(key&FIRE)) return;
    if(!g.reload){
        if(g.weapon==LASER){
            if(l==1) fire(0,0,LASER,5);
            else for(k=-1;k<=1;k+=2) fire(k*(g.focus?3:6),0,LASER,l+1);
            g.reload=4;
        }else if(g.weapon==PLASMA){
            fire(0,0,PLASMA,l+1);
            if(l>=2) for(k=-1;k<=1;k+=2) fire(k*9,k*2,PLASMA,l-1);
            g.reload=6;
        }else{
            fire(0,0,WIDE,2);
            if(l>=2) for(k=-1;k<=1;k+=2){
                fire(k*6,k*(g.focus?1:2),WIDE,l==4?2:1);
                if(l>=3) fire(k*12,k*(g.focus?2:4),WIDE,1);
            }
            g.reload=5;
        }
        if(!(g.t&4)) sfx(g.weapon==LASER?S_LASER:S_FIRE);
    }
    if(g.missiles && !g.homing){
        fire(-17,-2,3,5);fire(17,2,3,5);
        g.homing=g.missiles==2?15:23;
    }
}

static void hit(void)
{
    if(g.inv) return;
    g.inv=80;g.hits++;g.hp--;g.combo=g.chain=0;
    if(g.level>1) g.level--;
    burst(g.x,g.y,0);
    if(!g.hp){g.death=1;sfx(S_DOWN);}
    else sfx(S_HIT);
}
static void hazards(void)
{
    int i=0,dx,dy;
    while(i<g.nb){
        Ball *b=&g.ball[i];
        b->x+=b->vx;b->y+=b->vy;
        dx=abs((b->x>>4)-g.x);dy=abs((b->y>>4)-g.y);
        if(b->x<0 || b->x>=5120 || b->y<192 || b->y>=3248){
            *b=g.ball[--g.nb]; continue;
        }
        if(!g.inv && dx<14 && dy<14){
            int r=b->kind==2?6:5;
            if(dx<r && dy<r && dx+dy<=r+1){
                hit();
                *b=g.ball[--g.nb];continue;
            }
            if(!b->graze){
                b->graze=1;g.graze++;g.score+=120;
                burst(g.x,g.y+4,1);energy(1);
            }
        }
        i++;
    }
    if(g.beam){
        --g.beam;
        if(g.beam==19) sfx(S_LASER);
        if(g.beam && g.beam<20 && abs(abs(g.x-g.beamx)-g.beamgap)<8) hit();
    }
    if(!g.inv) for(i=0;i<g.nf;i++){
        Foe *e=&g.foe[i];
        int w=radius[e->kind];
        if(abs(g.x-e->x)<w && abs(g.y-e->y)<w*2/3+2){hit();break;}
    }
}
static void destroy(int i)
{
    Foe *e=&g.foe[i];
    int x=e->x,y=e->y,k=e->kind;
    static const int value[]={100,200,120,600,350,180,850,4000,12000};
    if(g.combo<9) ++g.combo;
    g.chain=84;
    g.score+=(long)value[k]*g.combo;
    ++g.kills;
    burst(x,y,0);
    if(k>=GUARD){
        g.nb=0;g.beam=0;
        burst(x+19,y-6,0);burst(x-17,y+8,0);
        if(k==BOSS){
            g.fall=1; g.bx=x;g.by=y;g.bomb=g.ns=g.nd=0;
            g.inv=150;
            return;
        }
        scatter(x-40,y,NUKE);scatter(x+40,y,ROCKET);
    }
    scatter(x,y,e->loot);
    sfx(S_BLAST);
    *e=g.foe[--g.nf];
}
static void steer(Shot *p)
{
    int j,dx=0,best=500;
    for(j=0;j<g.nf;j++){
        Foe *e=&g.foe[j];
        int dist=p->y-e->y;
        if(dist<0) continue;
        dist+=abs(e->x-p->x);
        if(dist<best){best=dist;dx=e->x-p->x;}
    }
    p->vx=clamp(dx,p->vx-2,p->vx+2);
    p->vx=clamp(p->vx,-6,6);
}
static void impacts(void)
{
    int i,j,dx,dy,r;
    for(i=0;i<g.ns;){
        Shot *p=&g.shot[i];
        if(p->kind>=PLASMA) steer(p);
        p->x+=p->vx;
        p->y-=p->kind==LASER?10:p->kind==3?5:8;
        if(p->x<0 || p->x>319 || p->y<10){
            *p=g.shot[--g.ns]; continue;
        }
        for(j=0;j<g.nf;j++){
            Foe *e=&g.foe[j];
            /* Only fully emerged targets intercept fire. */
            if(e->y<29 || (e->kind==GUARD && e->age<55) ||
               (e->kind==BOSS && e->age<45)) continue;
            r=radius[e->kind];
            dx=abs(e->x-p->x);
            if(dx>r+2) continue;
            dy=abs(e->y-p->y);
            if(dy>r*2/3+6) continue;
            e->hp-=p->power;
            if(e->kind==BOSS && dx<=10) e->hp-=p->power/2;
            if(!e->flash) burst(p->x,p->y-4,1);
            e->flash=3;
            break;
        }
        if(j<g.nf) *p=g.shot[--g.ns];
        else i++;
    }
    for(i=g.nf-1;i>=0;--i){
        Foe *e=&g.foe[i];
        if(g.bomb && !(g.bomb%4) && e->y>=15){
            e->hp-=e->kind==BOSS?6:10;e->flash=3;
            burst(e->x+wave[g.bomb&63]/2,e->y,1);
        }
        if(e->hp<=0) destroy(i);
    }
}
int step(int key)
{
    int i;
    for(i=0;i<g.nx;){
        Fx *p=&g.fx[i];
        if(p->kind==2){p->x+=p->vx;p->y+=p->vy;}
        if(++p->age>=(p->kind==1?6:12)) *p=g.fx[--g.nx];
        else ++i;
    }
    if(g.death) return ++g.death>36?LOST:PLAYING;
    if(g.fall){
        i=++g.fall;
        if(i<58 && i%3==0){
            burst(g.bx+wave[(i*19)&63],g.by+wave[(i*7)&63]*2/3,0);
            if(i&1) sfx(S_BLAST);
        }
        if(i==58){g.nf=0;sfx(S_BOMB);}
        if(i>70) g.y-=5;
        if(i==115){
            g.bonus=g.hp*1000+g.bombs*500+g.medals*400+(g.hits?0:10000);
            g.score+=g.bonus;
            return WON;
        }
        return PLAYING;
    }
    g.t++;
    if(g.t==30000) g.t-=26880;
    if(g.inv) --g.inv;
    if(g.bomb) --g.bomb;
    if(g.notice_t) --g.notice_t;
    if(g.chain && !--g.chain) g.combo=0;
    formation();pilot(key);advance();impacts();
    if(!g.fall){hazards();if(!g.death) drops();}
    return PLAYING;
}
