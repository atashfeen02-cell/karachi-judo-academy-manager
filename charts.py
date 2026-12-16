"""Charts drawn on a tkinter Canvas (no matplotlib needed)."""

import config
import core

C = config.COLORS
FONT = ("Segoe UI", 9)
FONT_BOLD = ("Segoe UI", 9, "bold")


def _frame(canvas, peak, left=48, right=14, top=14, bottom=26):
    canvas.delete("all")
    width = max(canvas.winfo_width(), 200)
    height = max(canvas.winfo_height(), 120)
    plot_w, plot_h = width - left - right, height - top - bottom
    for step in range(4):
        y = top + plot_h - plot_h * step / 3
        canvas.create_line(left, y, width - right, y, fill=C["line"])
        canvas.create_text(left - 6, y, anchor="e", font=FONT, fill=C["muted"],
                           text=core.compact_money(peak * step / 3))
    return width, height, left, top, plot_w, plot_h


def empty(canvas, text):
    canvas.delete("all")
    canvas.create_text(max(canvas.winfo_width(), 200) / 2,
                       max(canvas.winfo_height(), 120) / 2, text=text,
                       fill=C["muted"], font=FONT_BOLD, justify="center")


def stacked_bars(canvas, labels, paid, pending):
    """Bars per month: collected (green) and unpaid part (gold)."""
    if not labels:
        return empty(canvas, "No bills yet")
    peak = max(p + q for p, q in zip(paid, pending)) * 1.15 or 1
    _w, _h, left, top, plot_w, plot_h = _frame(canvas, peak)
    slot = plot_w / len(labels)
    bar = min(slot * 0.55, 58)
    base = top + plot_h
    for i, label in enumerate(labels):
        cx = left + slot * (i + 0.5)
        y_paid = base - plot_h * paid[i] / peak
        y_top = y_paid - plot_h * pending[i] / peak
        canvas.create_rectangle(cx - bar / 2, y_paid, cx + bar / 2, base,
                                fill=C["accent"], outline="")
        if pending[i]:
            canvas.create_rectangle(cx - bar / 2, y_top, cx + bar / 2, y_paid,
                                    fill=C["gold"], outline="")
        canvas.create_text(cx, y_top - 9, font=FONT_BOLD, fill=C["text"],
                           text=core.compact_money(paid[i] + pending[i]))
        canvas.create_text(cx, base + 13, text=label, font=FONT, fill=C["muted"])


def line_chart(canvas, labels, values, forecast=None):
    """Line chart with an optional dashed forecast point."""
    if not values:
        return empty(canvas, "No bills for this athlete yet")
    all_values = values + ([forecast] if forecast is not None else [])
    all_labels = labels + (["Next"] if forecast is not None else [])
    peak = max(all_values) * 1.2 or 1
    _w, _h, left, top, plot_w, plot_h = _frame(canvas, peak)
    slot = plot_w / len(all_values)
    pts = [(left + slot * (i + 0.5), top + plot_h - plot_h * v / peak)
           for i, v in enumerate(all_values)]
    n = len(values)
    for i in range(n - 1):
        canvas.create_line(*pts[i], *pts[i + 1], fill=C["accent"], width=3)
    if forecast is not None:
        canvas.create_line(*pts[n - 1], *pts[n], fill=C["gold"], width=3,
                           dash=(5, 3))
    for i, (x, y) in enumerate(pts):
        colour = C["gold"] if i >= n else C["accent"]
        canvas.create_oval(x - 5, y - 5, x + 5, y + 5, fill="white",
                           outline=colour, width=3)
        canvas.create_text(x, y - 15, font=FONT_BOLD, fill=C["text"],
                           text=core.compact_money(all_values[i]))
        canvas.create_text(x, top + plot_h + 13, text=all_labels[i], font=FONT,
                           fill=C["muted"])


def donut(canvas, parts, centre_text, sub_text):
    """Donut chart. parts = [(label, value, colour)]."""
    canvas.delete("all")
    width = max(canvas.winfo_width(), 160)
    height = max(canvas.winfo_height(), 120)
    total = sum(v for _, v, _ in parts)
    size = min(width * 0.5, height - 20)
    cx, cy = width * 0.30, height / 2
    box = (cx - size / 2, cy - size / 2, cx + size / 2, cy + size / 2)
    if total <= 0:
        canvas.create_oval(*box, outline=C["line"], width=18)
    else:
        start = 90
        for _label, value, colour in parts:
            extent = -359.99 * value / total
            if value:
                canvas.create_arc(*box, start=start, extent=extent,
                                  style="arc", outline=colour, width=18)
            start += extent
    canvas.create_text(cx, cy - 8, text=centre_text, font=("Segoe UI", 15, "bold"),
                       fill=C["text"])
    canvas.create_text(cx, cy + 14, text=sub_text, font=FONT, fill=C["muted"])
    y = cy - 22 * len(parts) / 2 + 8
    for label, value, colour in parts:
        canvas.create_rectangle(width * 0.60, y - 5, width * 0.60 + 10, y + 5,
                                fill=colour, outline="")
        canvas.create_text(width * 0.60 + 16, y, anchor="w", font=FONT,
                           fill=C["text"], text=f"{label}\n{core.money(value)}")
        y += 36
