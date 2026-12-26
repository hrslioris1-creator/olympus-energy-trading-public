import unittest
import numpy as np
from battery import dispatch, value


class Storage(unittest.TestCase):
    def test_constant(self):
        self.assertAlmostEqual(value(dispatch([80]*24),80).sum(),0.)

    def test_round_trip(self):
        p=np.array([0,100])
        s=dispatch(p)
        self.assertAlmostEqual(s[1,1],22.5)
        self.assertAlmostEqual(value(s,p).sum(),2160.)

    def test_constraints(self):
        p=np.array([-80,500]*12)
        a,b,s=dispatch(p).T
        self.assertTrue(np.all(a*b<1e-6))
        self.assertTrue(np.allclose(s,np.cumsum(a*.9**.5-b/.9**.5)))
        self.assertTrue(min(s)>=-1e-6 and max(s)<=100.00001)
        self.assertAlmostEqual(s[-1],0.)
        self.assertLessEqual(b.sum()/.9**.5,200.00001)
        self.assertLessEqual(max(*a,*b),25.00001)
