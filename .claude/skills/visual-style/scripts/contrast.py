#!/usr/bin/env python3
"""Коэффициент контраста WCAG для пар «цвет текста — цвет фона».

Использование:
    python3 contrast.py "#1A1A1A" "#FFFFFF" "#8A8A8A" "#F5F5F5"
Цвета идут парами: текст, фон, текст, фон, ... Формат: #RGB или #RRGGBB.
"""
import sys


def parse(hex_color):
    h = hex_color.strip().lstrip("#")
    if len(h) == 3:
        h = "".join(ch * 2 for ch in h)
    if len(h) != 6:
        raise ValueError(f"не похоже на цвет: {hex_color}")
    return [int(h[i:i + 2], 16) for i in (0, 2, 4)]


def luminance(rgb):
    def channel(v):
        c = v / 255
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = (channel(v) for v in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def ratio(fg, bg):
    l1, l2 = sorted((luminance(parse(fg)), luminance(parse(bg))), reverse=True)
    return (l1 + 0.05) / (l2 + 0.05)


def level(r):
    if r >= 7:
        return "AAA — любой текст"
    if r >= 4.5:
        return "AA — обычный текст"
    if r >= 3:
        return "AA только для крупного текста (от 24px или от ~18,7px жирного)"
    return "не проходит"


def main(args):
    if not args or len(args) % 2:
        print(__doc__.strip())
        return 1
    for fg, bg in zip(args[::2], args[1::2]):
        r = ratio(fg, bg)
        print(f"{fg} на {bg}: {r:.2f}:1 — {level(r)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
