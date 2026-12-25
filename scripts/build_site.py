#!/usr/bin/env python3
"""Build Railthump's deterministic, multilingual GitHub Pages site.

The private ipe_web_kit is vendored under vendor/ipe_web_kit/ (see scripts/kit_lock.py);
the kit source is never committed to this public repo.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "public"
sys.path.insert(0, str(ROOT / "vendor"))
from ipe_web_kit import geo, journal, languages, seo
from ipe_web_kit.seo import esc

DOMAIN = "railthump.ipe.rest"
BASE = f"https://{DOMAIN}"
CONTACT = "privacy@ipe.rest"
PAGES = ("", "play", "journal", "privacy", "terms")

# Company-wide legal pages every language points at (all four return 200).
LEGAL_ROOT = "https://ipe.rest"

# Game name per language — copied verbatim from the app's ARB "title"
# (foundry-f039 commit d3400ee, lib/l10n/app_<locale>.arb). Tests pin these values.
BRAND = {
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

# Hand-written marketing copy per language. No machine translation leftovers.
COPY = {
    "en": {
        "genre": "One-touch mine cart arcade",
        "tag": "Clack, clack — smash the crates, dodge the rocks.",
        "desc": "Guide a bear engineer's mine cart along three rails. Switch lanes, smash crates in a chain, dodge the rocks, and survive three missions and a run that keeps speeding up.",
        "play": "Web play is not available yet. Railthump is being made for iOS and Android.",
        "journal": "Journal",
        "privacy": "Privacy Policy",
        "terms": "Terms of Use",
        "menu": "Menu",
        "how": "How to play",
        "empty": "The first journal entry is in the works.",
        "facts": "Three rails · crates · rocks",
        "modes": "Three missions · endless run",
        "coming": "Coming soon",
    },
    "ko": {
        "genre": "한 손가락 광차 아케이드",
        "tag": "쿵쿵 — 상자를 부수고 바위를 피해요.",
        "desc": "곰 기관사의 광차를 세 레일 위에서 이끌어요. 레일을 옮겨 다니며 상자를 연쇄로 부수고 바위를 피해, 미션 3개와 점점 빨라지는 무한 도전을 달려요.",
        "play": "웹 플레이는 아직 제공하지 않아요. 쿵쿵 광차는 iOS와 Android용으로 준비 중이에요.",
        "journal": "제작 저널",
        "privacy": "개인정보처리방침",
        "terms": "이용약관",
        "menu": "메뉴",
        "how": "노는 법",
        "empty": "첫 제작 기록을 준비하고 있어요.",
        "facts": "세 레일 · 상자 · 바위",
        "modes": "미션 3개 · 무한 도전",
        "coming": "준비 중",
    },
    "ja": {
        "genre": "指一本のトロッコアーケード",
        "tag": "ガタン、ガタン — 箱を壊して岩をよけよう。",
        "desc": "クマ機関士のトロッコを三本のレールで導きます。レールを切り替えて箱を連鎖で壊し、岩をよけて、3つのミッションとどんどん速くなる無限チャレンジを走ります。",
        "play": "ウェブ版はまだ遊べません。Railthump は iOS と Android 向けに準備中です。",
        "journal": "開発日誌",
        "privacy": "プライバシーポリシー",
        "terms": "利用規約",
        "menu": "メニュー",
        "how": "遊び方",
        "empty": "最初の記事を準備中です。",
        "facts": "三本のレール · 箱 · 岩",
        "modes": "3つのミッション · 無限チャレンジ",
        "coming": "準備中",
    },
    "zh-Hant": {
        "genre": "一指礦車街機遊戲",
        "tag": "咚咚——打碎木箱，閃避岩石。",
        "desc": "帶領熊工程師的礦車在三條軌道上奔馳。切換軌道、連鎖打碎木箱、閃避岩石，挑戰三個任務與不斷加速的無限挑戰。",
        "play": "網頁版尚未開放遊玩。Railthump 正在為 iOS 與 Android 準備中。",
        "journal": "開發日誌",
        "privacy": "隱私權政策",
        "terms": "使用條款",
        "menu": "選單",
        "how": "遊戲方式",
        "empty": "第一篇紀錄正在準備中。",
        "facts": "三條軌道 · 木箱 · 岩石",
        "modes": "三個任務 · 無限挑戰",
        "coming": "準備中",
    },
    "es": {
        "genre": "Arcade de vagoneta con un dedo",
        "tag": "Clac, clac: rompe las cajas y esquiva las rocas.",
        "desc": "Guía la vagoneta de un oso ingeniero por tres raíles. Cambia de carril, rompe cajas en cadena, esquiva las rocas y supera tres misiones y una carrera cada vez más rápida.",
        "play": "El juego web aún no está disponible. Railthump se está preparando para iOS y Android.",
        "journal": "Diario",
        "privacy": "Privacidad",
        "terms": "Condiciones de uso",
        "menu": "Menú",
        "how": "Cómo jugar",
        "empty": "La primera nota está en preparación.",
        "facts": "Tres raíles · cajas · rocas",
        "modes": "Tres misiones · carrera sin fin",
        "coming": "Muy pronto",
    },
    "pt-BR": {
        "genre": "Arcade de carrinho com um dedo",
        "tag": "Tlec, tlec: quebre as caixas e desvie das rochas.",
        "desc": "Guie o carrinho de um urso engenheiro por três trilhos. Troque de trilho, quebre caixas em sequência, desvie das rochas e encare três missões e uma corrida cada vez mais rápida.",
        "play": "O jogo para web ainda não está disponível. Railthump está sendo preparado para iOS e Android.",
        "journal": "Diário",
        "privacy": "Privacidade",
        "terms": "Termos de uso",
        "menu": "Menu",
        "how": "Como jogar",
        "empty": "A primeira nota está sendo preparada.",
        "facts": "Três trilhos · caixas · rochas",
        "modes": "Três missões · corrida sem fim",
        "coming": "Em breve",
    },
    "fr": {
        "genre": "Arcade de wagonnet au doigt",
        "tag": "Tac, tac — fracassez les caisses et évitez les rochers.",
        "desc": "Guide le wagonnet d'un ours ingénieur sur trois rails. Change de rail, fracasse les caisses en chaîne, évite les rochers et affronte trois missions et une course de plus en plus rapide.",
        "play": "Le jeu web n'est pas encore disponible. Railthump est en préparation pour iOS et Android.",
        "journal": "Journal",
        "privacy": "Confidentialité",
        "terms": "Conditions d'utilisation",
        "menu": "Menu",
        "how": "Comment jouer",
        "empty": "La première note est en préparation.",
        "facts": "Trois rails · caisses · rochers",
        "modes": "Trois missions · course sans fin",
        "coming": "Bientôt",
    },
    "de": {
        "genre": "Ein-Finger-Loren-Arcade",
        "tag": "Klong, klong — zerschlag die Kisten und weich den Felsen aus.",
        "desc": "Führe die Lore eines Bären-Ingenieurs über drei Schienen. Wechsle die Spur, zerschlag Kisten in Ketten, weich den Felsen aus und meistere drei Missionen und eine immer schnellere Fahrt.",
        "play": "Webspiel ist noch nicht verfügbar. Railthump entsteht für iOS und Android.",
        "journal": "Tagebuch",
        "privacy": "Datenschutz",
        "terms": "Nutzungsbedingungen",
        "menu": "Menü",
        "how": "Spielanleitung",
        "empty": "Der erste Eintrag ist in Arbeit.",
        "facts": "Drei Schienen · Kisten · Felsen",
        "modes": "Drei Missionen · endlose Fahrt",
        "coming": "Bald",
    },
    "id": {
        "genre": "Arkade kereta tambang satu jari",
        "tag": "Klung, klung — hancurkan peti dan hindari batu.",
        "desc": "Pandu kereta tambang beruang insinyur di tiga rel. Berpindah rel, hancurkan peti beruntun, hindari batu, dan taklukkan tiga misi serta lintasan tanpa akhir yang makin cepat.",
        "play": "Permainan web belum tersedia. Railthump sedang disiapkan untuk iOS dan Android.",
        "journal": "Jurnal",
        "privacy": "Privasi",
        "terms": "Ketentuan penggunaan",
        "menu": "Menu",
        "how": "Cara bermain",
        "empty": "Catatan pertama sedang disiapkan.",
        "facts": "Tiga rel · peti · batu",
        "modes": "Tiga misi · lintasan tanpa akhir",
        "coming": "Segera",
    },
    "th": {
        "genre": "เกมอาร์เคดรถรางนิ้วเดียว",
        "tag": "กุกๆ — ทุบกล่องให้แตกและหลบหิน",
        "desc": "พารถรางของหมีช่างเครื่องไปบนรางสามเส้น สลับราง ทุบกล่องแตกเป็นชุด หลบหิน และฝ่าด่านสามภารกิจกับลูปไม่จำกัดที่เร็วขึ้นเรื่อย ๆ",
        "play": "เกมบนเว็บยังไม่พร้อมให้เล่น Railthump กำลังเตรียมสำหรับ iOS และ Android",
        "journal": "บันทึกการพัฒนา",
        "privacy": "นโยบายความเป็นส่วนตัว",
        "terms": "ข้อกำหนดการใช้งาน",
        "menu": "เมนู",
        "how": "วิธีเล่น",
        "empty": "กำลังเตรียมบันทึกแรก",
        "facts": "สามราง · กล่อง · หิน",
        "modes": "สามภารกิจ · ลูปไม่จำกัด",
        "coming": "เร็ว ๆ นี้",
    },
    "vi": {
        "genre": "Game arcade xe goòng một ngón",
        "tag": "Cộc, cộc — đập vỡ thùng và né đá.",
        "desc": "Dẫn xe goòng của chú gấu thợ máy trên ba đường ray. Đổi ray, đập vỡ thùng liên hoàn, né đá, và chinh phục ba nhiệm vụ cùng đường chạy vô tận ngày càng nhanh.",
        "play": "Trò chơi web chưa có sẵn. Railthump đang được chuẩn bị cho iOS và Android.",
        "journal": "Nhật ký",
        "privacy": "Quyền riêng tư",
        "terms": "Điều khoản sử dụng",
        "menu": "Menu",
        "how": "Cách chơi",
        "empty": "Ghi chú đầu tiên đang được chuẩn bị.",
        "facts": "Ba đường ray · thùng · đá",
        "modes": "Ba nhiệm vụ · đường chạy vô tận",
        "coming": "Sắp ra mắt",
    },
    "tr": {
        "genre": "Tek parmak maden vagonu arcade",
        "tag": "Tak, tak — sandıkları kır, kayalardan kaç.",
        "desc": "Bir ayı mühendisin vagonunu üç ray boyunca yönlendir. Ray değiştir, sandıkları zincirleme kır, kayalardan kaç ve üç görevi ve giderek hızlanan sonsuz koşuyu tamamla.",
        "play": "Web oyunu henüz kullanılamıyor. Railthump iOS ve Android için hazırlanıyor.",
        "journal": "Günlük",
        "privacy": "Gizlilik",
        "terms": "Kullanım koşulları",
        "menu": "Menü",
        "how": "Nasıl oynanır",
        "empty": "İlk not hazırlanıyor.",
        "facts": "Üç ray · sandıklar · kayalar",
        "modes": "Üç görev · sonsuz koşu",
        "coming": "Yakında",
    },
}

# Picture slots for the design member's next pass. Files are optional; a missing
# file renders the font-free placeholder glyph below instead of a broken image.
ART = {
    "hero": "public/assets/hero.png",
    "scene1": "public/assets/scene-mission.png",
    "scene2": "public/assets/scene-endless.png",
    "scene3": "public/assets/scene-result.png",
    "icon": "public/assets/favicon-32.png",
    "og": "public/assets/og-image.png",
    "apple": "public/assets/apple-touch-icon.png",
}

ART_ALT = {
    "en": "Railthump art placeholder",
    "ko": "쿵쿵 광차 임시 그림",
    "ja": "Railthump 仮アート",
    "zh-Hant": "咚咚礦車 臨時插圖",
    "es": "Ilustración provisional de Railthump",
    "pt-BR": "Arte provisória de Railthump",
    "fr": "Illustration provisoire de Railthump",
    "de": "Vorläufige Railthump-Grafik",
    "id": "Gambar sementara Railthump",
    "th": "ภาพชั่วคราวของ Railthump",
    "vi": "Hình tạm thời của Railthump",
    "tr": "Railthump geçici görseli",
}

# Font-free SVG placeholders (shape only, so labels never depend on a font).
ART_GLYPH = ('<svg viewBox="0 0 320 200" aria-hidden="true">'
 '<rect x="30" y="40" width="70" height="70" rx="8" fill="none" stroke="currentColor" stroke-width="6"/>'
 '<path d="M30 40 100 110 M100 40 30 110" stroke="currentColor" stroke-width="6" stroke-linecap="round"/>'
 '<path d="M210 110 245 50 300 70 288 118 218 120Z" fill="none" stroke="currentColor" stroke-width="6" stroke-linejoin="round"/>'
 '<path d="M0 150 H320 M0 178 H320" stroke="currentColor" stroke-width="6" stroke-dasharray="18 12"/></svg>')


def copy_for(lang):
    c = dict(COPY[lang])
    c["brand"] = BRAND[lang]
    return c


def route(lang, page=""):
    prefix = "" if lang == "en" else lang + "/"
    return "/" + prefix + (page + "/" if page else "")


def legal_url(lang, page):
    # Korean uses the Korean company pages; every other language the English ones.
    base = LEGAL_ROOT + ("/ko" if lang == "ko" else "/en") + "/legal/" + page + "/"
    return base


def art_block(lang, key, css_class="art-placeholder"):
    path = ROOT / ART[key]
    if path.is_file():
        rel = "/" + ART[key].removeprefix("public/")
        digest = hashlib.sha256(path.read_bytes()).hexdigest()[:12]
        return f'<img class="{css_class}" src="{rel}?v={digest}" alt="{esc(ART_ALT[lang])}">'
    return f'<div class="{css_class}" role="img" aria-label="{esc(ART_ALT[lang])}">{ART_GLYPH}<small>RAILTHUMP · ART PREVIEW</small></div>'


def head_common(lang, page, title, desc, urls):
    alternates = seo.alternate_links(urls, urls["en"])
    js = hashlib.sha256((ROOT / "assets/site.js").read_bytes()).hexdigest()[:12]
    css = hashlib.sha256((ROOT / "assets/site.css").read_bytes()).hexdigest()[:12]
    favicon = hashlib.sha256((ROOT / "public/assets/favicon-32.png").read_bytes()).hexdigest()[:12]
    apple = hashlib.sha256((ROOT / "public/assets/apple-touch-icon.png").read_bytes()).hexdigest()[:12]
    og = hashlib.sha256((ROOT / "public/assets/og-image.png").read_bytes()).hexdigest()[:12]
    return (f'<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<meta name="description" content="{esc(seo.meta_desc(desc))}">'
            f'<meta name="theme-color" content="#31253F">'
            f'<meta property="og:type" content="website">'
            f'<meta property="og:title" content="{esc(title)}">'
            f'<meta property="og:description" content="{esc(seo.meta_desc(desc))}">'
            f'<meta property="og:image" content="{BASE}/assets/og-image.png?v={og}">'
            f'<meta name="twitter:card" content="summary_large_image">'
            f'<link rel="icon" type="image/png" sizes="32x32" href="/assets/favicon-32.png?v={favicon}">'
            f'<link rel="apple-touch-icon" href="/assets/apple-touch-icon.png?v={apple}">'
            f'<title>{esc(title)}</title>'
            f'<link rel="canonical" href="{urls[lang]}">{alternates}'
            f'<link rel="stylesheet" href="/assets/site.css?v={css}">'
            f'<script src="/assets/site.js?v={js}" defer></script>')


def nav_html(lang, c):
    items = (("play", c["how"]), ("journal", c["journal"]), ("privacy", c["privacy"]), ("terms", c["terms"]))
    return "".join(f'<a href="{route(lang,p)}">{esc(label)}</a>' for p, label in items)


def page_html(lang, page, c, posts=None):
    posts = posts or {}
    slug = page.removeprefix("journal/") if page.startswith("journal/") else None
    if page == "":
        title = c["brand"]
    elif slug and slug in posts:
        title = posts[slug][lang]["title"]
    else:
        title = {"play": c["how"], "journal": c["journal"], "privacy": c["privacy"], "terms": c["terms"]}[page]
    full_title = title if title == c["brand"] else title + " · " + c["brand"]
    desc = c["desc"] if page == "" else title + " · " + c["brand"]
    urls = {code: BASE + route(code, page) for code in languages.SUPPORTED}
    options = "".join(f'<option value="{route(code,page)}"{" selected" if code==lang else ""}>{esc(languages.NAMES[code])}</option>' for code in languages.SUPPORTED)
    navigation = nav_html(lang, c)

    if page == "":
        body = (
            f'<section class="hero"><div>'
            f'<p class="eyebrow">{esc(c["genre"])}</p>'
            f'<h1>{esc(c["tag"])}</h1>'
            f'<p>{esc(c["desc"])}</p>'
            f'<p class="store"><span class="badge">{esc(c["coming"])}</span></p>'
            f'<a class="button" href="{route(lang,"play")}">{esc(c["how"])}</a>'
            f'</div>{art_block(lang, "hero")}</section>'
            f'<section class="facts"><h2>{esc(c["how"])}</h2><ul>'
            f'<li>← &nbsp; {esc(c["menu"])} &nbsp; →</li>'
            f'<li>{esc(c["facts"])}</li>'
            f'<li>{esc(c["modes"])}</li>'
            f'</ul></section>'
            f'<section class="scenes">'
            f'<h2>{esc(c["facts"])}</h2>'
            f'<div class="scene-grid">'
            f'<figure>{art_block(lang, "scene1", "art-scene")}<figcaption>Mission 1 · 36 crates · 45s</figcaption></figure>'
            f'<figure>{art_block(lang, "scene2", "art-scene")}<figcaption>Mission 2 · 16-row streak · 60s</figcaption></figure>'
            f'<figure>{art_block(lang, "scene3", "art-scene")}<figcaption>Mission 3 · 28 near-misses · 75s</figcaption></figure>'
            f'</div></section>'
            f'<section class="facts"><h2>{esc(c["modes"])}</h2><ul>'
            f'<li>{esc(c["facts"])}</li>'
            f'<li>{esc(c["how"])}: {esc(c["coming"])}</li>'
            f'</ul></section>'
        )
    elif page == "play":
        body = (f'<article class="document"><h1>{esc(title)}</h1>'
                f'<p>{esc(c["play"])}</p>'
                f'<p><span class="badge">{esc(c["coming"])}</span></p></article>')
    elif page == "journal":
        cards = "".join(
            f'<li><a href="{route(lang,"journal/"+post_slug)}"><h2>{esc(post[lang]["title"])}</h2>'
            f'<p>{esc(post[lang]["summary"])}</p></a></li>' for post_slug, post in posts.items())
        body = (f'<article class="document"><h1>{esc(title)}</h1>'
                f'{"<ul>"+cards+"</ul>" if cards else "<p>"+esc(c["empty"])+"</p>"}</article>')
    elif slug:
        edition = posts[slug][lang]
        paragraphs = edition["body"] if isinstance(edition["body"], list) else [edition["body"]]
        body = (f'<article class="document"><h1>{esc(title)}</h1><p>{esc(edition["summary"])}</p>'
                + "".join("<p>" + esc(p) + "</p>" for p in paragraphs) + "</article>")
    else:
        target = legal_url(lang, page)
        label = c["privacy"] if page == "privacy" else c["terms"]
        body = (f'<article class="document"><h1>{esc(title)}</h1>'
                f'<p>{esc(c["desc"])}</p>'
                f'<p>This website and the Railthump app are covered by ipe\'s company-wide '
                f'{esc(label)}.</p>'
                f'<p><a class="button" href="{target}">{esc(label)} ↗</a></p>'
                f'<h2>{esc(COPY[lang].get("menu",""))}</h2>'
                f'<p><a href="mailto:{CONTACT}">{CONTACT}</a></p></article>')
    return (
        f'<!doctype html><html lang="{lang}"><head>{head_common(lang, page, full_title, desc, urls)}</head>'
        f'<body><header><a class="brand" href="{route(lang)}">● {esc(c["brand"])}</a>'
        f'<nav>{navigation}</nav>'
        f'<label class="sr-only" for="language">Language</label>'
        f'<select id="language">{options}</select></header>'
        f'<main>{body}</main>'
        f'<footer><span>ipe Studio</span>{navigation}</footer></body></html>')


def not_found_html():
    c = copy_for("en")
    title = "Page not found · " + c["brand"]
    js = hashlib.sha256((ROOT / "assets/site.js").read_bytes()).hexdigest()[:12]
    css = hashlib.sha256((ROOT / "assets/site.css").read_bytes()).hexdigest()[:12]
    favicon = hashlib.sha256((ROOT / "public/assets/favicon-32.png").read_bytes()).hexdigest()[:12]
    apple = hashlib.sha256((ROOT / "public/assets/apple-touch-icon.png").read_bytes()).hexdigest()[:12]
    navigation = nav_html("en", c)
    body = ('<article class="document"><h1>Page not found</h1>'
            '<p>That page has rolled off the rails. Head back and keep exploring.</p>'
            '<p><a class="button" href="/">Back to the home page</a></p></article>')
    return (
        f'<!doctype html><html lang="en"><head><meta charset="utf-8">'
        f'<meta name="viewport" content="width=device-width,initial-scale=1">'
        f'<meta name="description" content="{esc(seo.meta_desc(title))}">'
        f'<meta name="theme-color" content="#31253F"><meta name="robots" content="noindex">'
        f'<title>{esc(title)}</title>'
        f'<link rel="icon" type="image/png" sizes="32x32" href="/assets/favicon-32.png?v={favicon}">'
        f'<link rel="apple-touch-icon" href="/assets/apple-touch-icon.png?v={apple}">'
        f'<link rel="stylesheet" href="/assets/site.css?v={css}">'
        f'<script src="/assets/site.js?v={js}" defer></script></head>'
        f'<body><header><a class="brand" href="/">● {esc(c["brand"])}</a><nav>{navigation}</nav></header>'
        f'<main>{body}</main><footer><span>ipe Studio</span>{navigation}</footer></body></html>')


def published_posts():
    """Draft journal entries from content/journal/*.json, published only when the
    kit's journal gate is satisfied (all 12 editions + Iris copy review + date).
    With no drafts the journal renders an honest empty state."""
    drafts = {}
    journal_dir = ROOT / "content/journal"
    if journal_dir.is_dir():
        for path in sorted(journal_dir.glob("*.json")):
            drafts[path.stem] = json.loads(path.read_text(encoding="utf-8"))["editions"]
    editions = {
        slug: {lang: {**edition, "url": BASE + route(lang, "journal/" + slug)} for lang, edition in post.items()}
        for slug, post in drafts.items()
    }
    return journal.publishable(editions)


def sitemap_xml(entries):
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
            'xmlns:xhtml="http://www.w3.org/1999/xhtml">' + "".join(entries) + '</urlset>\n')


def expected_files():
    posts = published_posts()
    files = {
        "assets/site.css": (ROOT / "assets/site.css").read_bytes(),
        "assets/site.js": (ROOT / "assets/site.js").read_bytes(),
        "assets/favicon-32.png": (ROOT / "public/assets/favicon-32.png").read_bytes(),
        "assets/apple-touch-icon.png": (ROOT / "public/assets/apple-touch-icon.png").read_bytes(),
        "assets/og-image.png": (ROOT / "public/assets/og-image.png").read_bytes(),
        "CNAME": (DOMAIN + "\n").encode(),
        ".nojekyll": b"",
    }
    for key, rel in ART.items():
        src = ROOT / rel
        if src.is_file():
            files["assets/" + Path(rel).name] = src.read_bytes()
    entries = []
    for lang in languages.SUPPORTED:
        c = copy_for(lang)
        for page in PAGES:
            path = route(lang, page)[1:] + "index.html"
            files[path] = page_html(lang, page, c, posts).encode()
            entries.append(f'<url><loc>{BASE}/{path.removesuffix("index.html")}</loc></url>')
        for slug in posts:
            path = route(lang, "journal/" + slug)[1:] + "index.html"
            files[path] = page_html(lang, "journal/" + slug, c, posts).encode()
    for slug, localized in posts.items():
        entries.append(journal.sitemap_entry(localized))
    files["sitemap.xml"] = sitemap_xml(entries).encode()
    files["robots.txt"] = geo.render_robots(geo.load(ROOT / "geo.json")).encode()
    files["404.html"] = not_found_html().encode()
    return files


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    check = parser.parse_args().check
    files = expected_files()
    stale = {p.relative_to(PUBLIC).as_posix() for p in PUBLIC.rglob("*") if p.is_file()} - files.keys()
    if check:
        stale |= {name for name, data in files.items() if not (PUBLIC / name).is_file() or (PUBLIC / name).read_bytes() != data}
        if stale:
            for name in sorted(stale):
                print("생성물 불일치 " + name, file=sys.stderr)
            return 1
    else:
        for name, data in files.items():
            path = PUBLIC / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        for name in stale:
            (PUBLIC / name).unlink()
    print(f"공개 파일 {len(files)}개 {'검증' if check else '생성'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
