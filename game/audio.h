#ifndef GAME_AUDIO_H
#define GAME_AUDIO_H

enum { S_FIRE, S_HIT, S_BLAST, S_BOMB, S_POWER, S_DANGER,
       S_SELECT, S_CLEAR, S_DOWN, S_LASER, S_COUNT };
void audio_init(void);
int audio_song(int id);  /* 0 title, 1..6 stages, 7 credits */
void audio_close(void);
void audio_mute(int flag);
void sfx(int id);
void audio_tick(void);   /* effect envelopes at 35 Hz */

#endif
