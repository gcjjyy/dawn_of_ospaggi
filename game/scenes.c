#include <stdlib.h>
#include <stdio.h>
#include <string.h>
#include "art.h"
#include "print.h"
#include "world.h"
#include "render.h"
#include "scenes.h"

const char *areas[]={"TIDAL GATE","VERDANT VAULT","DUST FRONT","NIGHT CIRCUIT","DEAD ORBIT","SOL CATHEDRAL"};
static const char *levels[DIFF_COUNT]={
    "VERY EASY (ROOKIE)","EASY (CADET)","NORMAL (ARCADE)","HARD (ACE)","VERY HARD (ELITE)"
};

void logo_tick(unsigned t)
{
    static const int points[][2]={{87,98},{101,45},{180,45},{226,45},{256,62}};
    int n=t/14;
    if(n<5) shine(points[n][0],points[n][1],7-abs((int)t%14-7));
    if(t>58 && t<78){
        shine(105,165,5-abs((int)t-68)/2);
        shine(214,165,5-abs((int)t-68)/2);
    }
}
int screen_title(int saved,long best,int problem)
{
    char buf[40];
    if(!backdrop("TITLE.VGA")) return 0;
    center(75,133,4,"PRESS ENTER");
    label(30,149,3,"DIFFICULTY");
    center(75,162,12,"<                    >");
    if(problem) center(238,149,5,"SAVE ERROR");
    else if(saved){
        sprintf(buf,"C  CONTINUE ST %02d",saved);
        center(238,149,10,buf);
    }
    sprintf(buf,"HI  %08ld",best);
    center(238,162,4,buf);
    box(base,0,179,320,21,1);
    box(base,0,179,320,1,13);
    center(160,186,12,"F1 GUIDE   F2 STAGE   F3 MUSIC   D DEMO   ESC DOS");
    refresh();
    return 1;
}
void title_tick(unsigned t,int diff)
{
    static const int glints[][2]={{33,12},{172,32},{9,73},{194,67},{93,18}};
    int index=diff-DIFF_VERY_EASY;
    int i=(t/24)%5;
    int n=(int)(t%24);
    if(n<14) shine(glints[i][0],glints[i][1],7-abs(n-7));
    i=wave[t&63]/8;
    display(33+i,133,">"); display(111-i,133,"<");
    number(102,149,1,index+1);
    display(108,149,"/");
    number(114,149,1,DIFF_COUNT);
    display(75-3*strlen(levels[index]),162,levels[index]);
    if((t&63)<40){
        box(frame,46,144,58,1,13);
        box(frame,46+(t&63),144,19,1,3);
    }
}
void handbook(void)
{
    static const char *info[]={"확산포","레이저","추적탄","폭탄","장갑","훈장","미사일"};
    int i;
    box(base,0,0,320,200,1);
    panel(6,5,308,190);
    big(160,14,3,"FLIGHT MANUAL");
    center(160,36,2,"방향키 이동    Z 연사    X 폭탄");
    center(160,54,2,"SHIFT 저속 이동   P 정지   M 소리");
    box(base,20,73,280,1,13);
    for(i=0;i<7;i++){
        int x=i<3?46+i*94:34+(i-3)*72,y=i<3?79:100;
        stamp(base,S_ITEM+i,x-15,y);
        label(x+4,y+1,4,info[i]);
    }
    center(160,122,12,"무기 색이 바뀔 때 골라 먹자!");
    center(160,141,12,"탄을 스치면 폭탄 게이지 충전");
    center(160,160,12,"연속 격추로 최대 9배 득점");
    center(160,180,3,"ENTER   /   RETURN");
    refresh();
}
int mission(int stage,int select)
{
    static const char *name[]={"새벽의 항구","수몰된 신전","모래의 성벽","잠들지 않는 도시","침묵의 궤도","태양의 심장"};
    static const char *line1[]={"항구가 불탄다","숲속의 신호를","포대 사이로","가짜 신호다","잔해 너머로","빼앗긴 아침을"};
    static const char *line2[]={"함대를 막아라","따라가라","돌파하라","기습에 대비해","고리가 보인다","되찾아라"};
    char buf[40];
    int i;
    if(!backdrop("ROUTE.VGA")) return 0;
    sprintf(buf,"%s  %02d / 06",select?"STAGE SELECT":"MISSION",stage+1);
    label(10,10,3,buf);
    panel(163,11,151,165);
    center(238,20,4,name[stage]);
    center(238,40,12,areas[stage]);
    stamp(base,S_BOSS0+stage,191,53);
    center(238,120,7,bosses[stage]);
    center(238,137,2,line1[stage]);
    center(238,155,2,line2[stage]);
    for(i=0;i<6;i++)
        box(base,10+i*23,23,20,2,i==stage?4:13);
    center(160,186,4,select?"<  PREV    ENTER  LAUNCH    NEXT  >":"-  ENTER  /  LAUNCH  -");
    refresh();return 1;
}
void marker(int stage,unsigned t)
{
    static const int nodes[][2]={{40,145},{73,116},{49,84},{101,77},{135,53},{155,26}};
    int x=nodes[stage][0],y=nodes[stage][1];
    int r=9+wave[(t*2)&63]/8;
    box(frame,x-r,y,4,1,4);box(frame,x+r-3,y,4,1,4);
    box(frame,x,y-r,1,4,4);box(frame,x,y+r-3,1,4,4);
    stamp(frame,S_GEM,x-3,y-3);
}
int jukebox(int track)
{
    char buf[32];
    int i;
    if(!backdrop("ROUTE.VGA")) return 0;
    label(10,12,3,"OSPAGGI   /   FM SOUND");
    panel(164,13,149,175);
    center(238,25,4,"SOUND TEST");
    for(i=0;i<8;i++){
        sprintf(buf,"ST%02d  %s",i,i==0?"DAWN OF OSPAGGI":i==7?"END CREDITS":areas[i-1]);
        if(i==track) box(base,170,40+i*15,137,13,26);
        label(176,43+i*15,i==track?4:12,buf);
    }
    center(238,171,3,"<  TRACK  >   ESC");
    box(base,12,141,139,43,1);
    refresh();return 1;
}
void meters(unsigned t)
{
    int i;
    for(i=0;i<22;i++){
        int n=4+(wave[(t*2+i*7)&63]+32)/4+(wave[(t+i*14)&63]+32)/4;
        box(frame,16+6*i,180-n,4,n,6);
        box(frame,16+6*i,180-n,4,2,3);
    }
}
void intermission(int dead,int muted)
{
    panel(52,57,216,94);
    big(160,69,dead?7:4,dead?"CONTINUE?":"PAUSE");
    if(dead){
        center(160,94,2,"점수를 잃고 부활");
        center(160,118,10,"ENTER  CONTINUE");
    }else{
        center(160,94,2,"P 키로 계속하기");
        center(160,118,10,muted?"M  SOUND OFF":"M  SOUND ON");
    }
    center(160,135,12,"ESC  BACK TO TITLE");
    refresh();
}
void tally(void)
{
    char buf[40];
    int rate=g.kills*100/g.made;
    panel(46,26,228,154);
    big(160,37,4,"STAGE CLEAR");
    sprintf(buf,"ST %02d   /   %s",g.stage+1,areas[g.stage]);
    center(160,59,3,buf);
    sprintf(buf,"KILLS  %3d/%3d     GRAZE  %3d",g.kills,g.made,g.graze);
    center(160,81,2,buf);
    sprintf(buf,"HITS   %7d     MEDALS %4d",g.hits,g.medals);
    center(160,96,2,buf);
    sprintf(buf,"RANK   %c       BONUS   %05d",!g.hits && rate>=90?'S':rate>=80?'A':rate>=60?'B':'C',g.bonus);
    center(160,111,4,buf);
    box(base,64,126,192,1,13);
    sprintf(buf,"SCORE  %08ld",g.score);
    center(160,135,10,buf);
    center(160,161,12,"ENTER   /   PROCEED");
    refresh();
}
int epilogue(int part,long score)
{
    char buf[40];
    if(!backdrop("ENDING.VGA")) return 0;
    if(!part){
        center(77,63,4,"06  /  06   CLEAR");
        center(77,85,3,"PILOT  /  TX");
        center(77,106,2,"다녀왔어.");
        center(77,127,2,"좋은 아침이야.");
    }else if(part==1){
        center(78,58,4,"DAWN OF OSPAGGI");
        center(78,81,3,"PRODUCTION");
        center(78,94,2,"QUICKBASIC 4.5");
        center(78,106,2,"& OSPAGGI");
        center(78,126,3,"ORIGINAL MUSIC");
        center(78,139,2,"OSPAGGI");
        center(78,161,12,"POWERED BY CODEX");
    }else{
        big(77,82,4,"THE END");
        sprintf(buf,"SCORE  %08ld",score);
        center(77,112,2,buf);
        center(77,137,3,"THANK YOU FOR PLAYING");
        center(77,165,12,"ENTER   /   TITLE");
    }
    refresh();return 1;
}
void ending_tick(unsigned t)
{
    int i;
    for(i=0;i<5;i++){
        int p=(t/2+i*21)%34;
        if(p<10) shine(159+((i*97)%150),14+i*37,5-abs(5-p));
    }
}
