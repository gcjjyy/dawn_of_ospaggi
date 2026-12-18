#include <dos.h>
#include <i86.h>
#include <conio.h>
#include <fcntl.h>
#include <io.h>
#include <stdio.h>
#include <string.h>
#include "video.h"
#include "system.h"

#define VRAM ((Page)MK_FP(0xa000,0))
#define SIZE 64000u
#define BANDS 50
#define VIEW_START (WIDTH*HUD_ROWS)
#define HALF 61440u

Page base,frame;
static Page banks[BANK_LIMIT],sprite[SPRITE_LIMIT];
static Page halves[2];
static int bank_count,scrolling,mapfd=-1,section[2];
static Byte pal[768],shown[768];
static int in_mode, new_palette;

/* 4개 주사선 단위로 갱신 구역을 합친다. 이전 프레임의 자취도 지운다. */
typedef struct { unsigned left,right; } Range;
static Range areas[2][BANDS];
static int cur;

static void block(unsigned src,unsigned dst,unsigned offset,unsigned words,unsigned rows);
#pragma aux block = \
    "push bp" "mov bp,cx" "push ds" "push es" "mov ds,ax" "mov es,dx" "mov di,si" \
    "mov ax,320" "sub ax,bx" "sub ax,bx" "sub ax,bx" "sub ax,bx" \
    "L: mov cx,bx" "rep movsd" "add si,ax" "add di,ax" "dec bp" "jnz L" \
    "pop es" "pop ds" "pop bp" \
    parm [ax] [dx] [si] [bx] [cx] modify exact [ax cx si di];

/* Contiguous frame and viewport transfers. No 64 KiB boundary crossing. */
static void linear(unsigned src,unsigned dst,unsigned offset,unsigned dwords);
#pragma aux linear = \
    "push ds" "push es" "mov ds,ax" "mov es,dx" "mov di,si" "rep movsd" \
    "pop es" "pop ds" \
    parm [ax] [dx] [si] [cx] modify exact [cx si di];

static void blit(unsigned src,unsigned dst,unsigned start,unsigned offset,unsigned dwords);
#pragma aux blit = \
    "push ds" "push es" "mov ds,ax" "mov es,dx" "rep movsd" \
    "pop es" "pop ds" \
    parm [ax] [dx] [si] [di] [cx] modify exact [cx si di];

/* Run format: [x, length, pixels ...] ... 0xff. Copy low bits first so the
 * inner repeat uses a 32-bit transfer even on unaligned 386 addresses. */
static void spans(unsigned src,unsigned dst,unsigned start,unsigned offset,unsigned rows);
#pragma aux spans = \
    "push bp" "push ds" "push es" "mov ds,ax" "mov es,dx" "mov bp,cx" "xor ax,ax" \
    "run: lodsb" "cmp al,255" "je nextrow" "mov di,bx" "add di,ax" \
    "lodsb" "mov cx,ax" "shr cx,1" "jnc bytwos" "movsb" \
    "bytwos: shr cx,1" "jnc dwords" "movsw" "dwords: rep movsd" "jmp run" \
    "nextrow: add bx,320" "dec bp" "jnz run" \
    "pop es" "pop ds" "pop bp" \
    parm [ax] [dx] [si] [bx] [cx] modify exact [ax bx cx si di];

/* A run cannot cross both edges (the 8-bit length is at most 255).
 * For the left edge, advance SI past the invisible prefix. For the
 * right edge, skip the suffix after copying the visible part. */
static void clipped(unsigned src,unsigned dst,unsigned start,unsigned row,
                    int x,unsigned rows);
#pragma aux clipped = \
    "push bp" "push ds" "push es" "mov ds,ax" "mov es,dx" "mov bp,cx" "mov dx,di" \
    "run: xor ax,ax" "lodsb" "cmp al,255" "je nextrow" "add ax,dx" "mov di,ax" \
    "xor ax,ax" "lodsb" "mov cx,ax" "cmp di,0" "jl leftedge" \
    "cmp di,320" "jge skip" "add ax,di" "cmp ax,320" "jle drawrun" \
    "mov cx,320" "sub cx,di" "add di,bx" "rep movsb" "sub ax,320" \
    "skip: add si,ax" "jmp run" \
    "leftedge: add cx,di" "jle skip" "sub si,di" "xor di,di" \
    "drawrun: add di,bx" "rep movsb" "jmp run" \
    "nextrow: add bx,320" "dec bp" "jnz run" \
    "pop es" "pop ds" "pop bp" \
    parm [ax] [dx] [si] [bx] [di] [cx] modify exact [ax bx cx dx si di];

static void mode(int n)
{
    union REGS r;
    r.w.ax=n;
    int86(0x10,&r,&r);
}

static Page allocate(unsigned bytes)
{
    unsigned seg;
    if (_dos_allocmem((bytes+15)/16,&seg)) return 0;
    return (Page)MK_FP(seg,0);
}

static int read_all(int fd,Page p,unsigned n)
{
    unsigned got;
    return !_dos_read(fd,p,n,&got) && got==n;
}

/* Validate all span boundaries once, before publishing any sprite IDs.
 * The first offset doubles as the index table size in bytes. */
static int register_bank(Page bank,unsigned bytes,unsigned first)
{
    unsigned __far *index=(unsigned __far *)bank;
    unsigned pos=index[0],i,count;
    if(pos<2 || pos>=bytes || (pos&1)) return 0;
    count=pos/2;
    if(count>SPRITE_LIMIT-first) return 0;
    for(i=0;i<count;i++){
        unsigned w,h;
        if(sprite[first+i] || index[i]!=pos || pos+2>bytes) return 0;
        w=bank[pos++]; h=bank[pos++];
        if(!w || !h) return 0;
        while(h--){
            for(;;){
                unsigned a,len;
                if(pos>=bytes) return 0;
                a=bank[pos++];
                if(a==255) break;
                if(pos>=bytes) return 0;
                len=bank[pos++];
                if(!len || a+len>w || pos+len>bytes) return 0;
                pos+=len;
            }
        }
    }
    if(pos!=bytes) return 0;
    for(i=0;i<count;i++) sprite[first+i]=bank+index[i];
    return 1;
}

int sprite_bank(const char *name,int first_id)
{
    int fd,ok;
    long bytes;
    Page bank=0;
    if(bank_count>=BANK_LIMIT || (unsigned)first_id>=SPRITE_LIMIT) return 0;
    if(_dos_open(name,O_RDONLY,&fd)) return 0;
    bytes=filelength(fd);
    if(bytes>=2 && bytes<=SIZE) bank=allocate((unsigned)bytes);
    ok=bank && read_all(fd,bank,(unsigned)bytes) &&
       register_bank(bank,(unsigned)bytes,first_id);
    _dos_close(fd);
    if(!ok){
        if(bank) _dos_freemem(FP_SEG(bank));
        return 0;
    }
    banks[bank_count++]=bank;
    return 1;
}

int video_open(const char *name)
{
    base=allocate(SIZE);
    frame=allocate(SIZE);
    if(!base || !frame || !sprite_bank(name,0)) return 0;
    mode(0x13);
    in_mode=1;
    return 1;
}

void video_close(void)
{
    if(in_mode) mode(3);
    in_mode=new_palette=scrolling=0;
    if(mapfd!=-1) _dos_close(mapfd);
    while(bank_count) _dos_freemem(FP_SEG(banks[--bank_count]));
    if(halves[0]) _dos_freemem(FP_SEG(halves[0]));
    if(halves[1]) _dos_freemem(FP_SEG(halves[1]));
    if(frame) _dos_freemem(FP_SEG(frame));
    if(base) _dos_freemem(FP_SEG(base));
    halves[0]=halves[1]=base=frame=0;
    memset(sprite,0,sizeof sprite);
}

int backdrop(const char *name)
{
    int fd,ok;
    if(_dos_open(name,O_RDONLY,&fd)) return 0;
    ok=read_all(fd,pal,768) && read_all(fd,base,SIZE);
    _dos_close(fd);
    new_palette=ok;
    return ok;
}

/* A 384-line ring is split into two paragraph-aligned DOS blocks.
 * At a scenery change the upper block stays on screen until it has
 * scrolled below the viewport. Only then may its replacement load. */
static int load_half(int which,int zone)
{
    if(section[which]==zone) return 1;
    if(lseek(mapfd,384L+(2*zone+which)*61440L,SEEK_SET)<0 ||
       !read_all(mapfd,halves[which],HALF)) return 0;
    section[which]=zone;
    return 1;
}

int map_open(int stage)
{
    char name[]="MAP1.BIN";
    int fd,ok;
    name[3]+=stage;
    if(mapfd!=-1) _dos_close(mapfd);
    mapfd=-1;
    if(_dos_open("COMMON.BIN",O_RDONLY,&fd)) return 0;
    ok=read_all(fd,pal,384);
    _dos_close(fd);
    if(!ok || _dos_open(name,O_RDONLY,&mapfd) || !read_all(mapfd,pal+384,384)) return 0;
    if(!halves[0]) halves[0]=allocate(HALF);
    if(!halves[1]) halves[1]=allocate(HALF);
    section[0]=section[1]=-1;
    new_palette=1;
    return halves[0] && halves[1] && load_half(0,0) && load_half(1,0);
}

/* During flight the menu backing store is free. Keep only the clean
 * pieces behind the moving layer. Save every tile before drawing any
 * foreground pixels so the patches also work when bullets overlap. */
typedef struct { unsigned at,words,rows; } Patch;
static Patch patches[90];
static unsigned patch_count;
int mid_shown;

void patches_reset(void) { patch_count=0; }

void patch_save(int x,int y,int w,int h)
{
    Patch *p;
    if(x<0){ w+=x; x=0; }
    if(y<HUD_ROWS){ h+=y-HUD_ROWS; y=HUD_ROWS; }
    if(x+w>320) w=320-x;
    if(y+h>200) h=200-y;
    if(w<=0 || h<=0 || patch_count>=sizeof patches/sizeof *patches) return;
    p=&patches[patch_count++];
    p->at=y*320u+x;
    p->words=(w+3)>>2;
    p->rows=h;
    if(x+4*p->words>320) p->at-=x+4*p->words-320;
    block(FP_SEG(frame),FP_SEG(base),p->at,p->words,p->rows);
}

static void middle(unsigned start)
{
    unsigned i;
    Patch *p=patches;
    if((unsigned)(ticks()-start)>=4) return;
    timer_defer(1);
    retrace();
    timer_defer(0);
    for(i=0;i<patch_count;i++,p++)
        block(FP_SEG(base),0xa000,p->at,p->words,p->rows);
    mid_shown=1;
}

static void scenery(unsigned offset,unsigned dest,unsigned n)
{
    unsigned part=offset/192,row=offset%192,lines=192-row;
    if(lines>n) lines=n;
    blit(FP_SEG(halves[part]),FP_SEG(frame),row*320,dest,lines*80);
    if(lines<n) blit(FP_SEG(halves[!part]),FP_SEG(frame),0,dest+lines*320,(n-lines)*80);
}

int scroll_frame(unsigned t,int interpolate,unsigned start)
{
    unsigned zone=t/768,offset=(384-t%384)%384,rows=0;
    if(zone>2) zone=2;
    if(section[1]!=(int)zone && !load_half(1,zone)) return 0;
    if(section[0]!=(int)zone && t%768>=192 && !load_half(0,zone)) return 0;
    scrolling=1;
    /* Put the first strip of the next background under the previous
     * frame's retrace wait, leaving more cycles for the next sprites. */
    if(interpolate){
        rows=85;
        scenery(offset,VIEW_START,rows);
        middle(start);
    }
    scenery((offset+rows)%384,VIEW_START+rows*320,184-rows);
    return 1;
}

void dirty(int x,int y,int w,int h)
{
    int end=y+h,right=x+w;
    Range *r;
    if(scrolling) return;
    if(x<0) x=0;
    if(y<0) y=0;
    if(right>320) right=320;
    if(end>200) end=200;
    if(right<=x || end<=y) return;
    x &= ~3;
    right=(right+3)&~3;
    r=&areas[cur][y>>2];
    for(y&=~3;y<end;y+=4,r++){
        if(r->left>x) r->left=x;
        if(r->right<right) r->right=right;
    }
}

void box(Page p,int x,int y,int w,int h,int c)
{
    if(x<0) {w+=x;x=0;}
    if(y<0) {h+=y;y=0;}
    if(w>320-x) w=320-x;
    if(h>200-y) h=200-y;
    if(w<=0 || h<=0) return;
    if(p==frame) dirty(x,y,w,h);
    p+=y*320u+x;
    while(h--){ _fmemset(p,c,w); p+=320; }
}

static void paint(Page p,int id,int x,int y,int clip)
{
    Page s;
    int w,h,top=0;
    if((unsigned)id>=SPRITE_LIMIT || !(s=sprite[id])) return;
    w=*s++; h=*s++;
    if(x>=320 || x+w<=0 || y>=200 || y+h<=0) return;
    if(p==frame){
        if(!scrolling) dirty(x,y,w,h);
        else if(clip){
            top=HUD_ROWS;
            if(y+h<=top) return;
        }
    }
    if(y+h>200) h=200-y;
    while(y<top){
        while(*s++!=255) s+=1+*s;
        ++y;
        --h;
    }
    if(x>=0 && x+w<=320)
        spans(FP_SEG(s),FP_SEG(p),FP_OFF(s),FP_OFF(p)+y*320u+x,h);
    else
        clipped(FP_SEG(s),FP_SEG(p),FP_OFF(s),FP_OFF(p)+y*320u,x,h);
}

void stamp(Page p,int id,int x,int y)
{
    paint(p,id,x,y,0);
}

#include "../build/blit.h"
void place(int id,int x,int y)
{
    Page s=sprite[id];
    unsigned w=s[0],h=s[1],n=compiled[id];
    x-=w/2;y-=h/2;
    if(n && (unsigned)x<=320-w && (unsigned)(y-HUD_ROWS)<=200-HUD_ROWS-h){
        small_sprite(n,FP_SEG(frame),320u*y+x);
        return;
    }
    paint(frame,id,x,y,1);
}

void snapshot(void)
{
    linear(FP_SEG(frame),FP_SEG(base),0,SIZE/4);
}

void refresh(void)
{
    int i;
    scrolling=0;
    linear(FP_SEG(base),FP_SEG(frame),0,SIZE/4);
    for(i=0;i<BANDS;i++){
        areas[cur][i].left=320;
        areas[cur][i].right=0;
        areas[!cur][i].left=0;
        areas[!cur][i].right=320;
    }
}

void retrace(void)
{
    while(inp(0x3da)&8) {}
    while(!(inp(0x3da)&8)) {}
}

void present(void)
{
    int i;
    Range *a=areas[cur], *b=areas[!cur];
    unsigned row=0,l,r;
    if(new_palette) outp(0x3c6,0);
    if(scrolling){
        linear(FP_SEG(frame),0xa000,0,SIZE/4);
    }else{
        for(i=0;i<BANDS;i++,row+=1280,a++,b++){
            l=a->left<b->left?a->left:b->left;
            r=a->right>b->right?a->right:b->right;
            if(l<r) block(FP_SEG(frame),0xa000,row+l,(r-l)>>2,4);
            if(a->right) block(FP_SEG(base),FP_SEG(frame),row+a->left,
                               (a->right-a->left)>>2,4);
            b->left=320;
            b->right=0;
        }
        cur=!cur;
    }
    if(new_palette){
        memcpy(shown,pal,768);
        outp(0x3c8,0);
        for(i=0;i<768;i++) outp(0x3c9,pal[i]);
        retrace();
        outp(0x3c6,255);
        new_palette=0;
    }
}

void capture(const char *name)
{
    int fd;
    unsigned n;
    if(!_dos_creat(name,0,&fd)){
        _dos_write(fd,shown,768,&n);
        _dos_write(fd,VRAM,SIZE,&n);
        _dos_close(fd);
    }
}

/* Brighten scenery only. Projectile and HUD colors stay legible. */
void tint(int level)
{
    int i;
    outp(0x3c8,128);
    for(i=384;i<768;i++){
        int v=pal[i]+level;
        shown[i]=(Byte)(v>63?63:v);
        outp(0x3c9,shown[i]);
    }
}
