"""Untested gem5 classic-cache baseline; run using an x86 gem5 binary, not Python."""
import argparse
import m5
from m5.objects import *

p=argparse.ArgumentParser()
p.add_argument("binary")
p.add_argument("--size",default="4KiB")
p.add_argument("--ways",type=int,default=4)
p.add_argument("--trace-output",help="Argument passed to TRACE benchmark")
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
system.dcache=Cache(size=a.size,assoc=a.ways,tag_latency=2,data_latency=2,response_latency=2,
    mshrs=4,tgts_per_mshr=8,replacement_policy=LRURP())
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
proc=Process(cmd=[a.binary]+([a.trace_output] if a.trace_output else []))
system.cpu.workload=proc
system.cpu.createThreads()
root=Root(full_system=False,system=system)
m5.instantiate()
event=m5.simulate()
print("Exit:",event.getCause(),"ticks:",m5.curTick())
