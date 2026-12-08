// Records the training video: plays scenes.html in Chromium (Playwright) and converts it to MP4.
//
//   python3 scripts/training_video/render_shop.py OUT/media
//   node scripts/training_video/record.js OUT
//
// The zone editor shown in chapter 5 is the real server/miniapp.html; its API is mocked here.
const { chromium } = require("playwright");
const fs = require("fs");
const path = require("path");
const { execFileSync } = require("child_process");

const HERE = __dirname;
const ROOT = path.resolve(HERE, "..", "..");
const OUT = path.resolve(process.argv[2] || "out");
const MEDIA = path.join(OUT, "media");

// zones "drawn by AI" for media/cam1.jpg (1280x720); the exit zone is wrong on purpose (on the door glass)
const AI_ZONES = {
  zones: [
    { name: "Javon 1", kind: "shelf", points: [[290, 306], [890, 306], [900, 368], [280, 368]] },
    { name: "Kassa", kind: "checkout", points: [[345, 410], [480, 410], [500, 560], [350, 560]] },
    { name: "Kassir", kind: "staff", points: [[110, 410], [225, 410], [225, 540], [95, 540]] },
    { name: "Eshik", kind: "exit", points: [[1098, 150], [1195, 150], [1195, 285], [1098, 285]] },
  ],
  not_visible: [],
  note: "",
};
const INFO = {
  name: "Kamera 1", zones: [], has_frame: true, ai: true,
  store: { labels: { shelf: "Javon", checkout: "Kassa", staff: "Xodim", exit: "Chiqish" }, other_cameras: {} },
};
const TG_STUB = `
(() => {
  let el = null;
  const btn = () => {
    if (!el) {
      el = document.createElement("button"); el.id = "mainbtn";
      el.style.cssText = "position:fixed;left:0;right:0;bottom:0;height:52px;border:0;background:#2481cc;color:#fff;" +
                         "font:600 16px sans-serif;display:none;z-index:9";
      el.onclick = () => cb && cb();
      document.body.appendChild(el); document.body.style.paddingBottom = "60px";
    }
    return el;
  };
  let cb = null;
  window.Telegram = { WebApp: {
    initData: "demo", ready() {}, expand() {},
    close() { window.__onclose && window.__onclose(); },
    showAlert(m) { console.log("alert:", m); },
    HapticFeedback: { selectionChanged() {}, notificationOccurred() {} },
    MainButton: { setText(t) { btn().textContent = t; }, show() { btn().style.display = "block"; },
                  hide() { btn().style.display = "none"; }, onClick(f) { cb = f; }, showProgress() {}, hideProgress() {} },
  } };
})();`;

const TYPES = { ".html": "text/html", ".js": "application/javascript", ".jpg": "image/jpeg", ".webm": "video/webm" };

(async () => {
  if (!fs.existsSync(path.join(MEDIA, "cam1.jpg"))) throw new Error(`avval render_shop.py: ${MEDIA}`);
  // the browser that records (open-source Chromium) plays WebM, not H.264
  execFileSync("ffmpeg", ["-v", "error", "-y", "-i", path.join(MEDIA, "signal.mp4"), "-c:v", "libvpx-vp9", "-b:v", "0",
                          "-crf", "34", "-an", path.join(MEDIA, "signal.webm")]);
  const browser = await chromium.launch();
  const vdir = path.join(OUT, "raw");
  fs.rmSync(vdir, { recursive: true, force: true });
  const ctx = await browser.newContext({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1,
                                         recordVideo: { dir: vdir, size: { width: 1080, height: 1920 } } });
  const t0 = Date.now();
  await ctx.route("**/*", async (route) => {
    const req = route.request(), u = new URL(req.url());
    if (u.hostname === "telegram.org") return route.fulfill({ contentType: "application/javascript", body: TG_STUB });
    if (u.hostname !== "demo.test") return route.abort();
    const p = u.pathname;
    const file = (f) => route.fulfill({ contentType: TYPES[path.extname(f)] || "application/octet-stream", body: fs.readFileSync(f) });
    if (p === "/scenes.html" || p === "/scenes.js") return file(path.join(HERE, p.slice(1)));
    if (p.startsWith("/media/")) return file(path.join(MEDIA, path.basename(p)).replace(/signal\.mp4$/, "signal.webm"));
    if (p === "/app") return file(path.join(ROOT, "server", "miniapp.html"));
    if (p === "/api/camera/1") return route.fulfill({ json: INFO });
    if (p === "/api/camera/1/frame") return file(path.join(MEDIA, "cam1.jpg"));
    if (p === "/api/camera/1/ai-zones") { await new Promise((r) => setTimeout(r, 2600)); return route.fulfill({ json: AI_ZONES }); }
    if (p === "/api/camera/1/zones") return route.fulfill({ json: { ok: true, note: "", warning: null } });
    return route.fulfill({ status: 404, body: "" });
  });
  const page = await ctx.newPage();
  page.on("console", (m) => m.type() === "error" && console.log("console:", m.text()));
  page.on("pageerror", (e) => console.log("pageerror:", e.message));
  await page.goto("http://demo.test/scenes.html?speed=" + (process.env.SPEED || 1));
  await page.evaluate(() => document.fonts.ready);
  await page.waitForTimeout(500);
  const start = (Date.now() - t0) / 1000;
  await page.evaluate(() => window.__start());
  await page.waitForFunction(() => window.__done || window.__error, null, { timeout: 15 * 60 * 1000, polling: 500 });
  const err = await page.evaluate(() => window.__error);
  await page.waitForTimeout(800);
  const video = await page.video().path();
  await ctx.close(); await browser.close();
  if (err) throw new Error(err);
  const mp4 = path.join(OUT, "camera-ai-agent-qollanma.mp4");
  execFileSync("ffmpeg", ["-v", "error", "-y", "-ss", String(start), "-i", video, "-c:v", "libx264", "-preset", "slow",
                          "-crf", "23", "-pix_fmt", "yuv420p", "-r", "30", "-movflags", "+faststart", mp4]);
  fs.rmSync(vdir, { recursive: true, force: true });
  console.log("tayyor:", mp4);
})().catch((e) => { console.error(e); process.exit(1); });
