"""Network symbols and geometry adapted from uhyogo-epa/GFM-deceleration.
Source: docs/figures/system.py at 82574a32e6e738a5dc28f16e6c62e881476e0b37.
"""
import numpy as np
from matplotlib.patches import Circle, Rectangle, Polygon, FancyArrowPatch

INK = '#151515'
WIRE_WIDTH = .85
BUSBAR_WIDTH = 1.85
SYMBOL_WIDTH = .80


def polyline(ax, points, **kw):
    xy = np.array(points); ax.plot(xy[:,0], xy[:,1], solid_capstyle='butt', **kw)


def ground(ax, x, y):
    for k, w in enumerate([.32,.22,.11]):
        polyline(ax, [(x-w,y-.12*k),(x+w,y-.12*k)], color=INK, lw=SYMBOL_WIDTH)


def text(ax, x, y, label, size=7.5, **kw):
    return ax.text(x, y, label, fontsize=size, ha=kw.pop('ha', 'center'),
                   va=kw.pop('va', 'center'), color=INK, **kw)


def wire(ax, points, arrow=False, **kw):
    if arrow:
        if len(points) > 2:
            polyline(ax, points[:-1], color=INK, lw=WIRE_WIDTH, **kw)
        ax.add_patch(FancyArrowPatch(points[-2], points[-1], arrowstyle='-|>',
                                    mutation_scale=6, color=INK, lw=WIRE_WIDTH,
                                    shrinkA=0, shrinkB=0, zorder=6, **kw))
    else:
        polyline(ax, points, color=INK, lw=WIRE_WIDTH, **kw)


def converter(ax, x, y, w=1.6, h=1.3):
    """DC/AC converter icon. It does not introduce a modeled DC subsystem."""
    ax.add_patch(Rectangle((x-w/2, y-h/2), w, h, fc='white', ec=INK, lw=SYMBOL_WIDTH, zorder=5))
    wire(ax, [(x-w/2, y-h/2), (x+w/2, y+h/2)], zorder=6)
    # DC: solid line over a dashed line, in the upper-left triangle.
    wire(ax, [(x-.57,y+.34),(x-.13,y+.34)], zorder=6)
    for a,b in [(-.57,-.40),(-.30,-.13)]:
        wire(ax, [(x+a,y+.19),(x+b,y+.19)], zorder=6)
    xx=np.linspace(0,.5,40)
    ax.plot(x+.12+xx, y-.27+.12*np.sin(2*np.pi*xx/.5), color=INK, lw=SYMBOL_WIDTH, zorder=6)


# Fixed eight-bus layout. Lines from above and below Bus 5 are offset so none
# appears to pass through it; Bus 5 is long enough to carry the load and capacitor.
TOPOLOGY={1:(1,4),2:(4,6),3:(5,6),4:(3,5),5:(2,3),6:(2,5),7:(4,5),8:(2,8),9:(2,7),10:(7,8),11:(5,8)}
BARS={1:((5,11.7),(5,14.7)),4:((11,11.7),(11,14.7)),6:((17.5,15),(20.6,15)),
      7:((3.8,5.9),(3.8,9.6)),8:((8,9.5),(12.4,9.5)),2:((8,5.4),(12.4,5.4)),
      5:((16.6,9.5),(22.3,9.5)),3:((16.6,5.4),(21,5.4))}
PATHS={1:[(5,13),(11,13)],2:[(11,13.9),(18,13.9),(18,15)],3:[(19.0,9.5),(19.0,15)],
       4:[(19.6,5.4),(19.6,9.5)],5:[(12,5.4),(12,4.2),(17.2,4.2),(17.2,5.4)],
       6:[(11.6,5.4),(11.6,6.7),(17.8,6.7),(17.8,9.5)],7:[(11,12.2),(18.3,12.2),(18.3,9.5)],
       8:[(10.4,5.4),(10.4,9.5)],9:[(8.8,5.4),(8.8,7),(3.8,7)],
       10:[(3.8,8.3),(8.5,8.3),(8.5,9.5)],11:[(17.2,9.5),(17.2,8.35),(11.6,8.35),(11.6,9.5)]}
def network(ax, cfg, opened, show_fault, *, show_bus_labels=True):
    drawn = {j: tuple(b) for j, b in enumerate(cfg['network']['branches'], 1)}
    assert drawn == TOPOLOGY, 'Update the fixed eight-bus layout for changed topology'
    ax.set(xlim=NET_XLIM, ylim=NET_YLIM, aspect='equal'); ax.axis('off')
    for j, path in PATHS.items():
        if j not in opened:
            wire(ax, path)
            continue
        if j != 7:
            raise ValueError(f"No drawing geometry for open line L{j}")
        # L7 retains its original conductor route and opens at this switch.
        left, right = (14.05, 12.2), (15.02, 12.2)
        wire(ax, [path[0], left])
        wire(ax, [right, *path[1:]])
        wire(ax, [left, (14.92, 12.54)])
        for x, y in (left, right):
            ax.add_patch(Circle((x,y),.075,fc="white",ec=INK,lw=SYMBOL_WIDTH,zorder=7))
    for a,b in BARS.values():
        polyline(ax,[a,b],color=INK,lw=BUSBAR_WIDTH,zorder=3)
    for bus,x,y,port in [(1,2.7,13,(5,13)),(7,1.5,7.7,(3.8,7.7)),
                         (2,9.7,2.5,(9.7,5.4)),(3,19.4,2.5,(19.4,5.4))]:
        end=(x+.8,y) if bus in [1,7] else (x,y+.65)
        wire(ax,[end,port]); converter(ax,x,y)
        # Numbered by bus, as in the result plots; the lower two are labeled
        # beside the icon so the network needs no extra row below them.
        if bus in [1,7]:text(ax,x,y-1.12,f'GFM {bus}',6.9)
        elif bus==2:text(ax,x-1.05,y,f'GFM {bus}',6.9,ha='right')
        else:text(ax,x+1.05,y,f'GFM {bus}',6.9,ha='left')
    for x in [17.8,18.4,19,19.6,20.2]:
        wire(ax,[(x,15),(x+.32,15.55)])
    if show_bus_labels:
        # Each label sits at a bar end or centered above it, away from line labels.
        labels={1:(5,15.6,'center'),4:(11,15.6,'center'),6:(21.0,15,'left'),
                7:(3.8,10.08,'center'),8:(10.2,10.3,'center'),2:(7.75,5.4,'right'),
                3:(21.4,5.4,'left'),5:(22.3,10.3,'right')}
        for b,(x,y,ha) in labels.items():
            label='Bus 6\n(Infinite bus)' if b==6 else f'Bus {b}'
            text(ax,x,y,label,7.5,ha=ha,linespacing=1.0,bbox=dict(fc='white',ec='none',pad=.2),zorder=8)
    # Shunt capacitor (unlabeled; named in the caption) inside, load at the bar end.
    wire(ax,[(20.7,9.5),(20.7,8.45)])
    for y in [8.45,8.2]:wire(ax,[(20.28,y),(21.12,y)])
    wire(ax,[(20.7,8.2),(20.7,7.6)]);ground(ax,20.7,7.6)
    wire(ax,[(21.9,9.5),(21.9,7.9)])
    text(ax,22.25,8.45,'Load',6.9,ha='left')
    if show_fault:
        # The lightning mark identifies the Bus 4 fault location on L7.
        bolt=[(12.1,10.9),(11.65,11.55),(12.0,11.5),(11.35,12.2),(11.55,11.65),(11.2,11.7)]
        ax.add_patch(Polygon(bolt,closed=True,fc=INK,ec=INK,lw=.4,zorder=9))

NET_XLIM, NET_YLIM = (.1, 26.5), (0.85, 16.1)
