// Small CPU path tracer. Reads one flattened scene from stdin, writes RGB8 to stdout.
#include <algorithm>
#include <atomic>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <iostream>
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

enum Shape { SPHERE, BOX, CYLINDER, TORUS, PLANE };

// A unit primitive placed by the columns a, b, c and the position p.
struct Object {
    int shape, pattern;
    float tube, rough, metal, glass, ior, emit, scale;
    V a, b, c, p, color, color2;
    V ia, ib, ic, lo, hi;
    V local(V d) const { return {dot(ia, d), dot(ib, d), dot(ic, d)}; }
    V normal(V n) const { return unit(ia*n.x + ib*n.y + ic*n.z); }
};

std::vector<Object> objects;
std::vector<int> order, planes, lamps;
struct Node { V lo, hi; int left, first, count; };
std::vector<Node> nodes;

struct Hit { float t = FAR; int id = -1; V n; };

bool slab(V lo, V hi, V o, V inv, float limit) {
    V a = (lo-o)*inv, b = (hi-o)*inv, near = lower(a, b), far = upper(a, b);
    return std::max({near.x, near.y, near.z, 0.f}) <= std::min({far.x, far.y, far.z, limit});
}

float torus(V p, float tube) {
    float ring = std::hypot(p.x, p.z) - 1;
    return std::hypot(ring, p.y) - tube;
}

void intersect(int id, V o, V d, Hit& hit) {
    const Object& s = objects[id];
    V a = s.local(o-s.p), b = s.local(d), n;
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

Hit closest(V o, V d) {
    Hit hit;
    for (int id : planes) intersect(id, o, d, hit);
    if (order.empty()) return hit;
    V inv{1/d.x, 1/d.y, 1/d.z};
    int stack[64], top = 0;
    stack[top++] = 0;
    while (top) {
        const Node& node = nodes[stack[--top]];
        if (!slab(node.lo, node.hi, o, inv, hit.t)) continue;
        if (node.left < 0)
            for (int i = node.first; i < node.first+node.count; i++) intersect(order[i], o, d, hit);
        else {
            stack[top++] = node.left;
            stack[top++] = node.left+1;
        }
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
    Hit block = closest(p + n*1e-3f, l);
    if (light >= 0 ? block.id != light : block.t < reach) return {};
    return reflectance(s, base, n, view, l)*radiance;
}

V radiance(V o, V d, int bounces, Random& rng) {
    V total, weight{1, 1, 1};
    // Lights sampled directly are skipped when a diffuse bounce finds them again.
    bool sampled = false;
    for (int depth = 0; depth <= bounces; depth++) {
        Hit hit = closest(o, d);
        if (hit.id < 0) {
            V c = sky(d);
            if (!sampled && dot(d, sun) > sun_cos) c = c + sunlight*(1/(2*PI*(1-sun_cos)));
            total = total + weight*c;
            break;
        }
        const Object& s = objects[hit.id];
        bool lamp = s.emit > 0 && s.shape == SPHERE;
        V p = o + d*hit.t, base = albedo(s, p);
        if (s.emit > 0) {
            if (!(sampled && lamp)) total = total + weight*base*s.emit;
            break;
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
            for (int id : lamps) {
                const Object& e = objects[id];
                float radius = std::sqrt(dot(e.a, e.a));
                V to = e.p - p;
                float dist2 = dot(to, to);
                if (dist2 <= radius*radius) continue;
                float cosine = std::sqrt(1 - radius*radius/dist2);
                V dir = around(unit(to), 1 - rng.next()*(1-cosine), 2*PI*rng.next());
                V power = albedo(e, e.p)*(e.emit*2*PI*(1-cosine));
                total = total + weight*direct(s, base, p, n, view, dir, FAR, id, power);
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
    return peak > 20 ? total*(20/peak) : total;
}

unsigned char encode(float x) {
    x = std::max(0.f, (x*(2.51f*x+0.03f))/(x*(2.43f*x+0.59f)+0.14f));
    x = x <= 0.0031308f ? 12.92f*x : 1.055f*std::pow(x, 1/2.4f) - 0.055f;
    return static_cast<unsigned char>(std::min(1.f, x)*255 + 0.5f);
}

int main() {
    int width, height, samples, bounces, count;
    uint64_t seed;
    V eye, target;
    float fov, aperture, focus, exposure, sun_size;
    std::cin >> width >> height >> samples >> bounces >> seed >> exposure
             >> eye >> target >> fov >> aperture >> focus
             >> sun >> sunlight >> sun_size >> zenith >> horizon >> count;
    if (!std::cin || width < 1 || height < 1 || samples < 1 || count < 0) return 1;
    sun = unit(sun);
    sun_cos = std::cos(sun_size*PI/360);
    objects.resize(count);
    for (int i = 0; i < count; i++) {
        Object& s = objects[i];
        std::cin >> s.shape >> s.tube >> s.a >> s.b >> s.c >> s.p >> s.color >> s.color2
                 >> s.rough >> s.metal >> s.glass >> s.ior >> s.emit >> s.pattern >> s.scale;
        float det = dot(s.a, cross(s.b, s.c));
        if (!std::cin || std::fabs(det) < 1e-12f) return 1;
        s.ia = cross(s.b, s.c)*(1/det);
        s.ib = cross(s.c, s.a)*(1/det);
        s.ic = cross(s.a, s.b)*(1/det);
        V extent{1, 1, 1};
        if (s.shape == TORUS) extent = {1+s.tube, s.tube, 1+s.tube};
        V reach{std::fabs(s.a.x)*extent.x + std::fabs(s.b.x)*extent.y + std::fabs(s.c.x)*extent.z,
                std::fabs(s.a.y)*extent.x + std::fabs(s.b.y)*extent.y + std::fabs(s.c.y)*extent.z,
                std::fabs(s.a.z)*extent.x + std::fabs(s.b.z)*extent.y + std::fabs(s.c.z)*extent.z};
        s.lo = s.p-reach;
        s.hi = s.p+reach;
        if (s.shape == PLANE) planes.push_back(i);
        else order.push_back(i);
        if (s.emit > 0 && s.shape == SPHERE && lamps.size() < 8) lamps.push_back(i);
    }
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
    std::vector<unsigned char> image(size_t(width)*height*3);
    std::atomic<int> row{0};
    auto work = [&] {
        for (int y; (y = row++) < height;)
            for (int x = 0; x < width; x++) {
                Random rng{seed*0x9e3779b97f4a7c15ULL + uint64_t(y)*width + x + 1};
                rng.next();
                V sum;
                for (int k = 0; k < samples; k++) {
                    float u = (2*(x+rng.next()) - width)/height*span;
                    float v = (height - 2*(y+rng.next()))/height*span;
                    V origin = eye, dir = unit(forward + right*u + up*v);
                    if (aperture > 0) {
                        float r = aperture*std::sqrt(rng.next()), a = 2*PI*rng.next();
                        V point = eye + dir*(focus/dot(dir, forward));
                        origin = eye + right*(r*std::cos(a)) + up*(r*std::sin(a));
                        dir = unit(point-origin);
                    }
                    sum = sum + radiance(origin, dir, bounces, rng);
                }
                sum = sum*(exposure/samples);
                unsigned char* out = &image[(size_t(y)*width+x)*3];
                out[0] = encode(sum.x); out[1] = encode(sum.y); out[2] = encode(sum.z);
            }
    };
    std::vector<std::thread> threads;
    for (unsigned i = 1; i < std::max(1u, std::thread::hardware_concurrency()); i++) threads.emplace_back(work);
    work();
    for (auto& t : threads) t.join();
#ifdef _WIN32
    _setmode(1, _O_BINARY);
#endif
    return std::fwrite(image.data(), 1, image.size(), stdout) == image.size() ? 0 : 1;
}
