import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import unittest
from html import unescape as html_unescape
from html.parser import HTMLParser
from pathlib import Path
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import build_site as site
from ipe_web_kit import languages

# The game's name per language, pinned here as the app's ARB "title"
# (foundry-f039 commit d3400ee, lib/l10n/app_<locale>.arb). A drift fails the test.
APP_TITLES = {
    "en": "Railthump",
    "ko": "쿵쿵 광차",
    "ja": "クンクン・トロッコ",
    "zh-Hant": "咚咚礦車",
    "es": "Kungkung, la vagoneta",
    "pt-BR": "Kungkung, o carrinho",
    "fr": "Kungkung, le wagonnet",
    "de": "Kungkung Minenlore",
    "id": "Kungkung Kereta Tambang",
    "th": "คุงคุง รถรางเหมือง",
    "vi": "Kungkung Xe Mỏ",
    "tr": "Kungkung Maden Vagonu",
}

# Strings that must never appear again now that this site is Railthump, not Deepaw.
FORBIDDEN = (
    "deepaw", "꾹꾹", "두더지", "maulwurf", "taupe", "topo", "toupeira",
    "鼴鼠", "两个", "モグラ", "ipe.haven", "game center", "icloud",
    "play games", "leaderboard", "순위표", "랭킹",
)


class Tags(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.tags_seen = []
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        self.tags_seen.append((tag, dict(attrs)))


def meta_content(html, name=None, prop=None):
    for tag, attrs in Tags(html).tags_seen:
        if tag != "meta":
            continue
        if name is not None and attrs.get("name") == name:
            return attrs.get("content")
        if prop is not None and attrs.get("property") == prop:
            return attrs.get("content")
    return None


def title_of(html):
    return re.search(r"<title>(.*?)</title>", html).group(1)


class SiteTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = site.expected_files()

    def test_supported_languages_is_twelve(self):
        self.assertEqual(len(languages.SUPPORTED), 12)
        self.assertEqual(set(site.BRAND), set(languages.SUPPORTED))
        self.assertEqual(set(site.COPY), set(languages.SUPPORTED))

    def test_every_language_has_five_routes(self):
        self.assertEqual(site.PAGES, ("", "play", "journal", "privacy", "terms"))
        for lang in languages.SUPPORTED:
            for page in site.PAGES:
                path = site.route(lang, page)[1:] + "index.html"
                self.assertIn(path, self.files, path)

    def test_html_lang_canonical_alternates_title_description(self):
        for lang in languages.SUPPORTED:
            for page in site.PAGES:
                path = site.route(lang, page)[1:] + "index.html"
                html = self.files[path].decode()
                html_langs = [a.get("lang") for t, a in Tags(html).tags_seen if t == "html"]
                self.assertIn(lang, html_langs, (lang, page))
                canonical = [a.get("href") for t, a in Tags(html).tags_seen
                             if t == "link" and "canonical" in (a.get("rel") or "").split()]
                self.assertEqual(canonical, [f"https://railthump.ipe.rest{site.route(lang, page)}"], (lang, page))
                alternates = {a.get("hreflang") for t, a in Tags(html).tags_seen
                              if t == "link" and "alternate" in (a.get("rel") or "").split()}
                self.assertEqual(alternates, set(languages.SUPPORTED) | {"x-default"}, (lang, page))
                self.assertTrue(meta_content(html, name="description"), (lang, page))
                self.assertTrue(title_of(html), (lang, page))

    # --- mission facts and localized screen copy (see build_site.MISSIONS) ---

    def test_mission_goals_match_the_app_numbers_in_every_language(self):
        # lib/game/run.dart: crates(45, 27) · streak(60, 16) · dodge(75, 28).
        self.assertEqual([(m["goal"], m["count"], m["seconds"]) for m in site.MISSIONS],
                         [("crates", 27, 45), ("streak", 16, 60), ("dodge", 28, 75)])
        for lang in languages.SUPPORTED:
            label1 = site.mission_label(lang, site.MISSIONS[0])
            label2 = site.mission_label(lang, site.MISSIONS[1])
            label3 = site.mission_label(lang, site.MISSIONS[2])
            self.assertIn("27", label1, lang)
            self.assertIn("45", label1, lang)
            self.assertIn("16", label2, lang)
            self.assertIn("60", label2, lang)
            self.assertIn("28", label3, lang)
            self.assertIn("75", label3, lang)
            for label in (label1, label2, label3):
                self.assertNotIn("36", label, lang)

    def test_figcaptions_and_play_page_carry_the_real_numbers(self):
        for lang in languages.SUPPORTED:
            home = self.files[site.route(lang)[1:] + "index.html"].decode()
            captions = re.findall(r"<figcaption>(.*?)</figcaption>", home)
            self.assertEqual(len(captions), 3, lang)
            for cap, mission in zip(captions, site.MISSIONS, strict=True):
                self.assertIn(str(mission["count"]), cap, (lang, cap))
                self.assertIn(str(mission["seconds"]), cap, (lang, cap))
            self.assertNotIn("36 crates", home, lang)
            play = self.files[site.route(lang, "play")[1:] + "index.html"].decode()
            for mission in site.MISSIONS:
                self.assertIn(str(mission["count"]), play, (lang, mission))
                self.assertIn(str(mission["seconds"]), play, (lang, mission))
            for bad in ("36 crates", "36개", "36 個", "36 个"):
                self.assertNotIn(bad, home, (lang, bad))
                self.assertNotIn(bad, play, (lang, bad))

    def test_play_page_has_the_localized_how_to_play(self):
        for lang in languages.SUPPORTED:
            play = html_unescape(self.files[site.route(lang, "play")[1:] + "index.html"].decode())
            ready = site.TASKS[lang]["ready"]
            self.assertIn(ready, play, lang)
            # the endless card copy is present too
            self.assertIn(site.TASKS[lang]["endless"], play, lang)
            # the honest "web play is not ready" note stays
            self.assertIn(site.copy_for(lang)["play"], play, lang)

    # The app build 14 ARB "ready" wording (= how to play, one line). A drift
    # fails the test, and none of the pre-jump wording may survive anywhere.
    APP_READY = {
        "en": "Swipe sideways to smash crates. Swipe up to jump over rocks and catch floating gems.",
        "ko": "좌우로 밀어 상자를 한꺼번에 부수세요. 위로 밀어 바위를 넘고 공중 보석을 잡으세요.",
        "ja": "左右にスワイプして木箱を一気に壊そう。上にスワイプすると岩を飛び越えて空中の宝石を取れるよ。",
        "zh-Hant": "左右滑動撞破整排木箱。向上滑動跳過岩石，收集空中的寶石。",
        "es": "Desliza a los lados para romper cajas y hacia arriba para saltar rocas y atrapar gemas en el aire.",
        "pt-BR": "Deslize para os lados para quebrar caixas e para cima para saltar sobre pedras e pegar gemas no ar.",
        "fr": "Balayez de côté pour briser les caisses et vers le haut pour franchir les rochers et attraper les gemmes en vol.",
        "de": "Wische seitwärts, um Kisten zu knacken. Wische hoch, um über Felsen zu springen und schwebende Edelsteine zu fangen.",
        "id": "Geser ke samping untuk memecah peti. Geser ke atas untuk melompati batu dan meraih permata di udara.",
        "th": "ปัดด้านข้างเพื่อชนลังทั้งแถว ปัดขึ้นเพื่อกระโดดข้ามหินและเก็บอัญมณีกลางอากาศ",
        "vi": "Vuốt ngang để phá thùng. Vuốt lên để nhảy qua đá và nhặt đá quý trên không.",
        "tr": "Sandıkları kırmak için yana, kayaları aşıp havadaki mücevherleri toplamak için yukarı kaydır.",
    }
    OLD_READY = (
        "Hit crates. Steer clear of rocks.", "상자를 부수고 바위를 피하세요.",
        "木箱を壊して岩を避けよう。", "打破木箱，避開岩石。", "Rompe cajas y evita las rocas.",
        "Quebre caixas e evite as rochas.", "Brisez les caisses et évitez les rochers.",
        "Zerstöre Kisten und meide Felsen.", "Pecahkan peti dan hindari batu.",
        "ทำลายลังและหลบหิน", "Đập thùng và tránh đá.", "Sandıkları kır, kayalardan kaç.",
    )

    def test_ready_copy_matches_app_build14_in_every_language(self):
        for lang in languages.SUPPORTED:
            self.assertEqual(site.TASKS[lang]["ready"], self.APP_READY[lang], lang)
            for page in ("", "play"):
                text = html_unescape(self.files[site.route(lang, page)[1:] + "index.html"].decode())
                self.assertIn(self.APP_READY[lang], text, (lang, page))

    def test_old_ready_copy_is_gone_from_public(self):
        for lang in languages.SUPPORTED:
            for page in ("", "play"):
                text = html_unescape(self.files[site.route(lang, page)[1:] + "index.html"].decode())
                for old in self.OLD_READY:
                    self.assertNotIn(old, text, (lang, page, old))

    def test_language_auto_select_when_node_is_available(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("node is not available to exercise assets/site.js")
        script = r'''
const fs = require("fs");
const src = fs.readFileSync(process.env.SITE_JS, "utf8");
function run({search = "", languages = ["en-US"], language = "en-US", saved = null}) {
  const store = new Map();
  if (saved !== null) store.set("ipe-language", saved);
  const win = {
    location: { pathname: "/", search, replace(url) { this.href = url; } },
  };
  const sandbox = {
    window: win,
    navigator: { languages, language },
    localStorage: {
      getItem: k => (store.has(k) ? store.get(k) : null),
      setItem: (k, v) => store.set(k, String(v)),
    },
    URLSearchParams,
    document: { getElementById: () => null },
  };
  const vm = require("vm");
  vm.createContext(sandbox);
  vm.runInContext(src, sandbox);
  return win.location.href || null;
}
const cases = JSON.parse(process.argv[1]);
const out = cases.map(c => run(c));
process.stdout.write(JSON.stringify(out));
'''.lstrip()
        cases = [
            {"language": "ko-KR", "languages": ["ko-KR"]},
            {"language": "ja-JP", "languages": ["ja-JP"]},
            {"language": "es-MX", "languages": ["es-MX"]},
            {"language": "pt-PT", "languages": ["pt-PT"]},
            {"language": "zh-TW", "languages": ["zh-TW"]},
            {"language": "zh-CN", "languages": ["zh-CN"]},
            {"language": "en-US", "languages": ["en-US", "ko-KR"]},
            {"language": "en-US", "languages": ["ko-KR", "en-US"]},
            {"language": "en-US", "languages": ["en-US"], "saved": "ko"},
            {"language": "en-US", "languages": ["en-US"], "search": "?lang=ja"},
            {"language": "en-US", "languages": ["en-US"], "search": "?lang=ko", "saved": "fr"},
            {"language": "", "languages": [""], "saved": ""},
        ]
        result = subprocess.run(
            [node, "-e", script, json.dumps(cases)],
            capture_output=True, text=True,
            env={**os.environ, "SITE_JS": str(ROOT / "assets" / "site.js")})
        self.assertEqual(result.returncode, 0, result.stderr)
        expected = [
            "/ko/", "/ja/", "/es/", "/pt-BR/", "/zh-Hant/", None,
            None, "/ko/", "/ko/", "/ja/", "/ko/", None,
        ]
        self.assertEqual(json.loads(result.stdout), expected)

    def test_non_english_pages_have_no_english_fixed_screen_copy(self):
        # de/fr use "Mission" as their own word, so only check the phrases that
        # are unambiguously English leftovers.
        leftover = ("crates", "near-misses", "How to play", "Coming soon",
                    "Hit crates", "Steer clear", "Back to the home page",
                    "rolled off the rails", "How to play")
        for lang in languages.SUPPORTED:
            if lang == "en":
                continue
            for page in site.PAGES:
                path = site.route(lang, page)[1:] + "index.html"
                text = re.sub(r"<[^>]+>", " ", html_unescape(self.files[path].decode()))
                for phrase in leftover:
                    self.assertNotIn(phrase, text, (lang, page, phrase))
                # "Language" is the English label; the app localizes it.
                if lang not in ("de",):  # de "Sprache"; none kept as English
                    self.assertNotIn("Language", text, (lang, page))

    def test_brand_matches_app_title_per_language(self):
        for lang in languages.SUPPORTED:
            self.assertEqual(site.copy_for(lang)["brand"], APP_TITLES[lang], lang)
            html = self.files[site.route(lang)[1:] + "index.html"].decode()
            self.assertIn(APP_TITLES[lang], html, lang)

    def test_home_title_never_repeats_brand(self):
        for lang in languages.SUPPORTED:
            html = self.files[site.route(lang)[1:] + "index.html"].decode()
            title = title_of(html)
            self.assertEqual(title, APP_TITLES[lang], lang)
            self.assertEqual(meta_content(html, prop="og:title"), title, lang)

    def test_descriptions_are_localized_and_not_english_leftovers(self):
        en_meta = meta_content(self.files["index.html"].decode(), name="description")
        self.assertTrue(en_meta)
        for lang in languages.SUPPORTED:
            if lang == "en":
                continue
            html = self.files[site.route(lang)[1:] + "index.html"].decode()
            self.assertNotEqual(meta_content(html, name="description"), en_meta, lang)
            self.assertNotIn(site.COPY["en"]["desc"], html, lang)
            self.assertNotEqual(site.copy_for(lang)["desc"], site.copy_for("en")["desc"], lang)

    def test_no_deepaw_or_other_game_traces_anywhere(self):
        for name, data in self.files.items():
            low = html_unescape(data.decode("utf-8", "replace")).lower()
            for phrase in FORBIDDEN:
                self.assertNotIn(phrase, low, (name, phrase))
        # source too: build script and assets must be clean
        for rel in ("scripts/build_site.py", "assets/site.css", "assets/site.js"):
            low = (ROOT / rel).read_text(encoding="utf-8").lower()
            for phrase in FORBIDDEN:
                self.assertNotIn(phrase, low, (rel, phrase))

    def test_privacy_and_terms_link_to_company_pages_per_language(self):
        for lang in languages.SUPPORTED:
            prefix = "ko" if lang == "ko" else "en"
            for page in ("privacy", "terms"):
                html = self.files[site.route(lang, page)[1:] + "index.html"].decode()
                self.assertIn(f"https://ipe.rest/{prefix}/legal/{page}/", html, (lang, page))
                self.assertIn("privacy@ipe.rest", html, (lang, page))
                # the site never hosts its own legal text
                self.assertNotIn("Effective date", html, (lang, page))
                self.assertNotIn('class="effective"', html, (lang, page))

    def test_no_store_links_or_fake_social_proof_while_coming_soon(self):
        for lang in languages.SUPPORTED:
            for page in site.PAGES:
                html = self.files[site.route(lang, page)[1:] + "index.html"].decode().lower()
                for bad in ("apps.apple.com", "play.google.com", "itunes.apple.com",
                            "testflight", "stars", "downloads", "testers", "평점"):
                    self.assertNotIn(bad, html, (lang, page, bad))

    def test_404_exists_noindex_home_link_and_not_in_sitemap(self):
        self.assertIn("404.html", self.files)
        html = self.files["404.html"].decode()
        self.assertIn('content="noindex"', html)
        self.assertIn('href="/"', html)
        self.assertNotIn(b"404.html", self.files["sitemap.xml"])

    def test_icon_cache_busting_matches_each_file_sha256(self):
        for icon in ("favicon-32.png", "apple-touch-icon.png", "og-image.png"):
            sha = hashlib.sha256((ROOT / "public/assets" / icon).read_bytes()).hexdigest()[:12]
            html = self.files["index.html"].decode()
            self.assertIn(f"/assets/{icon}?v={sha}", html, icon)
        css_sha = hashlib.sha256((ROOT / "assets/site.css").read_bytes()).hexdigest()[:12]
        js_sha = hashlib.sha256((ROOT / "assets/site.js").read_bytes()).hexdigest()[:12]
        html = self.files["index.html"].decode()
        self.assertIn(f"/assets/site.css?v={css_sha}", html)
        self.assertIn(f"/assets/site.js?v={js_sha}", html)

    def test_sitemap_and_robots(self):
        self.assertIn("robots.txt", self.files)
        self.assertIn(b"Sitemap: https://railthump.ipe.rest/sitemap.xml", self.files["robots.txt"])
        # robots.txt is generated by the kit's geo module from geo.json
        from ipe_web_kit import geo
        cfg = geo.load(ROOT / "geo.json")
        self.assertEqual(self.files["robots.txt"], geo.render_robots(cfg).encode())
        self.assertEqual(geo.check_robots(cfg, self.files["robots.txt"].decode()), [])
        xml = ElementTree.fromstring(self.files["sitemap.xml"])
        locs = {el.text for el in xml.iter("{http://www.sitemaps.org/schemas/sitemap/0.9}loc")}
        self.assertEqual(len(locs), 12 * len(site.PAGES))
        self.assertIn("https://railthump.ipe.rest/", locs)
        self.assertIn("https://railthump.ipe.rest/ko/play/", locs)

    def test_journal_empty_state_is_honest_and_gate_blocks_unreviewed(self):
        # a draft without 12 editions + Iris review is never published
        draft = {lang: {"url": f"https://x/{lang}/", "title": "t", "summary": "s",
                        "body": ["b"], "alt": "a"} for lang in languages.SUPPORTED}
        from ipe_web_kit import journal
        self.assertFalse(journal.is_publishable(draft))
        self.assertIn("journal/index.html", self.files)
        html = self.files["journal/index.html"].decode()
        self.assertIn(site.COPY["en"]["empty"], html)

    def test_real_art_is_localized_and_sized(self):
        art_keys = {"hero", "scene1", "scene2", "scene3", "og"}
        self.assertEqual(set(site.ART_ALT), set(languages.SUPPORTED))
        for lang in languages.SUPPORTED:
            self.assertEqual(set(site.ART_ALT[lang]), art_keys, lang)
            self.assertTrue(all(text.strip() for text in site.ART_ALT[lang].values()), lang)
            html = self.files[site.route(lang)[1:] + "index.html"].decode()
            images = [attrs for tag, attrs in Tags(html).tags_seen if tag == "img"]
            self.assertEqual(len(images), 4, lang)
            home_keys = ("hero", "scene1", "scene2", "scene3")
            for key, attrs in zip(home_keys, images, strict=True):
                width, height = site.ART_SIZE[key]
                self.assertEqual(attrs.get("alt"), site.ART_ALT[lang][key], (lang, key))
                self.assertEqual(attrs.get("width"), str(width), (lang, key))
                self.assertEqual(attrs.get("height"), str(height), (lang, key))
                self.assertEqual(attrs.get("loading"), "eager" if key == "hero" else "lazy", (lang, key))
            self.assertEqual(meta_content(html, prop="og:image:alt"), site.ART_ALT[lang]["og"], lang)
            self.assertNotIn("<svg", html, lang)
        self.assertNotEqual(site.ART_ALT["en"], site.ART_ALT["ko"])

    def test_referenced_images_exist_and_are_not_empty(self):
        for key, rel in site.ART.items():
            path = ROOT / rel
            self.assertTrue(path.is_file(), (key, rel))
            self.assertGreater(path.stat().st_size, 0, (key, rel))
            self.assertIn("assets/" + Path(rel).name, self.files, key)
        for name, data in self.files.items():
            if not name.endswith(".html"):
                continue
            for tag, attrs in Tags(data.decode()).tags_seen:
                if tag != "img":
                    continue
                src = attrs.get("src", "").split("?", 1)[0]
                self.assertTrue(src.startswith("/assets/"), (name, src))
                path = ROOT / "public" / src.lstrip("/")
                self.assertTrue(path.is_file(), (name, src))
                self.assertGreater(path.stat().st_size, 0, (name, src))

    def test_public_has_no_working_source_images(self):
        self.assertEqual(list((ROOT / "public").rglob("*-work.png")), [])

    def test_og_image_is_compact_1200_by_630_png(self):
        data = (ROOT / "public/assets/og-image.png").read_bytes()
        self.assertEqual(data[:8], b"\x89PNG\r\n\x1a\n")
        dimensions = (int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big"))
        self.assertEqual(dimensions, (1200, 630))
        self.assertLessEqual(len(data), 300 * 1024)

    def test_no_ad_external_scripts_or_analytics(self):
        for lang in languages.SUPPORTED:
            html = self.files[site.route(lang)[1:] + "index.html"].decode()
            for bad in ("google-analytics", "googletagmanager", "doubleclick",
                        "fonts.googleapis", "fonts.gstatic", "facebook", "hotjar"):
                self.assertNotIn(bad, html, (lang, bad))

    def test_cname_and_nojekyll(self):
        self.assertEqual(self.files["CNAME"], b"railthump.ipe.rest\n")
        self.assertEqual(self.files[".nojekyll"], b"")

    def test_public_has_no_kit_source_only_the_lock(self):
        out = subprocess.run(["git", "ls-files", "vendor"], cwd=ROOT,
                             capture_output=True, text=True).stdout.split()
        self.assertEqual(out, ["vendor/ipe_web_kit.lock"], out)


if __name__ == "__main__":
    unittest.main()
