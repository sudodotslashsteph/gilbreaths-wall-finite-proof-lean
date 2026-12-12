// Independently rebuild the residue bytes using segmented Eratosthenes.
// argv[1] bounds every center. Stdin supplies one inclusive LOW HIGH COUNT
// triple per request. Stdout returns ceil(COUNT/8) packed bytes on success.
#include <algorithm>
#include <charconv>
#include <cmath>
#include <cstdint>
#include <iostream>
#include <stdexcept>
#include <string_view>
#include <vector>

using U64 = std::uint64_t;
using Prime = std::uint32_t;

U64 floor_root(U64 x) {
    if (x == 0) return 0;
    U64 r = static_cast<U64>(std::sqrt(static_cast<long double>(x)));
    while (r > x / r) --r;
    while (r + 1 <= x / (r + 1)) ++r;
    return r;
}

// Position i represents lo + 2*i. Mark odd multiples starting at p*p, so a
// base prime inside the interval survives its own pass. Calculate offsets
// before adding to lo to avoid unsigned overflow near the top of the range.
void mark(std::vector<unsigned char>& composite, U64 lo, U64 hi,
          const std::vector<Prime>& primes) {
    composite.assign((hi - lo) / 2 + 1, 0);
    for (U64 p : primes) {
        const U64 square = p * p;
        if (square > hi) break;
        U64 delta;
        if (square >= lo) {
            delta = square - lo;
        } else {
            const U64 residue = lo % p;
            delta = residue == 0 ? 0 : p - residue;
            if (delta % 2 != 0) delta += p;
        }
        for (U64 i = delta / 2; i < composite.size(); i += p) composite[i] = 1;
    }
}

std::vector<Prime> odd_primes_through(U64 limit) {
    const U64 small_limit = floor_root(limit);
    std::vector<unsigned char> small_composite(small_limit + 1);
    std::vector<Prime> seeds;
    for (U64 p = 3; p <= small_limit; p += 2) {
        if (small_composite[p]) continue;
        seeds.push_back(static_cast<Prime>(p));
        for (U64 i = p*p; i <= small_limit; i += 2*p) small_composite[i] = 1;
    }
    std::vector<Prime> primes;
    std::vector<unsigned char> composite;
    constexpr U64 width = 2 * (1 << 18);
    for (U64 lo = 3; lo <= limit; lo += width) {
        const U64 hi = std::min(limit, lo + width - 2);
        mark(composite, lo, hi, seeds);
        for (std::size_t i = 0; i < composite.size(); ++i) {
            if (!composite[i]) primes.push_back(static_cast<Prime>(lo + 2*i));
        }
    }
    return primes;
}

void emit_window(U64 low, U64 high, U64 count, const std::vector<Prime>& primes) {
    if (low < 3 || high < low || low % 2 != 1 || high % 2 != 1 || count == 0 ||
        count > (high - low) / 2 + 1) throw std::runtime_error("invalid prime interval or count");
    std::vector<unsigned char> packed((count - 1) / 8 + 1);
    std::vector<unsigned char> composite;
    constexpr U64 max_odds = 1 << 23;
    U64 found = 0;
    for (U64 lo = low;;) {
        const U64 hi = lo + std::min((high - lo) / 2, max_odds - 1) * 2;
        mark(composite, lo, hi, primes);
        if ((lo == low && composite.front()) || (hi == high && composite.back()))
            throw std::runtime_error("a declared endpoint is composite");
        for (std::size_t i = 0; i < composite.size(); ++i) {
            if (composite[i]) continue;
            if (found == count) throw std::runtime_error("more primes than declared");
            const U64 descending = count - (++found);
            if ((lo + 2*i) % 4 == 3) packed[descending / 8] |= 1u << (descending % 8);
        }
        if (hi == high) break;
        lo = hi + 2;
    }
    if (found != count) throw std::runtime_error("fewer primes than declared");
    std::cout.write(reinterpret_cast<const char*>(packed.data()), packed.size()).flush();
    if (!std::cout) throw std::runtime_error("could not write rebuilt residues");
}

int main(int argc, char** argv) try {
    if (argc != 2) throw std::runtime_error("usage: sponaugle_resieve MAXIMUM_CENTER");
    std::string_view arg(argv[1]);
    U64 max_center;
    const auto result = std::from_chars(arg.data(), arg.data() + arg.size(), max_center);
    if (result.ec != std::errc{} || result.ptr != arg.data() + arg.size() || max_center < 3)
        throw std::runtime_error("invalid maximum center");
    const auto primes = odd_primes_through(floor_root(max_center));
    for (U64 low, high, count; std::cin >> low;) {
        if (!(std::cin >> high >> count) || high > max_center) throw std::runtime_error("invalid request");
        emit_window(low, high, count, primes);
    }
    if (!std::cin.eof()) throw std::runtime_error("invalid input");
    return 0;
} catch (const std::exception& e) {
    std::cerr << e.what() << '\n';
    return 1;
}
