/* Independent private-cartridge checker. Never linked into an executor. */
#define ENABLE_SOUND 0
#define ENABLE_LCD 1
#include "peanut_gb.h"
#include <stdlib.h>
#include <string.h>

struct cartridge_probe {
    struct gb_s gb;
    const uint8_t *rom;
    size_t size;
    uint8_t ram[32768];
    int error;
};
static uint8_t read_rom(struct gb_s *g,uint_fast32_t a){
    struct cartridge_probe *p=g->direct.priv;return a<p->size?p->rom[a]:255;
}
static uint8_t read_ram(struct gb_s *g,uint_fast32_t a){
    struct cartridge_probe *p=g->direct.priv;return a<sizeof(p->ram)?p->ram[a]:255;
}
static void write_ram(struct gb_s *g,uint_fast32_t a,uint8_t v){
    struct cartridge_probe *p=g->direct.priv;if(a<sizeof(p->ram))p->ram[a]=v;
}
static void error(struct gb_s *g,enum gb_error_e e,uint16_t a){
    (void)a;struct cartridge_probe *p=g->direct.priv;p->error=e+1;
}
void *cartridge_create(const uint8_t *rom,size_t size,const uint8_t *io){
    struct cartridge_probe *p=calloc(1,sizeof(*p));if(!p)return NULL;
    p->rom=rom;p->size=size;
    if(gb_init(&p->gb,read_rom,read_ram,write_ram,error,p)!=GB_INIT_NO_ERROR){free(p);return NULL;}
    p->gb.gb_ime=false;
    p->gb.cpu_reg.f.reg=0xB0;
    memcpy(p->gb.hram_io,io,256);
    return p;
}
int cartridge_step(void *context,uint32_t *out){
    struct cartridge_probe *p=context;struct gb_s *g=&p->gb;
    uint32_t before=g->counter.rtc_count;
    __gb_step_cpu(g);
    out[0]=g->cpu_reg.a;out[1]=g->cpu_reg.f.reg;
    out[2]=g->cpu_reg.bc.bytes.b;out[3]=g->cpu_reg.bc.bytes.c;
    out[4]=g->cpu_reg.de.bytes.d;out[5]=g->cpu_reg.de.bytes.e;
    out[6]=g->cpu_reg.hl.bytes.h;out[7]=g->cpu_reg.hl.bytes.l;
    out[8]=g->cpu_reg.sp.reg;out[9]=g->cpu_reg.pc.reg;
    out[10]=(g->counter.rtc_count+RTC_CYCLES-before)%RTC_CYCLES;
    out[11]=g->hram_io[IO_IF]&31;out[12]=g->hram_io[IO_IE]&31;
    out[13]=g->selected_rom_bank;out[14]=g->cart_ram_bank;
    return p->error;
}
void cartridge_clock(void *context,uint32_t *out){
    struct gb_s *g=&((struct cartridge_probe *)context)->gb;
    out[0]=g->counter.rtc_count;out[1]=g->hram_io[IO_LY];out[2]=g->counter.lcd_count;
}
void cartridge_destroy(void *context){free(context);}
