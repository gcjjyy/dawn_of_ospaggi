/* Three flashes. The pilot's radio is silent during combat. */
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include "world.h"
#include "print.h"
#include "scenes.h"
#include "radio.h"

enum { TALK,ALARM,REGRET,SMILE };
typedef struct {
    int face;
    const char *line[3];
} Message;

static const Message script[]={
    {TALK,  {"들려? 나야, OSPAGGI.","지금 네 오른쪽에","우리 등대 보여?"}},
    {SMILE, {"불이 세 번 깜빡이면","집에 올 시간이란 뜻.","네가 늦으면 내가 켰지."}},
    {ALARM, {"벌써 사흘째 밤이야.","함대가 등대를 노려!","항구를 부탁해!"}},

    {TALK,  {"항구에 불이 돌아왔어.","잠깐, 숲에서도...","하나, 둘, 셋!"}},
    {ALARM, {"신전에 갇힌 사람들이","우리 신호를 봤나 봐.","구조선 길을 열어 줘!"}},

    {REGRET,{"다들 무사해. 이제는","네게 말할게. 헬리온을","깨운 건 나야."}},
    {REGRET,{"태양 폭풍을 막으려고","저 고리를 켰어.","폭풍은 그날 끝났는데..."}},
    {ALARM, {"고리는 아직도 태양을","가리고 있어. 포대를","뚫고 송신탑으로 가!"}},

    {ALARM, {"방금 내 목소리로","돌아오라고 했다고?","난 그런 말 안 했어!"}},
    {TALK,  {"디시버가 내 무전을","흉내 내고 있어.","진짜 신호는 몇 번?"}},
    {SMILE, {"맞아, 세 번!","내가 탑에 오를 동안","저 녀석을 맡아 줘."}},

    {TALK,  {"탑에서 보니 온 도시가","깜빡이고 있어. 다들","네 길을 비춰 주는 거야."}},
    {REGRET,{"궤도에선 내 목소리가","끊길지도 몰라.","그래도 불빛은 보이지?"}},

    {ALARM, {"응답해! ...들린다!","내가 여기서 고리를","딱 한 번 열 수 있어."}},
    {TALK,  {"세 번째 불빛에 맞춰","헬리온의 심장을 쏴.","그리고 꼭 돌아와."}},
    {REGRET,{"너랑 같이 보고 싶어.","그날 우리 둘 다","놓쳐 버린 해돋이."}},

    {REGRET,{"등대 불이 꺼졌다고?","응. 내가 껐어.","이젠 필요 없거든."}},
    {SMILE, {"고개 좀 들어 봐.","저기, 우리 집에도","아침이 오고 있어."}},
    {SMILE, {"어서 와.","네 옆에 앉아도 돼?","조금만 더 같이 보자."}}
};
static const int first[]={0,3,5,8,11,13,16,19};
static int chapter,show_all;
static const Message *message;

int radio_open(int stage)
{
    char path[]="RAD1.VGA";
    chapter=stage;
    path[3]+=stage;
    if(!backdrop(path)) return 0;
    radio_page(0);
    return 1;
}

int radio_page(int page)
{
    char buf[40];
    int i,n=first[chapter+1]-first[chapter];
    if(page<0 || page>=n) return 0;
    show_all=0;
    message=&script[first[chapter]+page];
    if(chapter<6) sprintf(buf,"ST %02d   /   %s",chapter+1,areas[chapter]);
    else sprintf(buf,"HOME   /   FIRST LIGHT");
    box(base,0,4,14+6*strlen(buf),13,1);
    box(base,0,4,3,13,3);
    label(8,7,12,buf);
    box(base,267,4,53,13,1);
    label(272,7,10,"LINK");
    box(base,0,96,320,104,1);
    panel(3,98,313,99);
    box(base,8,103,90,89,1);
    stamp(base,S_FACE+message->face,11,106);
    for(i=0;i<2;i++){
        box(base,8+81*i,103,9,1,3);
        box(base,8+81*i,191,9,1,3);
        box(base,8+89*i,103,1,8,3);
        box(base,8+89*i,184,1,8,3);
    }
    label(104,106,4,"OSPAGGI");
    sprintf(buf,"0%d / 0%d",page+1,n);
    label(268,106,12,buf);
    box(base,104,117,205,1,13);
    for(i=0;i<3;i++) label(103,123+i*19,2,message->line[i]);
    box(base,104,179,205,1,13);
    if(page) label(104,185,12,"< BACK");
    label(162,185,3,"ENTER NEXT");
    label(261,185,12,"X SKIP");
    refresh();
    radio_tick(0,0);
    return 1;
}

/* The full lettering stays on the backing page. Mask the unread part
 * on the transient page, stepping only at complete UTF-8 boundaries. */
int radio_tick(unsigned t,int reveal)
{
    static const int beacon[][2]={{292,28},{228,21},{224,20},{172,36},{235,38},{160,65}};
    int i,n=t/2,done=1,pulse=t%104;
    if(chapter<6 && pulse<36)
        shine(beacon[chapter][0],beacon[chapter][1],6-abs(6-pulse%12));
    for(i=0;i<3;i++){
        const Byte *p=(const Byte *)message->line[i];
        int x=103;
        box(frame,299+i*5,12-2*i,3,2+2*i,pulse/12==i?4:10);
        while(*p && n){
            if(*p>=128){ p+=3;x+=16; }
            else { p++;x+=6; }
            --n;
        }
        if(*p && !show_all){
            done=0;
            if(!reveal) box(frame,x,123+19*i,311-x,16,9);
        }
    }
    if(reveal) show_all=1;
    for(i=0;i<23;i++){
        int h=done?1:1+((wave[(t*3+i*7)&63]+32)*(i%3+2))/64;
        box(frame,158+i*4,109-h,2,1+2*h,done?14:3);
    }
    if(done && (t&31)<22) display(230,184,">");
    return done;
}
