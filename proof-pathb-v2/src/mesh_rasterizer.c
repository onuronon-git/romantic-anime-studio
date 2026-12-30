#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>

static inline float clampf(float v, float lo, float hi) {
    return v < lo ? lo : (v > hi ? hi : v);
}

static inline int clampi(int v, int lo, int hi) {
    return v < lo ? lo : (v > hi ? hi : v);
}

/* Bilinear sample from uint8 straight-alpha RGBA texture (src_w x src_h) */
static inline void sample_bilinear(
    const uint8_t *src, int src_w, int src_h,
    float u, float v,
    float *out_r, float *out_g, float *out_b, float *out_a
) {
    if (u < -0.5f || v < -0.5f || u > (float)(src_w - 1) + 0.5f || v > (float)(src_h - 1) + 0.5f) {
        *out_r = *out_g = *out_b = *out_a = 0.0f;
        return;
    }
    u = clampf(u, 0.0f, (float)(src_w - 1));
    v = clampf(v, 0.0f, (float)(src_h - 1));
    int x0 = (int)floorf(u);
    int y0 = (int)floorf(v);
    int x1 = x0 + 1 < src_w ? x0 + 1 : x0;
    int y1 = y0 + 1 < src_h ? y0 + 1 : y0;
    float fx = u - (float)x0;
    float fy = v - (float)y0;
    float w00 = (1.0f - fx) * (1.0f - fy);
    float w10 = fx * (1.0f - fy);
    float w01 = (1.0f - fx) * fy;
    float w11 = fx * fy;

    const uint8_t *p00 = src + (y0 * src_w + x0) * 4;
    const uint8_t *p10 = src + (y0 * src_w + x1) * 4;
    const uint8_t *p01 = src + (y1 * src_w + x0) * 4;
    const uint8_t *p11 = src + (y1 * src_w + x1) * 4;

    /* Premultiply before bilinear interpolation to avoid dark fringes on transparent edges */
    float a00 = p00[3] * (1.0f / 255.0f);
    float a10 = p10[3] * (1.0f / 255.0f);
    float a01 = p01[3] * (1.0f / 255.0f);
    float a11 = p11[3] * (1.0f / 255.0f);

    float a = w00 * a00 + w10 * a10 + w01 * a01 + w11 * a11;
    if (a <= 1e-6f) {
        *out_r = *out_g = *out_b = *out_a = 0.0f;
        return;
    }
    float pr = w00 * (p00[0] * (1.0f / 255.0f) * a00) +
               w10 * (p10[0] * (1.0f / 255.0f) * a10) +
               w01 * (p01[0] * (1.0f / 255.0f) * a01) +
               w11 * (p11[0] * (1.0f / 255.0f) * a11);
    float pg = w00 * (p00[1] * (1.0f / 255.0f) * a00) +
               w10 * (p10[1] * (1.0f / 255.0f) * a10) +
               w01 * (p01[1] * (1.0f / 255.0f) * a01) +
               w11 * (p11[1] * (1.0f / 255.0f) * a11);
    float pb = w00 * (p00[2] * (1.0f / 255.0f) * a00) +
               w10 * (p10[2] * (1.0f / 255.0f) * a10) +
               w01 * (p01[2] * (1.0f / 255.0f) * a01) +
               w11 * (p11[2] * (1.0f / 255.0f) * a11);

    *out_r = pr;
    *out_g = pg;
    *out_b = pb;
    *out_a = a;
}

/*
 * Rasterize a single triangulated mesh part into a premultiplied float32 canvas.
 * Uses a per-part bounding-box scratch buffer so shared triangle edges never double-blend.
 *
 * dst_rgba:   dst_h * dst_w * 4 float32 (premultiplied RGBA)
 * scratch:    dst_h * dst_w * 4 float32 (reusable buffer)
 * mask_alpha: optional dst_h * dst_w float32 (NULL if unmasked)
 * mode:       0 = composite onto dst_rgba; 1 = write alpha into mask_alpha (and also composite onto dst_rgba if composite_too != 0)
 */
void rasterize_mesh_part(
    const uint8_t *src_rgba, int src_w, int src_h,
    const float *verts_dst, const float *uvs, int n_verts,
    const int32_t *tris, int n_tris,
    float *dst_rgba, float *scratch, int dst_w, int dst_h,
    float *mask_alpha,
    float opacity,
    int write_mask,
    int use_mask
) {
    if (opacity <= 1e-5f || n_tris <= 0 || n_verts <= 0) return;

    /* Compute tight bounding box of the deformed mesh */
    float fmin_x = 1e9f, fmin_y = 1e9f, fmax_x = -1e9f, fmax_y = -1e9f;
    for (int i = 0; i < n_verts; i++) {
        float x = verts_dst[i * 2 + 0];
        float y = verts_dst[i * 2 + 1];
        if (x < fmin_x) fmin_x = x;
        if (y < fmin_y) fmin_y = y;
        if (x > fmax_x) fmax_x = x;
        if (y > fmax_y) fmax_y = y;
    }
    int bb_x0 = clampi((int)floorf(fmin_x) - 1, 0, dst_w - 1);
    int bb_y0 = clampi((int)floorf(fmin_y) - 1, 0, dst_h - 1);
    int bb_x1 = clampi((int)ceilf(fmax_x) + 1, 0, dst_w - 1);
    int bb_y1 = clampi((int)ceilf(fmax_y) + 1, 0, dst_h - 1);
    if (bb_x0 > bb_x1 || bb_y0 > bb_y1) return;

    /* Clear only the bounding box rows in scratch */
    int bb_w = bb_x1 - bb_x0 + 1;
    for (int y = bb_y0; y <= bb_y1; y++) {
        memset(scratch + (y * dst_w + bb_x0) * 4, 0, (size_t)bb_w * 4 * sizeof(float));
    }

    /* Rasterize each triangle into scratch */
    for (int t = 0; t < n_tris; t++) {
        int i0 = tris[t * 3 + 0];
        int i1 = tris[t * 3 + 1];
        int i2 = tris[t * 3 + 2];

        float x0 = verts_dst[i0 * 2 + 0], y0 = verts_dst[i0 * 2 + 1];
        float x1 = verts_dst[i1 * 2 + 0], y1 = verts_dst[i1 * 2 + 1];
        float x2 = verts_dst[i2 * 2 + 0], y2 = verts_dst[i2 * 2 + 1];

        float u0 = uvs[i0 * 2 + 0], v0 = uvs[i0 * 2 + 1];
        float u1 = uvs[i1 * 2 + 0], v1 = uvs[i1 * 2 + 1];
        float u2 = uvs[i2 * 2 + 0], v2 = uvs[i2 * 2 + 1];

        float area = (x1 - x0) * (y2 - y0) - (y1 - y0) * (x2 - x0);
        if (fabsf(area) < 1e-4f) continue;

        /* Ensure consistent winding (area > 0) */
        if (area < 0.0f) {
            float tx = x1; x1 = x2; x2 = tx;
            float ty = y1; y1 = y2; y2 = ty;
            float tu = u1; u1 = u2; u2 = tu;
            float tv = v1; v1 = v2; v2 = tv;
            area = -area;
        }
        float inv_area = 1.0f / area;

        int tx0 = clampi((int)floorf(fminf(x0, fminf(x1, x2))), bb_x0, bb_x1);
        int ty0 = clampi((int)floorf(fminf(y0, fminf(y1, y2))), bb_y0, bb_y1);
        int tx1 = clampi((int)ceilf(fmaxf(x0, fmaxf(x1, x2))), bb_x0, bb_x1);
        int ty1 = clampi((int)ceilf(fmaxf(y0, fmaxf(y1, y2))), bb_y0, bb_y1);

        float eps = -1e-4f * area;
        for (int py = ty0; py <= ty1; py++) {
            float fy = (float)py + 0.5f;
            float *row = scratch + (py * dst_w) * 4;
            for (int px = tx0; px <= tx1; px++) {
                float fx = (float)px + 0.5f;
                float w0 = (x1 - fx) * (y2 - fy) - (y1 - fy) * (x2 - fx);
                if (w0 < eps) continue;
                float w1 = (x2 - fx) * (y0 - fy) - (y2 - fy) * (x0 - fx);
                if (w1 < eps) continue;
                float w2 = area - w0 - w1;
                if (w2 < eps) continue;

                float b0 = w0 * inv_area;
                float b1 = w1 * inv_area;
                float b2 = w2 * inv_area;

                float u = b0 * u0 + b1 * u1 + b2 * u2;
                float v = b0 * v0 + b1 * v1 + b2 * v2;

                float pr, pg, pb, a;
                sample_bilinear(src_rgba, src_w, src_h, u, v, &pr, &pg, &pb, &a);
                if (a > 0.0f) {
                    float *dst_p = row + px * 4;
                    if (a > dst_p[3]) {
                        dst_p[0] = pr;
                        dst_p[1] = pg;
                        dst_p[2] = pb;
                        dst_p[3] = a;
                    }
                }
            }
        }
    }

    /* Composite scratch onto dst_rgba (and/or write mask_alpha) */
    for (int y = bb_y0; y <= bb_y1; y++) {
        float *s_row = scratch + (y * dst_w + bb_x0) * 4;
        float *d_row = dst_rgba + (y * dst_w + bb_x0) * 4;
        float *m_row = mask_alpha ? (mask_alpha + (y * dst_w + bb_x0)) : NULL;
        for (int i = 0; i < bb_w; i++) {
            float sa = s_row[i * 4 + 3];
            if (sa <= 1e-6f) continue;

            float mult = opacity;
            if (use_mask && m_row) {
                mult *= m_row[i];
                if (mult <= 1e-6f) continue;
            }
            float pr = s_row[i * 4 + 0] * mult;
            float pg = s_row[i * 4 + 1] * mult;
            float pb = s_row[i * 4 + 2] * mult;
            float pa = sa * mult;

            if (write_mask && m_row) {
                if (pa > m_row[i]) m_row[i] = pa;
            }

            float inv_a = 1.0f - pa;
            d_row[i * 4 + 0] = pr + d_row[i * 4 + 0] * inv_a;
            d_row[i * 4 + 1] = pg + d_row[i * 4 + 1] * inv_a;
            d_row[i * 4 + 2] = pb + d_row[i * 4 + 2] * inv_a;
            d_row[i * 4 + 3] = pa + d_row[i * 4 + 3] * inv_a;
        }
    }
}
