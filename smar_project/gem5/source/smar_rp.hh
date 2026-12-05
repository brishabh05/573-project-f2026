// EECS 573: Spatial Momentum-Aware Replacement for classic set-associative caches.
#ifndef __MEM_CACHE_REPLACEMENT_POLICIES_SMAR_RP_HH__
#define __MEM_CACHE_REPLACEMENT_POLICIES_SMAR_RP_HH__
#include "base/statistics.hh"
#include "mem/cache/replacement_policies/base.hh"
#include "mem/cache/replacement_policies/smar_tracker.hh"

namespace gem5
{
struct SMARRPParams;
namespace replacement_policy
{
class SMAR : public Base
{
  private:
    struct Data : ReplacementData
    {
        bool valid = false, owned = false;
        Addr pc = 0, block = 0;
        Tick lastTouch = 0;
    };

    static Data &data(const std::shared_ptr<ReplacementData> &r)
    {
        return *std::static_pointer_cast<Data>(r);
    }

    const unsigned lineSize;
    const bool enabled;
    SMARTracker tracker;

    mutable struct SMARStats : public statistics::Group
    {
        explicit SMARStats(statistics::Group *parent);
        statistics::Scalar demandAccesses, observedWithPC, ownedFills,
            fullSetSelections, frontierSelections, spatialOverrides;
    } smarStats;

    bool hasOwner(const PacketPtr pkt) const;
    void assignOwner(Data &d, const PacketPtr pkt) const;

  public:
    typedef SMARRPParams Params;
    explicit SMAR(const Params &p);
    void observeAccess(const PacketPtr pkt) override;
    void invalidate(const std::shared_ptr<ReplacementData> &r) override;
    void touch(const std::shared_ptr<ReplacementData> &r,
               const PacketPtr pkt) override;
    void touch(const std::shared_ptr<ReplacementData> &r) const override;
    void reset(const std::shared_ptr<ReplacementData> &r,
               const PacketPtr pkt) override;
    void reset(const std::shared_ptr<ReplacementData> &r) const override;
    ReplaceableEntry *getVictim(const ReplacementCandidates &c) const override;
    std::shared_ptr<ReplacementData> instantiateEntry() override;
};
} // namespace replacement_policy
} // namespace gem5
#endif
