// Browser-Test für simulator.html (Chromium über Playwright).
//
//   node tests/web/e2e.js <pyodide-ordner> <modus> [reax-datei]
//
// <pyodide-ordner>: lokale Kopie von pyodide 0.29.5 (pyodide.js, pyodide.asm.js,
//                   pyodide.asm.wasm, pyodide-lock.json, python_stdlib.zip)
// <modus>: "live"  -> GitHub-Anfragen werden mit den Dateien dieses Repos beantwortet
//          "offline" -> GitHub-Anfragen schlagen fehl (eingebaute Version muss greifen)
// Wird von tests/test_web_simulator.py gestartet. Gibt am Ende "OK" aus.
"use strict";
const { chromium } = require("playwright");
const fs = require("fs");
const path = require("path");
const { execSync } = require("child_process");

const ROOT = path.resolve(__dirname, "..", "..");
const [PYO, MODUS, REAX] = process.argv.slice(2);
const SEITE = "http://sim.test/simulator.html";

function pruefe(bed, text) { if (!bed) { throw new Error("FEHLER: " + text); } console.log("ok  " + text); }

function repoBaum() {
  const liste = execSync("git ls-files lcdlib tools/fake_machine.py", { cwd: ROOT }).toString().trim().split("\n");
  // auch noch nicht eingecheckte Dateien (beim Entwickeln)
  return liste.filter(p => fs.existsSync(path.join(ROOT, p))).map(p => ({ path: p, type: "blob" }));
}

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1400, height: 1000 } });
  let githubAnfragen = 0;
  await page.route("https://cdn.jsdelivr.net/npm/pyodide@0.29.5/**", r => {
    const f = path.join(PYO, new URL(r.request().url()).pathname.split("/").pop());
    const typ = f.endsWith(".wasm") ? "application/wasm" : f.endsWith(".js") ? "text/javascript"
      : f.endsWith(".json") ? "application/json" : "application/zip";
    r.fulfill({ status: 200, body: fs.readFileSync(f), contentType: typ, headers: { "access-control-allow-origin": "*" } });
  });
  await page.route("http://sim.test/**", r => r.fulfill({
    status: 200, contentType: "text/html; charset=utf-8", body: fs.readFileSync(path.join(ROOT, "simulator.html")) }));
  await page.route("https://api.github.com/**", r => {
    githubAnfragen++;
    if (MODUS !== "live") return r.fulfill({ status: 503, body: "aus" });
    r.fulfill({ status: 200, contentType: "application/json", headers: { "access-control-allow-origin": "*" },
      body: JSON.stringify({ sha: "abcdef1234567", tree: repoBaum() }) });
  });
  await page.route("https://raw.githubusercontent.com/**", r => {
    githubAnfragen++;
    if (MODUS !== "live") return r.abort();
    const p = decodeURIComponent(new URL(r.request().url()).pathname).split("/").slice(4).join("/");
    let text = fs.readFileSync(path.join(ROOT, p), "utf-8");
    if (p === "lcdlib/__init__.py") text += "\nLIVE_GELADEN = True\n";   // Erkennungszeichen
    r.fulfill({ status: 200, contentType: "text/plain", headers: { "access-control-allow-origin": "*" }, body: text });
  });
  const fehler = [];
  page.on("pageerror", e => fehler.push(String(e)));
  page.on("dialog", d => d.accept());

  await page.goto(SEITE);
  await page.waitForFunction(() => !document.getElementById("start").disabled, null, { timeout: 120000 });
  const st = await page.textContent("#status");
  pruefe(githubAnfragen > 0, "Seite fragt GitHub nach der neuesten Bibliothek");
  if (MODUS === "live") pruefe(st.includes("GitHub (abcdef1)"), "Bibliothek von GitHub geladen: " + st);
  else pruefe(st.includes("eingebaute Version"), "ohne GitHub eingebaute Version: " + st);

  const konsole = () => page.textContent("#konsole");
  const lcdZeile = (r) => page.evaluate(r => {
    const z = SIM.zustand && Object.values(SIM.zustand.lcd)[0];
    return z ? String.fromCharCode(...z.zeilen[r]) : "";
  }, r);
  async function codeSetzen(text) {
    await page.evaluate(t => { const c = document.getElementById("code"); c.value = t; c.dispatchEvent(new Event("input")); }, text);
  }
  async function laufenBis(text) {
    await page.click("#start");
    await page.waitForFunction(t => document.getElementById("status").textContent.includes(t), text, { timeout: 60000 });
  }

  // 1) Hallo LCD
  await page.selectOption("#vorlage", "standard");
  await page.selectOption("#beispiel", "Hallo LCD");
  await laufenBis("Programm beendet");
  pruefe((await lcdZeile(1)).includes("Hallo Welt!"), "LCD zeigt „Hallo Welt!“");
  if (MODUS === "live") {
    await codeSetzen("import lcdlib\nprint('live', getattr(lcdlib, 'LIVE_GELADEN', False))\n");
    await laufenBis("Programm beendet");
    pruefe((await konsole()).includes("live True"), "Programm benutzt die GitHub-Bibliothek");
  }

  // 2) Fehler mit Erklärung
  await page.selectOption("#beispiel", "Fehler (mit Erklärung)");
  await laufenBis("Fehler");
  const k = await konsole();
  pruefe(k.includes("print_centre") && k.includes("print_center"), "Fehler wird erklärt (Tippfehler-Vorschlag)");

  // 3) Taster + LED mit Tastatur, Stop-Knopf
  await page.selectOption("#beispiel", "Taster + LED");
  await page.click("#start");
  await page.waitForFunction(() => document.getElementById("status").textContent.includes("läuft"));
  await page.waitForTimeout(500);
  await page.focus("#start");
  await page.keyboard.down("Enter");     // Enter = Taster OK (GPIO 27)
  await page.waitForTimeout(300);
  pruefe(await page.evaluate(() => SIM.zustand.pins["2"] === 1), "Taster gedrückt -> LED (GPIO 2) an");
  const ledFarbe = await page.$eval("[data-led]", el => el.style.background);
  pruefe(ledFarbe !== "" && !ledFarbe.includes("58, 58, 58"), "LED leuchtet auf der Seite");
  await page.keyboard.up("Enter");
  await page.waitForTimeout(300);
  pruefe(await page.evaluate(() => SIM.zustand.pins["2"] === 0), "losgelassen -> LED aus");
  pruefe((await lcdZeile(2)).includes("Gedrueckt: 1"), "LCD zählt den Tastendruck");
  // Knopf mit der Maus
  const okKnopf = (await page.$$("[data-taster]"))[4];
  await okKnopf.scrollIntoViewIfNeeded();
  const box = await okKnopf.boundingBox();
  await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2);
  await page.mouse.down(); await page.waitForTimeout(250); await page.mouse.up(); await page.waitForTimeout(300);
  pruefe((await lcdZeile(2)).includes("Gedrueckt: 2"), "Klick auf den Taster-Knopf zählt auch");
  const t0 = Date.now();
  await page.click("#stopp");
  await page.waitForFunction(() => document.getElementById("status").textContent.includes("Gestoppt"), null, { timeout: 5000 });
  pruefe(Date.now() - t0 < 3000, "Stop beendet die Endlosschleife sofort");

  // 4) Falsch verkabelt: LCD an anderen Pins als im Code
  await page.selectOption("#beispiel", "Hallo LCD");
  await page.evaluate(() => { aufbau.bauteile.find(b => b.art === "lcd").sda = 18; geaendert(); });
  pruefe((await page.textContent("#hinweise")).includes("mehrfach") === false, "kein Doppel-Pin-Hinweis bei freiem Pin");
  await laufenBis("Fehler");
  pruefe((await konsole()).match(/I.?2.?C|Adresse|angeschlossen|OSError/), "falsche Verkabelung gibt einen Fehler");
  await page.selectOption("#vorlage", "standard");

  // 5) Reax-Test des Nutzers (optional)
  if (REAX) {
    await page.selectOption("#vorlage", "reax");
    await codeSetzen(fs.readFileSync(REAX, "utf-8"));
    await page.click("#start");
    await page.waitForTimeout(1500);
    const bild = [0, 1, 2, 3]; const zeilen = [];
    for (const r of bild) zeilen.push(await lcdZeile(r));
    console.log("LCD:\n" + zeilen.join("\n"));
    pruefe(zeilen.join("").trim().length > 0, "Reax-Programm zeigt etwas auf dem LCD");
    // durch die Menüs: Menü -> OK, "...jetzt!" -> Reaktionstaster (→ = GPIO 14)
    const gesehen = new Set(); let ergebnis = ""; let ledGesehen = false;
    const ende = Date.now() + 120000;
    await page.focus("#start");
    while (Date.now() < ende && !ergebnis) {
      const bild = (await Promise.all([0, 1, 2, 3].map(lcdZeile))).join("|");
      gesehen.add(bild);
      if (await page.evaluate(() => SIM.zustand && SIM.zustand.pins["2"] === 1)) ledGesehen = true;
      if (/\d+ ?ms/.test(bild)) { ergebnis = bild; break; }
      if (bild.includes("jetzt")) {
        await page.waitForTimeout(150);
        await page.keyboard.down("ArrowRight"); await page.waitForTimeout(120); await page.keyboard.up("ArrowRight");
      } else if (bild.includes("~")) {
        await page.keyboard.down("Enter"); await page.waitForTimeout(80); await page.keyboard.up("Enter");
        await page.waitForTimeout(300);
      }
      await page.waitForTimeout(60);
    }
    console.log("Bildschirme:\n  " + [...gesehen].join("\n  "));
    pruefe(ledGesehen, "Reax: LED leuchtet während „Warte...“");
    pruefe(ergebnis, "Reax: Reaktionszeit wird angezeigt: " + ergebnis);
    const ms = parseInt(ergebnis.match(/(\d+) ?ms/)[1]);
    pruefe(ms >= 100 && ms < 2000, "Reax: Reaktionszeit plausibel (" + ms + " ms, gedrückt nach ca. 150–300 ms)");
    await page.evaluate(() => window.scrollTo(0, 0));
    await page.screenshot({ path: path.join(path.dirname(REAX), "reax_web.png") });
    await page.click("#stopp");
    await page.waitForFunction(() => document.getElementById("status").textContent.includes("Gestoppt"), null, { timeout: 5000 });
  }

  await page.screenshot({ path: path.join(PYO, "..", "..", "sim_" + MODUS + ".png") });
  pruefe(fehler.length === 0, "keine JavaScript-Fehler" + (fehler.length ? ": " + fehler.join(" | ") : ""));
  await browser.close();
  console.log("OK");
})().catch(e => { console.error(e); process.exit(1); });
