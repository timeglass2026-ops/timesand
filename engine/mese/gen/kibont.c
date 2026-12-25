/* 4-bit weights -> bfloat16: every group of 64 has its own scale and bias, so 16 ready values per group.
   gcc -O3 -march=native -fopenmp -shared -fPIC kibont.c -o kibont.so */
#include <stdint.h>
#include <string.h>
static inline float f32(uint16_t v) { uint32_t u = (uint32_t)v << 16; float f; memcpy(&f, &u, 4); return f; }
static inline uint16_t b16(float f) { uint32_t u; memcpy(&u, &f, 4); return (uint16_t)((u + 0x7fff + ((u >> 16) & 1)) >> 16); }
void kibont(const uint8_t *q, const uint16_t *scale, const uint16_t *bias, uint16_t *out, long rows, long groups) {
#pragma omp parallel for schedule(static)
    for (long r = 0; r < rows; r++)
        for (long g = 0; g < groups; g++) {
            float a = f32(scale[r * groups + g]), b = f32(bias[r * groups + g]);
            uint16_t t[16];
            for (int i = 0; i < 16; i++) t[i] = b16(a * i + b);
            const uint8_t *p = q + (r * groups + g) * 32;
            uint16_t *o = out + (r * groups + g) * 64;
            for (int i = 0; i < 32; i++) { o[2 * i] = t[p[i] & 15]; o[2 * i + 1] = t[p[i] >> 4]; }
        }
}
