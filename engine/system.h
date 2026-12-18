#ifndef ENGINE_SYSTEM_H
#define ENGINE_SYSTEM_H
/* AT 키보드의 set 1 스캔 코드. 확장 방향키와 숫자 패드를 함께 받는다. */
enum { ESC=1, ONE=2, ZERO=11, BACKSPACE=14, ENTER=28, CTRL=29, ZKEY=44, XKEY=45, MKEY=50,
       PKEY=25, SPACE=57, F1KEY=59, F2KEY=60, UP=72, LEFT=75, RIGHT=77, DOWN=80 };
void sys_open(void);
void sys_close(void);
unsigned ticks(void);  /* 280.35 Hz, use unsigned subtraction across wrap */
void timer_hook(void (*callback)(void)); /* IRQ0, no DOS calls */
void timer_defer(int flag); /* hold just the callback across a VGA retrace wait */
int held(int scan);
int tapped(int scan);
void clear_input(void);
#endif
