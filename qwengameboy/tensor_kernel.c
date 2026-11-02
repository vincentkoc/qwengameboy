/* Generic emitted-tensor arithmetic. No guest instructions, addresses or CPU state. */
#define _POSIX_C_SOURCE 200809L
#include <stdint.h>
#include <time.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <float.h>

typedef struct {
    int rows,columns;int32_t *row_ids,*cols;double *values;
} RowBatch;
typedef struct {
    RowBatch *groups;int32_t *row_group;int count;uint64_t calls;
} RowBatches;
typedef struct {
    int32_t *rows, *cols; double *values; int n, height, width;
    int32_t *used; float *previous, *cached; int nused; uint64_t *profile;
    int32_t *row_ptr,*row_order,*col_ptr,*col_order;uint8_t *dirty;
    int32_t *dirty_rows;int valid,changed_rows;
    int32_t *runs;int run_count;int nonzero_rows,track_nonzero;
    int32_t *ordered_cols;double *ordered_values;
    RowBatches *batches;
} Matrix;
typedef struct {
    uintptr_t *addresses;uint32_t *values;size_t capacity,count;int overflow;
} Journal;
static void journal_bits(Journal *j,float *target,uint32_t value) {
    uint32_t old;memcpy(&old,target,4);
    if(old!=value) {
        if(j->count<j->capacity) {
            j->addresses[j->count]=(uintptr_t)target;j->values[j->count++]=value;
        } else j->overflow=1;
    }
    memcpy(target,&value,4);
}
static void journal_float(Journal *j,float *target,float value) {
    uint32_t bits;memcpy(&bits,&value,4);journal_bits(j,target,bits);
}
/* Opaque addresses originate only in this executor's physical write journal.
   The Python owner/generation guard rejects cross-instance or stale replay. */
void qgb_apply_writes(const uintptr_t *addresses,const uint32_t *values,size_t count) {
    for(size_t i=0;i<count;i++)memcpy((void *)addresses[i],&values[i],4);
}
typedef struct {int valid,kn,qn,row;} Support;
static void key_support(Support *s,const float *keys,const float *query) {
    if(s->valid)return;
    s->kn=s->qn=s->row=0;
    for(int j=0;j<128;j++) {
        if(keys[j]!=0){s->kn++;s->row=j;}if(query[j]!=0)s->qn++;
    }
    s->valid=1;
}
typedef struct {float a,log,value;int valid;} Decay;
static float delta_decay(Decay *cache,float a,float log) {
    if(cache && cache->valid && !memcmp(&cache->a,&a,4) && !memcmp(&cache->log,&log,4))
        return cache->value;
    float soft=fmaxf(a,0.0f)+log1pf(expf(-fabsf(a)));
    float value=expf(-expf(log)*soft);
    if(cache){cache->a=a;cache->log=log;cache->value=value;cache->valid=1;}
    return value;
}
typedef struct {
    Matrix maps[8];
    float *norm1, *norm2, *conv, *a_log, *dt, *gated_norm, *history;
    float **recurrent;
    int *active;
    int count, kernel, finite_conv;
    int *conv_active;int conv_count;
    float *conv_cached;uint8_t *conv_valid;
    int32_t *conv_pending;uint8_t *conv_marked;int conv_pending_count;
    Decay *decay_cache;
    Support *support;
} Layer;
typedef struct {
    int32_t *parents,*cols;double *values,*sums;int32_t *leaves;int count;
} Prefix;
typedef struct {double *low,*high;int columns,slots,block;} HeadBounds;
typedef struct {
    int32_t *used;float *previous;int count;float inverse;int valid;uint64_t hits;
} InputCache;
typedef struct {
    int hidden, nk, nv, layers, vocab;
    float eps;
    float *embedding, *norm;
    Matrix head;
    Layer *layer;
    Prefix *head_prefix;
    Journal *journal;
    HeadBounds *head_bounds;
    InputCache *mlp_inputs;
} Model;

/* Only the two immutable MLP input projections are reused. Their consumed raw
   columns and the RMS inverse must match bit for bit; output projection and
   residual addition still run. No recurrent transition is omitted here. */
static int inputs_match(InputCache *cache,const Layer *la,const float *x,
                          int safe,int valid,float inverse) {
    if(!cache || !cache->valid || !safe || !valid ||
       memcmp(&cache->inverse,&inverse,4) || !la->maps[5].valid || !la->maps[6].valid)return 0;
    for(int i=0;i<cache->count;i++)
        if(memcmp(cache->previous+i,x+cache->used[i],4))return 0;
    cache->hits++;return 1;
}
static void inputs_update(InputCache *cache,const Layer *la,const float *x,
                            int entry_safe,int valid,float inverse) {
    if(!cache)return;
    cache->valid=entry_safe && valid && la->maps[5].valid && la->maps[6].valid;
    if(!cache->valid)return;
    for(int i=0;i<cache->count;i++)cache->previous[i]=x[cache->used[i]];
    cache->inverse=inverse;
}

static int profiling;
static uint64_t forward_ns, forward_calls, norm_ns, conv_ns, gdn_ns, conv_calls, conv_hits, norm_reductions, norm_hits;
static uint64_t now_ns(void) {
    struct timespec t; clock_gettime(CLOCK_MONOTONIC,&t);
    return (uint64_t)t.tv_sec*1000000000ULL+t.tv_nsec;
}
void qgb_profile(int enabled) { profiling=enabled; forward_ns=forward_calls=norm_ns=conv_ns=gdn_ns=conv_calls=conv_hits=norm_reductions=norm_hits=0; }
int qgb_profile_enabled(void) { return profiling; }
void qgb_profile_totals(uint64_t *out) { out[0]=forward_calls;out[1]=forward_ns;out[2]=norm_ns;out[3]=conv_ns;out[4]=gdn_ns;out[5]=conv_calls;out[6]=conv_hits;out[7]=norm_reductions;out[8]=norm_hits; }

static float bf(float x) {
    uint32_t u; memcpy(&u, &x, 4);
    u = (u + 0x7fffU + ((u >> 16) & 1U)) & 0xffff0000U;
    memcpy(&x, &u, 4); return x;
}
/* NumPy contiguous float32 reduction tree; contraction is disabled at build. */
static float sum(const float *a, int n) {
    if(n < 8) { float s=-0.0f; for(int i=0;i<n;i++)s+=a[i]; return s; }
    if(n<=128) {
        float r[8]; for(int j=0;j<8;j++)r[j]=a[j];
        int i=8; for(;i<n-(n%8);i+=8)for(int j=0;j<8;j++)r[j]+=a[i+j];
        float s=((r[0]+r[1])+(r[2]+r[3]))+((r[4]+r[5])+(r[6]+r[7]));
        for(;i<n;i++)s+=a[i]; return s;
    }
    int half=n/2; half-=half%8; return sum(a,half)+sum(a+half,n-half);
}
static float silu(float x) {
    /* Exact float32 saturation, not an approximation: expf(104) overflows;
       1+expf(-18) rounds to 1. Preserve -infinity's NaN and signed zero. */
    if(x>=18.0f)return x;
    if(x<=-104.0f && isfinite(x))return -0.0f;
    return x/(1.0f+expf(-x));
}
static inline __attribute__((always_inline)) void mat_row(Matrix *m,const float *x,int row) {
    double value=0;
    if(m->ordered_cols) {
        for(int j=m->row_ptr[row];j<m->row_ptr[row+1];j++) {
            int col=m->ordered_cols[j];
            if(x[col]!=0.0f)value+=m->ordered_values[j]*(double)x[col];
        }
    } else for(int j=m->row_ptr[row];j<m->row_ptr[row+1];j++) {
        int i=m->row_order[j];
        if(x[m->cols[i]]!=0.0f)value+=m->values[i]*(double)x[m->cols[i]];
    }
    float rounded=bf((float)value);
    if(m->track_nonzero)m->nonzero_rows+=(rounded!=0.0f)-(m->cached[row]!=0.0f);
    m->cached[row]=rounded;m->dirty[row]=0;
}
static void mat(Matrix *m, const float *x, float *y, double *scratch) {
    uint64_t start=profiling?now_ns():0;
    int changed=0,count=0;
    (void)scratch;
    if(m->valid && m->run_count) {
        int same=1;
        for(int r=0;r<m->run_count;r++) {
            int at=m->runs[r],end=m->runs[r+1];
            if(memcmp(m->previous+at,x+m->used[at],(size_t)(end-at)*sizeof(float))) {
                same=0;break;
            }
        }
        if(same) {
            m->changed_rows=0;
            if(y)memcpy(y,m->cached,m->height*sizeof(float));
            if(profiling){m->profile[0]++;m->profile[1]++;m->profile[3]+=now_ns()-start;}
            return;
        }
    }
    for(int i=0;i<m->nused;i++)if(!m->valid || memcmp(&m->previous[i],&x[m->used[i]],4)) {
        changed++;m->previous[i]=x[m->used[i]];
        for(int j=m->col_ptr[i];j<m->col_ptr[i+1];j++) {
            int row=m->rows[m->col_order[j]];
            if(!m->dirty[row]){m->dirty[row]=1;m->dirty_rows[count++]=row;}
        }
    }
    m->changed_rows=count;
    if(profiling){m->profile[0]++;m->profile[2]+=changed;}
    if(profiling && !changed)m->profile[1]++;
    RowBatches *batches=m->batches;
    if(!batches)for(int r=0;r<count;r++)mat_row(m,x,m->dirty_rows[r]);
    else for(int r=0;r<count;r++) {
        int row=m->dirty_rows[r],group=batches->row_group[row];
        if(group>=0) {
            if(!m->dirty[row])continue;
            RowBatch *batch=batches->groups+group;
            /* Rows sharing the complete ordered input sequence become dirty
               together. SIMD lanes are independent rows; each row retains its
               original left-to-right double additions, including duplicates. */
            for(int base=0;base<batch->rows;base+=8) {
                int width=batch->rows-base;if(width>8)width=8;
                double sums[8]={0};
                for(int j=0;j<batch->columns;j++) {
                    float input=x[batch->cols[j]];
                    if(input!=0.0f) {
                        const double *coefficients=batch->values+(size_t)j*batch->rows+base;
                        #if defined(__clang__)
                        #pragma clang loop vectorize(enable) interleave(disable)
                        #endif
                        for(int k=0;k<width;k++)sums[k]+=coefficients[k]*(double)input;
                    }
                }
                for(int k=0;k<width;k++) {
                    int target=batch->row_ids[base+k];float rounded=bf((float)sums[k]);
                    if(m->track_nonzero)m->nonzero_rows+=(rounded!=0.0f)-(m->cached[target]!=0.0f);
                    m->cached[target]=rounded;m->dirty[target]=0;
                }
            }
            batches->calls++;continue;
        }
        mat_row(m,x,row);
    }
    m->valid=1;if(y)memcpy(y,m->cached,m->height*sizeof(float));
    if(profiling)m->profile[3]+=now_ns()-start;
}
/* A shared prefix repeats exactly the same double additions as each COO row.
   Parent indices precede children; neither terms nor rounding are reordered. */
static void prefix_mat(Matrix *m,Prefix *p,const float *x) {
    uint64_t start=profiling?now_ns():0;
    int changed=0;
    for(int i=0;i<m->nused;i++)if(!m->valid || memcmp(&m->previous[i],&x[m->used[i]],4)) {
        changed++;m->previous[i]=x[m->used[i]];
    }
    if(profiling){m->profile[0]++;m->profile[2]+=changed;if(!changed)m->profile[1]++;}
    if(changed || !m->valid) {
        for(int i=1;i<p->count;i++) {
            double value=p->sums[p->parents[i]];
            if(x[p->cols[i]]!=0.0f)value+=p->values[i]*(double)x[p->cols[i]];
            p->sums[i]=value;
        }
        for(int i=0;i<m->height;i++)m->cached[i]=bf((float)p->sums[p->leaves[i]]);
    }
    m->valid=1;
    if(profiling)m->profile[3]+=now_ns()-start;
}
/* Coefficient intervals eliminate rows only when their rounded score cannot
   reach the current winner. Leaf scores retain the original ordered COO sum.
   The small sparse-column admission and generous outward guard cover both
   interval summation and any leaf's double-addition order. Extreme magnitudes
   decline the optimization, preserving the original nonfinite rejection. */
static double head_upper(const Matrix *m,const HeadBounds *b,const float *x,int node,double *magnitude) {
    double upper=0,absolute=0;
    for(int j=0;j<b->columns;j++) {
        double input=x[m->used[j]];
        double a=b->low[node*b->columns+j]*input,c=b->high[node*b->columns+j]*input;
        upper+=fmax(a,c);absolute+=fabs(a)+fabs(c);
    }
    if(magnitude)*magnitude=absolute;
    double guard=(absolute+1.0)*DBL_EPSILON*(8*b->columns+8);
    return (double)bf((float)nextafter(upper+guard,INFINITY));
}
typedef struct {int best,tied,bad;float score;} HeadWinner;
static void head_search(const Matrix *m,const HeadBounds *b,const float *x,int node,int start,int span,HeadWinner *winner) {
    if(start>=m->height)return;
    if(head_upper(m,b,x,node,NULL)<winner->score)return;
    if(node>=b->slots) {
        int end=start+span;if(end>m->height)end=m->height;
        for(int row=start;row<end;row++) {
            double value=0;
            for(int at=m->row_ptr[row];at<m->row_ptr[row+1];at++) {
                int i=m->row_order[at];
                if(x[m->cols[i]]!=0.0f)value+=m->values[i]*(double)x[m->cols[i]];
            }
            float score=bf((float)value);
            if(!isfinite(score)){winner->bad=1;return;}
            if(winner->best<0 || score>winner->score){winner->score=score;winner->best=row;winner->tied=0;}
            else if(score==winner->score)winner->tied=1;
        }
        return;
    }
    int half=span/2,left=node*2,right=left+1;
    double a=head_upper(m,b,x,left,NULL),c=start+half<m->height?head_upper(m,b,x,right,NULL):-INFINITY;
    if(c>a){head_search(m,b,x,right,start+half,half,winner);head_search(m,b,x,left,start,half,winner);}
    else {head_search(m,b,x,left,start,half,winner);head_search(m,b,x,right,start+half,half,winner);}
}
static int bounded_head(Matrix *m,const HeadBounds *b,const float *x,int *best) {
    if(!b || !b->columns)return 0;
    for(int j=0;j<b->columns;j++)if(!isfinite(x[m->used[j]]))return 0;
    double magnitude;
    head_upper(m,b,x,1,&magnitude);
    /* This stronger bound keeps every leaf sum, cast and bf16 round finite.
       It also avoids relying on relative error bounds for tiny underflows. */
    if(!isfinite(magnitude) || magnitude>FLT_MAX/4.0)return 0;
    uint64_t start=profiling?now_ns():0;
    HeadWinner winner={-1,0,0,-INFINITY};
    head_search(m,b,x,1,0,b->slots*b->block,&winner);
    *best=winner.bad || winner.tied?-1:winner.best;
    m->valid=0; /* A later fallback must never see partial head outputs. */
    if(profiling){m->profile[0]++;m->profile[3]+=now_ns()-start;}
    return 1;
}
static void norm(const float *x,const float *w,float *y,int n,float eps,float *scratch,
                 const Matrix *consumers,int count,float *inverse,int *valid) {
    if(!*valid) {
        for(int i=0;i<n;i++)scratch[i]=x[i]*x[i];
        *inverse=1.0f/sqrtf(sum(scratch,n)/(float)n+eps);*valid=1;
        if(profiling)norm_reductions++;
    } else if(profiling)norm_hits++;
    float inv=*inverse;
    /* Every input participates in the unchanged reduction. Only columns
       consumed by the next sparse projections need an output value. */
    int used=0;for(int m=0;m<count;m++)used+=consumers[m].nused;
    if(used>=n) {
        for(int i=0;i<n;i++)y[i]=bf((x[i]*inv)*(1.0f+w[i]));
    } else for(int m=0;m<count;m++)for(int j=0;j<consumers[m].nused;j++) {
        int i=consumers[m].used[j];y[i]=bf((x[i]*inv)*(1.0f+w[i]));
    }
}

/* Fuse exact input-change detection with the existing residual update. No
   cached input copy, extra scan, or changed reduction order is needed. */
static int residual(float *x,const Matrix *m,int n,int *safe) {
    /* For already rounded finite x without -0, either zero sign is inert. */
    if(*safe && m->track_nonzero && !m->nonzero_rows)return 1;
    const float *delta=m->cached;
    uint32_t changed=0,exceptional=0;
    /* Outside the coefficient row support, the projection is exactly +0.
       Once x is rounded, finite and free of -0, adding +0 is bit-inert.
       Unrounded embeddings and exceptional results always take a full pass. */
    int sparse=*safe;
    for(int at=0;at<(sparse?m->n:n);) {
        int i=sparse?m->rows[m->row_order[at]]:at;
        at=sparse?m->row_ptr[i+1]:at+1;
        uint32_t before,after;memcpy(&before,&x[i],4);
        float value=bf(x[i]+delta[i]);memcpy(&after,&value,4);
        changed|=before^after;x[i]=value;
        exceptional|=(after&0x7f800000U)==0x7f800000U || after==0x80000000U;
    }
    *safe=!exceptional;
    return changed==0;
}

/* Per-forward cache of the original sum tree, never an add/subtract delta.
   Changed residual bits invalidate ancestors of the refreshed squared value.
   The original helpers above remain arithmetic counterfactuals for tests. */
typedef struct {float *squares,*values;int *leaves;uint8_t *dirty;int ready;const float *normalized_weights;int normalized_full;} Reduction;
static void reduction_build(Reduction *r,int at,int offset,int n) {
    r->dirty[at]=1;
    if(n<=128){for(int i=offset;i<offset+n;i++)r->leaves[i]=at;return;}
    int half=n/2;half-=half%8;
    reduction_build(r,at*2,offset,half);reduction_build(r,at*2+1,offset+half,n-half);
}
static float reduction_value(Reduction *r,int at,int offset,int n) {
    if(!r->dirty[at])return r->values[at];
    float value;
    if(n<=128)value=sum(r->squares+offset,n);
    else {int half=n/2;half-=half%8;value=reduction_value(r,at*2,offset,half)+reduction_value(r,at*2+1,offset+half,n-half);}
    r->dirty[at]=0;r->values[at]=value;return value;
}

static void norm_reduced(const float *x,const float *w,float *y,int n,float eps,float *scratch,
                 const Matrix *consumers,int count,float *inverse,int *valid,Reduction *r) {
    /* The forward owns one y buffer. Reuse only a complete result for the
       same immutable coefficients and an unchanged, exactly proved residual. */
    if(*valid && r->normalized_full && r->normalized_weights==w){if(profiling)norm_hits++;return;}
    r->normalized_full=0;
    if(!*valid) {
        if(!r->ready){for(int i=0;i<n;i++)r->squares[i]=x[i]*x[i];r->ready=1;}
        *inverse=1.0f/sqrtf(reduction_value(r,1,0,n)/(float)n+eps);*valid=1;
        if(profiling)norm_reductions++;
    } else if(profiling)norm_hits++;
    float inv=*inverse;
    /* Every input participates in the unchanged reduction. Only columns
       consumed by the next sparse projections need an output value. */
    int used=0;for(int m=0;m<count;m++)used+=consumers[m].nused;
    if(used>=n) {
        r->normalized_full=1;r->normalized_weights=w;
        for(int i=0;i<n;i++)y[i]=bf((x[i]*inv)*(1.0f+w[i]));
    } else for(int m=0;m<count;m++)for(int j=0;j<consumers[m].nused;j++) {
        int i=consumers[m].used[j];y[i]=bf((x[i]*inv)*(1.0f+w[i]));
    }
}

static int residual_reduced(float *x,const Matrix *m,int n,int *safe,Reduction *r) {
    /* For already rounded finite x without -0, either zero sign is inert. */
    if(*safe && m->track_nonzero && !m->nonzero_rows)return 1;
    const float *delta=m->cached;
    uint32_t changed=0,exceptional=0;
    /* Outside the coefficient row support, the projection is exactly +0.
       Once x is rounded, finite and free of -0, adding +0 is bit-inert.
       Unrounded embeddings and exceptional results always take a full pass. */
    int sparse=*safe;
    for(int at=0;at<(sparse?m->n:n);) {
        int i=sparse?m->rows[m->row_order[at]]:at;
        at=sparse?m->row_ptr[i+1]:at+1;
        uint32_t before,after;memcpy(&before,&x[i],4);
        float value=bf(x[i]+delta[i]);memcpy(&after,&value,4);
        changed|=before^after;x[i]=value;
        if(before!=after && r->ready){r->squares[i]=value*value;for(int at=r->leaves[i];at;at/=2)r->dirty[at]=1;}
        exceptional|=(after&0x7f800000U)==0x7f800000U || after==0x80000000U;
    }
    *safe=!exceptional;
    return changed==0;
}

/* Full numeric capture/comparison for fixed-point proofs, with no arithmetic
   or interpretation of the emitted state. Derived operator caches are excluded. */
int qgb_numeric_state(Model *m,unsigned char *buffer,size_t bytes,int compare) {
    size_t required=0;
    for(int l=0;l<m->layers;l++) {
        Layer *la=&m->layer[l];
        required+=((size_t)(2*m->nk+m->nv)*128*la->kernel+(size_t)la->count*16384)*sizeof(float);
    }
    if(bytes!=required || (bytes && !buffer))return -1;
    for(int l=0;l<m->layers;l++) {
        Layer *la=&m->layer[l];
        size_t n=(size_t)(2*m->nk+m->nv)*128*la->kernel*sizeof(float);
        if(compare) {if(memcmp(buffer,la->history,n))return 0;}
        else memcpy(buffer,la->history,n);
        buffer+=n;
        for(int vi=0;vi<la->count;vi++) {
            n=16384*sizeof(float);
            if(compare) {if(memcmp(buffer,la->recurrent[la->active[vi]],n))return 0;}
            else memcpy(buffer,la->recurrent[la->active[vi]],n);
            buffer+=n;
        }
    }
    return 1;
}

int qgb_forward_input(Model *m,int token,const float *input,float *residual) {
    uint64_t start=profiling?now_ns():0;
    int h=m->hidden,nk=m->nk,nv=m->nv,qdim=(2*nk+nv)*128;
    int max=h>qdim?h:qdim;
    for(int l=0;l<m->layers;l++)for(int j=0;j<8;j++)
        if(m->layer[l].maps[j].height>max)max=m->layer[l].maps[j].height;
    if(m->vocab>max)max=m->vocab;
    float *arena=calloc((size_t)(h*2+nv*128+nv+max*3),sizeof(float));
    if(!arena)return -2;
    Reduction reduction={0};
    reduction.squares=calloc(h,sizeof(float));reduction.values=calloc(h*2,sizeof(float));
    reduction.leaves=calloc(h,sizeof(int));reduction.dirty=calloc(h*2,1);
    if(!reduction.squares || !reduction.values || !reduction.leaves || !reduction.dirty){free(reduction.squares);free(reduction.values);free(reduction.leaves);free(reduction.dirty);free(arena);return -2;}
    reduction_build(&reduction,1,0,h);
    double *scratch=NULL; /* Sparse row accumulation needs no dense double vector. */
    float *x=arena,*y=x+h,*out=y+h,*beta=out+nv*128,*tmp=beta+nv;
    float *gate=tmp+max,*result=gate+max;
    memcpy(x,input?input:m->embedding+(size_t)token*h,h*sizeof(float));
    float inverse=0;int norm_valid=0,residual_safe=0;
    for(int l=0;l<m->layers;l++) {
        Layer *la=&m->layer[l];
        uint64_t stage=profiling?now_ns():0;
        norm_reduced(x,la->norm1,y,h,m->eps,tmp,la->maps,4,&inverse,&norm_valid,&reduction);
        if(profiling)norm_ns+=now_ns()-stage;
        mat(&la->maps[0],y,NULL,scratch);
        if(profiling)stage=now_ns();
        /* Only a changed projection row or an unsettled history can change a
           convolution. Stable rows reuse their previously computed activation. */
        Matrix *projection=&la->maps[0];
        for(int r=0;r<projection->changed_rows;r++) {
            int i=projection->dirty_rows[r];
            if(!la->conv_marked[i]){la->conv_marked[i]=1;la->conv_pending[la->conv_pending_count++]=i;}
        }
        float *qkv=la->conv_cached;
        if(profiling){conv_calls+=la->conv_count;conv_hits+=la->conv_count-la->conv_pending_count;}
        /* Validity 2 adds a derived proof: the previous GDN transition left
           every recurrent bit unchanged. Reuse also needs identical source
           projections and already settled convolution histories. Bind, restore
           and numeric replay invalidate these flags through the usual caches. */
        int gdn_stable=la->maps[4].valid==2 && !la->conv_pending_count && !projection->changed_rows;
        int pending=0;
        if(la->kernel==1) {
            /* A one-sample history settles immediately. Keep its canonical
               write/journal, then revisit only changed projection rows. */
            for(int ci=0;ci<la->conv_pending_count;ci++) {
                int i=la->conv_pending[ci];
                if(la->support && i<2*nk*128)la->support[(i/128)%nk].valid=0;
                float input=projection->cached[i],*hist=la->history+i;
                uint32_t bits,old;memcpy(&bits,&input,4);memcpy(&old,hist,4);
                if(la->conv_valid[i] && bits==old) {
                    if(profiling)conv_hits++;la->conv_marked[i]=0;continue;
                }
                if(la->finite_conv && bits==0 && old==0) {
                    qkv[i]=0;la->conv_valid[i]=1;la->conv_marked[i]=0;continue;
                }
                if(m->journal)journal_bits(m->journal,hist,bits);
                else *hist=input;
                float v=0;v+=hist[0]*la->conv[i];
                v=bf(v);qkv[i]=v==0.0f?v:bf(silu(v));
                la->conv_valid[i]=1;la->conv_marked[i]=0;
            }
        } else {
        for(int ci=0;ci<la->conv_pending_count;ci++) {
            int i=la->conv_pending[ci];
            if(la->support && i<2*nk*128)la->support[(i/128)%nk].valid=0;
            float input=projection->cached[i];
            float *hist=la->history+i*la->kernel;
            /* A zero convolution window stays exactly zero for finite taps.
               Preserve the history bit for bit; do not skip a signed-zero input. */
            uint32_t bits;memcpy(&bits,&input,4);
            const float zero4[4]={0};
            const float repeated[4]={input,input,input,input};
            /* Cached activation belongs to the current history window. If the
               next input leaves that window bit-identical, nothing changes. */
            if(la->kernel==4 && la->conv_valid[i] && !memcmp(hist,repeated,sizeof(repeated))) {
                if(profiling)conv_hits++;la->conv_marked[i]=0;continue;
            }
            if(la->finite_conv && la->kernel==4 && bits==0 && !memcmp(hist,zero4,sizeof(zero4))) {
                qkv[i]=0;la->conv_cached[i]=0;la->conv_valid[i]=1;la->conv_marked[i]=0;continue;
            }
            if(m->journal) {
                for(int j=0;j<la->kernel-1;j++) {
                    uint32_t bits;memcpy(&bits,hist+j+1,4);journal_bits(m->journal,hist+j,bits);
                }
                uint32_t bits;memcpy(&bits,&input,4);journal_bits(m->journal,hist+la->kernel-1,bits);
            } else {memmove(hist,hist+1,(la->kernel-1)*sizeof(float));hist[la->kernel-1]=input;}
            float v=0;for(int j=0;j<la->kernel;j++)v+=hist[j]*la->conv[i*la->kernel+j];
            v=bf(v);qkv[i]=v==0.0f?v:bf(silu(v));
            la->conv_cached[i]=qkv[i];la->conv_valid[i]=1;
            if(la->kernel!=4 || memcmp(hist,repeated,sizeof(repeated)))la->conv_pending[pending++]=i;
            else la->conv_marked[i]=0;
        }
        }
        la->conv_pending_count=pending;
        if(profiling)conv_ns+=now_ns()-stage;
        mat(&la->maps[1],y,NULL,scratch);mat(&la->maps[2],y,NULL,scratch);
        const float *z=la->maps[1].cached,*aa=la->maps[2].cached;
        mat(&la->maps[3],y,beta,scratch);
        for(int vi=0;vi<la->count;vi++) {
            int i=la->active[vi];beta[i]=bf(1.0f/(1.0f+expf(-beta[i])));
        }
        gdn_stable &= !la->maps[1].changed_rows && !la->maps[2].changed_rows && !la->maps[3].changed_rows;
        int gdn_fixed=1;
        if(gdn_stable){la->maps[4].changed_rows=0; if(profiling){la->maps[4].profile[0]++;la->maps[4].profile[1]++;}}
        else {
        /* Only the downstream projection consumes this scratch vector. */
        if(la->maps[4].nused < nv*128) {
            for(int j=0;j<la->maps[4].nused;j++)out[la->maps[4].used[j]]=0.0f;
        } else memset(out,0,nv*128*sizeof(float));
        if(profiling)stage=now_ns();
        for(int vi=0;vi<la->count;vi++) {
            int v=la->active[vi],kh=v/(nv/nk);
            float *keys=qkv+nk*128+kh*128,*query=qkv+kh*128;
            float *values=qkv+2*nk*128+v*128,*state=la->recurrent[v];
            float a=aa[v]+la->dt[v];
            float decay=delta_decay(la->decay_cache?&la->decay_cache[v]:NULL,a,la->a_log[v]);
            if(decay!=1.0f) {
                gdn_fixed=0;
                if(m->journal)for(int i=0;i<16384;i++)journal_float(m->journal,state+i,state[i]*decay);
                else for(int i=0;i<16384;i++)state[i]*=decay;
            }
            Support local={0},*support=la->support?&la->support[kh]:&local;
            key_support(support,keys,query);
            int kn=support->kn,qn=support->qn,row=support->row;
            if(kn && beta[v]!=0) {
                float k[128];for(int j=0;j<128;j++)tmp[j]=keys[j]*keys[j];
                float inv=1.0f/sqrtf(sum(tmp,128)+1e-6f);
                for(int j=0;j<128;j++)k[j]=keys[j]*inv;
                if(kn==1 && k[row]==1.0f) {
                    /* Compare all row bits, including signed zero; dense or
                       decaying transitions conservatively decline reuse. */
                    float previous_row[128];memcpy(previous_row,state+row*128,sizeof(previous_row));
                    if(m->journal)for(int j=0;j<128;j++) {
                        float *target=state+row*128+j;
                        journal_float(m->journal,target,*target+(values[j]-*target)*beta[v]);
                    } else for(int j=0;j<128;j++)state[row*128+j]+=(values[j]-state[row*128+j])*beta[v];
                    if(memcmp(previous_row,state+row*128,sizeof(previous_row)))gdn_fixed=0;
                } else {
                    gdn_fixed=0;
                    float diff[128]={0};
                    for(int i=0;i<128;i++)for(int j=0;j<128;j++)diff[j]+=state[i*128+j]*k[i];
                    for(int j=0;j<128;j++)diff[j]=(values[j]-diff[j])*beta[v];
                    if(m->journal)for(int i=0;i<128;i++)for(int j=0;j<128;j++) {
                        float *target=state+i*128+j;
                        journal_float(m->journal,target,*target+k[i]*diff[j]);
                    } else for(int i=0;i<128;i++)for(int j=0;j<128;j++)state[i*128+j]+=k[i]*diff[j];
                }
            }
            if(!qn)continue;
            for(int j=0;j<128;j++)tmp[j]=query[j]*query[j];
            float inv=1.0f/sqrtf(sum(tmp,128)+1e-6f),q[128],r[128];
            for(int j=0;j<128;j++)q[j]=(query[j]*inv)/sqrtf(128.0f);
            memset(r,0,sizeof(r));
            for(int i=0;i<128;i++)if(query[i]!=0)
                for(int j=0;j<128;j++)r[j]+=state[i*128+j]*q[i];
            for(int j=0;j<128;j++){r[j]=bf(r[j]);tmp[j]=r[j]*r[j];}
            inv=1.0f/sqrtf(sum(tmp,128)/128.0f+m->eps);
            for(int j=0;j<128;j++)out[v*128+j]=bf(bf(bf(r[j]*inv)*la->gated_norm[j])*silu(z[v*128+j]));
        }
        if(profiling)gdn_ns+=now_ns()-stage;
        mat(&la->maps[4],out,NULL,scratch);
        la->maps[4].valid=gdn_fixed?2:1;
        }
        norm_valid&=residual_reduced(x,&la->maps[4],h,&residual_safe,&reduction);
        if(profiling)stage=now_ns();
        InputCache *cache=m->mlp_inputs?m->mlp_inputs+l:NULL;
        if(inputs_match(cache,la,x,residual_safe,norm_valid,inverse)) {
            la->maps[5].changed_rows=la->maps[6].changed_rows=0;
        } else {
            norm_reduced(x,la->norm2,y,h,m->eps,tmp,la->maps+5,2,&inverse,&norm_valid,&reduction);
            if(profiling)norm_ns+=now_ns()-stage;
            mat(&la->maps[5],y,NULL,scratch);mat(&la->maps[6],y,NULL,scratch);
            inputs_update(cache,la,x,residual_safe,norm_valid,inverse);
        }
        const float *projected_gate=la->maps[5].cached,*up=la->maps[6].cached;
        if(la->maps[7].valid && !la->maps[5].changed_rows && !la->maps[6].changed_rows) {
            /* Both exact source projections are unchanged. Their pointwise
               product and the downstream projection therefore remain exact. */
            la->maps[7].changed_rows=0;
            if(profiling){la->maps[7].profile[0]++;la->maps[7].profile[1]++;}
        } else {
            for(int j=0;j<la->maps[7].nused;j++) {
                int i=la->maps[7].used[j];
                float value=projected_gate[i];
                gate[i]=bf(bf(value==0.0f?value:silu(value))*up[i]);
            }
            mat(&la->maps[7],gate,NULL,scratch);
        }
        norm_valid&=residual_reduced(x,&la->maps[7],h,&residual_safe,&reduction);
    }
    if(residual)memcpy(residual,x,h*sizeof(float));
    norm_reduced(x,m->norm,y,h,m->eps,tmp,&m->head,1,&inverse,&norm_valid,&reduction);
    int best=0;
    if(!bounded_head(&m->head,m->head_bounds,y,&best)) {
    if(m->head_prefix)prefix_mat(&m->head,m->head_prefix,y);
    else mat(&m->head,y,NULL,scratch);
    result=m->head.cached;
    float runner=-INFINITY;
    for(int i=0;i<m->vocab;i++) {
        if(!isfinite(result[i])){best=-1;break;}
        if(result[i]>result[best]){runner=fmaxf(runner,result[best]);best=i;}
        else if(i!=best)runner=fmaxf(runner,result[i]);
    }
    if(best>=0 && result[best]<=runner)best=-1;
    }
    free(reduction.squares);free(reduction.values);free(reduction.leaves);free(reduction.dirty);
    free(arena);
    if(profiling){forward_calls++;forward_ns+=now_ns()-start;}
    return best;
}

int qgb_forward(Model *m,int token) {
    return qgb_forward_input(m,token,NULL,NULL);
}
