/* Draws a bent net of a picture (premultiplied RGBA) onto a premultiplied RGBA canvas, all cores, no gaps and no double edges.
   cc -O3 -march=native -fopenmp -shared -fPIC halo.c -o halo.so -lm */
#include <math.h>
#include <stdint.h>

typedef struct { const uint8_t *p; int w, h; float k; } level;                       /* k: this level's size against the full picture */

static inline void look(const level *l, float u, float v, float *o)
{
    u = u * l->k - .5f; v = v * l->k - .5f;
    if (u < 0) u = 0; if (v < 0) v = 0; if (u > l->w - 1.001f) u = l->w - 1.001f; if (v > l->h - 1.001f) v = l->h - 1.001f;
    int x = (int)u, y = (int)v; float a = u - x, b = v - y; const uint8_t *q = l->p + 4 * ((long)y * l->w + x), *r = q + 4 * l->w;
    for (int i = 0; i < 4; i++) o[i] = (q[i] * (1 - a) + q[i + 4] * a) * (1 - b) + (r[i] * (1 - a) + r[i + 4] * a) * b;
}

/* which side of the edge a-b a point lies on: the ends are always taken in the same order, so two neighbours never disagree */
static inline double side(const double *a, const double *b, double x, double y, int *flip)
{
    *flip = a[1] > b[1] || (a[1] == b[1] && a[0] > b[0]); if (*flip) { const double *t = a; a = b; b = t; }
    return (b[0] - a[0]) * (y - a[1]) - (b[1] - a[1]) * (x - a[0]);
}

void net(uint8_t *out, int W, int H, const double *V, const float *T, const int *idx, int n, const uint8_t **lp, const int *lw, const int *lh, const float *lk, int nl, float lod, float alpha, int add)
{
    if (lod < 0) lod = 0; if (lod > nl - 1) lod = nl - 1; int l0 = (int)lod, l1 = l0 + 1 < nl ? l0 + 1 : l0; float f = lod - l0; level A = {lp[l0], lw[l0], lh[l0], lk[l0]}, B = {lp[l1], lw[l1], lh[l1], lk[l1]};
    int bands = (H + 31) / 32;
    #pragma omp parallel for schedule(dynamic)
    for (int band = 0; band < bands; band++) {
        int Y0 = band * 32, Y1 = Y0 + 32 < H ? Y0 + 32 : H;
        for (int t = 0; t < n; t++) {
            const double *a = V + 2 * idx[3 * t], *b = V + 2 * idx[3 * t + 1], *c = V + 2 * idx[3 * t + 2]; double lo = fmin(a[1], fmin(b[1], c[1])), hi = fmax(a[1], fmax(b[1], c[1]));
            if (hi < Y0 || lo > Y1) continue;
            double D = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]); if (fabs(D) < 1e-9) continue;
            int s = D > 0 ? 1 : -1, x0 = (int)fmax(0, floor(fmin(a[0], fmin(b[0], c[0])) - .5)), x1 = (int)fmin(W - 1, ceil(fmax(a[0], fmax(b[0], c[0])) - .5)), y0 = (int)fmax(Y0, floor(lo - .5)), y1 = (int)fmin(Y1 - 1, ceil(hi - .5)); const float *ta = T + 2 * idx[3 * t], *tb = T + 2 * idx[3 * t + 1], *tc = T + 2 * idx[3 * t + 2];
            for (int y = y0; y <= y1; y++) {
                uint8_t *o = out + 4 * ((long)y * W + x0); double py = y + .5; int seen = 0;
                for (int x = x0; x <= x1; x++, o += 4) {
                    double px = x + .5; int f0, f1, f2; double e0 = side(b, c, px, py, &f0), e1 = side(c, a, px, py, &f1), e2 = side(a, b, px, py, &f2);
                    int i0 = f0 ? -s : s, i1 = f1 ? -s : s, i2 = f2 ? -s : s;           /* a point right on an edge belongs to the positive side */
                    if (!((i0 > 0 ? e0 >= 0 : e0 < 0) && (i1 > 0 ? e1 >= 0 : e1 < 0) && (i2 > 0 ? e2 >= 0 : e2 < 0))) { if (seen) break; continue; }
                    seen = 1; double wa = (f0 ? -e0 : e0) / D, wb = (f1 ? -e1 : e1) / D, wc = 1 - wa - wb; float u = wa * ta[0] + wb * tb[0] + wc * tc[0], v = wa * ta[1] + wb * tb[1] + wc * tc[1], p[4], q[4];
                    look(&A, u, v, p); if (f > .01f) { look(&B, u, v, q); for (int i = 0; i < 4; i++) p[i] += (q[i] - p[i]) * f; }
                    float al = p[3] * alpha; if (al < .3f) continue; float k = add ? 1 : 1 - al / 255;
                    for (int i = 0; i < 4; i++) { float z = p[i] * alpha + o[i] * k + .5f; o[i] = z > 255 ? 255 : (uint8_t)z; }
                }
            }
        }
    }
}
