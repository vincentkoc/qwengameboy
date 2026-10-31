/* Test-only adapter. Never linked into or imported by an execution backend. */
#define ENABLE_SOUND 0
#define ENABLE_LCD 0
#include "peanut_gb.h"
#include <string.h>
#include <stdlib.h>

static const uint8_t *fixture_rom;
static uint8_t fixture_ram[32768];
static uint8_t read_rom(struct gb_s *g, uint_fast32_t address) {
    (void)g; return address < 32768 ? fixture_rom[address] : 0xFF;
}
static uint8_t read_ram(struct gb_s *g, uint_fast32_t address) {
    (void)g; return fixture_ram[address & 32767];
}
static void write_ram(struct gb_s *g, uint_fast32_t address, uint8_t value) {
    (void)g; fixture_ram[address & 32767] = value;
}
static void fail(struct gb_s *g, enum gb_error_e error, uint16_t address) {
    (void)g; (void)error; (void)address; abort();
}
void probe(const uint8_t *rom, const uint8_t *initial, uint8_t *memory, uint16_t *out) {
    struct gb_s gb;
    memset(&gb, 0, sizeof(gb));
    fixture_rom = rom;
    gb.gb_rom_read=read_rom; gb.gb_cart_ram_read=read_ram;
    gb.gb_cart_ram_write=write_ram; gb.gb_error=fail;
    gb.selected_rom_bank=1; gb.num_rom_banks_mask=1;
    gb.hram_io[IO_BOOT]=1;
    memcpy(gb.wram,memory+0xC000,sizeof(gb.wram));
    memcpy(gb.vram,memory+0x8000,sizeof(gb.vram));
    memcpy(gb.oam,memory+0xFE00,sizeof(gb.oam));
    gb.cpu_reg.a=initial[0]; gb.cpu_reg.f.reg=initial[1];
    gb.cpu_reg.bc.reg=(initial[2]<<8)|initial[3];
    gb.cpu_reg.de.reg=(initial[4]<<8)|initial[5];
    gb.cpu_reg.hl.reg=(initial[6]<<8)|initial[7];
    gb.cpu_reg.sp.reg=initial[8]|(initial[9]<<8);
    gb.cpu_reg.pc.reg=initial[10]|(initial[11]<<8);
    __gb_step_cpu(&gb);
    out[0]=gb.cpu_reg.a; out[1]=gb.cpu_reg.f.reg;
    out[2]=gb.cpu_reg.bc.bytes.b; out[3]=gb.cpu_reg.bc.bytes.c;
    out[4]=gb.cpu_reg.de.bytes.d; out[5]=gb.cpu_reg.de.bytes.e;
    out[6]=gb.cpu_reg.hl.bytes.h; out[7]=gb.cpu_reg.hl.bytes.l;
    out[8]=gb.cpu_reg.sp.reg; out[9]=gb.cpu_reg.pc.reg;
    out[10]=gb.counter.lcd_off_count;
    memcpy(memory+0xC000,gb.wram,sizeof(gb.wram));
}
