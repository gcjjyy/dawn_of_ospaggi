/* OPL2 music, OPL3 upper bank for independent effects when present. */
#include <conio.h>
#include <i86.h>
#include "opl.h"

#define OPL_ADDR 0x388
#define KEY_ON   0x20

static const unsigned slot[] = {0,1,2,8,9,10,16,17,18,0x100,0x101,0x102,0x108,0x109};
static const unsigned channel[] = {0,1,2,3,4,5,6,7,8,0x100,0x101,0x102,0x103,0x104};
static unsigned char key[OPL_VOICES+OPL_EXTRA];
static unsigned voices,recovery_reads;

void opl_raw(unsigned reg, unsigned value)
{
    unsigned n,port=OPL_ADDR+((reg>>7)&2);
    /* Allow 6 + 35 ISA reads on YM3812, 6 + 6 on YMF262. */
    outp(port, reg);
    for(n=0;n<6;++n) inp(OPL_ADDR);
    outp(port+1, value);
    for(n=0;n<recovery_reads;++n) inp(OPL_ADDR);
}

static void reg_write(unsigned reg, unsigned value)
{
    _disable();
    opl_raw(reg,value);
    _enable();
}

void opl_quiet(void)
{
    unsigned v;
    reg_write(0xbd,0);
    for(v=0;v<voices;++v){
        reg_write(0x40+slot[v],63);
        reg_write(0x43+slot[v],63);
        reg_write(0xb0+channel[v],0);
        key[v]=0;
    }
}

int opl_init(void)
{
    int stereo=(inp(OPL_ADDR)&6)==0;
    voices=stereo?OPL_VOICES+OPL_EXTRA:OPL_VOICES;
    recovery_reads=stereo?6:35;
    if(stereo){
        reg_write(0x105,1); /* enable second bank */
        reg_write(0x104,0); /* independent two-operator channels */
    }
    reg_write(0x01,0x20); /* enable waveforms */
    reg_write(0x08,0);
    opl_quiet();
    return stereo;
}

void opl_close(void)
{
    opl_quiet();
    if(voices>OPL_VOICES) reg_write(0x105,0);
}

void opl_off(unsigned voice)
{
    if(voice<voices && (key[voice]&KEY_ON)){
        key[voice]&=~KEY_ON;
        reg_write(0xb0+channel[voice],key[voice]);
    }
}

static void set_operator(unsigned s,const OplOperator *op)
{
    reg_write(0x20+s,op->mode);
    reg_write(0x40+s,op->level);
    reg_write(0x60+s,op->attack_decay);
    reg_write(0x80+s,op->sustain_release);
    reg_write(0xe0+s,op->wave);
}

void opl_pan(unsigned voice,const OplPatch *patch,unsigned pan)
{
    if(voice<voices) reg_write(0xc0+channel[voice],patch->feedback|pan);
}

void opl_patch(unsigned voice,const OplPatch *patch)
{
    if(voice>=voices) return;
    opl_off(voice);
    set_operator(slot[voice],&patch->modulator);
    set_operator(slot[voice]+3,&patch->carrier);
    opl_pan(voice,patch,0x30);
}

void opl_slide(unsigned voice,unsigned note)
{
    static const unsigned fnum[] = {
        345,365,387,410,435,460,488,517,547,580,615,651
    };
    unsigned block,freq,hi;
    if(voice>=voices || note<12 || note>107) return;
    block=note/12-1;
    freq=fnum[note%12];
    hi=KEY_ON|(block<<2)|(freq>>8);
    reg_write(0xa0+channel[voice],freq&255);
    if(key[voice]!=hi){
        key[voice]=(unsigned char)hi;
        reg_write(0xb0+channel[voice],hi);
    }
}

void opl_note(unsigned voice,unsigned note)
{
    opl_off(voice);
    opl_slide(voice,note);
}
