/* Original test-only adapter over pinned SameBoy Core. Never an executor.
   Internal/external bit wiring follows the Expat-licensed upstream libretro
   callback pattern; see sameboy.LICENSE and PROVENANCE.md. */
#ifndef GB_INTERNAL
#define GB_INTERNAL
#endif
#include "gb.h"
#include "timing.h"
#include "display.h"
#include <stdlib.h>
#include <string.h>

_Static_assert(GB_VBLANK_TYPE_NORMAL_FRAME==0 && GB_VBLANK_TYPE_LCD_OFF==1 &&
               GB_VBLANK_TYPE_ARTIFICIAL==2 && GB_VBLANK_TYPE_REPEAT==3 &&
               GB_VBLANK_TYPE_SKIPPED_FRAME==4,"unexpected callback enum layout");

struct qgb_ppu_frame {
    uint64_t cycle,type,lcd_enabled,startup_pending;
    uint8_t pixels[160*144];
};
struct qgb_bus_write {
    uint64_t clock;
    uint16_t address;
    uint8_t value;
};

struct qgb_sameboy {
    GB_gameboy_t gb;
    struct qgb_sameboy *peer;
    uint32_t pixels[160*144];
    uint64_t clocks,frames,edges;
    uint64_t frame_types[5];
    unsigned last_frame_type;
    bool last_frame_lcd_enabled,last_frame_startup_pending;
    bool outgoing;
    struct qgb_ppu_frame *ppu_frames;
    unsigned ppu_capacity,ppu_count;
    bool ppu_overflow;
    bool ppu_seeded;
    bool ppu_stat_pending;
    uint8_t ppu_stat_requested;
    uint64_t ppu_stat_finish;
    struct qgb_bus_write *writes;
    unsigned write_capacity,write_count;
    bool write_overflow;
};
/* Observe attempted bus writes before upstream bus blocking, never prevent or
   alter them. GB_run resets cycles_since_run before each CPU instruction. */
static bool observe_write(GB_gameboy_t *g,uint16_t address,uint8_t value){
    struct qgb_sameboy *p=GB_get_user_data(g);
    if(p->write_count==p->write_capacity){p->write_overflow=true;return true;}
    p->writes[p->write_count++]=(struct qgb_bus_write){
        p->clocks+g->cycles_since_run,address,value};
    return true;
}
static uint32_t rgb(GB_gameboy_t *g,uint8_t r,uint8_t green,uint8_t b){
    (void)g;(void)green;(void)b;return r;
}
static void vblank(GB_gameboy_t *g,GB_vblank_type_t type){
    struct qgb_sameboy *p=GB_get_user_data(g);
    p->frames++;p->last_frame_type=type;
    if((unsigned)type<5)p->frame_types[type]++;
    p->last_frame_lcd_enabled=!!(g->io_registers[GB_IO_LCDC]&GB_LCDC_ENABLE);
    p->last_frame_startup_pending=g->frame_skip_state==GB_FRAMESKIP_LCD_TURNED_ON;
    if(p->ppu_frames) {
        if(p->ppu_count==p->ppu_capacity){p->ppu_overflow=true;return;}
        struct qgb_ppu_frame *f=&p->ppu_frames[p->ppu_count++];
        f->cycle=p->clocks/2;f->type=type;
        f->lcd_enabled=p->last_frame_lcd_enabled;
        f->startup_pending=p->last_frame_startup_pending;
        for(unsigned i=0;i<160*144;i++)f->pixels[i]=(255-p->pixels[i])/85;
    }
}
static void bit_start(GB_gameboy_t *g,bool bit){
    ((struct qgb_sameboy *)GB_get_user_data(g))->outgoing=bit;
}
static bool bit_end(GB_gameboy_t *g){
    struct qgb_sameboy *p=GB_get_user_data(g);p->edges++;
    if(!p->peer)return true;
    bool result=GB_serial_get_data_bit(&p->peer->gb);
    GB_serial_set_data_bit(&p->peer->gb,p->outgoing);return result;
}
void *qgb_sameboy_create(const uint8_t *rom,size_t size,const uint8_t *io){
    struct qgb_sameboy *p=calloc(1,sizeof(*p));if(!p)return NULL;
    GB_init(&p->gb,GB_MODEL_DMG_B);
    GB_load_rom_from_buffer(&p->gb,rom,size);
    GB_set_user_data(&p->gb,p);
    GB_set_border_mode(&p->gb,GB_BORDER_NEVER);
    GB_set_palette(&p->gb,&GB_PALETTE_GREY);
    GB_set_rgb_encode_callback(&p->gb,rgb);
    GB_set_pixels_output(&p->gb,p->pixels);
    GB_set_vblank_callback(&p->gb,vblank);
    /* Explicit deterministic post-firmware entry, not a firmware execution.
       No ROM/RAM game preparation, party state or image is installed here. */
    memset(p->gb.ram,0,p->gb.ram_size);
    memset(p->gb.vram,0,p->gb.vram_size);
    memset(p->gb.oam,0,sizeof(p->gb.oam));
    memset(p->gb.hram,0,sizeof(p->gb.hram));
    if(p->gb.mbc_ram)memset(p->gb.mbc_ram,0,p->gb.mbc_ram_size);
    GB_registers_t *r=GB_get_registers(&p->gb);
    r->af=0x01B0;r->bc=0x0013;r->de=0x00D8;r->hl=0x014D;r->sp=0xFFFE;r->pc=0x0100;
    p->gb.ime=false;p->gb.boot_rom_finished=true;
    for(unsigned i=0;i<256;i++)if(io[i])GB_write_memory(&p->gb,0xFF00+i,io[i]);
    /* SameBoy randomizes power-on wave RAM; declare zeroes for replay. */
    for(unsigned i=0;i<16;i++)GB_write_memory(&p->gb,0xFF30+i,0);
    p->gb.div_counter=0xAB00;
    GB_set_serial_transfer_bit_start_callback(&p->gb,bit_start);
    GB_set_serial_transfer_bit_end_callback(&p->gb,bit_end);
    return p;
}
void qgb_sameboy_connect(void *left,void *right){
    struct qgb_sameboy *a=left,*b=right;a->peer=b;b->peer=a;
}
unsigned qgb_sameboy_step(void *context){
    struct qgb_sameboy *p=context;if(p->ppu_frames)return 0;
    unsigned cycles=GB_run(&p->gb);p->clocks+=cycles;return cycles;
}
int qgb_sameboy_writes_begin(void *context,unsigned capacity){
    struct qgb_sameboy *p=context;
    if(p->clocks || p->frames || p->ppu_frames || p->writes || !capacity || capacity>65536)return -1;
    p->writes=calloc(capacity,sizeof(*p->writes));if(!p->writes)return -2;
    p->write_capacity=capacity;GB_set_write_memory_callback(&p->gb,observe_write);return 0;
}
int qgb_sameboy_writes(void *context,unsigned capacity,uint64_t *out){
    struct qgb_sameboy *p=context;
    if(!p->writes || capacity!=p->write_capacity)return -1;
    if(p->write_overflow)return -2;
    for(unsigned i=0;i<p->write_count;i++) {
        out[3*i]=p->writes[i].clock;out[3*i+1]=p->writes[i].address;out[3*i+2]=p->writes[i].value;
    }
    return p->write_count;
}
void qgb_sameboy_stats(void *context,uint64_t *out){
    struct qgb_sameboy *p=context;out[0]=p->clocks;out[1]=p->frames;out[2]=p->edges;
}
/* Callback metadata only; do not advance clocks or alter the guest/PPU. */
void qgb_sameboy_frame_events(void *context,uint64_t *out){
    struct qgb_sameboy *p=context;
    for(unsigned i=0;i<5;i++)out[i]=p->frame_types[i];
    out[5]=p->last_frame_type;out[6]=p->last_frame_lcd_enabled;
    out[7]=p->last_frame_startup_pending;
}
/* Read-only instruction-boundary registers/timer state, never execution input. */
void qgb_sameboy_cpu(void *context,uint16_t *out){
    struct qgb_sameboy *p=context;GB_registers_t *r=GB_get_registers(&p->gb);
    out[0]=r->af;out[1]=r->bc;out[2]=r->de;out[3]=r->hl;out[4]=r->sp;out[5]=r->pc;
    out[6]=p->gb.ime;out[7]=p->gb.halted;out[8]=p->gb.stopped;out[9]=p->gb.div_counter;
    out[10]=GB_read_memory(&p->gb,0xFF05);out[11]=p->gb.io_registers[GB_IO_TMA];
    out[12]=p->gb.io_registers[GB_IO_TAC]&7;out[13]=p->gb.io_registers[GB_IO_IF]&31;
    out[14]=p->gb.interrupt_enable&31;
    out[15]=p->gb.io_registers[GB_IO_TIMA];out[16]=p->gb.tima_reload_state;
}
/* Raw preparation admission observations only, not a portable hardware state
   or a setter. In particular cycles_for_line is an upstream internal clock. */
void qgb_sameboy_boundary(void *context,uint32_t *out){
    struct qgb_sameboy *p=context;GB_gameboy_t *g=&p->gb;
    out[0]=g->ime_toggle;out[1]=g->halt_bug;out[2]=g->just_halted;
    out[3]=g->mbc_rom_bank;out[4]=g->mbc_ram_bank;out[5]=g->mbc_ram_enable;
    out[6]=g->current_line;out[7]=g->cycles_for_line;
    out[8]=g->io_registers[GB_IO_STAT]&3;out[9]=g->io_registers[GB_IO_LY];
    out[10]=g->frame_skip_state==GB_FRAMESKIP_LCD_TURNED_ON;
    out[11]=g->dma_current_dest;out[12]=g->dma_restarting;
    out[13]=g->serial_count;out[14]=g->mbc_ram_size;
    out[15]=(g->wy_check_modulo>>1)&3;
    out[16]=0;for(unsigned i=0;i<8;i++)out[16]|=!!g->keys[0][i]<<i;
}
/* Raw cartridge storage observation, including disabled/unselected banks.
   No mapper writes, battery import, RTC data or CPU bus reads occur. */
int qgb_sameboy_ram(void *context,uint32_t size,uint8_t *out){
    struct qgb_sameboy *p=context;
    if(size!=p->gb.mbc_ram_size || size>32768)return -1;
    if(size)memcpy(out,p->gb.mbc_ram,size);
    return 0;
}
/* Declarative RAM/I/O image, never bus reads. ROM and cartridge RAM have
   separate owners; unmapped bytes remain zero. No lazy device sync occurs. */
int qgb_sameboy_ram_image(void *context,uint8_t *out){
    struct qgb_sameboy *p=context;GB_gameboy_t *g=&p->gb;
    if(g->ram_size!=8192 || g->vram_size!=8192)return -1;
    memset(out,0,65536);
    memcpy(out+0x8000,g->vram,8192);memcpy(out+0xC000,g->ram,8192);
    memcpy(out+0xE000,g->ram,7680);memcpy(out+0xFE00,g->oam,160);
    memcpy(out+0xFF00,g->io_registers,128);memcpy(out+0xFF80,g->hram,127);
    out[0xFF04]=g->div_counter>>8;out[0xFFFF]=g->interrupt_enable;
    return 0;
}
void qgb_sameboy_memory(void *context,uint8_t *out){
    struct qgb_sameboy *p=context;
    for(unsigned i=0;i<65536;i++)out[i]=GB_read_memory(&p->gb,i);
}
/* Unblocked test observation, not a CPU bus read or execution input. */
void qgb_sameboy_dma(void *context,uint16_t *state,uint8_t *oam){
    struct qgb_sameboy *p=context;
    state[0]=p->gb.dma_current_src;state[1]=p->gb.dma_current_dest;
    state[2]=GB_is_dma_active(&p->gb);
    memcpy(oam,p->gb.oam,160);
}
void qgb_sameboy_buttons(void *context,uint8_t mask){
    GB_set_key_mask(&((struct qgb_sameboy *)context)->gb,(GB_key_mask_t)mask);
}
void qgb_sameboy_pixels(void *context,uint8_t *out){
    struct qgb_sameboy *p=context;for(unsigned i=0;i<160*144;i++)out[i]=(255-p->pixels[i])/85;
}
void qgb_sameboy_destroy(void *context){
    struct qgb_sameboy *p=context;
    if(p->peer)p->peer->peer=NULL;
    GB_free(&p->gb);free(p->ppu_frames);free(p->writes);free(p);
}

/* Independent PPU-only trace checking. GB_run is never called in this mode.
   Only caller-supplied guest bus writes and elapsed T-cycles enter the oracle;
   host-rendered pixels, DMA results, CPU registers and read answers do not. */
int qgb_sameboy_ppu_begin(void *context,unsigned capacity){
    struct qgb_sameboy *p=context;
    if(p->peer || p->clocks || p->frames || p->ppu_frames || p->writes || !capacity || capacity>4096)return -1;
    p->ppu_frames=calloc(capacity,sizeof(*p->ppu_frames));
    if(!p->ppu_frames)return -2;
    p->ppu_capacity=capacity;return 0;
}
/* Guest bytes only; never CPU/PPU latches, timer phase or source pixels. */
static int seed_video(void *context,const uint8_t *memory,int include_wram){
    struct qgb_sameboy *p=context;
    if(!p->ppu_frames || p->peer || p->clocks || p->frames || p->ppu_seeded ||
       p->gb.ram_size!=8192 || p->gb.vram_size!=8192)return -1;
    GB_write_memory(&p->gb,0xFF40,memory[0xFF40]&0x7F);
    if(include_wram)memcpy(p->gb.ram,memory+0xC000,8192);
    memcpy(p->gb.vram,memory+0x8000,8192);
    memcpy(p->gb.oam,memory+0xFE00,160);
    static const uint8_t registers[]={0x42,0x43,0x47,0x48,0x49,0x4A,0x4B};
    for(unsigned i=0;i<sizeof(registers);i++)
        GB_write_memory(&p->gb,0xFF00+registers[i],memory[0xFF00+registers[i]]);
    p->ppu_seeded=true;return 0;
}
/* Declared video/WRAM trace preparation still requires a later generated
   long LCD-off/on epoch before image comparison. Static rendering below is a
   separate oracle operation with synthetic clocks, not bus-trace replay. */
int qgb_sameboy_ppu_seed(void *context,const uint8_t *memory){
    return seed_video(context,memory,1);
}
int qgb_sameboy_ppu_advance(void *context,unsigned cycles){
    struct qgb_sameboy *p=context;
    if(!p->ppu_frames || p->peer || cycles>4194304)return -1;
    for(unsigned i=0;i<cycles;i++) {
        p->clocks+=2;GB_advance_cycles(&p->gb,1);GB_display_sync(&p->gb);
        if(p->ppu_stat_pending && p->clocks==p->ppu_stat_finish) {
            GB_write_memory(&p->gb,0xFF41,p->ppu_stat_requested);
            p->ppu_stat_pending=false;
        }
    }
    return p->ppu_overflow?-2:0;
}
int qgb_sameboy_ppu_write(void *context,uint16_t address,uint8_t value){
    struct qgb_sameboy *p=context;
    if(!p->ppu_frames || p->peer)return -1;
    GB_display_sync(&p->gb);GB_write_memory(&p->gb,address,value);return p->ppu_overflow?-2:0;
}
/* Pinned Core/sm83_cpu.c GB_CONFLICT_STAT_DMG, isolated from CPU execution.
   The bus-write caller supplies the requested byte and its clock. Only the
   peripheral's one-T transient and exceptional HBlank/OAM edge run here. */
int qgb_sameboy_ppu_stat_write(void *context,uint8_t value){
    struct qgb_sameboy *p=context;
    if(!p->ppu_frames || p->peer || p->ppu_stat_pending)return -1;
    GB_display_sync(&p->gb);
    uint8_t transient=(p->gb.display_state==7 &&
                       (p->gb.io_registers[GB_IO_STAT]&0x28)==0x08)?0xDF:0xFF;
    GB_write_memory(&p->gb,0xFF41,transient);
    p->ppu_stat_requested=value;p->ppu_stat_finish=p->clocks+2;p->ppu_stat_pending=true;
    return 0;
}
int qgb_sameboy_ppu_frame(void *context,unsigned index,uint64_t *metadata,uint8_t *pixels){
    struct qgb_sameboy *p=context;
    if(!p->ppu_frames || index>=p->ppu_count || p->ppu_overflow)return -1;
    struct qgb_ppu_frame *f=&p->ppu_frames[index];
    metadata[0]=f->cycle;metadata[1]=f->type;metadata[2]=f->lcd_enabled;metadata[3]=f->startup_pending;
    memcpy(pixels,f->pixels,160*144);return 0;
}
/* Independent static video-memory rendering. No GB_run, guest CPU state,
   WRAM, prepared pipeline latches or image enters this operation. The LCD
   reset and four-frame clock are synthetic oracle inputs, never game inputs.
   This cannot establish generated-write timing or whole-game equivalence. */
int qgb_sameboy_static_video(void *context,const uint8_t *memory,
                             uint8_t *pixels,uint64_t *metadata){
    if(!memory || !pixels || !metadata || !(memory[0xFF40]&0x80))return -1;
    if(qgb_sameboy_ppu_begin(context,8) || seed_video(context,memory,0))return -1;
    if(qgb_sameboy_ppu_advance(context,70224) ||
       qgb_sameboy_ppu_write(context,0xFF40,memory[0xFF40]) ||
       qgb_sameboy_ppu_advance(context,3*70224))return -2;
    struct qgb_sameboy *p=context;unsigned normal=0;struct qgb_ppu_frame *last=NULL;
    for(unsigned i=0;i<p->ppu_count;i++) {
        struct qgb_ppu_frame *f=&p->ppu_frames[i];
        if(f->type==GB_VBLANK_TYPE_NORMAL_FRAME && f->lcd_enabled){normal++;last=f;}
    }
    if(!last || normal<2 || last->startup_pending)return -3;
    memcpy(pixels,last->pixels,160*144);
    metadata[0]=p->clocks/2;metadata[1]=last->cycle;metadata[2]=normal;
    metadata[3]=p->ppu_count;return 0;
}
int qgb_sameboy_ppu_position(void *context,uint16_t *out){
    struct qgb_sameboy *p=context;if(!p->ppu_frames)return -1;
    out[0]=p->gb.current_line;out[1]=p->gb.cycles_for_line;
    out[2]=p->gb.lcd_x;out[3]=p->gb.position_in_line;
    out[4]=p->gb.io_registers[GB_IO_STAT]&3;
    out[5]=p->gb.io_registers[GB_IO_LY];return 0;
}
int qgb_sameboy_ppu_signals(void *context,uint8_t *out){
    struct qgb_sameboy *p=context;if(!p->ppu_frames)return -1;
    out[0]=p->gb.io_registers[GB_IO_LY];out[1]=p->gb.io_registers[GB_IO_STAT];
    out[2]=p->gb.io_registers[GB_IO_IF];out[3]=p->gb.lyc_interrupt_line;
    out[4]=p->gb.stat_interrupt_line;out[5]=p->gb.oam_read_blocked;
    out[6]=p->gb.oam_write_blocked;out[7]=p->gb.vram_read_blocked;
    out[8]=p->gb.vram_write_blocked;return 0;
}
/* Read-only fetch diagnostics; neither CPU execution nor PPU state is supplied. */
int qgb_sameboy_ppu_window(void *context,uint16_t *out){
    struct qgb_sameboy *p=context;if(!p->ppu_frames)return -1;
    out[0]=p->gb.wy_triggered;out[1]=p->gb.wy_check_scheduled;
    out[2]=p->gb.wy_check_modulo;out[3]=p->gb.current_line;
    out[4]=p->gb.ly_for_comparison;return 0;
}
int qgb_sameboy_ppu_object(void *context,uint16_t *out){
    struct qgb_sameboy *p=context;if(!p->ppu_frames)return -1;
    out[0]=p->gb.during_object_fetch;out[1]=p->gb.mode2_y_bus;
    out[2]=p->gb.object_flags;out[3]=p->gb.object_low_line_address;
    out[4]=p->gb.n_visible_objs;out[5]=p->gb.dma_current_dest;
    out[6]=p->gb.fetcher_state;out[7]=(uint8_t)p->gb.position_in_line;
    out[8]=p->gb.lcd_x;out[9]=p->gb.cycles_for_line;
    out[10]=p->gb.object_tile_data[0];out[11]=p->gb.object_tile_data[1];return 0;
}

/* Legitimate battery-backed cartridge input, only before any guest execution.
   The game still loads and validates its own save through ordinary code. */
int qgb_sameboy_battery(void *context,const uint8_t *data,size_t size){
    struct qgb_sameboy *p=context;
    if(p->clocks || size!=p->gb.mbc_ram_size)return -1;
    GB_load_battery_from_buffer(&p->gb,data,size);return 0;
}

int qgb_sameboy_frame(void *context,uint8_t buttons,unsigned limit,unsigned *steps){
    struct qgb_sameboy *p=context;uint64_t target=p->frames+1;
    qgb_sameboy_buttons(context,buttons);*steps=0;
    while(p->frames<target && *steps<limit){
        if(!qgb_sameboy_step(context))return -1;
        (*steps)++;
    }
    return p->frames>=target;
}

/* Both isolated reference CPUs share elapsed-clock scheduling. */
int qgb_sameboy_pair(void *left,void *right,uint64_t interval,unsigned limit,uint64_t *counts){
    struct qgb_sameboy *a=left,*b=right;
    if(a->peer!=b || b->peer!=a)return -1;
    uint64_t target=(a->clocks>b->clocks?a->clocks:b->clocks)+interval;
    uint64_t targets[2]={target,target};
    counts[0]=counts[1]=0;
    while(a->clocks<targets[0] || b->clocks<targets[1]){
        if(counts[0]+counts[1]>=limit)return 0;
        unsigned i=a->clocks>=targets[0]?1:b->clocks>=targets[1]?0:a->clocks<=b->clocks?0:1;
        if(!qgb_sameboy_step(i?right:left))return -1;
        counts[i]++;
    }
    return 1;
}

/* Test-only peripheral observation: IE=0 and genuine guest HALT. No CPU retires. */
int qgb_sameboy_halted_ppu_trace(void *context,unsigned count,uint8_t *out){
    struct qgb_sameboy *p=context;
    if(p->peer || !p->gb.halted || p->gb.stopped || p->gb.interrupt_enable || !count || count>4096)return -1;
    for(unsigned i=0;i<count;i++){
        GB_display_sync(&p->gb);
        out[4*i]=GB_read_memory(&p->gb,0xFF44);
        out[4*i+1]=GB_read_memory(&p->gb,0xFF41);
        out[4*i+2]=GB_read_memory(&p->gb,0xFF0F);
        out[4*i+3]=p->gb.lyc_interrupt_line;
        GB_advance_cycles(&p->gb,1);p->clocks+=2;
    }
    return 0;
}

/* Observe the independent serial divider/latch at M-cycle boundaries. */
int qgb_sameboy_halted_serial_trace(void *context,unsigned count,uint16_t *out){
    struct qgb_sameboy *p=context;
    if(p->peer || !p->gb.halted || p->gb.stopped || p->gb.interrupt_enable || !count || count>1024)return -1;
    for(unsigned i=0;i<count;i++){
        out[6*i]=GB_read_memory(&p->gb,0xFF01);
        out[6*i+1]=GB_read_memory(&p->gb,0xFF02);
        out[6*i+2]=GB_read_memory(&p->gb,0xFF0F);
        out[6*i+3]=p->gb.div_counter;
        out[6*i+4]=p->gb.serial_master_clock;
        out[6*i+5]=p->gb.serial_count;
        GB_advance_cycles(&p->gb,4);p->clocks+=8;
    }
    return 0;
}
