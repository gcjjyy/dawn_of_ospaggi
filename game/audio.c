/* Tracker playback runs on IRQ0. Effects follow the 35 Hz game clock. */
#include <string.h>
#include "audio.h"
#include "opl.h"
#include "stream.h"

typedef unsigned char Byte;
enum { GUN, IMPACT, RUMBLE, BELL, ECHO };

/* One patch per effect voice. The fifth voice is a quieter, delayed
 * answer to the fourth, on the other speaker. */
static const OplPatch patches[OPL_EXTRA]={
    {{0x22,0x18,0xf7,0x67,0},{0x21,0x10,0xf6,0x7d,0},0x06},
    {{0x0d,0x04,0xf8,0x79,2},{0x02,0x11,0xf7,0xbb,0},0x0e},
    {{0x07,0x03,0xf5,0x58,1},{0x01,0x09,0xf4,0x8a,0},0x0e},
    {{0x03,0x19,0xf6,0x68,0},{0x01,0x09,0xf4,0x36,0},0x02},
    {{0x03,0x1d,0xf6,0x68,0},{0x01,0x11,0xf4,0x37,0},0x02}
};

/* High bit retriggers a note, unflagged pitches slide. 1 releases, 0 ends. */
#define N(x) (128+(x))
static const Byte fire[]={N(80),62,47,0};
static const Byte laser[]={N(65),75,82,78,72,59,0};
static const Byte hit[]={N(82),57,0};
static const Byte blast[]={N(57),44,33,29,24,22,0};
static const Byte bomb[]={N(67),44,29,N(52),39,35,30,27,24,N(39),32,28,26,
                         24,22,21,20,19,18,18,17,16,0};
static const Byte crack[]={N(75),57,46,42,N(64),57,38,34,N(60),47,35,0};
static const Byte power[]={N(69),N(73),N(76),N(81),81,N(88),88,88,0};
static const Byte danger[]={N(76),78,80,81,81,80,77,1,1,N(76),78,80,81,81,80,77,0};
static const Byte select[]={N(74),N(81),81,0};
static const Byte clear[]={N(69),69,N(73),73,N(76),76,N(81),81,1,1,N(80),80,
                          N(81),81,N(85),85,N(88),88,88,88,88,88,88,0};
static const Byte down[]={N(67),66,61,59,54,51,48,46,41,39,36,32,29,26,23,21,0};

typedef struct {
    Byte patch,priority;
    const Byte *notes;
} Effect;

static const Effect fx[S_COUNT]={
    {GUN,1,fire}, {IMPACT,2,hit}, {RUMBLE,3,blast}, {RUMBLE,5,bomb},
    {BELL,4,power}, {BELL,5,danger}, {BELL,3,select}, {BELL,7,clear},
    {RUMBLE,6,down}, {GUN,1,laser}
};

typedef struct {
    const Byte *next;
    Byte priority,patch,wait,pitch;
} Voice;

static Voice voices[OPL_EXTRA];
static int stereo,muted,playing,loaded;
static unsigned shared;

static void reset(void)
{
    unsigned i;
    memset(voices,0,sizeof voices);
    loaded=-1;
    if(stereo && !muted){
        for(i=0;i<OPL_EXTRA;++i) opl_patch(OPL_VOICES+i,&patches[i]);
        opl_pan(OPL_VOICES+BELL,&patches[BELL],0x10);
        opl_pan(OPL_VOICES+ECHO,&patches[ECHO],0x20);
    }
}

void audio_init(void)
{
    stereo=opl_init();
    playing=muted=0;
    reset();
}

int audio_song(int id)
{
    char path[]="ST00.OPL";
    if((unsigned)id>7) return 0;
    path[3]+=(char)id;
    if(!playing) opl_quiet();
    playing=stream_open(path,muted);
    reset();
    return playing;
}

void audio_close(void)
{
    stream_close();
    opl_close();
    playing=0;
    muted=1;
}

void audio_mute(int flag)
{
    if(muted==(flag!=0)) return;
    muted=flag!=0;
    if(playing) stream_pause(muted);
    else if(muted) opl_quiet();
    reset();
}

static void start(Voice *v,unsigned patch,unsigned priority,const Byte *notes,unsigned wait)
{
    v->next=notes;
    v->patch=(Byte)patch;
    v->priority=(Byte)priority;
    v->wait=(Byte)wait;
    v->pitch=0;
}

void sfx(int id)
{
    const Effect *e;
    Voice *v;
    if(muted || (unsigned)id>=S_COUNT) return;
    e=&fx[id];
    v=&voices[stereo?e->patch:0];
    if(v->next && v->priority>=e->priority) return;
    start(v,e->patch,e->priority,e->notes,0);
    if(stereo){
        if(e->patch==BELL) start(&voices[ECHO],ECHO,e->priority,e->notes,2);
        if(id==S_BOMB || id==S_DOWN)
            start(&voices[IMPACT],IMPACT,e->priority,crack,0);
    }
}

void audio_tick(void)
{
    unsigned i,n,p;
    if(muted) return;
    for(i=0;i<(stereo?OPL_EXTRA:1);++i){
        Voice *v=&voices[i];
        if(!v->next) continue;
        if(v->wait){
            --v->wait;
            continue;
        }
        if(stereo) n=OPL_VOICES+i;
        else {
            if(loaded!=v->patch){
                shared=playing?stream_borrow():0;
                loaded=v->patch;
                opl_patch(shared,&patches[loaded]);
            }
            n=shared;
        }
        p=*v->next++;
        if(!p){
            opl_off(n);
            v->next=0;
            if(!stereo && playing){
                stream_release();
                loaded=-1;
            }
        }else if(p==1) opl_off(n);
        else if(p&128) opl_note(n,p&127);
        else if(p!=v->pitch) opl_slide(n,p);
        v->pitch=(Byte)(p&127);
    }
}
