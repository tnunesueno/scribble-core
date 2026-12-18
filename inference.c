#include "weights.h"

typedef signed char byte;

// RV32I lacks multiplication. The compiler calls this for scalar multiplies.
#ifdef __riscv
unsigned __mulsi3(unsigned a, unsigned b) {
    unsigned sum = 0;
    while (b) {
        if (b & 1) sum += a;
        a <<= 1;
        b >>= 1;
    }
    return sum;
}
#endif

// The first convolution has nine inputs. Handle its last byte separately.
static int dot(const byte *x, const byte *w, int n) {
    int sum = 0, i = 0;
#ifdef ACCEL
    for (; i + 4 <= n; i += 4) {
        unsigned a, b;
        int four;
        __builtin_memcpy(&a, x+i, 4);
        __builtin_memcpy(&b, w+i, 4);
        __asm__(".insn r 0x0b, 0, 0, %0, %1, %2"
                : "=r"(four) : "r"(a), "r"(b));
        sum += four;
    }
#endif
    for (; i < n; ++i) sum += x[i] * w[i];
    return sum;
}

// ReLU, round positive halves up, and saturate to a signed byte.
static byte activate(int sum, int shift) {
    if (sum <= 0) return 0;
    if (shift) sum = (sum + (1 << (shift-1))) >> shift;
    return sum > 127 ? 127 : sum;
}

// One 3x3 patch feeds all filters. Pool directly into the output buffer
// so we never have to store an unpooled feature map.
static void conv(const byte *src, byte *dst, int side, int channels,
                 int filters, const byte *weights, const int *bias, int shift) {
    byte patch[16*9];
    int width = side/2;
    for (int y=0; y<2*width; ++y) {
        for (int x=0; x<2*width; ++x) {
            int n = 0;
            for (int c=0; c<channels; ++c)
                for (int r=y-1; r<=y+1; ++r)
                    for (int s=x-1; s<=x+1; ++s)
                        patch[n++] = (r<0 || s<0 || r>=side || s>=side)
                            ? 0 : src[(c*side+r)*side+s];

            for (int f=0; f<filters; ++f) {
                int sum = bias[f] + dot(patch, weights+f*n, n);
                byte value = activate(sum, shift);
                int pos = (f*width+y/2)*width+x/2;
                if (((x|y)&1)==0 || value > dst[pos]) dst[pos] = value;
            }
        }
    }
}

int classify(const byte *pixels) {
    static byte a[8*14*14], b[16*7*7];
    conv(pixels, a, 28, 1, 8, w0, b0, s0);
    conv(a, b, 14, 8, 16, w1, b1, s1);
    conv(b, a, 7, 16, 24, w2, b2, s2);

    for (int i=0; i<64; ++i)
        b[i] = activate(b3[i] + dot(a, w3+i*216, 216), s3);

    int best = -2147483647, label = 0;
    for (int i=0; i<345; ++i) {
        int score = b4[i] + dot(b, w4+i*64, 64);
        if (score > best) { best = score; label = i; }
    }
    return label;
}
