#ifndef ENGINE_OPL_H
#define ENGINE_OPL_H

/* Nine YM3812 voices. The extra five voices use the YMF262 upper bank. */
#define OPL_VOICES 9
#define OPL_EXTRA  5

typedef struct {
    unsigned char mode, level, attack_decay, sustain_release, wave;
} OplOperator;

typedef struct {
    OplOperator modulator, carrier;
    unsigned char feedback;
} OplPatch;

int opl_init(void);  /* True on OPL3 */
void opl_close(void);
/* Both port writes must be inside the same interrupt-disabled region. */
void opl_raw(unsigned reg, unsigned value);
void opl_patch(unsigned voice, const OplPatch *patch);
void opl_pan(unsigned voice, const OplPatch *patch, unsigned pan);
/* MIDI notes 12..107. Slide preserves the current envelope. */
void opl_note(unsigned voice, unsigned note);
void opl_slide(unsigned voice, unsigned note);
void opl_off(unsigned voice);
/* Hard mute also clears operator levels. Reload patches before playing. */
void opl_quiet(void);

#endif
