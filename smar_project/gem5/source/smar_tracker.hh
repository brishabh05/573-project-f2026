// EECS 573 SMAR prototype: bounded per-PC spatial frontier tracker.
#ifndef __MEM_CACHE_REPLACEMENT_POLICIES_SMAR_TRACKER_HH__
#define __MEM_CACHE_REPLACEMENT_POLICIES_SMAR_TRACKER_HH__
#include <algorithm>
#include <cassert>
#include <cstdint>
#include <vector>

namespace gem5::replacement_policy
{
class SMARTracker
{
  public:
    struct Stream
    {
        bool valid = false;
        uint64_t pc = 0, frontier = 0, last = 0;
        int64_t stride = 0;
        unsigned confidence = 0;
    };

    SMARTracker(unsigned entries, unsigned threshold, unsigned distance,
                unsigned timeout, unsigned max_stride)
      : streams(entries), threshold(threshold), distance(distance),
        timeout(timeout), maxStride(max_stride)
    {
        assert(entries && threshold && threshold <= 7 &&
               distance && timeout && max_stride);
    }

    void advance() { ++now; }

    void observe(uint64_t pc, uint64_t block)
    {
        Stream *s = nullptr;
        for (auto &e : streams) {
            if (e.valid && e.pc == pc) {
                s = &e;
                break;
            }
        }
        if (!s) {
            // Prefer an invalid entry; otherwise replace the LRU tracker.
            s = &*std::min_element(streams.begin(), streams.end(),
                [](const Stream &a, const Stream &b) {
                    if (a.valid != b.valid)
                        return !a.valid;
                    return a.last < b.last;
                });
            *s = Stream{true, pc, block, now, 0, 0};
            return;
        }
        // Block numbers are physical byte addresses divided by line size.
        // Compute the magnitude before conversion to avoid unsigned wrap.
        const bool forward = block > s->frontier;
        const uint64_t magnitude = forward ?
            block - s->frontier : s->frontier - block;
        if (now - s->last > timeout) {
            s->stride = 0;
            s->confidence = 0;
        }
        if (!magnitude || magnitude > maxStride) {
            s->stride = 0;
            s->confidence = 0;
        } else {
            const int64_t delta = forward ? int64_t(magnitude) :
                                            -int64_t(magnitude);
            if (delta == s->stride)
                s->confidence = std::min(7u, s->confidence + 1);
            else {
                s->stride = delta;
                s->confidence = 1;
            }
        }
        s->frontier = block;
        s->last = now;
    }

    bool behind(uint64_t pc, uint64_t block) const
    {
        for (const auto &s : streams) {
            if (!s.valid || s.pc != pc || !s.stride ||
                s.confidence < threshold || now - s.last > timeout)
                continue;
            if (s.stride > 0)
                return s.frontier > block &&
                    s.frontier - block >= uint64_t(distance) * s.stride;
            return block > s.frontier &&
                block - s.frontier >= uint64_t(distance) * (-s.stride);
        }
        return false;
    }

  private:
    std::vector<Stream> streams;
    const unsigned threshold, distance, timeout, maxStride;
    uint64_t now = 0;
};
} // namespace gem5::replacement_policy
#endif
