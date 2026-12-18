#ifndef ENGINE_STREAM_H
#define ENGINE_STREAM_H

/* OSP1 files from tools/vgm.js. Start or stop from the main thread. */
int stream_open(const char *path,int paused);
void stream_close(void);
void stream_pause(int paused);
/* On OPL2 borrow the track's secondary voice for a sound effect. */
unsigned stream_borrow(void);
void stream_release(void);

#endif
