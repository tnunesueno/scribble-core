#include "weights.h"

static int dot(const signed char *x, const signed char *w, int n) {
    int total=0;
#ifdef ACCEL
    for (int i=0; i<n; i+=4) {
        unsigned a,b;
        int partial;
        __builtin_memcpy(&a, x+i, 4);
        __builtin_memcpy(&b, w+i, 4);
        __asm__(".insn r 0x0b, 0, 0, %0, %1, %2"
                : "=r"(partial) : "r"(a), "r"(b));
        total+=partial;
    }
#else
    for (int i=0; i<n; ++i) total+=x[i]*w[i];
#endif
    return total;
}

// RV32I has no multiply instruction.
#ifdef __riscv
unsigned __mulsi3(unsigned a, unsigned b) {
    unsigned sum=0;
    while (b) {
        if (b&1) sum+=a;
        b>>=1;
        a<<=1;
    }
    return sum;
}
#endif

int classify(const signed char *pixels) {
    signed char hidden[32] __attribute__((aligned(4)));
    for (int i=0;i<32;i++) {
        int h=dot(pixels,w1+i*784,784);
        hidden[i]=h<0 ? 0 : h>127 ? 127 : h;
    }
    int best=-2147483647, label=0;
    for (int i=0;i<4;i++) {
        int score=dot(hidden,w2+i*32,32);
        if (score>best) { best=score; label=i; }
    }
    return label;
}
