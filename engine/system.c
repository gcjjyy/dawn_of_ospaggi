#include <dos.h>
#include <conio.h>
#include <i86.h>
#include "system.h"

#define DIVISOR 4256u
static void (__interrupt __far *bios_timer)(void);
static void (__interrupt __far *bios_keyboard)(void);
static volatile unsigned char down[128], pressed[128];
static volatile unsigned clock280;
static unsigned phase;
static void (*volatile callback)(void);
static volatile unsigned deferred,queued;

/* A burst of OPL writes can span the entire vertical sync pulse.
 * Keep PIT, BIOS and keyboard interrupts running while polling the VGA. */
void timer_defer(int flag)
{
    if(flag){
        deferred=1;
        return;
    }
    _disable();
    deferred=0;
    while(queued){
        --queued;
        if(callback) callback();
    }
    _enable();
}

void timer_hook(void (*fn)(void))
{
    _disable();
    callback=fn;
    _enable();
}

static void __interrupt __far irq0(void)
{
    ++clock280;
    if(deferred) ++queued;
    else if(callback) callback();
    /* BIOS 시계와 플로피 타이머에는 원래 평균 주기로 넘긴다. */
    phase += DIVISOR;
    if (phase < DIVISOR) _chain_intr(bios_timer);
    outp(0x20,0x20);
}

static void __interrupt __far irq1(void)
{
    unsigned char k = inp(0x60);
    if (k < 128) {
        if (!down[k]) pressed[k] = 1;
        down[k] = 1;
    } else if (k != 0xe0 && k != 0xe1) down[k & 127] = 0;
    outp(0x20,0x20);
}

int held(int scan) { return down[scan]; }
int tapped(int scan)
{
    int result;
    _disable();
    result = pressed[scan];
    pressed[scan] = 0;
    _enable();
    return result;
}
void clear_input(void)
{
    int i;
    for(i=0;i<128;i++) pressed[i] = 0;
}
unsigned ticks(void) { return clock280; }

static void set_pit(unsigned divisor)
{
    outp(0x43,0x36);
    outp(0x40,divisor & 255);
    outp(0x40,divisor >> 8);
}

void sys_open(void)
{
    bios_timer = _dos_getvect(8);
    bios_keyboard = _dos_getvect(9);
    _dos_setvect(9,irq1);
    _disable();
    _dos_setvect(8,irq0);
    set_pit(DIVISOR);
    _enable();
}

void sys_close(void)
{
    _disable();
    callback=0;
    set_pit(0);
    _dos_setvect(8,bios_timer);
    _enable();
    _dos_setvect(9,bios_keyboard);
}
