#include "print.h"
#include "../build/glyphs.h"

static int width(const char *s)
{
    int w=0;
    while(*s){
        if((Byte)*s>=128){w+=16;s+=3;}
        else {w+=6;s++;}
    }
    return w;
}
/* Strings are build-time checked NFC syllables and ASCII. */
static void line(int x,int y,int c,const char *s,int scale)
{
    int i,j,k,dy=0;
    const Byte *p=(const Byte *)s;
    for(i=0;p[i];i++) if(p[i]>=128){dy=3;break;}
    while(*p){
        unsigned v=*p++;
        if(v>=128){
            v=((v&15)<<12)|((p[0]&63)<<6)|(p[1]&63);
            p+=2;
            for(k=0;k<(int)(sizeof syllables/sizeof *syllables);k++)
                if(syllables[k]==v) break;
            if(k<(int)(sizeof syllables/sizeof *syllables))
                for(i=0;i<14;i++){
                    unsigned b=korean[k][i];
                    for(j=0;j<16;j++,b<<=1)
                        if(b&0x8000) box(base,x+j,y+i,1,1,c);
                }
            x+=16;
        }else{
            if(v>='a' && v<='z') v-=32;
            if(v>32 && v<=95){
                for(i=0;i<7;i++){
                    unsigned b=latin[v-32][i];
                    for(j=0;j<5;j++,b<<=1)
                        if(b&16) box(base,x+j*scale,y+dy+i*scale,scale,scale,c);
                }
            }
            x+=6*scale;
        }
    }
}
void label(int x,int y,int color,const char *s)
{
    line(x+1,y+1,1,s,1);
    line(x,y,color,s,1);
}
void center(int x,int y,int color,const char *s)
{
    label(x-width(s)/2,y,color,s);
}
void big(int x,int y,int color,const char *s)
{
    x-=width(s);
    line(x+1,y+2,1,s,2);line(x,y,color,s,2);
}
void display(int x,int y,const char *s)
{
    while(*s){
        if(*s>32 && *s<=95) stamp(frame,S_FONT+*s-32,x,y);
        x+=6;s++;
    }
}
void number(int x,int y,int len,long value)
{
    while(len--){
        stamp(frame,S_FONT+16+(int)(value%10),x+len*6,y);
        value/=10;
    }
}
void panel(int x,int y,int w,int h)
{
    box(base,x+2,y+2,w,h,1);box(base,x,y,w,h,14);
    box(base,x+1,y+1,w-2,h-2,1);
    box(base,x+2,y+2,w-4,h-4,9);
    box(base,x,y,19,2,3);box(base,x+w-19,y+h-2,19,2,3);
}
void shine(int x,int y,int n)
{
    if(n<=0) return;
    box(frame,x-n,y,n*2+1,1,3); box(frame,x,y-n,1,n*2+1,3);
    box(frame,x-1,y-1,3,3,2);
}
