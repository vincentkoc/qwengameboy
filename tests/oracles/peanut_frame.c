/* Independent test renderer only. Never linked into the tensor executor. */
#define ENABLE_SOUND 0
#define ENABLE_LCD 1
#include "peanut_gb.h"
#include <string.h>
static const uint8_t *rom;
static uint8_t *frame;
static unsigned lines;
#ifndef QGB_FRAME_STEPS
#define QGB_FRAME_STEPS 10000
#endif
static uint8_t read_rom(struct gb_s *g,uint_fast32_t a){(void)g;return a<32768?rom[a]:255;}
static uint8_t read_ram(struct gb_s *g,uint_fast32_t a){(void)g;(void)a;return 0;}
static void write_ram(struct gb_s *g,uint_fast32_t a,uint8_t v){(void)g;(void)a;(void)v;}
static void error(struct gb_s *g,enum gb_error_e e,uint16_t a){(void)g;(void)e;(void)a;}
static void line(struct gb_s *g,const uint8_t *pixels,uint_fast8_t y){
    (void)g;if(y>=144)return;
    for(unsigned x=0;x<160;x++)frame[y*160+x]=pixels[x]&3;
    lines++;
}
int render_original_buttons(const uint8_t *program,uint8_t *out,uint8_t buttons){
    struct gb_s gb;memset(&gb,0,sizeof(gb));rom=program;frame=out;lines=0;
    gb.gb_rom_read=read_rom;gb.gb_cart_ram_read=read_ram;gb.gb_cart_ram_write=write_ram;
    gb.gb_error=error;gb.selected_rom_bank=1;gb.num_rom_banks_mask=1;gb.hram_io[IO_BOOT]=1;
    gb.display.lcd_draw_line=line;
    gb.direct.joypad=buttons;
    /* Peanut suppresses its first LCD startup frame. Compare its next stable
       complete frame; its PPU timing is not the timing oracle for this proof. */
    for(unsigned i=0;i<QGB_FRAME_STEPS && lines<144;i++)__gb_step_cpu(&gb);
    return lines==144?0:-1;
}
int render_original(const uint8_t *program,uint8_t *out){
    return render_original_buttons(program,out,0xFF);
}
