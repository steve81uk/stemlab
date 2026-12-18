"""Immediate-mode ink, painted on a 1280 x 720 stage in Blender's Pycairo."""
from contextlib import contextmanager
from math import pi
import cairo
from app.art import rgb

INK = '101421'
BONE = 'ffecca'


class Ink:
    def __init__(self, w, h):
        self.surface = cairo.ImageSurface(cairo.FORMAT_RGB24, w, h)
        self.c = cairo.Context(self.surface)
        self.c.scale(h/720, h/720)
        self.c.translate((w*720/h-1280)/2,0)
        self.bounds = {}
        self.c.set_line_join(cairo.LINE_JOIN_ROUND)
        self.c.set_line_cap(cairo.LINE_CAP_ROUND)

    @contextmanager
    def at(self, x=0, y=0, angle=0, scale=1, sy=None):
        self.c.save()
        self.c.translate(x, y)
        self.c.rotate(angle)
        self.c.scale(scale, scale if sy is None else sy)
        yield
        self.c.restore()

    @contextmanager
    def measure(self, label):
        """Record silhouette bounds in output pixels before flattening the cel."""
        import numpy as np
        self.c.push_group()
        yield
        surf=self.c.get_group_target()
        surf.flush()
        alpha=np.frombuffer(surf.get_data(),dtype=np.uint8).reshape(surf.get_height(),-1)[:,3::4]
        rows=np.flatnonzero(alpha.max(axis=1))
        cols=np.flatnonzero(alpha.max(axis=0))
        if len(rows):
            self.bounds[label]=[int(cols[0]), int(rows[0]), int(cols[-1]), int(rows[-1])]
        self.c.pop_group_to_source()
        self.c.paint()

    def color(self, color, a=1):
        if isinstance(color, str):
            self.c.set_source_rgba(*rgb(color), a)
        else:
            self.c.set_source(color)

    def grad(self, colors, height, y=0):
        g = cairo.LinearGradient(0, y, 0, y+height)
        for i, col in enumerate(colors):
            g.add_color_stop_rgb(i/(len(colors)-1), *rgb(col))
        return g

    def fill(self, color, a=1, edge=0):
        self.color(color, a)
        if edge:
            self.c.fill_preserve()
            self.c.set_line_width(edge)
            self.color(INK)
            self.c.stroke()
        else:
            self.c.fill()

    def box(self, col, x,y,w,h, a=1, edge=0):
        self.c.rectangle(x,y,w,h)
        self.fill(col,a,edge)

    def oval(self, col, x,y,w,h, a=1, edge=0):
        with self.at(x,y,0,w,h):
            self.c.arc(0,0,1,0,2*pi)
        self.fill(col,a,edge)

    def path(self, points):
        self.c.move_to(*points[:2])
        for i in range(2,len(points),2):
            self.c.line_to(*points[i:i+2])

    def poly(self, col, *points, a=1, edge=0):
        self.path(points)
        self.c.close_path()
        self.fill(col,a,edge)

    def line(self, col, width, *points, a=1):
        self.path(points)
        self.color(col,a)
        self.c.set_line_width(width)
        self.c.stroke()

    def text(self, txt, col, x,y,size):
        self.c.select_font_face('DejaVu Sans',0,1)
        self.c.set_font_size(size)
        self.c.move_to(x,y)
        self.color(col)
        self.c.show_text(txt)
