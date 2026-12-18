#ifndef PRINT_H
#define PRINT_H
#include "video.h"
#define S_FONT 64
void label(int x,int y,int color,const char *s);
void big(int x,int y,int color,const char *s);
void center(int x,int y,int color,const char *s);
void display(int x,int y,const char *s);
void number(int x,int y,int len,long value);
void panel(int x,int y,int w,int h);
void shine(int x,int y,int n);
#endif
