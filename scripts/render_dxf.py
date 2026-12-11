#!/usr/bin/env python
"""Render a DXF modelspace to a black-and-white PNG / PDF preview.

Auto-fit mode (default):
    python render_dxf.py part.dxf part.png

Fixed paper mode (requires DXF units = millimetres):
    python render_dxf.py part.dxf part.pdf --paper A3 --scale 1
    python render_dxf.py part.dxf part.png --paper A4 --scale 0.5

--scale 1 means 1:1, --scale 0.5 means 1:2. The drawing is centred on the
paper inside --margin (default 10 mm). If the scaled drawing plus margins
does not fit the sheet, the script raises an error instead of silently
shrinking it. This sets paper and scale only; it does not draw a border or
title block.

--font PATH.ttf overrides the preview font for every text entity (the DXF
itself is not modified). No font file is bundled.
"""
import argparse
import math
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

import ezdxf  # noqa: E402
from ezdxf import bbox, disassemble  # noqa: E402
from ezdxf.addons.drawing import RenderContext, Frontend  # noqa: E402
from ezdxf.addons.drawing.matplotlib import MatplotlibBackend  # noqa: E402
from ezdxf.addons.drawing.config import (  # noqa: E402
    Configuration, BackgroundPolicy, ColorPolicy, TextPolicy,
)

from paper_sizes import PAPERS, paper_size


class EngineeringBackend(MatplotlibBackend):
    def draw_filled_paths(self, paths, properties):
        # TrueType glyph contours already carry their nonzero winding. The
        # generic nesting heuristic can reverse overlapping contours in Ø,
        # filling half its bowl. Preserve font winding; retain normal hole
        # detection for hatches/solids. This changes preview paths, not DXF.
        if any(e.dxftype() in ("TEXT", "MTEXT", "ATTRIB") for e, _ in self.entity_stack):
            from matplotlib.patches import PathPatch
            from ezdxf.addons.drawing.matplotlib import to_matplotlib_path
            # ISOCP's TrueType contours are hairlines intended for plotter
            # strokes. Give them the annotation pen width at physical scale.
            pen = any(p.font and p.font.family.casefold() == "isocp" for e,p in self.entity_stack)
            patch = PathPatch(to_matplotlib_path(paths, detect_holes=False),
                                        facecolor=properties.color,
                                        edgecolor=properties.color if pen else "none",
                                        linewidth=properties.lineweight*72/25.4 if pen else 0,
                                        fill=True, zorder=self._get_z())
            if getattr(self, "fixed_paper", False):
                # Sheet limits are fixed; add the glyph without recomputing its bounds.
                self.ax.add_artist(patch)
            else:
                self.ax.add_patch(patch)
        else:
            super().draw_filled_paths(paths, properties)


def _drawing_extents(msp):
    """Bounding box including rendered dimensions, leaders and text."""
    entities = list(disassemble.recursive_decompose(msp))
    return bbox.extents(entities)


def _make_context(doc, font_path):
    from ezdxf.fonts import fonts as ezfonts
    from typography import register_font, check_glyphs
    explicit = register_font(font_path) if font_path else None
    for entity in disassemble.recursive_decompose(doc.modelspace()):
        if entity.dxftype() not in ("TEXT", "MTEXT"):
            continue
        name = explicit or doc.styles.get(entity.dxf.style).dxf.font
        register_font(name)
        check_glyphs(entity.plain_text(), name)

    class _FontContext(RenderContext):
        def resolve_font(self, entity):
            name = explicit or doc.styles.get(entity.dxf.style).dxf.font
            return ezfonts.get_font_face(name, map_shx=False)

    return _FontContext(doc)


def render_many(dxf_path, out_paths, paper=None, scale=1.0, font=None, margin=10.0, dpi=200, doc=None, *, orientation="landscape"):
    """Render multiple formats from one parse, font context and figure."""
    out_paths = list(out_paths)
    if not out_paths:
        raise ValueError("at least one output is required")
    doc = doc if doc is not None else ezdxf.readfile(dxf_path)
    msp = doc.modelspace()
    ext = _drawing_extents(msp)
    if not ext.has_data:
        raise ValueError("drawing is empty: %s" % dxf_path)

    cfg = Configuration().with_changes(
        background_policy=BackgroundPolicy.WHITE,
        color_policy=ColorPolicy.BLACK,
        text_policy=TextPolicy.FILLING,
    )
    ctx = _make_context(doc, font)

    if paper is None:
        if orientation != "landscape":
            raise ValueError("orientation requires a fixed paper")
        fig = plt.figure()
        ax = fig.add_axes([0, 0, 1, 1])
        ax.set_axis_off()
        ax.set_xlim(ext.extmin.x, ext.extmax.x)
        ax.set_ylim(ext.extmin.y, ext.extmax.y)
        ax.set_aspect("equal")
        Frontend(ctx, EngineeringBackend(ax), config=cfg).draw_layout(msp, finalize=True)
        try:
            for out_path in out_paths:
                fig.savefig(out_path, dpi=dpi, facecolor="white")
        finally:
            plt.close(fig)
        return out_paths

    # ---- fixed paper mode ----
    pw, ph = paper_size(paper, orientation)
    if scale <= 0:
        raise ValueError("scale must be positive")
    if doc.header.get("$INSUNITS", 0) != 4:
        raise ValueError("fixed paper output requires DXF units = millimetres ($INSUNITS=4)")
    if 2 * margin >= min(pw, ph):
        raise ValueError("margin too large for the sheet")
    win_w = (pw - 2 * margin) / scale      # model-space window, mm
    win_h = (ph - 2 * margin) / scale
    dw, dh = ext.size.x, ext.size.y
    if dw > win_w + 1e-9 or dh > win_h + 1e-9:
        raise ValueError(
            "drawing %.1f x %.1f mm at scale %g does not fit %s "
            "(available %.1f x %.1f mm model space); reduce scale or use larger paper"
            % (dw, dh, scale, paper, win_w, win_h))

    cx = (ext.extmin.x + ext.extmax.x) / 2.0
    cy = (ext.extmin.y + ext.extmax.y) / 2.0
    fig = plt.figure(figsize=(pw / 25.4, ph / 25.4))
    ax = fig.add_axes([margin / pw, margin / ph,
                       (pw - 2 * margin) / pw, (ph - 2 * margin) / ph])
    ax.set_axis_off()
    ax.set_xlim(cx - win_w / 2.0, cx + win_w / 2.0)
    ax.set_ylim(cy - win_h / 2.0, cy + win_h / 2.0)
    ax.set_aspect("equal")
    # keep the exact paper figsize and limits: no autoscale, no figure resize
    backend = EngineeringBackend(ax, adjust_figure=False)
    backend.fixed_paper = True
    Frontend(ctx, backend, config=cfg).draw_layout(msp, finalize=False)
    try:
        for out_path in out_paths:
            fig.savefig(out_path, dpi=dpi, facecolor="white")
    finally:
        plt.close(fig)
    return out_paths


def render(dxf_path, out_path, paper=None, scale=1.0, font=None, margin=10.0, *, orientation="landscape"):
    render_many(dxf_path, [out_path], paper, scale, font, margin, orientation=orientation)
    print(out_path)
    return out_path


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dxf")
    ap.add_argument("out", help="output .png or .pdf")
    ap.add_argument("--paper", choices=sorted(PAPERS), default=None)
    ap.add_argument("--orientation", choices=("landscape", "portrait"), default="landscape")
    ap.add_argument("--scale", type=float, default=1.0)
    ap.add_argument("--font", default=None, help="TTF path overriding preview font")
    ap.add_argument("--margin", type=float, default=10.0, help="sheet margin in mm")
    args = ap.parse_args(argv)
    try:
        render(args.dxf, args.out, paper=args.paper, scale=args.scale,
               font=args.font, margin=args.margin, orientation=args.orientation)
    except ValueError as e:
        print("error:", e, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
