#define REG(n) (*(volatile unsigned *)(0x10000u + (n)))
extern int classify(const signed char *);
static signed char pixels[784] __attribute__((aligned(4)));
volatile unsigned elapsed;

__asm__(".section .boot,\"ax\"\n"
        ".globl _start\n_start:\n lui sp,16\n call run\n"
        ".text\n");

void run(void) {
    for (;;) {
        for (int i=0; i<784; i++) {
            while (!(REG(0)&1)) {}
            pixels[i] = REG(4);
        }
        unsigned start = REG(8);
        int label = classify(pixels);
        elapsed = REG(8)-start;
        while (REG(0)&2) {}
        REG(4) = label & 255;
        while (REG(0)&2) {}
        REG(4) = label >> 8;
    }
}
