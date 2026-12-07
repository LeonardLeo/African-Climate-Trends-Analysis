from pathlib import Path
import json,base64
from io import BytesIO
from PIL import Image
from playwright.sync_api import sync_playwright,expect
root=Path("results").resolve()
p=json.loads((root/"atlas_metrics.json").read_text())
def emit(name,data):
    s=base64.b64encode(data).decode()
    for i in range(0,len(s),6000):print(f"ATLAS_SHOT_{name}_{i//6000} "+s[i:i+6000],flush=True)
with sync_playwright() as pw:
    b=pw.chromium.launch()
    for name,w,h in [("desktop",1366,900),("mobile",390,844)]:
        page=b.new_page(viewport={"width":w,"height":h})
        errors=[]
        page.on("pageerror",lambda e:errors.append(str(e)))
        page.route("http**/*",lambda r:r.abort())
        page.goto((root/"atlas.html").as_uri())
        for threshold,c in [("80","Tunisia"),("95","Cameroon")]:
            page.locator(f'[data-threshold="{threshold}"]').click()
            page.locator("#country").select_option(c)
            expect(page.locator("#eligible")).to_have_text(str(p["thresholds"][threshold][c]["eligible_years"]))
            expect(page.locator("#annual rect")).to_have_count(len(p["countries"])*len(p["years"]))
            expect(page.locator("#calendar rect")).to_have_count(12*len(p["years"]))
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth+1")
            assert not errors,errors
            shot=page.screenshot(full_page=True,type="jpeg",quality=85)
            (root/f"{name}_{threshold}.jpg").write_bytes(shot)
            emit(f"{name}_{threshold}",shot)
        page.locator("#month-detail summary").click()
        page.locator("#detail-year").select_option(str(p["years"][-1]))
        expect(page.locator("#detail-rows tr")).to_have_count(12)
        expect(page.locator("#detail-rows tr").first.locator("td").first).to_have_text("Jan")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth+1")
        assert not errors,errors
        page.close()
    b.close()
for n in ("atlas-annual","atlas-coverage","atlas-sensitivity"):
    with Image.open(root/f"{n}.png") as im:
        im.thumbnail((1500,1100));out=BytesIO();im.convert("RGB").save(out,format="JPEG",quality=88);emit(n,out.getvalue())
print("ATLAS_BROWSER_PASS")
