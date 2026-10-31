/* Original test-only byte transport. Pinned CPU/renderer sources are unchanged.
   This callback oracle checks bytes, not silicon edge alignment. */
#include "peanut_prepare.c"

struct reference_cable {
    struct cartridge_probe *probe[2];
    uint8_t byte[2], pending[2], received[2], master[2];
    unsigned exchanges, error;
};
static struct reference_cable *cable;
static int endpoint(struct gb_s *g){return g==&cable->probe[1]->gb;}
static void link_tx(struct gb_s *g,const uint8_t byte){
    int i=endpoint(g);
    if(cable->pending[i]){
        /* External-clock retries can announce the same pending byte again. */
        if(cable->received[i] || cable->byte[i]!=byte)cable->error=1;
        return;
    }
    cable->byte[i]=byte;cable->pending[i]=1;
    cable->master[i]=g->hram_io[IO_SC]&1;
    if(cable->pending[0] && cable->pending[1] && cable->master[0] && cable->master[1])cable->error=2;
}
static enum gb_serial_rx_ret_e link_rx(struct gb_s *g,uint8_t *out){
    int i=endpoint(g),other=i^1;
    if(cable->error || !cable->pending[0] || !cable->pending[1] ||
       cable->master[0]==cable->master[1])return GB_SERIAL_RX_NO_CONNECTION;
    *out=cable->byte[other];cable->received[i]=1;
    if(cable->received[other]){
        cable->pending[0]=cable->pending[1]=0;
        cable->received[0]=cable->received[1]=0;cable->exchanges++;
    }
    return GB_SERIAL_RX_SUCCESS;
}
int reference_link_connect(void *left,void *right){
    if(cable || left==right)return -1;
    cable=calloc(1,sizeof(*cable));if(!cable)return -1;
    cable->probe[0]=left;cable->probe[1]=right;
    for(int i=0;i<2;i++)cable->probe[i]->serial_ever_connected=1;
    gb_init_serial(&cable->probe[0]->gb,link_tx,link_rx);
    gb_init_serial(&cable->probe[1]->gb,link_tx,link_rx);
    return 0;
}
void reference_link_stats(uint32_t *out){
    out[0]=cable->exchanges;out[1]=cable->error;
    out[2]=cable->pending[0]|(cable->pending[1]<<1);
}
int reference_link_step(void *context,uint32_t *out){
    struct gb_s *g=&((struct cartridge_probe *)context)->gb;
    /* The pinned HALT fast-forward cannot return without a possible source.
       Reject this reference limitation instead of hanging a paired driver. */
    if((g->gb_halt || __gb_read(g,g->cpu_reg.pc.reg)==0x76) &&
       !(g->hram_io[IO_LCDC]&128) && !(g->hram_io[IO_TAC]&4) &&
       (g->hram_io[IO_SC]&0x81)!=0x81 &&
       !(g->hram_io[IO_IF]&g->hram_io[IO_IE]&31))return -2;
    return cartridge_step(context,out);
}
void reference_link_disconnect(void){
    if(!cable)return;
    for(int i=0;i<2;i++)gb_init_serial(&cable->probe[i]->gb,NULL,NULL);
    free(cable);cable=NULL;
}

/* Ordinary controller input and read-only frame observation for separately
   prepared contexts. No CPU, party or cartridge-memory state is installed. */
void reference_link_buttons(void *context,uint8_t buttons){
    struct gb_s *g=&((struct cartridge_probe *)context)->gb;
    uint8_t old=__gb_read(g,0xFF00)&15;
    g->direct.joypad=(uint8_t)~(((buttons&15)<<4)|(buttons>>4));
    if(old&~__gb_read(g,0xFF00)&15)g->hram_io[IO_IF]|=CONTROL_INTR;
}
int reference_link_step_frame(void *context,uint32_t *out,int *frame){
    struct gb_s *g=&((struct cartridge_probe *)context)->gb;
    g->gb_frame=false;
    int error=reference_link_step(context,out);
    *frame=!!g->gb_frame;return error;
}
