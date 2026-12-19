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

#ifdef MAC
// Weights live inside the engine, so w0-w4 are word addresses, not arrays.
typedef unsigned weights_t;
#define VECTOR   ((volatile byte *)0x40000u)
#define ENGINE(n) (*(volatile unsigned *)(0x40800u + (n)))
#define RESULT   ((volatile int *)0x41000u)

// Multiply the vector by rows of n weights. Exported rows are padded with
// zero weights, so leftover bytes after the vector do no harm.
static void multiply(unsigned base, int n, int rows) {
    ENGINE(4) = base;
    ENGINE(8) = ((unsigned)n + LANES-1) / LANES;
    ENGINE(12) = rows;
    ENGINE(0) = 1;
    while (ENGINE(0)) {}
}

// Both buffers are aligned, so copy four bytes per store.
static void load_vector(const byte *x, int n) {
    for (int i=0; i<n; i+=4)
        *(volatile unsigned *)(VECTOR+i) =
            *(const unsigned *)__builtin_assume_aligned(x+i, 4);
}
#else
typedef const byte *weights_t;
#endif

// ReLU, round positive halves up, and saturate to a signed byte.
static byte activate(int sum, int shift) {
    if (sum <= 0) return 0;
    if (shift) sum = (sum + (1 << (shift-1))) >> shift;
    return sum > 127 ? 127 : sum;
}

// One 3x3 patch feeds all filters. Pool directly into the output buffer
// so we never have to store an unpooled feature map.
static void conv(const byte *src, byte *dst, int side, int channels,
                 int filters, weights_t weights, const int *bias, int shift) {
#ifdef MAC
    volatile byte *patch = VECTOR;  // build the patch inside the engine
#else
    byte patch[MAX_CHANNELS*9];
#endif
    int width = side/2;
    for (int y=0; y<2*width; ++y) {
        for (int x=0; x<2*width; ++x) {
            int n = 0;
            for (int c=0; c<channels; ++c)
                for (int r=y-1; r<=y+1; ++r)
                    for (int s=x-1; s<=x+1; ++s)
                        patch[n++] = (r<0 || s<0 || r>=side || s>=side)
                            ? 0 : src[(c*side+r)*side+s];

#ifdef MAC
            multiply(weights, n, filters);
#endif
            for (int f=0; f<filters; ++f) {
#ifdef MAC
                int sum = bias[f] + RESULT[f];
#else
                int sum = bias[f] + dot(patch, weights+f*n, n);
#endif
                byte value = activate(sum, shift);
                int pos = (f*width+y/2)*width+x/2;
                if (((x|y)&1)==0 || value > dst[pos]) dst[pos] = value;
            }
        }
    }
}

void classify(const byte *pixels, int *labels) {
    // The host sizes these two reusable buffers from the exported model.
    static byte a[BUFFER_A] __attribute__((aligned(4)));
    static byte b[BUFFER_B] __attribute__((aligned(4)));
    conv(pixels, a, 28, 1, C1, w0, b0, s0);
    conv(a, b, 14, C1, C2, w1, b1, s1);
    conv(b, a, 7, C2, C3, w2, b2, s2);

#ifdef MAC
    load_vector(a, FLAT);
    multiply(w3, FLAT, HIDDEN);
    for (int i=0; i<HIDDEN; ++i)
        b[i] = activate(b3[i] + RESULT[i], s3);
    load_vector(b, HIDDEN);
    multiply(w4, HIDDEN, 345);
#else
    for (int i=0; i<HIDDEN; ++i)
        b[i] = activate(b3[i] + dot(a, w3+i*FLAT, FLAT), s3);
#endif

    // Insert each new score into a three-place leaderboard. Earlier IDs win ties.
    int best[3] = {-2147483647, -2147483647, -2147483647};
    labels[0] = labels[1] = labels[2] = 0;
    for (int i=0; i<345; ++i) {
#ifdef MAC
        int score = b4[i] + RESULT[i];
#else
        int score = b4[i] + dot(b, w4+i*HIDDEN, HIDDEN);
#endif
        for (int j=0; j<3; ++j) {
            if (score <= best[j]) continue;
            for (int k=2; k>j; --k) {
                best[k] = best[k-1];
                labels[k] = labels[k-1];
            }
            best[j] = score;
            labels[j] = i;
            break;
        }
    }
}
