"""Matched gem5 classic-cache configurations for SMAR and baseline policies."""
import argparse
import m5
from m5.objects import *

p=argparse.ArgumentParser()
p.add_argument("binary")
p.add_argument("--size",default="4KiB")
p.add_argument("--ways",type=int,default=4)
p.add_argument("--trace-output",help="Argument passed to TRACE benchmark")
p.add_argument("--policy",choices=["lru","smar","srrip","ablation",
    "stride_lru","stride_smar"],default="lru",
    help="Replacement policy, optionally combined with gem5 Stride prefetching")
p.add_argument("--workload",help="Optional benchmark suite workload argument")
p.add_argument("--confidence",type=int,default=3)
p.add_argument("--distance",type=int,default=4)
p.add_argument("--entries",type=int,default=16)
a=p.parse_args()
system=System()
system.clk_domain=SrcClockDomain(clock="2GHz",voltage_domain=VoltageDomain())
system.mem_mode="timing"
system.mem_ranges=[AddrRange("512MiB")]
system.cache_line_size=64
system.cpu=X86TimingSimpleCPU()
system.membus=SystemXBar()
system.icache=Cache(size="32KiB",assoc=4,tag_latency=2,data_latency=2,response_latency=2,
    mshrs=4,tgts_per_mshr=8,replacement_policy=LRURP())
replacement = a.policy[7:] if a.policy.startswith("stride_") else a.policy
policy = (LRURP() if replacement == "lru" else
          RRIPRP(num_bits=2, hit_priority=True) if replacement == "srrip" else
          SMARRP(line_size=64, tracker_entries=a.entries, confidence=a.confidence,
                 distance=a.distance, enabled=replacement=="smar"))
system.dcache=Cache(size=a.size,assoc=a.ways,tag_latency=2,data_latency=2,response_latency=2,
    mshrs=4,tgts_per_mshr=8,replacement_policy=policy)
if a.policy.startswith("stride_"):
    # Use gem5's built-in PC-based Stride prefetcher with its documented defaults.
    system.dcache.prefetcher=StridePrefetcher()
system.cpu.icache_port=system.icache.cpu_side
system.cpu.dcache_port=system.dcache.cpu_side
system.icache.mem_side=system.membus.cpu_side_ports
system.dcache.mem_side=system.membus.cpu_side_ports
system.cpu.createInterruptController()
system.cpu.interrupts[0].pio=system.membus.mem_side_ports
system.cpu.interrupts[0].int_requestor=system.membus.cpu_side_ports
system.cpu.interrupts[0].int_responder=system.membus.mem_side_ports
system.mem_ctrl=MemCtrl(dram=DDR3_1600_8x8())
system.mem_ctrl.dram.range=system.mem_ranges[0]
system.mem_ctrl.port=system.membus.mem_side_ports
system.system_port=system.membus.cpu_side_ports
system.workload=SEWorkload.init_compatible(a.binary)
proc=Process(cmd=[a.binary]+([a.workload] if a.workload else [])+([a.trace_output] if a.trace_output else []))
system.cpu.workload=proc
system.cpu.createThreads()
root=Root(full_system=False,system=system)
m5.instantiate()
event=m5.simulate()
print("Exit:",event.getCause(),"ticks:",m5.curTick())
