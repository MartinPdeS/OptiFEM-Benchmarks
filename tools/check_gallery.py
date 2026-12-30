"""Check actual field, error and mesh pixels with optional Playwright Chromium."""

import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

url = sys.argv[1] if len(sys.argv) > 1 else Path("build/report/index.html").resolve().as_uri()
with sync_playwright() as runtime:
    browser = runtime.chromium.launch()
    page = browser.new_page(viewport={"width": 1330, "height": 920})
    errors = []
    page.on("pageerror", lambda exception: errors.append(str(exception)))
    page.goto(url + "#A12")
    chart = page.locator("#A12 figure canvas")
    chart.wait_for()
    page.wait_for_function("document.querySelector('#A12 figure canvas').width===600")
    # The seven measured grid levels should survive metric changes.
    for metric in ("Error (%)", "Time (ms)", "Memory (MiB)"):
        page.locator("#A12 .metric").select_option(metric)
        points = page.locator("#A12 .chart circle")
        if metric == "Memory (MiB)" and not points.count():
            assert "No measurements available" in page.locator("#A12 .chart").inner_text()
            continue
        assert points.count() == 7
        assert "Level 32" in points.last.locator("title").text_content()
    page.locator("#A12 .metric").select_option("Error (%)")
    # Remove one observation from a copy. The plot must leave the missing interval open.
    positions, segments = page.evaluate("""() => {
        const rows = structuredClone(studies.A12.rows);
        rows.splice(1, 1);
        rows[2] = {level: rows[2].level, failure: "missing"};
        const container = document.createElement("div");
        container.innerHTML = plot({rows}, "Error (%)", false);
        return [Array.from(container.querySelectorAll("circle"), c => +c.getAttribute("cx")),
                container.querySelectorAll("line").length];
    }""")
    assert len(positions) == 5 and segments == 3
    assert positions[1] - positions[0] == 2 * (positions[-1] - positions[-2])
    images = set()
    for mode in ("Field", "Error", "Mesh"):
        page.locator("#A12 .view").select_option(mode)
        caption = page.locator("#A12 figure figcaption").last.inner_text()
        assert ("triangles" if mode == "Mesh" else "m/s") in caption, caption
        images.add(chart.evaluate("node=>node.toDataURL()"))
    assert len(images) == 3 and not errors, errors
    page.locator("#validation summary").click()
    page.get_by_label("Find a study").fill("A12")
    assert page.locator("#validation tbody tr:visible").count() == 1
    assert "✅ Pass" in page.locator("#check-A12").inner_text()
    page.locator("#A12 summary").click()
    page.locator("#check-A12 a").click()
    page.locator("#A12[open]").wait_for()
    page.get_by_label("Find a study").fill("")
    page.locator("#A12 .view").select_option("Error")
    page.locator("#A12").screenshot(path="build/duct-preview.png")
    page.set_viewport_size({"width": 390, "height": 844})
    assert page.evaluate("document.body.scrollWidth <= innerWidth")
