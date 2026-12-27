from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--enable-unsafe-swiftshader"])
    page = browser.new_page(viewport={"width": 1450, "height": 1180})
    page.on("pageerror", lambda e: print(e, flush=True))
    page.set_default_timeout(12000)
    page.goto("http://127.0.0.1:8069/?volume&example=Blank%20volume")
    page.get_by_role("button", name="Assembly", exact=True).click()
    panel = page.get_by_role("region", name="STEP inspection")
    upload = panel.get_by_label("STEP file", exact=True)
    upload.set_input_files(HERE / "STEP-taper.step")
    panel.get_by_label("Solid 1 material", exact=True).select_option(label="Copper")

    def change(label, value):
        control = panel.get_by_label(label, exact=True)
        control.fill(value)
        control.press("Enter")

    change("Target spacing", "800")
    change("Segments per circle", "8")
    panel.get_by_text("Local sizing and verification", exact=True).click()
    change("Maximum fit passes", "3")
    panel.get_by_label("STEP verification").select_option("strict")
    change("CAD error allowance", "1")
    with page.expect_download() as save:
        panel.get_by_role("button", name="Save STEP study").click()
    save.value.save_as(HERE / "STEP-taper.ofstep")
    upload.set_input_files(HERE / "STEP-taper.ofstep")
    panel.get_by_role("button", name="Generate tetrahedra", exact=True).click()
    panel.get_by_text("Global cell intersection checks passed", exact=True).wait_for(timeout=60000)
    print(panel.inner_text(), flush=True)
    save = panel.get_by_role("button", name="Download Gmsh mesh")
    save.evaluate('button => button.scrollIntoView({block:"end"})')
    page.mouse.move(1100, 580)
    page.wait_for_timeout(500)
    page.screenshot(path=HERE / "Studio-STEP-strict.png")
    with page.expect_download() as download:
        save.click()
    download.value.save_as(HERE / "STEP-taper.msh")
    page.set_viewport_size({"width": 390, "height": 844})
    save.evaluate('button => button.scrollIntoView({block:"end"})')
    page.wait_for_timeout(500)
    page.screenshot(path=HERE / "Studio-STEP-strict-mobile.png")
    browser.close()
