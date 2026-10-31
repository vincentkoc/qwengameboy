/* Read-only preparation export. The reference execution adapter is unchanged. */
#include "peanut_cartridge.c"

void cartridge_initial_state(void *context,uint32_t *out,uint8_t *memory){
    struct cartridge_probe *p=context;struct gb_s *g=&p->gb;
    out[0]=g->cpu_reg.a;out[1]=g->cpu_reg.f.reg;
    out[2]=g->cpu_reg.bc.bytes.b;out[3]=g->cpu_reg.bc.bytes.c;
    out[4]=g->cpu_reg.de.bytes.d;out[5]=g->cpu_reg.de.bytes.e;
    out[6]=g->cpu_reg.hl.bytes.h;out[7]=g->cpu_reg.hl.bytes.l;
    out[8]=g->cpu_reg.sp.reg;out[9]=g->cpu_reg.pc.reg;
    out[10]=(g->gb_ime?1:0)|(g->gb_halt?4:0);
    out[11]=g->selected_rom_bank;out[12]=g->cart_ram_bank;
    out[13]=!!g->enable_cart_ram;
    out[14]=g->hram_io[IO_LY];out[15]=g->counter.lcd_count;
    out[16]=((uint32_t)g->hram_io[IO_DIV]<<8)|(g->counter.div_count&255);
    out[17]=g->counter.tima_count;out[18]=g->counter.serial_count;
    out[19]=g->display.WY;
    memset(memory,0,65536);
    memcpy(memory+0x8000,g->vram,8192);
    memcpy(memory+0xC000,g->wram,8192);
    memcpy(memory+0xE000,g->wram,7680);
    memcpy(memory+0xFE00,g->oam,160);
    memcpy(memory+0xFF00,g->hram_io,256);
}

/* Preparation admission only. The unchanged reference enables IME immediately
   on EI. If the completed instruction was EI, its immutable ROM byte must be
   at PC-1: EI changes neither PC flow nor the mapper. Reject ambiguous cases,
   including all non-ROM successors. This is sufficient, not necessary. */
int cartridge_ei_settled(void *context){
    struct gb_s *g=&((struct cartridge_probe *)context)->gb;
    uint16_t pc=g->cpu_reg.pc.reg;
    return g->gb_ime && pc>0 && pc<=0x8000 && __gb_read(g,pc-1)!=0xFB;
}

/* A disconnected external port has received no cable edges. The byte oracle's
   serial_count is elapsed polling time, not an imported bit phase. */
int cartridge_serial_never_connected(void *context){
    struct gb_s *g=&((struct cartridge_probe *)context)->gb;
    return !((struct cartridge_probe *)context)->serial_ever_connected &&
           g->gb_serial_tx==NULL && g->gb_serial_rx==NULL;
}
