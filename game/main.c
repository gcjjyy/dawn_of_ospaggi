/* Dawn of Ospaggi. DOS / 386 / VGA. */
#include <stdio.h>
#include <string.h>
#include "system.h"
#include "world.h"
#include "print.h"
#include "audio.h"
#include "art.h"
#include "render.h"
#include "scenes.h"
#include "record.h"
#include "radio.h"

enum { LOGO,TITLE,GUIDE,MUSIC,SELECT,RADIO,BRIEF,FLIGHT,PAUSE,DOWNED,CLEAR,ENDING };
static int state,quit,error,muted,diff=DIFF_NORMAL,selected,track,part,practice;
static unsigned elapsed,last,extra[6];
static int demo,test,quick,chapter,page,continuous;
static Byte tape[22000];
static unsigned position,length;
static unsigned frames[6],duration[6],late[6],peak[6];
static int kills[6],graze[6],hits[6];

static void change(int next)
{
    state=next;
    elapsed=0;
    clear_input();
}
static void music(int id)
{
    if(!audio_song(id)) error=1;
}
static int accept(void)
{
    return tapped(ENTER)|tapped(SPACE)|tapped(ZKEY);
}
static int direction(void)
{
    return (tapped(RIGHT)|tapped(DOWN))-(tapped(LEFT)|tapped(UP));
}
static void title(void)
{
    demo=practice=0;
    change(TITLE);
    music(0);
    if(!screen_title(record.stage,record.best,save_error)) error=1;
    title_tick(0,diff);
}
static void radio(int stage)
{
    change(RADIO);
    chapter=stage;
    page=0;
    music(stage+1);
    if(!radio_open(stage)) error=1;
}
static void travel(int stage,int carry)
{
    launch(stage,demo?DIFF_NORMAL:diff,carry);
    radio(stage);
}
static void take_off(void)
{
    change(FLIGHT);reset_hud();
    if(!map_open(g.stage)||!render(demo,0,0)) error=1;
}
static void conversation(void)
{
    int next=accept()|tapped(RIGHT), skip=tapped(XKEY);
    int ready=radio_tick(elapsed,next || test);
    if(tapped(ESC)){title();return;}
    if(tapped(LEFT) && page){
        --page;elapsed=0;
        radio_page(page);sfx(S_SELECT);
        return;
    }
    if(!skip){
        if(!((next && ready) || elapsed>=224 || (test && elapsed>=3))) return;
        if(radio_page(page+1)){
            ++page;elapsed=0;
            sfx(S_SELECT);
            return;
        }
    }
    if(chapter==6){
        part=0;change(ENDING);
        if(!epilogue(part,g.score)) error=1;
    }else if(skip) take_off();
    else{
        change(BRIEF);
        if(!mission(g.stage,0)) error=1;
    }
}
static void play_demo(void)
{
    FILE *f=fopen("DEMO.KEY","rb");
    if(!f){error=1;return;}
    length=fread(tape,1,sizeof tape,f);
    fclose(f);
    position=0;
    demo=1;
    travel(0,0);
}
static void menu(void)
{
    int d=direction();
    if(d){
        diff+=d;
        if(diff<DIFF_VERY_EASY) diff=DIFF_VERY_HARD;
        if(diff>DIFF_VERY_HARD) diff=DIFF_VERY_EASY;
        sfx(S_SELECT);
    }
    title_tick(elapsed,diff);
    if(tapped(ESC)) quit=1;
    else if(tapped(F1KEY) || test){
        change(GUIDE);
        if(!backdrop("ROUTE.VGA")) error=1;
        handbook();
    }
    else if(tapped(F2KEY)){
        selected=0;
        change(SELECT);
        if(!mission(selected,1)) error=1;
    }else if(tapped(61)){
        track=0;change(MUSIC);
        if(!jukebox(track)) error=1;
    }else if(tapped(32)) play_demo();
    else if(tapped(46) && record.stage){
        restore();diff=record.diff;
        travel(record.stage-1,1);
    }else if(accept()) travel(0,0);
}
static int controls(void)
{
    int k=0;
    if(held(LEFT)) k|=GO_L;
    if(held(RIGHT)) k|=GO_R;
    if(held(UP)) k|=GO_U;
    if(held(DOWN)) k|=GO_D;
    if(tapped(ZKEY)||held(ZKEY)||held(SPACE)||held(CTRL)) k|=FIRE;
    if(held(42)||held(54)) k|=FOCUS;
    if(tapped(XKEY)|tapped(56)) k|=BOMB;
    return k;
}
static void fly(void)
{
    int r,k,interpolate;
    if(tapped(ESC)){
        if(test) error=2;
        else if(demo) title();
        else {snapshot();intermission(0,muted);change(PAUSE);}
        return;
    }
    if(tapped(PKEY)){
        snapshot();intermission(0,muted);change(PAUSE);return;
    }
    if(demo && position>=length){error=2;return;}
    k=demo?tape[position++]:controls();
    interpolate=continuous && between(k);
    r=step(k);
    if(g.stage==5 && !g.fall && !g.death && g.bossmax &&
       g.foe[0].age<=45 && g.foe[0].age%15==0) sfx(S_SELECT);
    if(r==WON){
        if(!demo && !practice) save_record(g.stage<5?g.stage+2:0);
        kills[g.stage]=g.kills;graze[g.stage]=g.graze;hits[g.stage]=g.hits;
        snapshot();tally();change(CLEAR);sfx(S_CLEAR);
    }else if(r==LOST){
        if(demo){error=2;return;}
        if(!practice) save_record(0);
        snapshot();intermission(1,muted);change(DOWNED);
    }else if(!render(demo,interpolate,last)) error=1;
}
static void update(void)
{
    int d;
    elapsed++;
    if(tapped(MKEY)){
        muted=!muted;audio_mute(muted);
        if(state==PAUSE) intermission(0,muted);
    }
    switch(state){
    case LOGO:
        logo_tick(elapsed);
        if(tapped(ESC)||accept()||elapsed>=89||test) title();
        break;
    case TITLE:menu();break;
    case GUIDE:
        if(test){
            track=4;music(4);change(MUSIC);
            if(!jukebox(track)) error=1;
        }else if(tapped(ESC)||accept()||tapped(F1KEY)) title();
        break;
    case MUSIC:
        d=direction();
        if(d){
            track=(track+8+d)%8;music(track);
            if(!jukebox(track)) error=1;
        }
        meters(elapsed);
        if(test && elapsed==3) play_demo();
        else if(tapped(ESC)||accept()||tapped(61)) title();
        break;
    case SELECT:
        d=direction();
        if(d){
            selected=(selected+6+d)%6;
            sfx(S_SELECT);
            if(!mission(selected,1)) error=1;
        }
        marker(selected,elapsed);
        if(tapped(ESC)) title();
        else if(accept()){practice=1;travel(selected,0);}
        break;
    case RADIO:conversation();break;
    case BRIEF:
        marker(g.stage,elapsed);
        if(tapped(ESC)) title();
        else if(accept()||tapped(XKEY)||elapsed>=86||(test && elapsed>=3)) take_off();
        break;
    case FLIGHT:fly();break;
    case PAUSE:
    case DOWNED:
        if(tapped(ESC)) title();
        else if(accept()||(state==PAUSE && tapped(PKEY))){
            if(state==DOWNED) revive();
            change(FLIGHT);reset_hud();tint(0);
            if(!render(demo,0,0)) error=1;
        }
        break;
    case CLEAR:
        if(tapped(ESC)) title();
        else if(accept()||elapsed>=155||test){
            if(g.stage<5) travel(g.stage+1,1);
            else radio(6);
        }
        break;
    case ENDING:
        ending_tick(elapsed);
        if(tapped(ESC)) title();
        else if(accept() || (part<2 && elapsed>=210) || test){
            if(part<2){
                ++part;change(ENDING);
                if(!epilogue(part,g.score)) error=1;
            }else if(test){
                if(position!=length) error=2;
                quit=1;
            }else title();
        }
        break;
    }
}

/* Screens are captured after the VGA upload, exactly as displayed. */
static int save_frame(void)
{
    char name[]="A1.RAW",story[]="R11.RAW";
    const char *file=NULL;
    if(state==LOGO) file="LOGO.RAW";
    if(state==TITLE) file="TITLE.RAW";
    if(state==GUIDE) file="GUIDE.RAW";
    if(state==MUSIC && elapsed==2) file="MUSIC.RAW";
    if(state==RADIO && elapsed==2){
        story[1]+=chapter;story[2]+=page;
        file=story;
    }
    if(state==BRIEF && elapsed==2) file="MAP.RAW";
    if(state==CLEAR) file="CLEAR.RAW";
    if(state==ENDING){
        file=part==0?"RETURN.RAW":part==1?"CREDITS.RAW":"ENDING.RAW";
    }
    if(state==FLIGHT){
        name[1]+=g.stage;
        switch(g.t){
        case 148: break;
        case 605: name[0]='B';break;
        case 997: name[0]='C';break;
        case 1672: name[0]='D';break;
        case 2350: if(g.stage!=5) return 0; name[0]='H';break;
        case 2450: name[0]='E';break;
        case 2540: name[0]='F';break;
        case 2670: name[0]='G';break;
        default:return 0;
        }
        file=name;
    }
    if(!file) return 0;
    capture(file);return 1;
}
static void report(void)
{
    int i;
    FILE *f=fopen("RESULT.TXT","w");
    if(!f) return;
    fprintf(f,"mode %s\nST frames ticks280 late peak kills graze hits mid\n",quick?"sample":"full");
    for(i=0;i<6;i++)
        fprintf(f,"%d %u %u %u %u %d %d %d %u\n",i+1,frames[i],duration[i],late[i],peak[i],kills[i],graze[i],hits[i],extra[i]);
    fprintf(f,"%s inputs=%u/%u score=%ld\n",!error && part==2 && kills[5]?"PASS":"FAIL",position,length,g.score);
    fclose(f);
}

int main(int argc,char **argv)
{
    unsigned now,cost;
    int stage,active,skipping;
    test=argc>1 && stricmp(argv[1],"/test")==0;
    quick=test && argc>2 && stricmp(argv[2],"quick")==0;
    if(!video_open("ACTOR.PAK") || !sprite_bank("BOSS.PAK",S_BOSS0) ||
       !sprite_bank("TYPE.PAK",S_FONT)||!sprite_bank("FACE.PAK",S_FACE)||
       !backdrop("LOGO.VGA")){
        video_close();puts("DAWN requires LOGO.VGA, PAK files and conventional memory.");
        return 1;
    }
    if(!test) read_record();
    sys_open();audio_init();sfx(S_CLEAR);
    refresh();present();
    if(test) save_frame();
    last=ticks();
    while(!quit && !error){
        stage=g.stage;
        active=state==FLIGHT;
        /* Quick check advances every input but draws only short samples. */
        skipping=quick && active && !g.fall && g.t<29000 && g.t%384>7 &&
            (g.t<2400 || g.t>2470) && g.t!=147 && g.t!=604 && g.t!=996 &&
            g.t!=1671 && g.t!=2539 && g.t!=2669;
        if(skipping){
            if(position>=length || step(tape[position++])!=PLAYING){error=2;break;}
            continuous=0;last=ticks();continue;
        }
        mid_shown=0;
        update();audio_tick();
        if(error || quit) break;
        while((unsigned)(ticks()-last)<7) {}
        timer_defer(1);retrace();timer_defer(0);
        now=ticks();cost=now-last;
        if(test && active && state==FLIGHT){
            frames[stage]++;
            extra[stage]+=mid_shown;
            duration[stage]+=cost;
            if(cost>9) late[stage]++;
            if(cost>peak[stage]) peak[stage]=cost;
        }
        last=now;
        present();
        continuous=active && state==FLIGHT;
        if(test && save_frame()){last=ticks();continuous=0;}
    }
    audio_close();sys_close();video_close();
    if(test) report();
    if(save_error) puts("Could not save DAWN.SAV.");
    if(error==1) puts("Check DAWN data files and free conventional memory.");
    if(error==2) puts("Replay interrupted or out of sync.");
    return error;
}
