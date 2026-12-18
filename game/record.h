#ifndef RECORD_H
#define RECORD_H
typedef struct {
    long best,score;
    unsigned char stage;
    signed char diff;
    unsigned char gun,level,missiles,hp,bombs,charge;
    unsigned checksum;
} Record;
extern Record record;
extern int save_error;
void read_record(void);
void save_record(int next);
void restore(void);
#endif
