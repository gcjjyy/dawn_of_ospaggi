#ifndef SCENES_H
#define SCENES_H
extern const char *areas[6];
int screen_title(int saved,long best,int problem);
void title_tick(unsigned t,int diff);
void logo_tick(unsigned t);
void handbook(void);
int mission(int stage,int select);
void marker(int stage,unsigned t);
int jukebox(int track);
void meters(unsigned t);
void intermission(int dead,int muted);
void tally(void);
int epilogue(int part,long score);
void ending_tick(unsigned t);
#endif
