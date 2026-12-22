"""V0.06 (the research: the loop judges every family every day, and a t test read every day passes by luck far more often than its level
says): an anytime-valid test of a family's daily excess return over the benchmark, for the loop's rules L4.

The normal-mixture sequential probability ratio (mSPRT, Robbins; Johari et al.): with the daily excess returns x_1..x_n, their mean m and
variance s^2 (estimated, at least 1e-10), and a normal mixing distribution of the true mean with spread tau = r * s,
    L_n = sqrt(s^2 / (s^2 + n tau^2)) * exp(n^2 tau^2 m^2 / (2 s^2 (s^2 + n tau^2)))
is an e-value: under "no excess" P(L_n ever reaches 1/alpha) <= alpha, however often it is read. The family passes when L_n >= 1/alpha
and m > 0. The matching confidence sequence (valid at every n at once):
    m +- sqrt(2 s^2 (s^2 + n tau^2) / (n^2 tau^2) * log(sqrt((s^2 + n tau^2) / s^2) / alpha))
Futility: the sequence's upper end below the smallest excess worth having (min_effect, 0 by default) - the family can no longer be
shown better, and is archived. r = 0.1 suits a daily information ratio near 0.1 (an annual IR near 2), the loop's realistic best case."""
import math


def stats(x):
    n = len(x)
    if n < 2: return n, (sum(x) / n if n else 0.), None
    m = sum(x) / n; v = sum((a - m) ** 2 for a in x) / (n - 1)
    return n, m, max(v, 1e-10)


def evalue(x, r=.1):
    n, m, v = stats(x)
    if v is None: return None
    t2 = (r * r) * v; a = v + n * t2
    return math.sqrt(v / a) * math.exp(min(700., n * n * t2 * m * m / (2 * v * a)))


def cs(x, alpha=.05, r=.1):
    n, m, v = stats(x)
    if v is None: return None
    t2 = (r * r) * v; a = v + n * t2
    h = math.sqrt(2 * v * a / (n * n * t2) * math.log(math.sqrt(a / v) / alpha))
    return (m - h, m + h)


def judge(x, alpha=.05, r=.1, min_effect=0., min_n=28):
    """{'n', 'mean_bp', 'e', 'pass', 'futile', 'lo_bp', 'hi_bp'} for daily excess returns x (fractions)"""
    n, m, v = stats(x)
    if n < 2 or v is None: return dict(n=n, e=None, passed=False, futile=False)
    e = evalue(x, r); lo, hi = cs(x, alpha, r)
    return dict(n=n, mean_bp=round(m * 1e4, 3), e=round(e, 3), bar=round(1. / alpha, 1), passed=bool(n >= min_n and m > 0 and e >= 1. / alpha),
                futile=bool(n >= min_n and hi < min_effect), lo_bp=round(lo * 1e4, 3), hi_bp=round(hi * 1e4, 3))
