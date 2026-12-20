// Adapted from WerkPage::Connect1 in Farbrausch werkkzeug3/werkkzeug.cpp.
// BSD-2-Clause. See LICENSE.txt in this directory.
#include <algorithm>
#include <iostream>
#include <map>
#include <vector>

struct Block {
    int x, y, width, hidden, bypass;
    std::vector<int> inputs;
};

// Input indices are stable across row sorting and match the caller's block IDs.
int main() {
    int count;
    if (!(std::cin >> count) || count < 1 || count > 4096) return 1;
    std::vector<Block> blocks(count);
    std::map<int, std::vector<int>> rows;
    for (int i = 0; i < count; ++i) {
        auto& b = blocks[i];
        if (!(std::cin >> b.x >> b.y >> b.width >> b.hidden >> b.bypass)
            || b.x < 0 || b.x > 65535 || b.y < 0 || b.y > 65535
            || b.width < 1 || b.width > 65536 - b.x) return 1;
        if (!b.hidden) rows[b.y].push_back(i);
    }
    for (const auto& [y, row] : rows) {
        auto above = rows.find(y - 1);
        if (above == rows.end()) continue;
        for (int i : row) {
            auto& dst = blocks[i];
            const auto& candidates = above->second;
            for (auto it = candidates.rbegin(); it != candidates.rend(); ++it) {
                int id = *it;
                const auto& src = blocks[id];
                if (src.x + src.width <= dst.x || src.x >= dst.x + dst.width) continue;
                // Bypassed parents already have resolved inputs from earlier rows.
                if (src.bypass) {
                    if (src.inputs.empty()) continue;
                    id = src.inputs.front();
                }
                if (dst.inputs.size() == 256) {
                    std::cerr << "Input limit exceeded at block " << i;
                    return 2;
                }
                dst.inputs.push_back(id);
            }
            // Preserve Connect1's exchange order. Bypass can create equal X
            // coordinates across rows, where a stable sort gives different pins.
            for (std::size_t a = 0; a < dst.inputs.size(); ++a)
                for (std::size_t b = a + 1; b < dst.inputs.size(); ++b)
                    if (blocks[dst.inputs[a]].x > blocks[dst.inputs[b]].x)
                        std::swap(dst.inputs[a], dst.inputs[b]);
        }
    }
    for (const auto& block : blocks) {
        for (int id : block.inputs) std::cout << id << ' ';
        std::cout << '\n';
    }
}
