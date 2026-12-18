"""Desktop night charts. All astronomy is evaluated in the selected session."""
from datetime import timedelta
from math import ceil, nan
from textwrap import shorten

import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
from matplotlib.widgets import Button

from astronomy import calculate_altaz, calculate_moon_position
from astronomy.time_utils import as_utc, utc_to_local
from config import settings


BG, PANEL, OPEN = '#0a1221', '#1d283c', '#0a3846'
WHITE, MUTED, MOON = '#eff7ff', '#b6c6d9', '#ffcf73'
COLORS = ('#54e1e6', '#ffa68f', '#b4c4ff', '#9fe391',
          '#ee9bce', '#59adff', '#e3dc8e', '#be99fb')


def _clock(start, end):
    """Integer local hours placed by elapsed UTC time, even at a clock change."""
    t = start.replace(second=0, microsecond=0)
    ticks, labels = [], []
    while t <= end:
        local = utc_to_local(t)
        if t >= start and not local.minute:
            ticks.append((t-start).total_seconds()/3600)
            labels.append(local.strftime('%H'))
        t += timedelta(minutes=1)
    return ticks, [s if labels.count(s) == 1 else s + '\n' +
                   utc_to_local(start+timedelta(hours=x)).strftime('%Z')
                   for s,x in zip(labels,ticks)]


def _sky(ax, balcony, title):
    """Show the raw aperture. Bright paths account for the field and margin."""
    left, span = balcony.start, balcony.span
    # Retain sharp edges, even if a notch is narrower than the drawing grid.
    offsets = {span*i/400 for i in range(401)}
    offsets.update(getattr(balcony, 'azs', ()))
    xs = [left+x for x in sorted(offsets)]
    lows, highs = zip(*(balcony.bounds(x) or (nan, nan) for x in xs))
    ax.fill_between(xs, lows, highs, color=OPEN, edgecolor='#488794', lw=1)
    for x0,x1,_,_,edges in balcony.blocks:
        # Draw both pieces of a post that straddles the chart seam.
        shift = 360 * ceil((left-x1)/360)
        while x0 + shift <= left + span:
            ax.fill([a+shift for (a,b),_ in edges], [b for (a,b),_ in edges],
                    color=PANEL, edgecolor='#bb8294', lw=.8)
            shift += 360
    ax.set_xlim(left, left+span)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda x,_: f'{x%360:g}°'))
    ax.set_title(title, fontsize=10, color=WHITE, loc='left')


def _plot_path(ax, az0, points, **style):
    """Break at the edge of a cylindrical chart instead of drawing across it."""
    xs, ys = [], []
    for _,alt,az in points:
        x = az0 + (az-az0) % 360
        if xs and abs(x-xs[-1]) > 180:
            # Continue right up to each seam, including on all-sky fields.
            shift = 360 if x < xs[-1] else -360
            xs.extend([x+shift,nan,xs[-1]-shift])
            ys.extend([alt,nan,ys[-1]])
        xs.append(x)
        ys.append(alt)
    ax.plot(xs, ys, **style)


class NightChart:
    """One pageable figure. Retain the session snapshot when the CLI returns."""

    def __init__(self, plan, strategy, quarters):
        self.balcony = balcony = settings.BALCONY
        start, end = as_utc(plan.start), as_utc(plan.end)
        self.hours = (end-start).total_seconds()/3600
        self.ticks, self.labels = _clock(start, end)
        self.count = 4 if quarters else 1
        self.edges = [start+(end-start)*i/self.count for i in range(self.count+1)]
        self.times = [utc_to_local(t).strftime('%H:%M %Z') for t in self.edges]
        # Include endpoints and every visibility transition, including short gaps.
        samples = set(self.edges)
        t = start
        while t < end:
            samples.add(t)
            t += timedelta(minutes=3)

        def hours(t):
            return (as_utc(t)-start).total_seconds()/3600

        self.moon = [(hours(t), *calculate_moon_position(t)) for t in sorted(samples)]
        scheduled = {}
        for a,b,obj in plan.schedules[strategy]:
            scheduled.setdefault(obj.name, []).append((hours(a), hours(b)))
        order = {name:i for i,name in enumerate(scheduled)}
        objects = sorted(plan.targets, key=lambda o: (
            order.get(o.name, len(order)), -o.imaging['score'], o.name))
        self.rows = []
        for obj in objects:
            windows = [(as_utc(a),as_utc(b)) for a,b in obj.visibility_periods]
            times = samples.union(t for pair in windows for t in pair)
            path = [(hours(t), *calculate_altaz(obj,t)) for t in sorted(times)]
            clear = [(hours(a),hours(b)) for a,b in windows]
            near = [(hours(a),hours(b)) for a,b in obj.moon_influence_periods]
            label = obj.name.replace('Mosaic: ', 'Group  ')
            suffix = '  (crop)' if obj.imaging['crop'] else ''
            label = shorten(label, width=45-len(suffix)) + suffix
            self.rows.append((label, path, clear, near,
                              scheduled.get(obj.name, []), obj.imaging['field']))

        self.pages = max(1, ceil(len(self.rows)/len(COLORS)))
        self.page = 0
        self.fig = fig = plt.figure(figsize=(14, 9), facecolor=BG)
        fig.suptitle(f"{settings.DEFAULT_LOCATION['name']}   /   {plan.evening}    ·    "
                     f"{settings.SCOPE_NAME}    ·    {balcony.mount.upper()}    ·    "
                     f"{balcony.native[0]:.2f}° × {balcony.native[1]:.2f}°",
                     x=.06, ha='left', color=WHITE, fontsize=15)
        fig.text(.06,.918, f"{settings.TWILIGHT_TYPE.title()} twilight    "
                 f"{self.times[0]} – {self.times[-1]}     /     {settings.TIMEZONE}     /     "
                 f"{balcony.mode.title()} opening + {balcony.margin:g}° clearance",
                 fontsize=10, color=MUTED)
        shape = (2,2) if quarters else (1,1)
        sky = fig.add_gridspec(*shape, left=.06, right=.48, top=.856, bottom=.492,
                               hspace=.51, wspace=.23)
        self.skies = [fig.add_subplot(sky[i]) for i in range(self.count)]
        self.alt = fig.add_axes([.55, .492, .42, .364])
        self.bars = fig.add_axes([.31, .105, .66, .251])
        fig.text(.06,.423, 'True azimuth and altitude (°)     /     Teal opening    ·    '
                 'Bright tracks and outlines show clear fields    ·    Dashed Moon',
                 fontsize=9, color=MUTED)
        fig.text(.06,.039, 'Faint bars show clear intervals    ·    Solid bars show scheduled '
                 'exposures    ·    Gold marks Moon proximity', color=MUTED, fontsize=10)
        self.strategy = strategy.value.replace('_',' ').title()
        self.indicator = fig.text(.92,.04,'',color=WHITE,ha='center')
        if self.pages > 1:
            self.buttons = []
            for x, label, step in [(.816,'Previous',-1),(.90,'Next',1)]:
                button = Button(fig.add_axes([x,.926,.073,.042]),label,
                                color=PANEL,hovercolor=OPEN)
                button.label.set_color(WHITE)
                button.on_clicked(lambda event, n=step: self.turn(n))
                self.buttons.append(button)
        self.turn(0)

    def turn(self, step):
        self.page = (self.page + step) % self.pages
        index = self.page * len(COLORS)
        rows = self.rows[index:index+len(COLORS)]
        self.indicator.set_text(f'Page {self.page+1} of {self.pages}')
        for ax in self.skies+[self.alt,self.bars]:
            ax.clear()
            ax.set_facecolor(PANEL)
            ax.tick_params(colors=MUTED, labelsize=8, length=0, pad=5)
            ax.grid(True, color='#7290ab', alpha=.22, lw=.7)
            for spine in ax.spines.values():
                spine.set_visible(False)
            if ax != self.bars:
                ax.set_ylim(0,90)
                ax.set_yticks(range(0,91,30 if self.count==4 else 15))
            if ax in (self.alt,self.bars):
                ax.set_xticks(self.ticks)
                ax.set_xticklabels(self.labels)
                ax.set_xlim(0,self.hours)
        for i,ax in enumerate(self.skies):
            _sky(ax, self.balcony, self.times[i]+' – '+self.times[i+1])
        self.alt.set_title('Altitude (°) by local hour', color=WHITE, fontsize=11, loc='left')
        self.bars.set_title(f'{self.strategy}    /    Local hour', color=WHITE,
                            fontsize=11, loc='left')
        self.bars.set_ylim(max(2,len(rows))-.5,-.5)
        self.bars.set_yticks(range(len(rows)))
        self.bars.set_yticklabels([r[0] for r in rows],fontsize=10)
        self._track(self.moon, color=MOON, lw=1.4, ls='--')
        for i,(_,path,clear,near,slots,field) in enumerate(rows):
            color = COLORS[i]
            self.bars.get_yticklabels()[i].set_color(color)
            self._track(path, color=color, alpha=.24, lw=1)
            for a,b in clear:
                segment = [p for p in path if a<=p[0]<=b]
                self._track(segment,color=color,lw=2)
            for periods, ink, height, opacity in [(clear,color,.67,.29),
                                                   (slots,color,.48,1), (near,MOON,.085,1)]:
                for a,b in periods:
                    self.bars.barh(i,b-a,left=a,color=ink,height=height,alpha=opacity)
            for j,ax in enumerate(self.skies):
                # Illustrate the actual panel envelope near mid-pass, on each sky.
                points = [p for p in self._part(path,j) if any(a<=p[0]<=b for a,b in clear)]
                if points:
                    _,alt,az = points[len(points)//2]
                    corners = self.balcony.corners(alt,az,field)
                    outline = [(0,h,a) for a,h in corners+corners[:1]]
                    _plot_path(ax,self.balcony.start,outline,color=color,lw=1)
        self.fig.canvas.draw_idle()

    def _part(self, path, i):
        if self.count == 1:
            return path
        return [p for p in path if self.hours*i/4-1e-8 <= p[0] <= self.hours*(i+1)/4+1e-8]

    def _track(self, path, **style):
        self.alt.plot([p[0] for p in path], [p[1] for p in path], **style)
        for j,ax in enumerate(self.skies):
            _plot_path(ax,self.balcony.start,self._part(path,j),**style)


def show_charts(plan, strategy, args):
    """Display the same targets, field geometry and schedule as the text report."""
    chart = NightChart(plan, strategy, args.quarters)
    # Matplotlib keeps only weak references to widget callbacks.
    chart.fig._night_chart = chart
    plt.show()
    return chart.fig
