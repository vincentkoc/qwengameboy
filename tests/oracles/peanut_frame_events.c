/* Test-only event observer. The included, hash-pinned reference sources retain
   their CPU and display logic. Hooks only update this separate allocation. */
#include <stdint.h>
#include <stdlib.h>
struct gb_s;
static void qgb_reference_frame_event(struct gb_s *gb);
#include <peanut_prepare.c>

struct frame_observer {
    void *context;
    uint64_t on_vblanks, off_ticks;
    struct frame_observer *next;
};
static struct frame_observer *observers;

static struct frame_observer *observer_for(void *context) {
    for (struct frame_observer *p=observers;p;p=p->next)
        if (p->context==context) return p;
    return NULL;
}
static void qgb_reference_frame_event(struct gb_s *gb) {
    struct frame_observer *p=observer_for(gb->direct.priv);
    if (!p) return;
    if (gb->hram_io[IO_LCDC]&LCDC_ENABLE) p->on_vblanks++;
    else p->off_ticks++;
}
void *cartridge_observed_create(const uint8_t *rom,size_t size,const uint8_t *io) {
    void *context=cartridge_create(rom,size,io);
    if (!context) return NULL;
    struct frame_observer *p=calloc(1,sizeof(*p));
    if (!p) {cartridge_destroy(context);return NULL;}
    p->context=context;p->next=observers;observers=p;
    return context;
}
void cartridge_observed_destroy(void *context) {
    struct frame_observer **p=&observers;
    while (*p && (*p)->context!=context) p=&(*p)->next;
    if (*p) {struct frame_observer *old=*p;*p=old->next;free(old);}
    cartridge_destroy(context);
}
int cartridge_frame_events(void *context,uint64_t *out) {
    struct frame_observer *p=observer_for(context);
    if (!p) return -6;
    out[0]=p->on_vblanks;out[1]=p->off_ticks;
    return 0;
}
int cartridge_visible_vblank(void *context,uint8_t buttons,unsigned limit,uint64_t *out) {
    struct frame_observer *p=observer_for(context);
    if (!p) return -6;
    uint64_t on=p->on_vblanks,off=p->off_ticks;
    for (unsigned i=0;i<5;i++) out[i]=0;
    for (unsigned i=0;i<limit;i++) {
        uint32_t raw[2];
        int error=cartridge_frame(context,buttons,raw);
        out[0]+=raw[0];out[1]+=raw[1];out[2]++;
        out[3]=p->on_vblanks-on;out[4]=p->off_ticks-off;
        if (error) return error;
        if (out[3]>1) return -4; /* No pixel/frame-offset search after overshoot. */
        if (out[3]==1) return 0;
        if (!out[4]) return -5;
    }
    return -3;
}
