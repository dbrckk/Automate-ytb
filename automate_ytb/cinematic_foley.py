"""Deterministic original layered sound design for frame-locked Foley.

No samples, network, model weights or non-standard dependencies. Each cue
has a distinct material identity, a click-free envelope, and bounded output.
"""
from array import array
import math
import random

VERSION = 'cinematic-material-foley-v2'
RATE = 48000
TAU = math.tau


def synthesize(family: str, seed: int, duration: float, base: float,
               decay: float) -> array:
    """Return a mono float32 stem, starting at sample zero of the cue."""
    if family not in {'count', 'growth', 'contact', 'whoosh', 'reveal',
                      'water', 'electrical', 'scale-transition'}:
        raise ValueError('Unknown sound material')
    if not all(math.isfinite(x) and x > 0 for x in (duration, base, decay)) or duration > 4:
        raise ValueError('Invalid cue envelope')
    n = round(duration * RATE)
    rng = random.Random(seed)
    out = array('f')
    low = fast = slow = 0.0
    phase = phase2 = 0.0
    # Different filters for airy turbulence, liquid movement and crackle.
    a_low = 1 - math.exp(-TAU * 180 / RATE)
    a_fast = 1 - math.exp(-TAU * 3000 / RATE)
    a_slow = 1 - math.exp(-TAU * 650 / RATE)
    for i in range(n):
        t = i / RATE
        u = i / max(1, n - 1)
        noise = rng.uniform(-1, 1)
        low += a_low * (noise-low)
        fast += a_fast * (noise-fast)
        slow += a_slow * (noise-slow)
        air = fast - slow
        fizz = noise-fast
        # All signals start/end at zero, even a short hard impact.
        edge = min(1., i / 100., (n-1-i) / 650.)
        body = math.exp(-decay*t)
        if family == 'contact':
            phase += TAU * (52 + 105*math.exp(-t*35)) / RATE
            x = .70*math.sin(phase)*math.exp(-t*21) + .42*air*math.exp(-t*48) + .18*math.sin(TAU*490*t)*math.exp(-t*28)
        elif family == 'count':
            x = (.60*math.sin(TAU*base*t)+.18*math.sin(TAU*base*2.7*t))*math.exp(-t*27) + .25*fizz*math.exp(-t*80)
        elif family == 'electrical':
            phase += TAU*(base+150*math.sin(TAU*19*t)+220*u)/RATE
            pulses = .35+.65*max(0.,math.sin(TAU*43*t+seed%9))**3
            x = (.31*math.sin(phase)+.60*fizz*pulses+.2*air)*body
        elif family == 'water':
            phase += TAU*(110+85*math.sin(TAU*6*t)+100*u)/RATE
            flow = math.sin(math.pi*u)**1.15
            bubbles = max(0., math.sin(TAU*(9*t+8*t*t)))**4
            x = (.75*air+.35*low+.25*bubbles*math.sin(phase))*flow
        elif family == 'whoosh':
            flow = math.sin(math.pi*u)**1.5
            phase += TAU*(85+300*u)/RATE
            x = (.82*air + .28*fizz*u + .14*math.sin(phase))*flow
        elif family == 'growth':
            phase += TAU*(base*.55+base*1.1*u*u)/RATE
            x = (.46*math.sin(phase)+.14*math.sin(phase*2)+.32*air)*(math.sin(math.pi*u)**.7)
        elif family == 'scale-transition':
            phase += TAU*(base*.65+base*1.5*u*u)/RATE
            phase2 += TAU*(55+85*u)/RATE
            x = (.33*math.sin(phase)+.22*math.sin(phase2)+.55*air)*math.sin(math.pi*u)**.65
        else:  # reveal: low hit followed by a bright harmonic bloom
            phase += TAU*(55+100*math.exp(-t*18))/RATE
            bloom = min(1., t/.045)*math.exp(-t*5)
            x = .52*math.sin(phase)*math.exp(-t*12)+bloom*(.28*math.sin(TAU*base*t)+.16*math.sin(TAU*base*1.5*t)+.11*math.sin(TAU*base*2*t))+.23*air*math.exp(-t*14)
        out.append(x*edge)
    peak = max(map(abs,out),default=0.)
    if peak:
        gain = .78/peak
        out = array('f',(x*gain for x in out))
    return out