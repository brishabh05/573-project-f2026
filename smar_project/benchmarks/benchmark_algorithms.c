/* Deterministic algorithmic kernels for SMAR. All include initialization
 * and checksum computation in simulated timing, like the earlier suite.
 * Not full application benchmarks. Use identical binary for every policy.
 */
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#define N 64u
#define ROWS 1024u
#define COLS 4096u
#define NNZ 12u
#define V 2048u
#define DEG 8u
static uint32_t A[N][N], B[N][N], C[N][N];
static uint32_t rowptr[ROWS+1], col[ROWS*NNZ], value[ROWS*NNZ], x[COLS], y[ROWS];
static uint32_t edges[V][DEG], queue[V], depth[V];
static uint32_t state=1;
static uint32_t rng(void) { state=state*1664525u+1013904223u; return state>>8; }

__attribute__((noinline)) static uint64_t matmul(void)
{
    for(unsigned i=0;i<N;i++) for(unsigned j=0;j<N;j++){
        A[i][j]=rng()%31u+1u; B[i][j]=rng()%31u+1u;
    }
    /* Conventional ijk order: strided B reads, contiguous A reads. */
    for(unsigned i=0;i<N;i++) for(unsigned j=0;j<N;j++){
        uint32_t accum=0;
        for(unsigned k=0;k<N;k++) accum+=A[i][k]*B[k][j];
        C[i][j]=accum;
    }
    uint64_t check=0;
    for(unsigned i=0;i<N;i++) for(unsigned j=0;j<N;j++)
        check+=(uint64_t)(i*N+j+1u)*C[i][j];
    return check;
}
__attribute__((noinline)) static uint64_t spmv(void)
{
    for(unsigned i=0;i<COLS;i++) x[i]=rng()%31u+1u;
    for(unsigned i=0;i<=ROWS;i++) rowptr[i]=i*NNZ;
    for(unsigned i=0;i<ROWS*NNZ;i++){
        col[i]=rng()%COLS; value[i]=rng()%15u+1u;
    }
    uint64_t check=0;
    /* CSR SpMV: contiguous value/index reads and indirect vector reads. */
    for(unsigned rep=0;rep<12u;rep++){
        x[rep]+=1u; /* vary the input, prevent identical work elimination */
        for(unsigned i=0;i<ROWS;i++){
            uint32_t accum=0;
            for(unsigned j=rowptr[i];j<rowptr[i+1];j++)
                accum+=value[j]*x[col[j]];
            y[i]=accum;
        }
        for(unsigned i=0;i<ROWS;i++) check+=(uint64_t)(i+1u)*y[i];
    }
    return check;
}
__attribute__((noinline)) static uint64_t bfs(void)
{
    for(unsigned i=0;i<V;i++){
        edges[i][0]=(i+1u)%V; /* directed ring guarantees reachability */
        for(unsigned j=1;j<DEG;j++) edges[i][j]=rng()%V;
    }
    uint64_t check=0;
    for(unsigned rep=0;rep<4u;rep++){
        for(unsigned i=0;i<V;i++) depth[i]=UINT32_MAX;
        unsigned head=0,tail=0;
        const unsigned root=(rep*509u)%V;
        depth[root]=0; queue[tail++]=root;
        while(head<tail){
            unsigned node=queue[head++];
            for(unsigned j=0;j<DEG;j++){
                unsigned next=edges[node][j];
                if(depth[next]==UINT32_MAX){
                    depth[next]=depth[node]+1u;
                    queue[tail++]=next;
                }
            }
        }
        if(tail!=V) return 0;
        for(unsigned i=0;i<V;i++) check+=(uint64_t)(i+1u)*(depth[i]+1u);
    }
    return check;
}
int main(int argc,char **argv)
{
    if(argc!=2) return 2;
    uint64_t check;
    if(!strcmp(argv[1],"matmul")) check=matmul();
    else if(!strcmp(argv[1],"spmv")) check=spmv();
    else if(!strcmp(argv[1],"bfs")) check=bfs();
    else return 2;
    if(!check) return 3;
    printf("checksum=%llu\n",(unsigned long long)check);
    return 0;
}
