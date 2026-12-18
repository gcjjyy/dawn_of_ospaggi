#ifndef RADIO_H
#define RADIO_H
#define S_FACE 154
int radio_open(int chapter);
int radio_page(int page);
int radio_tick(unsigned t,int reveal);
#endif
