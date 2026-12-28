"""Portfolio weights with limits per stock and per sub-industry."""
import pandas as pd

GROUP_COL = 'NewSubIndustryName'  # IDX sub-industry: puts JPFA with CPIN, and ANTM with NCKL
EPS = 1e-9


def _spread(total, target, lo, hi):
    """Split `total` in proportion to `target`, keeping every item within [lo, hi]."""
    low, high = 0.0, 1.0
    fill = lambda scale: (target * scale).clip(lo, hi)
    while fill(high).sum() < total - EPS and high < 1e12:
        high *= 2
    for _ in range(100):
        mid = (low + high) / 2
        low, high = (mid, high) if fill(mid).sum() < total else (low, mid)
    return fill(high)


def _allocate(target, group, lo, hi, cap):
    """Weights that meet every limit, or None if no such weights exist."""
    g = pd.DataFrame({'target': target, 'lo': lo, 'hi': hi}).groupby(group).sum()
    g['hi'] = g['hi'].clip(upper=cap)
    if (g['lo'] > g['hi'] + EPS).any() or g['lo'].sum() > 1 + EPS or g['hi'].sum() < 1 - EPS:
        return None
    # Split the money over groups, then over the stocks in each group.
    group_w = _spread(1.0, g['target'], g['lo'], g['hi'])
    out = pd.concat([_spread(group_w[k], t, lo, hi) for k, t in target.groupby(group)])
    return out.reindex(target.index)


def capped_weights(target, group, min_weight, max_weight, group_cap):
    """Fit `target` weights to the limits. All limits are fractions (0.20 = 20%).

    Returns (weights, group_cap). With too few groups to invest everything, the cap
    rises one point at a time until it fits; compare the returned cap with the
    requested one to see whether that happened.
    """
    n = len(target)
    if n == 0:
        raise ValueError('No stocks to allocate.')
    if group_cap <= 0:
        raise ValueError('The group cap must be above 0.')
    if min_weight * n > 1 + EPS or max_weight * n < 1 - EPS:
        raise ValueError(f'{n} stocks cannot add up to 100% within {min_weight:.1%} to {max_weight:.1%} each.')
    target = target.clip(lower=EPS)  # a zero target could not be scaled up
    group = group.fillna('Unknown')
    for step in range(101):
        cap = min(1.0, group_cap + step / 100)
        weights = _allocate(target, group, min_weight, max_weight, cap)
        if weights is not None:
            return weights, cap
    raise RuntimeError('No weights satisfy the limits.')
