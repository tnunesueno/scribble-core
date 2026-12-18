#define REG(n) (*(volatile unsigned *)(0x30000u + (n)))
extern void classify(const signed char *, int *);
static signed char pixels[784] __attribute__((aligned(4)));
volatile unsigned elapsed;

__asm__(".section .boot,\"ax\"\n"
        ".globl _start\n_start:\n lui sp,48\n call run\n"
        ".text\n");

void run(void) {
    for (;;) {
        for (int i=0; i<784; i++) {
            while (!(REG(0)&1)) {}
            pixels[i] = REG(4);
        }
        unsigned start = REG(8);
        int labels[3];
        classify(pixels, labels);
        elapsed = REG(8)-start;
        for (int i=0; i<3; ++i) {
            while (REG(0)&2) {}
            REG(4) = labels[i] & 255;
            while (REG(0)&2) {}
            REG(4) = labels[i] >> 8;
        }
    }
}
