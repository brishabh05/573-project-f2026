import unittest
from smar import *
class Tests(unittest.TestCase):
    def test_lru(self):
        c=Config(size=128,ways=2)
        a=[Access("a",b*64) for b in [0,1,0,2,0,1]]
        r=simulate(a,c,"LRU")
        self.assertEqual((r["hits"],r["misses"],r["evictions"]),(2,4,2))
    def test_cold(self):
        for p in ("LRU","SMAR"):
            r=simulate(workload("sequential"),Config(),p)
            self.assertEqual(r["misses"],r["accesses"])
    def test_reversal(self):
        t=SMARTracker(Config())
        for i in range(10):t.observe("a",i,i)
        self.assertTrue(t.behind(Line(0,"a",0),9))
        t.observe("a",8,10)
        self.assertFalse(t.behind(Line(0,"a",0),10))
    def test_timeout(self):
        t=SMARTracker(Config())
        for i in range(10):t.observe("a",i,i)
        self.assertFalse(t.behind(Line(0,"a",0),200))
    def test_bounded(self):
        t=SMARTracker(Config(tracker_entries=2))
        for i in range(3):t.observe(str(i),i,i)
        self.assertEqual(len(t.table),2)
        self.assertNotIn("0",t.table)
    def test_stats(self):
        for n in WORKLOADS:
            for p in ("LRU","SMAR"):
                r=simulate(workload(n),Config(),p)
                self.assertEqual(r["accesses"],r["hits"]+r["misses"])
                self.assertEqual(r["read_fill_bytes"],r["misses"]*64)
if __name__=="__main__":unittest.main()
