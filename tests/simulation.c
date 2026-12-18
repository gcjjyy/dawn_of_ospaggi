/* Exercise the real flight simulation without DOS, graphics, sound or DEMO.KEY.
 * The shell wrapper runs this executable in a private temporary directory. */
#include <stdint.h>
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>
#include "world.h"
#include "audio.h"
#include "record.h"

static uint32_t seed=0xda7105u;
static unsigned frames,continues,victories,sounds[S_COUNT];

#define CHECK(cond) do { if(!(cond)){ \
    fprintf(stderr,"line %d, frame %u, stage %d, difficulty %d, t=%d, rng=%lu: %s\n",\
        __LINE__,frames,g.stage+1,g.diff,g.t,(unsigned long)seed,#cond); \
    exit(1); \
} } while(0)
#define RANGE(x,lo,hi) CHECK((x)>=(lo) && (x)<=(hi))

void sfx(int id)
{
    RANGE(id,0,S_COUNT-1);
    ++sounds[id];
}

static uint32_t random_word(void)
{
    seed^=seed<<13;
    seed^=seed>>17;
    seed^=seed<<5;
    return seed;
}

/* ASan alone cannot catch accesses that land in an adjacent World field. */
static int tick(int keys)
{
    int result=step(keys);
    ++frames;
    RANGE(result,PLAYING,WON);
    RANGE(g.stage,0,STAGES-1);
    RANGE(g.diff,DIFF_VERY_EASY,DIFF_VERY_HARD);
    RANGE(g.t,1,29999);
    RANGE(g.x,12,307);
    if(!g.fall) RANGE(g.y,29,185);
    RANGE(g.bank,-1,1);
    RANGE(g.hp,0,6);
    RANGE(g.bombs,0,5);
    RANGE(g.bomb,0,45);
    RANGE(g.weapon,WIDE,PLASMA);
    RANGE(g.level,1,4);
    RANGE(g.missiles,0,2);
    RANGE(g.charge,0,31);
    RANGE(g.combo,0,9);
    RANGE(g.kills,0,g.made);
    RANGE(g.score,0,INT32_MAX);
    RANGE(g.nf,0,MAXFOE);
    RANGE(g.nb,0,g.diff==DIFF_VERY_EASY?16:g.diff==DIFF_EASY?26:MAXBALL);
    RANGE(g.ns,0,MAXSHOT);
    RANGE(g.nd,0,MAXDROP);
    RANGE(g.nx,0,MAXFX);
    for(int i=0;i<g.nf;i++){
        const Foe *e=&g.foe[i];
        RANGE(e->kind,DRONE,BOSS);
        RANGE(e->x,-30,350);
        RANGE(e->y,-38,226);
        CHECK(e->hp>0 || (g.fall && e->kind==BOSS));
    }
    for(int i=0;i<g.nb;i++){
        RANGE(g.ball[i].kind,0,2);
        RANGE(g.ball[i].x,0,5119);
        RANGE(g.ball[i].y,192,3247);
    }
    for(int i=0;i<g.ns;i++){
        RANGE(g.shot[i].kind,WIDE,3);
        RANGE(g.shot[i].x,0,319);
        RANGE(g.shot[i].y,10,185);
        CHECK(g.shot[i].power>0);
    }
    for(int i=0;i<g.nd;i++) RANGE(g.drop[i].kind,WIDE,ROCKET);
    for(int i=0;i<g.nx;i++) RANGE(g.fx[i].kind,0,2);
    return result;
}

static void collect(int kind)
{
    scatter(g.x,g.y,kind);
    CHECK(tick(0)==PLAYING && g.nd==0);
    CHECK(g.notice==kind && g.notice_t>0);
}

static void movement_and_loot(void)
{
    launch(0,1,0);
    int x=g.x,y=g.y;
    tick(GO_L);
    CHECK(g.x==x-4 && g.bank==-1);
    tick(GO_R|GO_U|FOCUS);
    CHECK(g.focus && g.x==x-2 && g.y==y-2);
    tick(GO_R|GO_D);
    CHECK(!g.focus && g.x==x+1 && g.y==y+1);
    tick(GO_L|GO_R|GO_U|GO_D);
    CHECK(g.bank==0 && g.x==x+1 && g.y==y+1);
    for(int i=0;i<90;i++) tick(GO_L|GO_U);
    CHECK(g.x==12 && g.y==29);
    for(int i=0;i<110;i++) tick(GO_R|GO_D);
    CHECK(g.x==307 && g.y==185);

    launch(0,1,0);
    collect(LASER);
    CHECK(g.weapon==LASER && g.level==3);
    collect(PLASMA);
    CHECK(g.weapon==PLASMA && g.level==4);
    long score=g.score;
    collect(WIDE);
    CHECK(g.weapon==WIDE && g.level==4 && g.score>score+250);
    for(int i=0;i<3;i++){
        collect(ROCKET);
        collect(NUKE);
        collect(ARMOR);
    }
    CHECK(g.hp==6 && g.missiles==2 && g.bombs==5);
    tick(FIRE|FOCUS);
    CHECK(g.ns==7 && g.homing>0);
    for(int i=0;i<8;i++) collect(MEDAL);
    CHECK(g.medals==8 && g.charge==0 && g.bombs==5);

    launch(0,1,0);
    scatter(300,40,WIDE);
    for(int i=0;i<52;i++) tick(0);
    CHECK(g.nd==1 && g.drop[0].kind==LASER);
}

static void hazards_and_continue(void)
{
    launch(0,2,0);
    g.inv=0;
    emit(g.x+9,g.y,0,0,0);
    tick(0);
    CHECK(g.graze==1 && g.charge==1 && g.hits==0);
    tick(0);
    CHECK(g.graze==1);
    g.hp=1;
    /* Armor on the same frame must not undo an already lethal collision. */
    scatter(g.x,g.y,ARMOR);
    emit(g.x,g.y,0,0,2);
    tick(0);
    CHECK(g.death && g.hp==0 && g.hits==1);
    int when=g.t,result=PLAYING;
    for(int i=0;i<60 && result==PLAYING;i++) result=tick(FIRE|BOMB);
    CHECK(result==LOST && g.t==when);
    revive();
    CHECK(!g.nb && !g.death && g.inv && g.hp==4 && g.score==0);
    CHECK(g.t==when && g.bombs==3 && g.level==3);
    CHECK(tick(0)==PLAYING && g.t==when+1);

    launch(0,2,0);
    for(int i=0;i<100;i++){
        scatter(i,75,MEDAL);
        emit(i,30,0,1,1);
        burst(i,75,0);
    }
    CHECK(g.nd==MAXDROP && g.nb==MAXBALL && g.nx==MAXFX);
    g.beam=18;
    tick(BOMB);
    CHECK(g.bomb && !g.nb && !g.beam && g.bombs==2);
    CHECK(g.score==MAXBALL*50);
    tick(BOMB);
    CHECK(g.bombs==2);
}

/* Start immediately before arrival, then hold each health phase long enough
 * to cover the full attack cycle. Finish the boss with real bomb damage. */
static void bosses(void)
{
    for(int stage=0;stage<STAGES;stage++){
        launch(stage,2,0);
        g.t=FIELD-1;
        tick(0);
        CHECK(g.nf==1 && g.foe[0].kind==BOSS && g.bossmax>0);
        for(int phase=0;phase<3;phase++){
            g.foe[0].hp=g.bossmax*(5-2*phase)/6;
            int shots=0;
            for(int i=0;i<250;i++){
                g.inv=2;
                CHECK(tick(0)==PLAYING);
                shots+=g.nb;
            }
            CHECK(g.phase==phase && shots>0);
        }
        g.foe[0].hp=1;
        tick(BOMB);
        int result=PLAYING;
        for(int i=0;i<160 && result==PLAYING;i++) result=tick(0);
        CHECK(result==WON && g.bonus>0 && g.score>=g.bonus && g.nf==0);
    }
}

/* A player can keep dodging indefinitely. Stay in the last encounter
 * for two complete counter wraps, well past the 16-bit overflow point. */
static void long_fight(void)
{
    launch(STAGES-1,2,0);
    g.t=FIELD-1;
    for(int i=0;i<60000;i++){
        g.inv=2;
        CHECK(tick(0)==PLAYING);
        CHECK(g.t>=FIELD && g.nf==1 && g.foe[0].kind==BOSS);
        RANGE(g.foe[0].age,1,INT16_MAX);
    }
}

/* Alternate held directions, opposing directions, focus, sustained fire,
 * and runs that never shoot. Continue after every actual loss. */
static void random_flights(void)
{
    for(int stage=0;stage<STAGES;stage++) for(int diff=DIFF_VERY_EASY;diff<=DIFF_VERY_HARD;diff++){
        int boss_seen=0,guard_seen=0;
        for(int run=0;run<10;run++){
            launch(stage,diff,0);
            int keys=0,hold=0;
            for(int i=0;i<4700;i++){
                uint32_t bits=random_word();
                if(!hold--){
                    hold=(int)((bits>>8)%23);
                    keys=(int)bits&(GO_L|GO_R|GO_U|GO_D|FOCUS);
                    if(run && (bits&0x7000)) keys|=FIRE;
                }
                int state=tick(keys | (run && bits%157==0 ? BOMB:0));
                for(int j=0;j<g.nf;j++){
                    guard_seen |= g.foe[j].kind==GUARD;
                    boss_seen |= g.foe[j].kind==BOSS;
                }
                if(state==LOST){
                    revive();
                    ++continues;
                }
                if(state==WON){
                    ++victories;
                    break;
                }
            }
        }
        CHECK(boss_seen && guard_seen);
    }
    CHECK(continues && victories);
    CHECK(sounds[S_BOMB] && sounds[S_POWER] && sounds[S_DOWN] && sounds[S_DANGER]);
}

static void reload_record(void)
{
    memset(&record,0,sizeof record);
    read_record();
}

static void checkpoints(void)
{
    /* Never touch a player's saves even if the binary is run by hand. */
    CHECK(access("DAWN.SAV",F_OK)!=0 && access("DAWN.NEW",F_OK)!=0 &&
          access("DAWN.BAK",F_OK)!=0);
    reload_record();
    CHECK(!record.stage && !record.best);
    launch(2,2,0);
    g.weapon=PLASMA;g.level=4;g.missiles=2;g.charge=13;
    g.score=74350;g.hp=4;g.bombs=1;
    save_record(4);
    CHECK(!save_error);
    launch(0,0,0);
    reload_record();
    CHECK(record.stage==4 && record.diff==2 && record.best==74350);
    restore();
    CHECK(g.hp==4 && g.bombs==1);
    launch(record.stage-1,record.diff,1);
    CHECK(g.stage==3 && g.hp==5 && g.bombs==2 && g.charge==13);
    CHECK(g.weapon==PLASMA && g.level==4 && g.missiles==2 && g.score==74350);

    /* Raising the high score must not move the last cleared stage. */
    g.score=91800;
    save_record(0);
    reload_record();
    CHECK(record.best==91800 && record.score==74350 && record.stage==4);
    g.score=300;
    save_record(0);
    reload_record();
    CHECK(record.best==91800);
    save_record(5);
    reload_record();
    CHECK(record.stage==5 && record.score==300 && record.best==91800);

    FILE *f=fopen("DAWN.SAV","r+b");
    CHECK(f);
    /* Change a valid power gauge value to another valid value to exercise
     * checksum coverage at the end of the payload on either data model. */
    long offset=offsetof(Record,charge);
    CHECK(fseek(f,offset,SEEK_SET)==0);
    int charge=fgetc(f);
    CHECK(charge!=EOF && fseek(f,offset,SEEK_SET)==0);
    CHECK(fputc(charge^1,f)!=EOF && !fclose(f));
    reload_record();
    CHECK(record.stage==4 && record.score==74350);
    f=fopen("DAWN.SAV","wb");
    CHECK(f && fputc(42,f)!=EOF && !fclose(f));
    reload_record();
    CHECK(record.stage==4 && record.best==91800);
    CHECK(remove("DAWN.SAV")==0);
    reload_record();
    CHECK(record.stage==4);

    /* A directory blocks temporary file creation, even under root. */
    CHECK(mkdir("DAWN.NEW",0700)==0);
    save_record(6);
    CHECK(save_error);
    reload_record();
    CHECK(record.stage==4);
    CHECK(rmdir("DAWN.NEW")==0);
    save_record(6);
    reload_record();
    CHECK(!save_error && record.stage==6);
}

static void difficulties(void)
{
    static const int hp[]={6,6,5,4,3};
    static const int bullets[]={16,26,MAXBALL,MAXBALL,MAXBALL};
    static const int boss_hp[]={366,488,610,732,854};
    CHECK(DIFF_EASY==0 && DIFF_NORMAL==1 && DIFF_HARD==2);
    for(int i=0;i<DIFF_COUNT;i++){
        int diff=DIFF_VERY_EASY+i;
        launch(0,diff,0);
        CHECK(g.hp==hp[i] && g.bombs==(i?3:4));
        for(int j=0;j<MAXBALL;j++) emit(100,50,0,1,0);
        CHECK(g.nb==bullets[i]);
        revive();
        CHECK(g.hp==hp[i] && !g.nb);
        g.t=FIELD-1;
        tick(0);
        CHECK(g.bossmax==boss_hp[i]);
        save_record(2);
        reload_record();
        CHECK(!save_error && record.stage==2 && record.diff==diff);
        restore();
        launch(record.stage-1,record.diff,1);
        CHECK(g.diff==diff && g.stage==1);
    }
}

int main(void)
{
    movement_and_loot();
    hazards_and_continue();
    bosses();
    long_fight();
    random_flights();
    checkpoints();
    difficulties();
    printf("PASS %u steps, 300 random flights, %u continues, %u random wins, 6 boss scripts, save recovery\n",
           frames,continues,victories);
    return 0;
}
