"""Front end check of the Insights pages and Mile Zero tools. Usage: python testinsights.py http://127.0.0.1:8790/index.html (serve the docs folder first)."""
import asyncio,sys
from playwright.async_api import async_playwright
URL=sys.argv[1]
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); pg=await (await b.new_context(viewport={"width":1250,"height":900},accept_downloads=True)).new_page()
        errs=[]; pg.on("pageerror",lambda e:errs.append(str(e))); pg.on("console",lambda m: errs.append("C:"+m.text) if m.type=="error" else None)
        await pg.goto(URL); await pg.evaluate("localStorage.clear();localStorage.setItem('prism.modechoice','offline')"); await pg.reload()
        await pg.click("#demologins button >> nth=0"); await pg.wait_for_selector(".chooser"); await pg.click("#chr"); await pg.wait_for_timeout(500)
        try: await pg.click("#ixok")
        except: pass
        for i,pgid in enumerate(["survival","explain","calib","traj","volcano","flow","forest"]):
            await pg.evaluate(f"go('{pgid}')"); await pg.wait_for_timeout(1500)
            n=await pg.locator("#main svg").count(); h=(await pg.inner_text("#main h1")); 
            txt=await pg.inner_text("#main")
            print(pgid,"svg",n,"|",h,"| NaN" if "NaN" in txt or "undefined" in txt else "| clean")
            await pg.screenshot(path=f"/tmp/X_{pgid}.png",full_page=False)
        # export buttons
        async with pg.expect_download() as d: await pg.click("#main .xcsv >> nth=0")
        print("csv",(await d.value).suggested_filename)
        async with pg.expect_download() as d: await pg.click("#main .xpng >> nth=0")
        print("png",(await d.value).suggested_filename)
        await pg.evaluate("PRISM_MZ.setPortal('m')"); await pg.wait_for_timeout(800)
        try: await pg.click("#ixok")
        except: pass
        for rail in ["Today","Tests due","Suppression","Access approvals"]:
            await pg.click("#mzrail >> text="+rail) if await pg.locator("#mzrail").count() else await pg.click("#mz >> text="+rail+" >> nth=0")
            await pg.wait_for_timeout(900); t=await pg.inner_text("#mzmain") if await pg.locator("#mzmain").count() else await pg.inner_text("#mz")
            print(rail,len(t),"| bad" if ("NaN" in t or "undefined" in t) else "| clean")
            await pg.screenshot(path="/tmp/M_"+rail.replace(" ","")+".png")
        await pg.click("#mz >> text=Patients >> nth=0"); await pg.wait_for_timeout(600)
        await pg.click(".mopen >> nth=0"); await pg.wait_for_timeout(1200); t=await pg.inner_text("#mzmain"); print("patient trends","Trends" in t, "bad" if "NaN" in t else "clean"); await pg.screenshot(path="/tmp/M_patient.png",full_page=True)
        print("ERR",errs[:6]); await b.close()
asyncio.run(main())
