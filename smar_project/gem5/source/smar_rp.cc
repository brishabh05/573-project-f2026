#include "mem/cache/replacement_policies/smar_rp.hh"
#include <cassert>
#include "base/logging.hh"
#include "params/SMARRP.hh"
#include "sim/cur_tick.hh"

namespace gem5::replacement_policy
{
SMAR::SMAR(const Params &p)
    : Base(p), lineSize(p.line_size), enabled(p.enabled),
      tracker(p.tracker_entries, p.confidence, p.distance,
              p.timeout, p.max_stride), smarStats(this)
{
    fatal_if(!lineSize || (lineSize & (lineSize - 1)),
             "SMAR line_size must be a power of two");
    fatal_if(!p.tracker_entries || !p.confidence || p.confidence > 7 ||
             !p.distance || !p.timeout || !p.max_stride,
             "Invalid SMAR tracker configuration");
}

SMAR::SMARStats::SMARStats(statistics::Group *parent)
    : statistics::Group(parent),
      ADD_STAT(demandAccesses, "Cacheable demand lookup attempts"),
      ADD_STAT(observedWithPC, "Demand accesses with a valid PC"),
      ADD_STAT(ownedFills, "Fills assigned a PC owner"),
      ADD_STAT(fullSetSelections, "Victim selections from full sets"),
      ADD_STAT(frontierSelections, "Selections with an eligible frontier victim"),
      ADD_STAT(spatialOverrides, "Victim selections different from LRU")
{}

bool
SMAR::hasOwner(const PacketPtr pkt) const
{
    return pkt && pkt->req && pkt->req->hasPC() &&
        !pkt->req->isUncacheable() && !pkt->req->isPrefetch() &&
        !pkt->req->isCacheMaintenance() && !pkt->isEviction();
}

void
SMAR::assignOwner(Data &d, const PacketPtr pkt) const
{
    d.owned = hasOwner(pkt);
    if (d.owned) {
        d.pc = pkt->req->getPC();
        d.block = pkt->getAddr() / lineSize;
    }
}

void
SMAR::observeAccess(const PacketPtr pkt)
{
    // Called once per tag lookup, not on fill. In TimingSimpleCPU this
    // includes both hits and misses before the next victim is selected.
    if (!pkt || !pkt->req || !pkt->isDemand() ||
        pkt->req->isUncacheable() || pkt->req->isPrefetch())
        return;
    tracker.advance();
    ++smarStats.demandAccesses;
    if (hasOwner(pkt)) {
        ++smarStats.observedWithPC;
        tracker.observe(pkt->req->getPC(), pkt->getAddr() / lineSize);
    }
}

void
SMAR::invalidate(const std::shared_ptr<ReplacementData> &r)
{
    data(r) = Data{};
}

void
SMAR::touch(const std::shared_ptr<ReplacementData> &r,
            const PacketPtr pkt)
{
    auto &d = data(r);
    d.lastTouch = curTick();
    if (pkt && pkt->isDemand())
        assignOwner(d, pkt);
}

void
SMAR::touch(const std::shared_ptr<ReplacementData> &r) const
{
    auto &d = data(r);
    d.lastTouch = curTick();
    d.owned = false;
}

void
SMAR::reset(const std::shared_ptr<ReplacementData> &r,
            const PacketPtr pkt)
{
    reset(r);
    auto &d = data(r);
    // The miss response shares the original CPU request, including its PC.
    // No tracker training here: the demand was observed at lookup.
    assignOwner(d, pkt);
    if (d.owned)
        ++smarStats.ownedFills;
}

void
SMAR::reset(const std::shared_ptr<ReplacementData> &r) const
{
    auto &d = data(r);
    d = Data{};
    d.valid = true;
    d.lastTouch = curTick();
}

ReplaceableEntry *
SMAR::getVictim(const ReplacementCandidates &c) const
{
    assert(!c.empty());
    ReplaceableEntry *lru = c.front(), *spatial = nullptr;
    for (auto *entry : c) {
        const auto &d = data(entry->replacementData);
        if (!d.valid)
            return entry; // compulsory fill: never evict a valid line
        if (d.lastTouch < data(lru->replacementData).lastTouch)
            lru = entry;
        if (enabled && d.owned && tracker.behind(d.pc, d.block) &&
            (!spatial || d.lastTouch < data(spatial->replacementData).lastTouch))
            spatial = entry;
    }
    ++smarStats.fullSetSelections;
    if (spatial) {
        ++smarStats.frontierSelections;
        if (spatial != lru)
            ++smarStats.spatialOverrides;
        return spatial;
    }
    return lru;
}

std::shared_ptr<ReplacementData>
SMAR::instantiateEntry()
{
    return std::make_shared<Data>();
}
} // namespace gem5::replacement_policy
