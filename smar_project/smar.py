#!/usr/bin/env python3
"""Trace-driven, read-only cache simulator for SMAR. Python 3.10+, stdlib only."""
from __future__ import annotations
from dataclasses import dataclass
from collections import OrderedDict, defaultdict
import random, csv, argparse, bisect
from pathlib import Path
from typing import Iterable

@dataclass(frozen=True)
class Access:
    stream: str             # proxy for load PC; stable identity, not a future-use hint
    address: int            # byte address

@dataclass
class Stream:
    frontier: int
    stride: int = 0
    confidence: int = 0
    last: int = 0

@dataclass
class Line:
    block: int
    stream: str
    last: int

@dataclass(frozen=True)
class Config:
    size: int = 4096
    ways: int = 4
    line_size: int = 64
    tracker_entries: int = 16
    confidence: int = 3
    distance: int = 4         # measured in strides
    timeout: int = 128        # global access count
    max_stride: int = 64      # lines
    def __post_init__(self):
        if min(self.size,self.ways,self.line_size,self.tracker_entries,self.confidence,self.distance,self.timeout,self.max_stride)<=0:
            raise ValueError("Parameters must be positive")
        if self.confidence>7: raise ValueError("Confidence threshold must be <= 7")
        if self.size % (self.ways*self.line_size):
            raise ValueError("Cache must contain an integer number of sets")
    @property
    def sets(self): return self.size//(self.ways*self.line_size)

class SMARTracker:
    def __init__(self, cfg):
        self.cfg=cfg
        self.table=OrderedDict()
    def observe(self, stream, block, t):
        if stream not in self.table:
            if len(self.table)==self.cfg.tracker_entries:
                self.table.popitem(last=False)
            self.table[stream]=Stream(block,last=t)
            return
        s=self.table[stream]
        delta=block-s.frontier
        if t-s.last>self.cfg.timeout:
            s.stride=0; s.confidence=0
        if delta==0 or abs(delta)>self.cfg.max_stride:
            s.stride=0; s.confidence=0
        elif delta==s.stride:
            s.confidence=min(7,s.confidence+1)
        else:
            s.stride=delta; s.confidence=1  # immediately abandon old direction
        s.frontier=block; s.last=t
        self.table.move_to_end(stream)
    def behind(self, line, t):
        s=self.table.get(line.stream)
        if not s or not s.stride or s.confidence<self.cfg.confidence or t-s.last>self.cfg.timeout:
            return False
        delta=s.frontier-line.block
        return delta*s.stride>0 and abs(delta)>=self.cfg.distance*abs(s.stride)

def simulate(trace: list[Access], cfg: Config, policy: str, reuse_window=128):
    if policy not in ("LRU","SMAR"): raise ValueError(policy)
    sets=[{} for _ in range(cfg.sets)]
    tracker=SMARTracker(cfg)
    blocks=[a.address//cfg.line_size for a in trace]
    future=defaultdict(list)
    for i,b in enumerate(blocks): future[b].append(i)
    hits=misses=evictions=soon=overrides=0
    for t,(a,b) in enumerate(zip(trace,blocks)):
        # Prediction uses only current and past accesses.
        if policy=="SMAR": tracker.observe(a.stream,b,t)
        ways=sets[b%cfg.sets]
        if b in ways:
            hits+=1
            ways[b].last=t; ways[b].stream=a.stream
        else:
            misses+=1
            if len(ways)==cfg.ways:
                evictions+=1
                lru=min(ways.values(),key=lambda l:l.last)
                victim=lru
                if policy=="SMAR":
                    candidates=[l for l in ways.values() if tracker.behind(l,t)]
                    if candidates: victim=min(candidates,key=lambda l:l.last)
                    overrides+=victim.block!=lru.block
                del ways[victim.block]
                # Offline diagnostic ONLY; future is never supplied to replacement.
                times=future[victim.block]; j=bisect.bisect_right(times,t)
                soon+=j<len(times) and times[j]-t<=reuse_window
            ways[b]=Line(b,a.stream,t)
    return dict(accesses=len(trace),hits=hits,misses=misses,
        miss_rate=misses/max(1,len(trace)),read_fill_bytes=misses*cfg.line_size,
        evictions=evictions,reused_within_128=soon,
        reuse_eviction_rate=soon/max(1,evictions),spatial_overrides=overrides,
        modeled_cycles=hits+100*misses)

def workload(name,seed=1,line_size=64):
    rng=random.Random(seed)
    out=[]
    def emit(stream,b): out.append(Access(stream,b*line_size))
    if name=="sequential":
        for b in range(4096): emit("scan",b)
    elif name=="strided":
        for b in range(0,16384,4): emit("stride4",b)
    elif name=="random":
        for _ in range(8192): emit("random",rng.randrange(256))
    elif name=="loop":
        for _ in range(80):
            for b in range(80): emit("loop",b)
    elif name=="reversing":
        for _ in range(40):
            for b in range(96): emit("sweep",b)
            for b in range(94,-1,-1): emit("sweep",b)
    elif name in ("mixed","mixed_stride","mixed_reverse","mixed_short"):
        step=4 if name=="mixed_stride" else 1
        for epoch in range(100):
            # Stable hot array, separate instruction stream, interleaved with scan.
            for b in range(32): emit("hot",b)
            n=24 if name=="mixed_short" else 96
            for k in range(n):
                j=epoch*n+k if name!="mixed_reverse" or epoch%2==0 else (epoch+1)*n-1-k
                emit("scan",4096+step*j)
    elif name=="mixed_random_hot":
        for epoch in range(100):
            for b in rng.sample(range(32),32): emit("hot",b)
            for k in range(96): emit("scan",4096+epoch*96+k)
    elif name=="phase_reuse":
        # A forward stream appears dead, but its oldest lines will be reused.
        for epoch in range(80):
            base=epoch*256
            for b in range(64): emit("scan",base+b)
            for b in range(32): emit("other",base+128+b)
            for b in range(32): emit("scan",base+b)
    elif name=="interleaved":
        for j in range(4096):
            emit("forward",4096+j)
            emit("reverse",20000-j)
            if j%16==0:
                for b in range(32): emit("hot",b)
    else: raise ValueError(name)
    return out

WORKLOADS=("sequential","strided","random","loop","reversing","mixed","mixed_stride","mixed_reverse","mixed_short","mixed_random_hot","phase_reuse","interleaved")

def read_trace(path):
    with open(path,newline="") as f:
        return [Access(r["stream"],int(r["address"],0)) for r in csv.DictReader(f)]

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--out",default="results")
    p.add_argument("--trace",help="CSV of stream,address (byte addresses)")
    p.add_argument("--size",type=int,default=4096)
    p.add_argument("--ways",type=int,default=4)
    p.add_argument("--line",type=int,default=64)
    p.add_argument("--sweep",action="store_true")
    args=p.parse_args()
    dest=Path(args.out); dest.mkdir(parents=True,exist_ok=True)
    cases={"external":read_trace(args.trace)} if args.trace else {n:workload(n,line_size=args.line) for n in WORKLOADS}
    configs=[Config(size=args.size,ways=args.ways,line_size=args.line)]
    if args.sweep:
        configs += [Config(size=s,ways=args.ways,line_size=args.line) for s in (2048,8192,16384) if s!=args.size]
        configs += [Config(size=args.size,ways=args.ways,line_size=args.line,confidence=c,distance=d)
                    for c in (2,3,4) for d in (1,4,8) if (c,d)!=(3,4)]
    rows=[]
    for ci,cfg in enumerate(configs):
        for name,trace in cases.items():
            baseline=simulate(trace,cfg,"LRU")
            for pol in ("LRU","SMAR"):
                r=baseline if pol=="LRU" else simulate(trace,cfg,pol)
                rows.append(dict(config=ci,workload=name,policy=pol,size=cfg.size,ways=cfg.ways,
                    line_size=cfg.line_size,confidence=cfg.confidence,distance=cfg.distance,
                    **r,relative_miss_reduction=(baseline["misses"]-r["misses"])/max(1,baseline["misses"])))
    with (dest/"metrics.csv").open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader();w.writerows(rows)
    print(f"Wrote {len(rows)} rows to {dest/'metrics.csv'}")
    for r in rows:
        if r["config"]==0 and r["policy"]=="SMAR":
            print(f'{r["workload"]:16} SMAR miss rate {r["miss_rate"]:7.2%}  relative miss reduction {r["relative_miss_reduction"]:+7.2%}  overrides {r["spatial_overrides"]}')
if __name__=="__main__": main()
