"""One-hour blocks. Energy and cash flows at grid connection."""
import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp


def dispatch(prices, capacity=100., power=25., efficiency=.90, cycles=2., wear=4.):
    """Return grid charge, grid discharge and end of hour stored MWh."""
    p = np.asarray(prices, dtype=float)
    n = len(p)
    eta = efficiency**.5
    # Decision blocks: input MWh, output MWh, binary charging permission.
    eye, zero = np.eye(n), np.zeros((n,n))
    flow = np.hstack([eta*eye, -eye/eta, zero])
    soc = np.cumsum(flow, axis=0)
    upper = np.full(n, capacity)
    upper[-1] = 0.
    constraints = [
        LinearConstraint(soc, 0, upper),
        LinearConstraint(np.hstack([eye,zero,-power*eye]), -np.inf, 0),
        LinearConstraint(np.hstack([zero,eye,power*eye]), -np.inf, power),
        LinearConstraint(np.r_[np.zeros(n),np.ones(n)/eta,np.zeros(n)],0,cycles*capacity)]
    solution = milp(np.r_[p, wear-p, np.zeros(n)],
                    integrality=np.repeat([0,0,1],n),
                    bounds=Bounds(0,np.repeat([power,power,1],n)),
                    constraints=constraints, options={'mip_rel_gap':1e-8})
    if not solution.success:
        raise RuntimeError(solution.message)
    result = np.column_stack([solution.x[:n], solution.x[n:2*n], soc@solution.x])
    result[abs(result)<1e-7] = 0
    return result


def value(schedule, prices, wear=4.):
    return (schedule[:,1]-schedule[:,0])*prices - wear*schedule[:,1]


def evaluate(days):
    records = []
    for d in days:
        if 'pred' not in d:
            continue
        actual = np.array([r[1] for r in d['rows']]).reshape(24,4).mean(axis=1)
        forecast = np.asarray(d['pred']).reshape(24,4).mean(axis=1)
        plan = dispatch(forecast)
        net = value(plan,actual)
        oracle = value(dispatch(actual),actual)
        if net.sum() > oracle.sum()+1e-4:
            raise RuntimeError('Invalid oracle bound')
        d['battery'] = dict(schedule=plan.tolist(), net=net.tolist(),
                             ceiling=float(oracle.sum()), prices=actual.tolist(),
                             expected=forecast.tolist())
        for h,(charge,discharge,soc) in enumerate(plan):
            records.append(dict(day=d['day'],hour=h,forecast=forecast[h],price=actual[h],
                                charge_mwh=charge,discharge_mwh=discharge,end_mwh=soc,
                                net_eur=net[h],oracle_hour_eur=oracle[h]))
    return records
