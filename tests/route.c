/* Generate an input-only attract playthrough using the game's own physics.
 * Look ahead before each short stick movement. Only the chosen key sequence
 * is applied to the real run. The DOS reader has no autopilot or RNG. */
#include <stdio.h>
#include <stdlib.h>
#include "world.h"
#include "audio.h"

void sfx(int id) { (void)id; }

enum { HOLD=5, HORIZON=20, LIMIT=30000, STICK=GO_L|GO_R|GO_U|GO_D };
static const unsigned char directions[]={
    0, GO_L, GO_R, GO_U, GO_D, GO_L|GO_U, GO_R|GO_U, GO_L|GO_D, GO_R|GO_D
};
static int want(void)
{
    /* Vary weapons by leg, including the final assault. */
    return (g.stage + (g.t>=580) + (g.t>=1270) + (g.t>=1850))%3;
}

/* Circle the boss for its opening volleys, then close in on the core. */
static int opening(int age)
{
    return age<370+g.stage*24;
}

/* Reward a firing line in front of incoming targets and a path to loot.
 * Horizontal error accounts for target travel while a shot flies. */
static int positioning(void)
{
    int at=0,loot=0;
    int y=151+wave[(g.t/4)&63]/2;
    for(int i=0;i<g.nf;++i){
        const Foe *e=&g.foe[i];
        int dy=g.y-e->y;
        if(dy<8) continue;
        int tx=e->x+e->vx*(dy/9);
        int v=180-abs(tx-g.x)*2;
        if(e->kind==GUARD) v+=130;
        if(e->kind==BOSS){
            tx=opening(e->age)?320-e->x:e->x;
            v=500-abs(tx-g.x)*2;
            y=160+wave[(g.t/3)&63]/2;
        }
        if(v>at) at=v;
    }
    for(int i=0;i<g.nd;++i){
        const Drop *d=&g.drop[i];
        int v=220;
        if(d->kind==ROCKET && g.missiles<2) v=350;
        if(d->kind<=PLASMA){
            if(d->kind==want()) v=300;
            else if(g.level>=4) continue;
        }
        v-=abs(g.x-d->x)+abs(g.y-d->y);
        if(v>loot) loot=v;
    }
    return at+loot-abs(g.y-y)-abs(g.x-160)/5;
}

static long merit(const World *prev)
{
    long value=positioning();
    value-=30000*(g.hits-prev->hits);
    value+=450*(g.kills-prev->kills);
    value+=600*(g.level-prev->level)+350*(g.missiles-prev->missiles);
    value+=250*(g.bombs-prev->bombs)+150*(g.medals-prev->medals);
    value+=15*(g.graze-prev->graze);
    if(prev->weapon!=g.weapon) value+=(g.weapon==want()?350:-100);
    for(int i=0;i<g.nf;++i){
        const Foe *e=&g.foe[i];
        if(e->kind==BOSS && opening(e->age)) continue;
        value-=5*e->hp;
    }
    return value;
}

static int choose(int previous,int last_bomb)
{
    if(g.fall) return 0;
    const World root=g;
    long best=-10000000;
    int choice=0;
    int trigger=FIRE;
    /* Ease off while the boss enters, then interrupt plasma salvos
     * to concentrate on slipping between tracking beams. */
    if((g.t>=FIELD-50 && g.t<FIELD+45) ||
       (g.t>=FIELD && g.weapon==PLASMA && g.beam)) trigger=0;
    /* Score all directions at both speeds. Predict a short coast after
     * twelve frames, but commit to just five before planning again. */
    for(int i=0;i<18;++i){
        int key=trigger|directions[i%9]|(i>=9?FOCUS:0);
        g=root;
        long value=0;
        for(int t=0;t<HORIZON;++t){
            if(step(t<12?key:key&~STICK)!=PLAYING || g.fall) break;
            if(t==HOLD-1) value+=positioning()/2;
            if(t==11) value+=positioning();
        }
        value+=merit(&root);
        if((key&STICK)==(previous&STICK)) value+=28;
        if((key^previous)&FOCUS) value-=10;
        if(value>best){best=value;choice=key;}
    }
    g=root;
    if(g.bombs && !g.bomb && (best < -10000 ||
       (g.t-last_bomb>540 && ((g.bombs>=3 && g.nf>=5) || g.nb>=23))))
        choice|=BOMB;
    return choice;
}

int main(void)
{
    int total=0;
    for(int stage=0;stage<STAGES;++stage){
        launch(stage,DIFF_NORMAL,stage!=0);
        int state=PLAYING,key=0,bombs=0,last_bomb=-540,n=0;
        int active[3]={0};
        while(state==PLAYING && total<LIMIT){
            key=choose(key,last_bomb);
            if(key&BOMB){ ++bombs;last_bomb=g.t; }
            for(int i=0;i<HOLD && state==PLAYING && total<LIMIT;++i){
                if(fputc(key,stdout)==EOF) return EXIT_FAILURE;
                ++total;
                ++n;
                ++active[g.weapon];
                state=step(key);
                key&=~BOMB;
            }
        }
        fprintf(stderr,"ST%02d %4d frames, boss %4d, kills %3d/%3d, hits %d, bombs %d, medals %d, graze %d, weapons %4d/%4d/%4d, score %ld\n",
                stage+1,n,g.t-FIELD,g.kills,g.made,g.hits,bombs,g.medals,g.graze,
                active[0],active[1],active[2],g.score);
        if(state!=WON){
            fprintf(stderr,"Route stopped on stage %d (%s)\n",stage+1,
                    state==LOST?"ship lost":"input limit");
            return EXIT_FAILURE;
        }
    }
    fprintf(stderr,"Demo %d bytes\n",total);
    return fflush(stdout)?EXIT_FAILURE:EXIT_SUCCESS;
}
