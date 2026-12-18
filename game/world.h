#ifndef WORLD_H
#define WORLD_H
#define STAGES 6
#define FIELD 2304
#define MAXFOE 14
#define MAXBALL 50
#define MAXSHOT 36
#define MAXDROP 9
#define MAXFX 22
/* Keep the original three difficulty values in saves and combat formulas. */
enum { DIFF_VERY_EASY=-1,DIFF_EASY,DIFF_NORMAL,DIFF_HARD,DIFF_VERY_HARD };
#define DIFF_COUNT (DIFF_VERY_HARD-DIFF_VERY_EASY+1)
enum { GO_L=1,GO_R=2,GO_U=4,GO_D=8,FIRE=16,BOMB=32,FOCUS=64 };
enum { WIDE,LASER,PLASMA,NUKE,ARMOR,MEDAL,ROCKET };
enum { DRONE,FIGHTER,DART,BOMBER,GUN,MINE,ELITE,GUARD,BOSS };
enum { PLAYING,LOST,WON };
typedef struct {int x,y,kind,vx,vy,age,hp,base,mode,flash,loot;} Foe;
typedef struct {int x,y,vx,vy,kind,graze;} Ball;
typedef struct {int x,y,vx,kind,power;} Shot;
typedef struct {int x,y,kind,age;} Drop;
typedef struct {int x,y,age,kind,vx,vy;} Fx;
typedef struct {
    int stage,diff,t,x,y,bank,focus,hp,bombs,inv,bomb,bx,by;
    int weapon,level,missiles,reload,homing,combo,chain,charge;
    int made,kills,hits,medals,graze,bonus,fall,death;
    long score;
    int bossmax,phase,beam,beamx,beamy,beamgap,notice,notice_t;
    int nf,nb,ns,nd,nx;
    Foe foe[MAXFOE];
    Ball ball[MAXBALL];
    Shot shot[MAXSHOT];
    Drop drop[MAXDROP];
    Fx fx[MAXFX];
} World;
extern World g;
extern const signed char wave[64];
extern const unsigned char radius[9];
void launch(int stage,int diff,int carry);
void revive(void);
int flight_path(int key,int *x,int *y);
int step(int input);
void formation(void);
void advance(void);
void emit(int x,int y,int vx,int vy,int kind);
void burst(int x,int y,int kind);
void scatter(int x,int y,int item);
#endif
