// Small CPU path tracer. Reads one flattened scene from stdin, writes RGB8 to stdout.
#include <algorithm>
#include <atomic>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <functional>
#include <iostream>
#include <map>
#include <thread>
#include <utility>
#include <vector>
#ifdef _WIN32
#include <fcntl.h>
#include <io.h>
#endif

const float PI = 3.14159265f, FAR = 1e30f;

struct V {
    float x = 0, y = 0, z = 0;
    V operator+(V b) const { return {x+b.x, y+b.y, z+b.z}; }
    V operator-(V b) const { return {x-b.x, y-b.y, z-b.z}; }
    V operator*(V b) const { return {x*b.x, y*b.y, z*b.z}; }
    V operator*(float s) const { return {x*s, y*s, z*s}; }
    float operator[](int i) const { return i == 0 ? x : i == 1 ? y : z; }
};
float dot(V a, V b) { return a.x*b.x + a.y*b.y + a.z*b.z; }
V cross(V a, V b) { return {a.y*b.z-a.z*b.y, a.z*b.x-a.x*b.z, a.x*b.y-a.y*b.x}; }
V unit(V a) { return a * (1/std::sqrt(std::max(dot(a, a), 1e-20f))); }
V mix(V a, V b, float t) { return a + (b-a)*t; }
V lower(V a, V b) { return {std::min(a.x,b.x), std::min(a.y,b.y), std::min(a.z,b.z)}; }
V upper(V a, V b) { return {std::max(a.x,b.x), std::max(a.y,b.y), std::max(a.z,b.z)}; }
std::istream& operator>>(std::istream& in, V& v) { return in >> v.x >> v.y >> v.z; }

struct Random {
    uint64_t state;
    float next() {
        state = state*6364136223846793005ULL + 1442695040888963407ULL;
        uint32_t x = uint32_t(((state >> 18) ^ state) >> 27), r = uint32_t(state >> 59);
        return ((x >> r) | (x << ((32-r) & 31))) * 2.3283063e-10f;
    }
};

enum Shape { SPHERE, BOX, CYLINDER, TORUS, PLANE, LIMB, MESH, BODY };

// A unit primitive placed by the columns a, b, c and the position p.
struct Object {
    int shape, pattern;
    float tube, rough, metal, glass, ior, emit, scale, wet, steady;
    bool lamp = false;
    V a, b, c, p, color, color2;
    V ia, ib, ic, lo, hi;
    std::vector<int> parts;
    int mesh = -1;
    int map = -1, height = -1;
    float bump = 0;
    V local(V d) const { return {dot(ia, d), dot(ib, d), dot(ic, d)}; }
    V normal(V n) const { return unit(ia*n.x + ib*n.y + ic*n.z); }
};

std::vector<Object> objects;
std::vector<int> order, planes, lamps;
struct Node { V lo, hi; int left, first, count; };
std::vector<Node> nodes;

struct Hit { float t = FAR; int id = -1; V n; int part = -1; };
struct Guide { V albedo{1, 1, 1}, normal; float depth = 1e4f; bool done = false; float first = 1e4f; bool steady = false; };

float torus(V p, float tube) {
    float ring = std::hypot(p.x, p.z) - 1;
    return std::hypot(ring, p.y) - tube;
}

// Entry distance into a box, or FAR if the ray misses it.
float slab(const V& lo, const V& hi, const V& o, const V& inv, float limit) {
    V a = (lo-o)*inv, b = (hi-o)*inv, near = lower(a, b), far = upper(a, b);
    float enter = std::max({near.x, near.y, near.z, 0.f});
    return enter <= std::min({far.x, far.y, far.z, limit}) ? enter : FAR;
}

std::vector<Object> limbs;

float capsule(const Object& s, V p) {
    V pa = p-s.a, ba = s.b-s.a;
    float h = std::min(1.f, std::max(0.f, dot(pa, ba)/std::max(dot(ba, ba), 1e-12f)));
    V q = pa - ba*h;
    return std::sqrt(dot(q, q)) - (s.c.x + (s.c.y-s.c.x)*h);
}

// Smooth union of all limbs of one body, optionally reporting the nearest one.
float skin(const std::vector<int>& parts, V p, int* nearest = nullptr) {
    float total = FAR, best = FAR;
    for (int i : parts) {
        const Object& s = limbs[i];
        float d = capsule(s, p), k = std::max(s.c.z, 1e-4f);
        if (d < best) { best = d; if (nearest) *nearest = i; }
        float h = std::max(k - std::fabs(total-d), 0.f)/k;
        total = std::min(total, d) - h*h*k*0.25f;
    }
    return total;
}

void march(int id, V o, V d, Hit& hit) {
    const Object& s = objects[id];
    V inv{1/d.x, 1/d.y, 1/d.z};
    V a = (s.lo-o)*inv, b = (s.hi-o)*inv, near = lower(a, b), far = upper(a, b);
    float x = std::max({near.x, near.y, near.z, 1e-3f}), end = std::min({far.x, far.y, far.z, hit.t});
    if (x >= end) return;
    // Only limbs whose bounds the ray touches take part.
    static thread_local std::vector<int> close;
    close.clear();
    for (int i : s.parts)
        if (slab(limbs[i].lo, limbs[i].hi, o, inv, hit.t) < FAR) close.push_back(i);
    if (close.empty()) return;
    float side = skin(close, o + d*x) < 0 ? -1.f : 1.f;
    for (int step = 0; step < 128 && x < end; step++) {
        V p = o + d*x;
        float distance = side*skin(close, p);
        if (distance < 2e-4f) {
            int part = -1;
            skin(close, p, &part);
            const float e = 5e-4f;
            V n;
            for (V k : {V{1, -1, -1}, V{-1, -1, 1}, V{-1, 1, -1}, V{1, 1, 1}})
                n = n + k*skin(close, p + k*e);
            hit = {x, id, unit(n), part};
            return;
        }
        x += distance*0.9f;
    }
}

// Corner, two edges and three shading normals.
struct Triangle { V a, e1, e2, n0, n1, n2; };
struct Mesh { std::vector<Triangle> faces; std::vector<Node> tree; };
std::vector<Mesh> meshes;

void grow(Mesh& m, int index, int first, int count) {
    V lo{FAR, FAR, FAR}, hi{-FAR, -FAR, -FAR};
    for (int i = first; i < first+count; i++) {
        const Triangle& f = m.faces[i];
        for (V p : {f.a, f.a+f.e1, f.a+f.e2}) {
            lo = lower(lo, p);
            hi = upper(hi, p);
        }
    }
    m.tree[index] = {lo, hi, -1, first, count};
    if (count <= 4) return;
    V size = hi-lo;
    int axis = size.x > size.y && size.x > size.z ? 0 : size.y > size.z ? 1 : 2;
    int half = count/2;
    std::nth_element(m.faces.begin()+first, m.faces.begin()+first+half, m.faces.begin()+first+count,
        [&](const Triangle& a, const Triangle& b) {
            return a.a[axis]*3 + a.e1[axis] + a.e2[axis] < b.a[axis]*3 + b.e1[axis] + b.e2[axis];
        });
    int left = int(m.tree.size());
    m.tree.resize(left+2);
    m.tree[index].left = left;
    grow(m, left, first, half);
    grow(m, left+1, first+half, count-half);
}

// Nearest triangle of a mesh in its own space. The ray keeps its parameter t.
bool strike(const Mesh& m, V o, V d, float& t, V& normal) {
    V inv{1/d.x, 1/d.y, 1/d.z};
    int stack[64], top = 0;
    stack[top++] = 0;
    bool found = false;
    while (top) {
        const Node& node = m.tree[stack[--top]];
        if (node.left >= 0) {
            for (int child : {node.left, node.left+1})
                if (slab(m.tree[child].lo, m.tree[child].hi, o, inv, t) < FAR) stack[top++] = child;
            continue;
        }
        for (int i = node.first; i < node.first+node.count; i++) {
            const Triangle& f = m.faces[i];
            V p = cross(d, f.e2);
            float det = dot(f.e1, p);
            if (std::fabs(det) < 1e-14f) continue;
            V s = o - f.a, q = cross(s, f.e1);
            float u = dot(s, p)/det, v = dot(d, q)/det, root = dot(f.e2, q)/det;
            if (u < -1e-5f || v < -1e-5f || u+v > 1+1e-5f || root <= 1e-4f || root >= t) continue;
            t = root;
            normal = f.n0*(1-u-v) + f.n1*u + f.n2*v;
            found = true;
        }
    }
    return found;
}

void intersect(int id, V o, V d, Hit& hit) {
    const Object& s = objects[id];
    if (s.shape == BODY) return march(id, o, d, hit);
    V a = s.local(o-s.p), b = s.local(d), n;
    if (s.shape == MESH) {
        float near = hit.t;
        if (strike(meshes[s.mesh], a, b, near, n)) hit = {near, id, s.normal(n)};
        return;
    }
    float t = -1;
    auto take = [&](float root) { if (root > 1e-4f && (t < 0 || root < t)) { t = root; return true; } return false; };
    if (s.shape == SPHERE) {
        float A = dot(b, b), B = dot(a, b), D = B*B - A*(dot(a, a)-1);
        if (D <= 0) return;
        if (!take((-B-std::sqrt(D))/A)) take((-B+std::sqrt(D))/A);
        n = a + b*t;
    } else if (s.shape == BOX) {
        float enter = -FAR, leave = FAR;
        int in = 0, out = 0;
        for (int k = 0; k < 3; k++) {
            float inv = 1/b[k], x = (-1-a[k])*inv, y = (1-a[k])*inv;
            if (x > y) std::swap(x, y);
            if (x > enter) { enter = x; in = k; }
            if (y < leave) { leave = y; out = k; }
        }
        if (enter > leave) return;
        int axis = in;
        if (!take(enter)) { take(leave); axis = out; }
        V q = a + b*t;
        n = {axis == 0 ? q.x : 0, axis == 1 ? q.y : 0, axis == 2 ? q.z : 0};
    } else if (s.shape == CYLINDER) {
        float A = b.x*b.x + b.z*b.z, B = a.x*b.x + a.z*b.z, D = B*B - A*(a.x*a.x + a.z*a.z - 1);
        if (A > 1e-12f && D > 0)
            for (float root : {(-B-std::sqrt(D))/A, (-B+std::sqrt(D))/A})
                if (std::fabs(a.y + b.y*root) <= 1 && take(root)) n = {a.x+b.x*root, 0, a.z+b.z*root};
        for (float cap : {-1.f, 1.f}) {
            float root = (cap-a.y)/b.y, x = a.x+b.x*root, z = a.z+b.z*root;
            if (x*x + z*z <= 1 && take(root)) n = {0, cap, 0};
        }
    } else if (s.shape == PLANE) {
        float root = -a.y/b.y;
        if (take(root)) n = {0, 1, 0};
    } else {
        float speed = std::sqrt(dot(b, b)), radius = 1 + s.tube;
        V u = b*(1/speed);
        float mid = -dot(a, u), D = mid*mid - dot(a, a) + radius*radius;
        if (D <= 0) return;
        float x = std::max(mid-std::sqrt(D), 2e-3f*speed), end = mid + std::sqrt(D);
        float side = torus(a + u*x, s.tube) < 0 ? -1.f : 1.f;
        for (int i = 0; i < 160 && x < end; i++) {
            float step = side*torus(a + u*x, s.tube);
            if (step < 1e-4f) {
                t = x/speed;
                V q = a + u*x;
                float r = std::max(std::hypot(q.x, q.z), 1e-6f);
                n = q - V{q.x/r, 0, q.z/r};
                break;
            }
            x += step;
        }
    }
    if (t > 0 && t < hit.t) hit = {t, id, s.normal(n)};
}

void build(int index, int first, int count) {
    V lo{FAR, FAR, FAR}, hi{-FAR, -FAR, -FAR};
    for (int i = first; i < first+count; i++) {
        lo = lower(lo, objects[order[i]].lo);
        hi = upper(hi, objects[order[i]].hi);
    }
    nodes[index] = {lo, hi, -1, first, count};
    if (count <= 3) return;
    V size = hi-lo;
    int axis = size.x > size.y && size.x > size.z ? 0 : size.y > size.z ? 1 : 2;
    int half = count/2;
    std::nth_element(order.begin()+first, order.begin()+first+half, order.begin()+first+count,
        [&](int a, int b) { return (objects[a].lo+objects[a].hi)[axis] < (objects[b].lo+objects[b].hi)[axis]; });
    int left = int(nodes.size());
    nodes.resize(left+2);
    nodes[index].left = left;
    build(left, first, half);
    build(left+1, first+half, count-half);
}

// Nearest hit, or any hit closer than reach if reach is given.
Hit closest(V o, V d, float reach = 0) {
    Hit hit;
    for (int id : planes) intersect(id, o, d, hit);
    if (order.empty() || hit.t < reach) return hit;
    V inv{1/d.x, 1/d.y, 1/d.z};
    int stack[64], top = 0;
    stack[top++] = 0;
    while (top) {
        const Node& node = nodes[stack[--top]];
        if (node.left < 0) {
            for (int i = node.first; i < node.first+node.count; i++) intersect(order[i], o, d, hit);
            if (hit.t < reach) break;
            continue;
        }
        const Node &a = nodes[node.left], &b = nodes[node.left+1];
        float ta = slab(a.lo, a.hi, o, inv, hit.t), tb = slab(b.lo, b.hi, o, inv, hit.t);
        int first = node.left, second = node.left+1;
        if (tb < ta) { std::swap(ta, tb); std::swap(first, second); }
        if (tb < FAR) stack[top++] = second;
        if (ta < FAR) stack[top++] = first;
    }
    return hit;
}

V sun, sunlight, zenith, horizon;
float sun_cos;

V sky(V d) {
    float up = std::sqrt(std::max(d.y, 0.f));
    V c = mix(horizon, zenith, up);
    return d.y < 0 ? mix(horizon, horizon*0.25f, std::min(-d.y*3, 1.f)) : c;
}

float value_noise(V p) {
    int ix = int(std::floor(p.x)), iy = int(std::floor(p.y)), iz = int(std::floor(p.z));
    float fx = p.x-ix, fy = p.y-iy, fz = p.z-iz;
    fx = fx*fx*(3-2*fx); fy = fy*fy*(3-2*fy); fz = fz*fz*(3-2*fz);
    auto h = [](int x, int y, int z) {
        uint32_t n = uint32_t(x)*374761393u + uint32_t(y)*668265263u + uint32_t(z)*1274126177u;
        n = (n ^ (n >> 13))*1103515245u;
        return (n ^ (n >> 16))*2.3283063e-10f;
    };
    float v = 0;
    for (int k = 0; k < 8; k++)
        v += h(ix+(k&1), iy+((k>>1)&1), iz+((k>>2)&1))
             * (k&1 ? fx : 1-fx) * (k&2 ? fy : 1-fy) * (k&4 ? fz : 1-fz);
    return v;
}

struct Image {
    int size = 0;
    std::vector<unsigned char> rgb;

    V texel(int x, int y) const {
        const unsigned char* c = &rgb[3*(((y % size + size) % size)*size + (x % size + size) % size)];
        return V{float(c[0]), float(c[1]), float(c[2])}*(1.f/255);
    }

    V at(float u, float v) const {
        float x = u*size - 0.5f, y = v*size - 0.5f;
        int i = int(std::floor(x)), j = int(std::floor(y));
        float fx = x-i, fy = y-j;
        return mix(mix(texel(i, j), texel(i+1, j), fx), mix(texel(i, j+1), texel(i+1, j+1), fx), fy);
    }
};

std::vector<Image> images;

// Textures are projected along the object's own axes and blended by the normal, so they move with it.
void frame_of(const Object& s, V (&axis)[3], V& origin) {
    if (s.shape == LIMB) {
        axis[0] = {1, 0, 0}; axis[1] = {0, 1, 0}; axis[2] = {0, 0, 1};
        origin = {0, 0, 0};
        return;
    }
    axis[0] = unit(s.a); axis[1] = unit(s.b); axis[2] = unit(s.c);
    origin = s.p;
}

V textured(const Object& s, V p, V& n) {
    V axis[3], origin;
    frame_of(s, axis, origin);
    V d = p-origin;
    float q[3], w[3], total = 0;
    for (int k = 0; k < 3; k++) {
        q[k] = dot(d, axis[k])/s.scale;
        float c = dot(n, axis[k]);
        w[k] = c*c*c*c;
        total += w[k];
    }
    V color, slope;
    const int across[3] = {2, 0, 0}, down[3] = {1, 2, 1};
    for (int k = 0; k < 3; k++) {
        float weight = w[k]/total;
        if (weight < 0.01f) continue;
        float u = q[across[k]], v = -q[down[k]];
        if (s.map >= 0) color = color + images[s.map].at(u, v)*weight;
        if (s.height >= 0) {
            const Image& h = images[s.height];
            float e = 1.f/h.size;
            auto level = [&](float a, float b) { V c = h.at(a, b); return (c.x+c.y+c.z)/3; };
            float du = level(u+e, v) - level(u-e, v), dv = level(u, v+e) - level(u, v-e);
            slope = slope + (axis[across[k]]*du - axis[down[k]]*dv)*weight;
        }
    }
    if (s.height >= 0) n = unit(n - (slope - n*dot(slope, n))*(s.bump*2));
    return color;
}

V albedo(const Object& s, V p) {
    if (!s.pattern) return s.color;
    V q = p*(1/s.scale);
    float t;
    if (s.pattern == 1)
        t = float((int(std::floor(q.x+1e-3f)) + int(std::floor(q.y+1e-3f)) + int(std::floor(q.z+1e-3f))) & 1);
    else if (s.pattern == 2)
        t = std::min(1.f, std::max(0.f, (value_noise(q)*0.57f + value_noise(q*2.1f)*0.29f
                                         + value_noise(q*4.3f)*0.14f - 0.5f)*2.5f + 0.5f));
    else
        t = float(int(std::floor(q.y)) & 1);
    return mix(s.color, s.color2, t);
}

// Facade cells of 1.1 by 1.3 units. Returns the brightness of a lit window.
float window(V p, V n, bool& pane) {
    float u = (std::fabs(n.x) > std::fabs(n.z) ? p.z : p.x)/1.1f, v = p.y/1.3f;
    pane = std::fabs(n.y) < 0.5f && v > 1 && u-std::floor(u) > 0.18f && u-std::floor(u) < 0.82f
           && v-std::floor(v) > 0.22f && v-std::floor(v) < 0.78f;
    if (!pane) return 0;
    float r = value_noise({std::floor(u)*7.31f, std::floor(v)*5.17f, std::floor((n.x+n.z)*3)});
    return r > 0.62f ? (r-0.62f)*3 : 0;
}

// Orthonormal frame around n applied to spherical coordinates.
V around(V n, float cosine, float phi) {
    V u = unit(cross(std::fabs(n.y) < 0.9f ? V{0, 1, 0} : V{1, 0, 0}, n)), v = cross(n, u);
    float sine = std::sqrt(std::max(0.f, 1-cosine*cosine));
    return u*(sine*std::cos(phi)) + v*(sine*std::sin(phi)) + n*cosine;
}

V schlick(V f0, float cosine) {
    float k = std::pow(std::max(0.f, 1-cosine), 5.f);
    return f0 + (V{1, 1, 1}-f0)*k;
}

float ggx(float nh, float alpha) {
    float a = alpha*alpha, k = nh*nh*(a-1) + 1;
    return a/(PI*k*k);
}

float smith(float c, float alpha) {
    float k = alpha/2;
    return c/(c*(1-k)+k);
}

// Reflected radiance per unit irradiance from direction l, times cos.
V reflectance(const Object& s, V base, V n, V view, V l) {
    float nl = dot(n, l), nv = std::max(dot(n, view), 1e-4f);
    if (nl <= 0) return {};
    V h = unit(view+l), f = schlick(mix({.04f, .04f, .04f}, base, s.metal), dot(view, h));
    float alpha = std::max(s.rough*s.rough, 0.002f);
    float d = ggx(std::max(dot(n, h), 0.f), alpha) * smith(nl, alpha) * smith(nv, alpha) / (4*nl*nv);
    V diffuse = base*((1-s.metal)/PI) * (V{1, 1, 1}-f);
    return (diffuse + f*d)*nl;
}

V direct(const Object& s, V base, V p, V n, V view, V l, float reach, int light, V radiance) {
    if (dot(n, l) <= 0) return {};
    Hit block = closest(p + n*1e-3f, l, light >= 0 ? 0 : reach);
    if (light >= 0 ? block.id != light : block.t < reach) return {};
    return reflectance(s, base, n, view, l)*radiance;
}

V radiance(V o, V d, int bounces, Random& rng, Guide& guide) {
    V total, weight{1, 1, 1};
    // Lights sampled directly are skipped when a diffuse bounce finds them again.
    bool sampled = false;
    for (int depth = 0; depth <= bounces; depth++) {
        Hit hit = closest(o, d);
        if (hit.id < 0) {
            V c = sky(d);
            if (!sampled && dot(d, sun) > sun_cos) c = c + sunlight*(1/(2*PI*(1-sun_cos)));
            total = total + weight*c;
            if (!guide.done) {
                guide.albedo = upper(lower(weight*c, {1, 1, 1}), {});
                guide.normal = d*-1;
                guide.done = true;
            }
            break;
        }
        Object s = hit.part >= 0 ? limbs[hit.part] : objects[hit.id];
        V p = o + d*hit.t, base = albedo(s, p);
        if (s.map >= 0 || s.height >= 0) {
            V painted = textured(s, p, hit.n);
            if (s.map >= 0) base = painted;
        }
        bool mirror = s.glass > 0.5f || (s.metal > 0.5f && s.rough < 0.08f);
        if (depth == 0) {
            guide.first = hit.t;
            guide.steady = s.steady > 0.5f;
        }
        if (!guide.done && !mirror) {
            guide.albedo = base;
            guide.normal = hit.n;
            guide.depth = hit.t;
            guide.done = true;
        }
        if (s.pattern == 4) {
            bool pane;
            float lit = window(p, hit.n, pane);
            base = pane ? s.color*0.25f : s.color;
            if (pane) { s.rough = 0.06f; s.metal = 0; }
            if (lit > 0) {
                total = total + weight*s.color2*(s.emit*lit);
                break;
            }
        } else if (s.emit > 0) {
            if (!(sampled && s.lamp)) total = total + weight*base*s.emit;
            break;
        }
        if (s.wet > 0) {
            float pool = std::min(1.f, std::max(0.f, (value_noise(p*0.45f) - 0.62f + s.wet*0.35f)*5));
            s.rough += (0.02f - s.rough)*pool*s.wet;
            base = base*(1 - 0.5f*s.wet);
        }
        bool inside = dot(hit.n, d) > 0;
        V n = inside ? hit.n*-1 : hit.n, view = d*-1;
        if (s.glass > 0 && rng.next() < s.glass) {
            if (s.rough > 0) n = around(n, std::pow(rng.next(), s.rough*s.rough*0.25f), 2*PI*rng.next());
            float eta = inside ? s.ior : 1/s.ior, c = std::max(dot(n, view), 0.f);
            float k = 1 - eta*eta*(1-c*c), r0 = (1-s.ior)/(1+s.ior);
            float f = schlick({r0*r0, r0*r0, r0*r0}, c).x;
            if (k < 0 || rng.next() < f) d = unit(d - n*(2*dot(d, n)));
            else {
                d = unit(d*eta + n*(eta*c - std::sqrt(k)));
                weight = weight*base;
            }
            o = p + d*2e-3f;
            sampled = false;
            continue;
        }
        sampled = s.rough > 0.08f || s.metal < 0.5f;
        if (sampled) {
            V l = around(sun, 1 - rng.next()*(1-sun_cos), 2*PI*rng.next());
            total = total + weight*direct(s, base, p, n, view, l, FAR, -1, sunlight);
            if (!lamps.empty()) {
                int id = lamps[std::min(size_t(rng.next()*lamps.size()), lamps.size()-1)];
                const Object& e = objects[id];
                float radius = std::sqrt(dot(e.a, e.a));
                V to = e.p - p;
                float dist2 = dot(to, to);
                if (dist2 > radius*radius) {
                float cosine = std::sqrt(1 - radius*radius/dist2);
                V dir = around(unit(to), 1 - rng.next()*(1-cosine), 2*PI*rng.next());
                V power = albedo(e, e.p)*(e.emit*2*PI*(1-cosine)*lamps.size());
                total = total + weight*direct(s, base, p, n, view, dir, FAR, id, power);
                }
            }
        }
        float alpha = std::max(s.rough*s.rough, 0.002f);
        V f = schlick(mix({.04f, .04f, .04f}, base, s.metal), std::max(dot(n, view), 0.f));
        float chance = std::min(1.f, std::max(0.08f, s.metal + (1-s.metal)*(f.x+f.y+f.z)/3));
        if (rng.next() < chance) {
            float u = rng.next();
            V h = around(n, std::sqrt((1-u)/(1+(alpha*alpha-1)*u)), 2*PI*rng.next());
            V l = h*(2*dot(view, h)) - view;
            float nl = dot(n, l), nv = std::max(dot(n, view), 1e-4f), nh = std::max(dot(n, h), 1e-4f);
            if (nl <= 0) break;
            V F = schlick(mix({.04f, .04f, .04f}, base, s.metal), std::max(dot(view, h), 0.f));
            float g = smith(nl, alpha)*smith(nv, alpha)*std::max(dot(view, h), 0.f)/(nv*nh);
            weight = weight*F*(g/chance);
            d = l;
        } else {
            d = around(n, std::sqrt(rng.next()), 2*PI*rng.next());
            weight = weight*base*(V{1, 1, 1}-f)*((1-s.metal)/(1-chance));
        }
        o = p + n*1e-3f;
        if (depth > 2) {
            float keep = std::min(0.95f, std::max({weight.x, weight.y, weight.z}));
            if (rng.next() >= keep) break;
            weight = weight*(1/keep);
        }
    }
    float peak = std::max({total.x, total.y, total.z});
    return peak > 12 ? total*(12/peak) : total;
}

float luma(V c) { return 0.3f*c.x + 0.6f*c.y + 0.1f*c.z; }

void parallel(int rows, const std::function<void(int)>& job) {
    std::atomic<int> next{0};
    auto work = [&] { for (int y; (y = next++) < rows;) job(y); };
    std::vector<std::thread> threads;
    for (unsigned i = 1; i < std::max(1u, std::thread::hardware_concurrency()); i++) threads.emplace_back(work);
    work();
    for (auto& t : threads) t.join();
}

// Spread light above white into its surroundings.
void bloom(std::vector<V>& color, int width, int height, float exposure, float strength) {
    int w = (width+3)/4, h = (height+3)/4, radius = std::max(2, h/34);
    std::vector<V> bright(size_t(w)*h), temp(bright.size());
    for (int y = 0; y < height; y++)
        for (int x = 0; x < width; x++) {
            V c = color[size_t(y)*width+x]*exposure;
            V over = upper(c - V{0.9f, 0.9f, 0.9f}, {});
            bright[size_t(y/4)*w+x/4] = bright[size_t(y/4)*w+x/4] + over*(1.f/16/exposure);
        }
    for (int pass = 0; pass < 6; pass++) {
        int sx = pass % 2 == 0;
        for (int y = 0; y < h; y++)
            for (int x = 0; x < w; x++) {
                V sum;
                for (int k = -radius; k <= radius; k++) {
                    int qx = std::min(w-1, std::max(0, x + (sx ? k : 0)));
                    int qy = std::min(h-1, std::max(0, y + (sx ? 0 : k)));
                    sum = sum + bright[size_t(qy)*w+qx];
                }
                temp[size_t(y)*w+x] = sum*(1.f/(2*radius+1));
            }
        bright.swap(temp);
    }
    for (int y = 0; y < height; y++)
        for (int x = 0; x < width; x++) {
            float u = std::max(0.f, x/4.f - 0.375f), v = std::max(0.f, y/4.f - 0.375f);
            int i = std::min(int(u), w-1), j = std::min(int(v), h-1), i1 = std::min(i+1, w-1), j1 = std::min(j+1, h-1);
            V glow = mix(mix(bright[size_t(j)*w+i], bright[size_t(j)*w+i1], u-i),
                         mix(bright[size_t(j1)*w+i], bright[size_t(j1)*w+i1], u-i), v-j);
            color[size_t(y)*width+x] = color[size_t(y)*width+x] + glow*strength;
        }
}

struct View {
    V eye, forward, right, up;
    float span;
    void aim(V from, V to, float fov) {
        eye = from;
        forward = unit(to-from);
        right = unit(cross(forward, std::fabs(forward.y) > 0.999f ? V{0, 0, 1} : V{0, 1, 0}));
        up = cross(right, forward);
        span = std::tan(fov*PI/360);
    }
    V ray(float x, float y, int width, int height) const {
        return unit(forward + right*((2*x-width)/height*span) + up*((height-2*y)/height*span));
    }
    bool project(V point, int width, int height, float& x, float& y) const {
        V q = point-eye;
        float z = dot(q, forward);
        if (z < 0.1f) return false;
        x = (dot(q, right)/z/span*height + width)/2;
        y = (height - dot(q, up)/z/span*height)/2;
        return true;
    }
};

// Smear every pixel along its way since the previous frame. Steady objects stay sharp.
void motion(std::vector<V>& color, const std::vector<Guide>& guide, const View& now, const View& before,
            int width, int height, float shutter) {
    std::vector<V> out(color);
    parallel(height, [&](int y) {
        for (int x = 0; x < width; x++) {
            size_t i = size_t(y)*width+x;
            if (guide[i].steady) continue;
            float depth = guide[i].first, px, py;
            V point = now.eye + now.ray(x+0.5f, y+0.5f, width, height)*depth;
            if (!before.project(point, width, height, px, py)) continue;
            float dx = (px-x-0.5f)*shutter, dy = (py-y-0.5f)*shutter;
            // Shorter streaks close to the camera keep the street readable.
            float near = std::min(1.f, std::max(0.f, (1/depth - 1.f/15)*7.5f));
            float limit = height*(0.08f - 0.062f*near), length = std::hypot(dx, dy);
            if (length < 0.5f) continue;
            if (length > limit) { dx *= limit/length; dy *= limit/length; }
            V sum;
            for (int k = 0; k < 16; k++) {
                int qx = std::min(width-1, std::max(0, int(x + 0.5f + dx*k/15)));
                int qy = std::min(height-1, std::max(0, int(y + 0.5f + dy*k/15)));
                size_t j = size_t(qy)*width+qx;
                sum = sum + color[guide[j].steady ? i : j];
            }
            out[i] = sum*(1.f/16);
        }
    });
    color.swap(out);
}

// Thin lines that fly outwards from the direction of travel.
void streaks(std::vector<V>& color, const std::vector<Guide>& guide, const View& now, const View& before,
             int width, int height, float strength, float time) {
    float cx, cy;
    V travel = now.eye-before.eye;
    if (dot(travel, travel) < 1e-6f || !now.project(now.eye + unit(travel)*1000, width, height, cx, cy)) return;
    cx = std::min(width*0.9f, std::max(width*0.1f, cx));
    cy = std::min(height*0.85f, std::max(height*0.15f, cy));
    auto noise = [](uint32_t i) {
        i *= 2654435761u; i ^= i >> 15; i *= 2246822519u;
        return (i >> 8)/16777216.f;
    };
    float unit_size = height/432.f;
    for (uint32_t n = 1; n <= 185; n++) {
        float angle = noise(n*317)*2*PI, t = std::fmod(noise(n*511) + time*(1.9f + noise(n)*2), 1.f);
        float start = (125 + 470*t)*unit_size, dx = std::cos(angle), dy = std::sin(angle)*0.69f;
        int length = int((32 + noise(n*719)*161)*unit_size);
        V tone = n % 4 ? V{1, 0.95f, 0.85f} : V{0.05f, 0.1f, 0.25f};
        for (int k = 0; k < length; k++) {
            int x = int(cx + dx*(start+k)), y = int(cy + dy*(start+k));
            if (x < 0 || y < 0 || x >= width || y >= height) continue;
            size_t i = size_t(y)*width+x;
            if (guide[i].steady) continue;
            float edge = (std::fabs(x-width/2.f) + std::fabs(y-height/2.f)*1.3f)/unit_size - 152;
            float alpha = std::min(1.f, std::max(0.f, edge/248))*0.3f*strength*std::sin(k*PI/length);
            color[i] = mix(color[i], tone, alpha);
        }
    }
}

// Edge-aware a-trous filter on the lighting, guided by albedo, normal and depth.
void denoise(std::vector<V>& color, const std::vector<Guide>& guide, int width, int height, float strength) {
    auto tint = [&](int i) { return guide[i].albedo + V{0.05f, 0.05f, 0.05f}; };
    std::vector<V> light(color.size()), out(color.size());
    for (size_t i = 0; i < color.size(); i++) {
        V a = tint(int(i));
        light[i] = {color[i].x/a.x, color[i].y/a.y, color[i].z/a.z};
    }
    const float kernel[3] = {0.375f, 0.25f, 0.0625f};
    for (int step = 1; step <= 8; step *= 2) {
        parallel(height, [&](int y) {
            for (int x = 0; x < width; x++) {
                int i = y*width+x;
                V sum;
                float total = 0, center = luma(light[i]);
                for (int dy = -2; dy <= 2; dy++)
                    for (int dx = -2; dx <= 2; dx++) {
                        int qx = x+dx*step, qy = y+dy*step;
                        if (qx < 0 || qy < 0 || qx >= width || qy >= height) continue;
                        int j = qy*width+qx;
                        float facing = std::max(0.f, dot(guide[i].normal, guide[j].normal));
                        for (int k = 0; k < 5; k++) facing *= facing;
                        float far = std::fabs(guide[i].depth-guide[j].depth)/(0.05f*guide[i].depth*step + 1e-3f);
                        float shade = std::fabs(center-luma(light[j]))/(strength*(center + 0.15f)*2/step + 1e-3f);
                        float w = kernel[std::abs(dx)]*kernel[std::abs(dy)]*facing*std::exp(-far-shade);
                        if (i == j) w = kernel[0]*kernel[0];
                        sum = sum + light[j]*w;
                        total += w;
                    }
                out[i] = sum*(1/total);
            }
        });
        light.swap(out);
    }
    for (size_t i = 0; i < color.size(); i++) color[i] = light[i]*tint(int(i));
}

unsigned char encode(float x) {
    x = std::max(0.f, (x*(2.51f*x+0.03f))/(x*(2.43f*x+0.59f)+0.14f));
    x = x <= 0.0031308f ? 12.92f*x : 1.055f*std::pow(x, 1/2.4f) - 0.055f;
    return static_cast<unsigned char>(std::min(1.f, x)*255 + 0.5f);
}

int main() {
#ifdef _WIN32
    _setmode(0, _O_BINARY);
#endif
    int width, height, samples, bounces, count;
    uint64_t seed;
    V eye, target;
    float fov, aperture, focus, exposure, sun_size, clean, glare, shutter, lines, time;
    V eye_before, target_before;
    std::cin >> width >> height >> samples >> bounces >> seed >> exposure >> clean >> glare >> shutter >> lines >> time >> eye_before >> target_before
             >> eye >> target >> fov >> aperture >> focus
             >> sun >> sunlight >> sun_size >> zenith >> horizon >> count;
    if (!std::cin || width < 1 || height < 1 || samples < 1 || count < 0) return 1;
    sun = unit(sun);
    sun_cos = std::cos(sun_size*PI/360);
    objects.reserve(2*count);
    std::map<int, std::vector<int>> bodies;
    for (int i = 0; i < count; i++) {
        Object s{};
        std::cin >> s.shape >> s.tube >> s.a >> s.b >> s.c >> s.p >> s.color >> s.color2
                 >> s.rough >> s.metal >> s.glass >> s.ior >> s.emit >> s.pattern >> s.scale >> s.wet >> s.steady >> s.map >> s.height >> s.bump;
        if (std::cin && s.shape == LIMB) {
            float radius = std::max(s.c.x, s.c.y) + s.c.z*0.25f;
            s.lo = lower(s.a, s.b) - V{radius, radius, radius};
            s.hi = upper(s.a, s.b) + V{radius, radius, radius};
            bodies[int(s.p.x)].push_back(int(limbs.size()));
            limbs.push_back(s);
            continue;
        }
        float det = dot(s.a, cross(s.b, s.c));
        if (!std::cin || std::fabs(det) < 1e-12f) return 1;
        s.ia = cross(s.b, s.c)*(1/det);
        s.ib = cross(s.c, s.a)*(1/det);
        s.ic = cross(s.a, s.b)*(1/det);
        V extent{1, 1, 1};
        if (s.shape == TORUS) extent = {1+s.tube, s.tube, 1+s.tube};
        // The bounds of a mesh are known after its triangles are read.
        if (s.shape == MESH) s.mesh = int(s.tube);
        V reach{std::fabs(s.a.x)*extent.x + std::fabs(s.b.x)*extent.y + std::fabs(s.c.x)*extent.z,
                std::fabs(s.a.y)*extent.x + std::fabs(s.b.y)*extent.y + std::fabs(s.c.y)*extent.z,
                std::fabs(s.a.z)*extent.x + std::fabs(s.b.z)*extent.y + std::fabs(s.c.z)*extent.z};
        s.lo = s.p-reach;
        s.hi = s.p+reach;
        int index = int(objects.size());
        objects.push_back(s);
        if (s.shape == PLANE) planes.push_back(index);
        else order.push_back(index);
        if (s.emit > 0 && s.shape == SPHERE && s.pattern != 4) lamps.push_back(index);
    }
    int pictures = 0;
    std::cin >> pictures;
    if (!std::cin || pictures < 0 || pictures > 512) return 1;
    images.resize(pictures);
    for (Image& image : images) {
        std::cin >> image.size;
        if (!std::cin || image.size < 1 || image.size > 4096) return 1;
        std::cin.get();
        image.rgb.resize(size_t(image.size)*image.size*3);
        std::cin.read(reinterpret_cast<char*>(image.rgb.data()), std::streamsize(image.rgb.size()));
    }
    int forms = 0;
    std::cin >> forms;
    if (!std::cin || forms < 0 || forms > count) return 1;
    meshes.resize(forms);
    for (Mesh& m : meshes) {
        int size = 0;
        std::cin >> size;
        if (!std::cin || size < 1 || size > 1000000) return 1;
        std::cin.get();
        std::vector<float> values(size_t(size)*18);
        std::cin.read(reinterpret_cast<char*>(values.data()), std::streamsize(values.size()*sizeof(float)));
        m.faces.resize(size);
        for (int i = 0; i < size; i++) {
            const float* f = &values[size_t(i)*18];
            auto at = [&](int k) { return V{f[3*k], f[3*k+1], f[3*k+2]}; };
            m.faces[i] = {at(0), at(1)-at(0), at(2)-at(0), at(3), at(4), at(5)};
        }
        m.tree.resize(1);
        m.tree.reserve(2*size_t(size)+2);
        grow(m, 0, 0, size);
    }
    if (!std::cin) return 1;
    for (Object& s : objects) {
        if (s.shape != MESH) continue;
        if (s.mesh < 0 || s.mesh >= forms) return 1;
        const Node& root = meshes[s.mesh].tree[0];
        V middle = (root.lo+root.hi)*0.5f, half = (root.hi-root.lo)*0.5f;
        V center = s.p + s.a*middle.x + s.b*middle.y + s.c*middle.z;
        V reach{std::fabs(s.a.x)*half.x + std::fabs(s.b.x)*half.y + std::fabs(s.c.x)*half.z,
                std::fabs(s.a.y)*half.x + std::fabs(s.b.y)*half.y + std::fabs(s.c.y)*half.z,
                std::fabs(s.a.z)*half.x + std::fabs(s.b.z)*half.y + std::fabs(s.c.z)*half.z};
        s.lo = center-reach;
        s.hi = center+reach;
    }
    for (const Object& o : objects)
        if (o.map >= pictures || o.height >= pictures) return 1;
    for (const Object& o : limbs)
        if (o.map >= pictures || o.height >= pictures) return 1;
    for (auto& entry : bodies) {
        Object group{};
        group.shape = BODY;
        group.lo = {FAR, FAR, FAR};
        group.hi = {-FAR, -FAR, -FAR};
        group.parts = entry.second;
        for (int i : group.parts) {
            group.lo = lower(group.lo, limbs[i].lo);
            group.hi = upper(group.hi, limbs[i].hi);
        }
        order.push_back(int(objects.size()));
        objects.push_back(group);
    }
    // Only the lamps nearest to the target are sampled directly.
    auto distance = [&](int i) { V to = objects[i].p - target; return dot(to, to); };
    std::sort(lamps.begin(), lamps.end(), [&](int a, int b) { return distance(a) < distance(b); });
    if (lamps.size() > 8) lamps.resize(8);
    for (int i : lamps) objects[i].lamp = true;
    if (!order.empty()) {
        nodes.resize(1);
        nodes.reserve(2*order.size()+2);
        build(0, 0, int(order.size()));
    }
    V forward = unit(target-eye);
    V right = unit(cross(forward, std::fabs(forward.y) > 0.999f ? V{0, 0, 1} : V{0, 1, 0}));
    V up = cross(right, forward);
    float span = std::tan(fov*PI/360);
    if (focus <= 0) focus = std::sqrt(dot(target-eye, target-eye));
    std::vector<V> color(size_t(width)*height);
    std::vector<Guide> guides(color.size());
    parallel(height, [&](int y) {
        for (int x = 0; x < width; x++) {
            size_t i = size_t(y)*width+x;
            Random rng{seed*0x9e3779b97f4a7c15ULL + i + 1};
            rng.next();
            V sum;
            int wanted = samples;
            for (int k = 0; k < wanted; k++) {
                float u = (2*(x+rng.next()) - width)/height*span;
                float v = (height - 2*(y+rng.next()))/height*span;
                V origin = eye, dir = unit(forward + right*u + up*v);
                if (aperture > 0) {
                    float r = aperture*std::sqrt(rng.next()), a = 2*PI*rng.next();
                    V point = eye + dir*(focus/dot(dir, forward));
                    origin = eye + right*(r*std::cos(a)) + up*(r*std::sin(a));
                    dir = unit(point-origin);
                }
                Guide guide;
                sum = sum + radiance(origin, dir, bounces, rng, guide);
                if (k == 0) {
                    guides[i] = guide;
                    if (guide.steady) wanted = samples*4;
                }
            }
            color[i] = sum*(1.f/wanted);
        }
    });
    if (clean > 0) denoise(color, guides, width, height, clean);
    View now, before;
    now.aim(eye, target, fov);
    before.aim(eye_before, target_before, fov);
    if (shutter > 0) motion(color, guides, now, before, width, height, shutter);
    if (lines > 0) streaks(color, guides, now, before, width, height, lines, time);
    if (glare > 0) bloom(color, width, height, exposure, glare);
    std::vector<unsigned char> image(color.size()*3);
    for (size_t i = 0; i < color.size(); i++) {
        V c = color[i]*exposure;
        image[3*i] = encode(c.x); image[3*i+1] = encode(c.y); image[3*i+2] = encode(c.z);
    }
#ifdef _WIN32
    _setmode(1, _O_BINARY);
#endif
    return std::fwrite(image.data(), 1, image.size(), stdout) == image.size() ? 0 : 1;
}
