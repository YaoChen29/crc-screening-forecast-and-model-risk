from __future__ import annotations

import html
from pathlib import Path


def forecast_chart(rows: list[dict[str, object]], path: str | Path) -> None:
    series: dict[str, list[tuple[int, float]]] = {}
    for row in rows:
        if row["forecast_type"] == "raw":
            series.setdefault(str(row["scenario"]), []).append(
                (int(row["year"]), float(row["total_tests"]))
            )
    _line_chart(series, path, "Completed tests: raw scenarios", "completed tests")


def fan_chart(percentiles: list[dict[str, object]], path: str | Path) -> None:
    width, height, margin = 900, 520, 72
    years = [int(row["year"]) for row in percentiles]
    top = max(float(row["p90_total_tests"]) for row in percentiles) * 1.08
    x = lambda year: margin + (year - min(years)) / (max(years) - min(years)) * (width - 2 * margin)
    y = lambda value: height - margin - value / top * (height - 2 * margin)
    upper = " ".join(
        f"{x(int(r['year'])):.1f},{y(float(r['p90_total_tests'])):.1f}" for r in percentiles
    )
    lower = " ".join(
        f"{x(int(r['year'])):.1f},{y(float(r['p10_total_tests'])):.1f}"
        for r in reversed(percentiles)
    )
    median = " ".join(
        f"{x(int(r['year'])):.1f},{y(float(r['p50_total_tests'])):.1f}" for r in percentiles
    )
    svg = _header(width, height)
    svg += _axes(width, height, margin, years, top, "input-uncertainty simulation envelope")
    svg += f'<polygon points="{upper} {lower}" fill="#9ecae1" opacity="0.60"/>'
    svg += f'<polyline points="{median}" fill="none" stroke="#1f4d78" stroke-width="4"/>'
    svg += '<text x="690" y="54" font-size="15" fill="#1f4d78">P10–P90; P50 line</text></svg>'
    _save(path, svg)


def _line_chart(
    series: dict[str, list[tuple[int, float]]], path: str | Path, title: str, unit: str
) -> None:
    width, height, margin = 900, 520, 72
    years = sorted({year for points in series.values() for year, _ in points})
    top = max(value for points in series.values() for _, value in points) * 1.08
    x = lambda year: margin + (year - min(years)) / (max(years) - min(years)) * (width - 2 * margin)
    y = lambda value: height - margin - value / top * (height - 2 * margin)
    colors = {"downside": "#d95f02", "base": "#1f4d78", "upside": "#2ca25f"}
    svg = _header(width, height) + _axes(width, height, margin, years, top, title)
    for index, (name, points) in enumerate(series.items()):
        coords = " ".join(f"{x(year):.1f},{y(value):.1f}" for year, value in points)
        color = colors.get(name, "#555555")
        svg += f'<polyline points="{coords}" fill="none" stroke="{color}" stroke-width="4"/>'
        svg += f'<text x="720" y="{78 + 24 * index}" font-size="15" fill="{color}">{html.escape(name)}</text>'
    svg += f'<text x="18" y="28" font-size="13" fill="#555">Unit: {html.escape(unit)}</text></svg>'
    _save(path, svg)


def _header(width: int, height: int) -> str:
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}"><rect width="100%" height="100%" fill="white"/>'


def _axes(width: int, height: int, margin: int, years: list[int], top: float, title: str) -> str:
    svg = f'<text x="{margin}" y="38" font-size="24" font-weight="700" fill="#1f2937">{html.escape(title)}</text>'
    svg += f'<line x1="{margin}" y1="{height - margin}" x2="{width - margin}" y2="{height - margin}" stroke="#334155"/>'
    svg += (
        f'<line x1="{margin}" y1="{margin}" x2="{margin}" y2="{height - margin}" stroke="#334155"/>'
    )
    for i in range(5):
        value = top * i / 4
        y = height - margin - (height - 2 * margin) * i / 4
        svg += f'<line x1="{margin}" y1="{y:.1f}" x2="{width - margin}" y2="{y:.1f}" stroke="#e2e8f0"/>'
        svg += f'<text x="{margin - 10}" y="{y + 5:.1f}" text-anchor="end" font-size="13" fill="#475569">{value:,.0f}</text>'
    for year in years:
        x = margin + (year - min(years)) / (max(years) - min(years)) * (width - 2 * margin)
        svg += f'<text x="{x:.1f}" y="{height - margin + 26}" text-anchor="middle" font-size="14" fill="#475569">{year}</text>'
    return svg


def _save(path: str | Path, svg: str) -> None:
    output = Path(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(svg, encoding="utf-8")
