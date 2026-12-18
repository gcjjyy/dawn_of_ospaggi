/* 48 ~ 64 Hz YM3812 재생기. IRQ0에서는 메모리와 애드립 포트만 사용한다. */
#include <dos.h>
#include <i86.h>
#include <fcntl.h>
#include <io.h>
#include <string.h>
#include "system.h"
#include "stream.h"
#include "opl.h"

typedef unsigned char Byte;
static Byte __far *data;
static unsigned length,position,loop,phase,step,pending,due,voice;
static Byte owned[256],voice_regs[13];
static volatile Byte shadow[256],known[256],borrowed,silent;

/* The OPL2 voice used by an effect still follows the song in shadow[]. */
static void pump(unsigned budget)
{
    while(pending && budget--){
        unsigned r=data[position++],v=data[position++];
        --pending;
        if(r==1 || r==8 || r>=0x20){
            known[r]=1;
            shadow[r]=(Byte)v;
            if(!silent && (!borrowed || !owned[r])) opl_raw(r,v);
        }
    }
}

static void next_frame(void)
{
    if(position==length) position=loop;
    pending=data[position++];
    if(2*pending>length-position){
        position=loop;
        pending=0;
    }
}

/* PIT / 32 gives 37286.94 / 133 Hz. Keep fractional time and any
 * overdue rows across large instrument changes. Limit bus traffic to
 * 12 writes per IRQ and recover without changing the song tempo. */
static void interrupt_tick(void)
{
    phase+=step;
    if(phase>=37287u){
        phase-=37287u;
        ++due;
    }
    if(due && !pending){
        --due;
        next_frame();
    }
    if(pending) pump(12);
}

static void assign_voice(void)
{
    unsigned i,n=0,slot=voice<3?voice:voice+5;
    for(i=0x20;i<=0xe0;i+=0x20){
        if(i==0xa0 || i==0xc0) continue;
        voice_regs[n++]=(Byte)(i+slot);
        voice_regs[n++]=(Byte)(i+slot+3);
    }
    voice_regs[n++]=(Byte)(0xc0+voice);
    voice_regs[n++]=(Byte)(0xa0+voice);
    voice_regs[n]=(Byte)(0xb0+voice);
    memset(owned,0,sizeof owned);
    for(i=0;i<13;i++) owned[voice_regs[i]]=1;
}

unsigned stream_borrow(void)
{
    if(!borrowed){
        _disable();
        borrowed=1;
        opl_raw(0xb0+voice,0);
        _enable();
    }
    return voice;
}

void stream_release(void)
{
    unsigned i;
    if(!borrowed) return;
    /* The song continued to update shadow[] during the sound effect. */
    _disable();
    for(i=0;i<13;i++){
        unsigned r=voice_regs[i];
        if(known[r]) opl_raw(r,shadow[r]);
    }
    borrowed=0;
    _enable();
}

void stream_pause(int paused)
{
    unsigned r;
    if(!data) return;
    if(paused){
        timer_hook(0);
        borrowed=0;
        opl_quiet();
        return;
    }
    /* Restore operators and feedback before key-on and percussion. */
    for(r=0;r<256;r++) if(known[r] && (r<0xb0 || r>0xbf)) opl_raw(r,shadow[r]);
    for(r=0xb0;r<=0xbf;r++) if(known[r]) opl_raw(r,shadow[r]);
    silent=0;
    timer_hook(interrupt_tick);
}

void stream_close(void)
{
    if(!data) return;
    stream_pause(1);
    _dos_freemem(FP_SEG(data));
    data=0;
}

int stream_open(const char *path,int paused)
{
    int fd;
    long bytes;
    unsigned segment,got;
    stream_close();
    fd=open(path,O_RDONLY|O_BINARY);
    if(fd<0) return 0;
    bytes=filelength(fd);
    if(bytes<9 || bytes>64000L || _dos_allocmem(((unsigned)bytes+15)/16,&segment)){
        close(fd);
        return 0;
    }
    length=(unsigned)bytes;
    data=(Byte __far *)MK_FP(segment,0);
    if(_dos_read(fd,data,length,&got)) got=0;
    close(fd);
    if(got!=length || _fmemcmp(data,"OSP1",4)) goto bad;
    loop=data[4]+256u*data[5];
    voice=data[7];
    if(voice>5 || loop<8 || loop>=length || data[6]<48 || data[6]>64) goto bad;
    step=133u*data[6];
    assign_voice();
    memset((void *)known,0,sizeof known);
    phase=due=borrowed=0;
    silent=(Byte)paused;
    position=8;
    next_frame();
    pump(255);
    if(!paused) timer_hook(interrupt_tick);
    return 1;
bad:
    _dos_freemem(segment);
    data=0;
    return 0;
}
