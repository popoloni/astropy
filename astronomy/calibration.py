"""On-site checks. Store raw observations independently of any accepted fit."""
from datetime import datetime, timezone
from math import ceil
from statistics import median

from .celestial import calculate_altaz
from .time_utils import localize
from models import CelestialObject
from config import settings
from config.session import number


def direction(ra, dec, instant, name=''):
    obj = CelestialObject(name, number(ra,0,360,'RA')/15, number(dec,-90,90,'Declination'))
    return calculate_altaz(obj, instant)


def observation(change):
    name = str(change.get('name','')).strip()
    if not name or len(name)>1024:
        raise ValueError('Choose a reference object.')
    t = localize(datetime.fromisoformat(change['time']))
    edge = change['edge']
    kind = change['kind']
    if edge not in ('top','bottom','left','right','post') or kind not in ('centre','clip','clear','blocked'):
        raise ValueError('Choose an edge and an observation type.')
    alt, az = direction(change['ra'], change['dec'], t, name)
    b = settings.BALCONY
    status, reason = b.classify(alt,az)
    limits = b.bounds(az)
    predicted = None
    if limits and edge in ('top','bottom'):
        predicted = limits[edge=='top']
    return dict(name=name, time=t.isoformat(), edge=edge, kind=kind, alt=round(alt,5),
                az=round(az,5), predicted=predicted, status=status, reason=reason,
                note=str(change.get('note','')).strip()[:250])


def fit_profile(balcony, entries):
    """Update a small arc around each measured boundary. Never count the frame twice.

    Only centre-on-edge measurements calibrate a geometric mask. Keep clip and
    clear tests as validation. A physical measurement also has a pupil allowance
    which would be lost on conversion, so this path fits only angular profiles.
    """
    p = balcony.profile
    if p['mode'] == 'physical':
        raise ValueError('Adjust the physical depth or height using the observed residuals. Use angular mode for fitting.')
    if p['mode']=='mask':
        knots=p['mask']
        start=knots[0][0]
        span=sum((b[0]-a[0])%360 for a,b in zip(knots,knots[1:]))
        offsets=[(x[0]-start)%360 for x in knots]+[span]
    else:
        start=p['limits'][2]
        span=(p['limits'][3]-start)%360 or 360
        offsets=[0,span]
    samples={}
    for e in entries:
        x=(e['az']-start)%360
        if e['edge'] not in ('top','bottom') or e['kind']!='centre' or x>span:
            continue
        limits=balcony.bounds(e['az'])
        if limits is None:
            continue
        i=int(e['edge']=='top')
        k=(i,round(x*2)/2)
        samples.setdefault(k,[]).append(e['alt']-limits[i])
    if not samples:
        raise ValueError('Record a centre crossing at the ceiling or lower edge within the measured azimuth range first.')
    controls=[(i,x,median(values)) for (i,x),values in samples.items()]
    count=ceil(span/2)
    offsets.extend(span*j/count for j in range(count+1))
    offsets.extend(x for _,x,_ in controls if x<span)
    result=[]
    for x in sorted(set(round(q,6) for q in offsets)):
        az=(start+x)%360
        limits=balcony.bounds(az)
        if limits is None:
            limits=balcony.bounds((start+min(max(x,1e-5),span-1e-5))%360)
        if limits is None:
            raise ValueError('Check the mask edges before refining.')
        pair=list(limits)
        for i in [0,1]:
            values=[]
            for side,q,adjust in controls:
                d=abs(x-q)
                if span>=359.999:
                    d=min(d,360-d)
                if i==side and d<6:
                    values.append((1-d/6,adjust))
            if values:
                pair[i]+=sum(w*v for w,v in values)/max(1,sum(w for w,_ in values))
        if pair[0]<0 or pair[1]>90 or pair[0]>=pair[1]:
            raise ValueError('These observations give inconsistent bounds. Check the times or edit the edge manually.')
        result.append([round(az,6),round(pair[0],5),round(pair[1],5)])
    return dict(p,mode='mask',mask=result)
