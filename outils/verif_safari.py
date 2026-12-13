"""Vérifie dans WebKit (moteur de Safari) que les 6 vidéos de l'onglet Vidéos se lancent, sur ordinateur et sur téléphone."""
import sys, json, asyncio
from playwright.async_api import async_playwright
URL = sys.argv[1] if len(sys.argv) > 1 else "https://paolomtjn.github.io/redaction-ia/"
SORTIE = sys.argv[2] if len(sys.argv) > 2 else "."
SLUGS = ["chatgpt-eau-electricite", "getty-stability-droit-auteur", "ia-previent-police", "jouets-ia-enfants", "presidentielle-ia-electeurs", "samu-ia-google"]
JS = """async (slug) => {
  const v = [...document.querySelectorAll('video')].find(x => (x.getAttribute('src')||'').includes('/' + slug + '/') || (x.getAttribute('src')||'').includes('/' + slug + '.mp4'));
  if (!v) return {erreur: 'lecteur introuvable'};
  v.scrollIntoView({block: 'center'});
  const r = {src: v.currentSrc || v.src};
  let son = true;
  try { await v.play(); } catch (e) { son = false; v.muted = true; try { await v.play(); } catch (e2) { r.play = String(e2); } }
  r.avec_son = son;
  const t0 = Date.now();
  while (v.currentTime < 1.5 && !v.error && Date.now() - t0 < 25000) await new Promise(f => setTimeout(f, 200));
  Object.assign(r, {temps: +v.currentTime.toFixed(2), duree: +(v.duration||0).toFixed(1), largeur: v.videoWidth, hauteur: v.videoHeight,
    erreur: v.error ? ('code ' + v.error.code + ' ' + (v.error.message||'')) : null, readyState: v.readyState, en_lecture: !v.paused});
  return r;
}"""
async def main():
    bilan = {}
    async with async_playwright() as p:
        nav = await p.webkit.launch()
        for nom, ctx_args in (("ordinateur", {"viewport": {"width": 1440, "height": 900}}), ("telephone", p.devices["iPhone 14"])):
            ctx = await nav.new_context(**ctx_args)
            page = await ctx.new_page()
            types = {}
            page.on("response", lambda r: types.__setitem__(r.url.split("?")[0].split("/")[-2] + "/" + r.url.split("?")[0].split("/")[-1], (r.status, r.headers.get("content-type"))) if ".mp4" in r.url else None)
            await page.goto(URL + "?verif=" + nom + "#/videos", wait_until="networkidle")
            await page.wait_for_selector("video")
            res = {}
            for s in SLUGS:
                res[s] = await page.evaluate(JS, s)
                if s == SLUGS[-1]:
                    await page.wait_for_timeout(600)
                    await page.screenshot(path=f"{SORTIE}/{nom}-{s}.png")
                await page.evaluate("() => document.querySelectorAll('video').forEach(v => v.pause())")
            dl = await page.evaluate("() => [...document.querySelectorAll('a[download]')].filter(a => a.textContent.includes('Télécharger')).map(a => a.href)")
            bilan[nom] = {"videos": res, "reponses": types, "telecharger": dl}
            await ctx.close()
        await nav.close()
    ok = True
    for nom, b in bilan.items():
        print("==", nom)
        for s, r in b["videos"].items():
            bon = not r.get("erreur") and r.get("temps", 0) >= 1.5 and r.get("largeur", 0) > 0
            ok &= bon
            print(("  OK  " if bon else "  KO  ") + s, json.dumps(r, ensure_ascii=False))
        print("  réponses mp4 :", b["reponses"])
        print("  liens Télécharger vers la release :", sum("releases/download/videos-machinal" in x for x in b["telecharger"]), "/", len(b["telecharger"]))
    sys.exit(0 if ok else 1)
asyncio.run(main())
