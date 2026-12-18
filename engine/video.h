#ifndef ENGINE_VIDEO_H
#define ENGINE_VIDEO_H
typedef unsigned char Byte;
typedef Byte __far *Page;
extern Page base, frame;
#define WIDTH 320
#define HEIGHT 200
#define HUD_ROWS 16
#define BANK_LIMIT 4
#define SPRITE_LIMIT 384
int video_open(const char *sprite_file);
int sprite_bank(const char *name,int first_id);
void video_close(void);
int backdrop(const char *filename);
int map_open(int stage);
void patches_reset(void);
void patch_save(int x,int y,int w,int h);
int scroll_frame(unsigned t,int interpolate,unsigned start);
extern int mid_shown;
void box(Page page,int x,int y,int w,int h,int color);
void stamp(Page page,int id,int x,int y);
void place(int id,int x,int y);
void dirty(int x,int y,int w,int h);
void snapshot(void);
void refresh(void);
void retrace(void);
void present(void);
void capture(const char *name);
void tint(int level);
#endif
