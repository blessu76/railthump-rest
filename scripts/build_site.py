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

# Mission/endless wording copied verbatim from the app's ARB files
# (lib/l10n/app_<locale>.arb: rank, missions, language, crates, streak, dodge,
# seconds, endless, note, ready). The counts are the app's real goals from
# lib/game/run.dart (crates(45, 27), streak(60, 16), dodge(75, 28)); endless
# has no time limit.
TASKS = {
    "en": {
        "rank": "Mission {n}",
        "missions": "Missions",
        "language": "Language",
        "crates": "Break {count} crates",
        "streak": "Hit 16 crates in a row",
        "dodge": "Skim past 28 rocks",
        "seconds": "{n} sec",
        "endless": "Endless Rush",
        "note": "Three timed missions and Endless Rush.",
        "ready": "Swipe sideways to smash crates. Swipe up to jump over rocks and catch floating gems.",
    },
    "ko": {
        "rank": "미션 {n}",
        "missions": "미션",
        "language": "언어",
        "crates": "상자 {count}개 부수기",
        "streak": "상자 16연속 타격",
        "dodge": "아슬아슬한 회피 28회",
        "seconds": "{n}초",
        "endless": "가속 무한 도전",
        "note": "시간 미션 3개와 가속 무한 도전.",
        "ready": "좌우로 밀어 상자를 한꺼번에 부수세요. 위로 밀어 바위를 넘고 공중 보석을 잡으세요.",
    },
    "ja": {
        "rank": "ミッション {n}",
        "missions": "ミッション",
        "language": "言語",
        "crates": "木箱を{count}個壊す",
        "streak": "16列連続で木箱を壊す",
        "dodge": "岩を28回かすめる",
        "seconds": "{n}秒",
        "endless": "無限ラッシュ",
        "note": "時間制限ミッション3つと無限ラッシュ。",
        "ready": "左右にスワイプして木箱を一気に壊そう。上にスワイプすると岩を飛び越えて空中の宝石を取れるよ。",
    },
    "zh-Hant": {
        "rank": "任務 {n}",
        "missions": "任務",
        "language": "語言",
        "crates": "打破 {count} 個木箱",
        "streak": "連續打破 16 排木箱",
        "dodge": "擦身閃過 28 次",
        "seconds": "{n} 秒",
        "endless": "加速無盡挑戰",
        "note": "三個限時任務與加速無盡挑戰。",
        "ready": "左右滑動撞破整排木箱。向上滑動跳過岩石，收集空中的寶石。",
    },
    "es": {
        "rank": "Misión {n}",
        "missions": "Misiones",
        "language": "Idioma",
        "crates": "Rompe {count} cajas",
        "streak": "Rompe cajas en 16 filas seguidas",
        "dodge": "Esquiva 28 rocas por poco",
        "seconds": "{n} s",
        "endless": "Carrera sin fin",
        "note": "Tres misiones cronometradas y carrera sin fin.",
        "ready": "Desliza a los lados para romper cajas y hacia arriba para saltar rocas y atrapar gemas en el aire.",
    },
    "pt-BR": {
        "rank": "Missão {n}",
        "missions": "Missões",
        "language": "Idioma",
        "crates": "Quebre {count} caixas",
        "streak": "Quebre caixas em 16 fileiras seguidas",
        "dodge": "Desvie por pouco 28 vezes",
        "seconds": "{n} s",
        "endless": "Corrida sem fim",
        "note": "Três missões com tempo e corrida sem fim.",
        "ready": "Deslize para os lados para quebrar caixas e para cima para saltar sobre pedras e pegar gemas no ar.",
    },
    "fr": {
        "rank": "Mission {n}",
        "missions": "Missions",
        "language": "Langue",
        "crates": "Brisez {count} caisses",
        "streak": "Brisez des caisses sur 16 rangées de suite",
        "dodge": "Frôlez 28 rochers",
        "seconds": "{n} s",
        "endless": "Course sans fin",
        "note": "Trois missions chronométrées et une course sans fin.",
        "ready": "Balayez de côté pour briser les caisses et vers le haut pour franchir les rochers et attraper les gemmes en vol.",
    },
    "de": {
        "rank": "Mission {n}",
        "missions": "Missionen",
        "language": "Sprache",
        "crates": "Zerstöre {count} Kisten",
        "streak": "Zerstöre Kisten in 16 Reihen in Folge",
        "dodge": "Weiche 28 Felsen knapp aus",
        "seconds": "{n} Sek.",
        "endless": "Endlosfahrt",
        "note": "Drei Zeitmissionen und eine Endlosfahrt.",
        "ready": "Wische seitwärts, um Kisten zu knacken. Wische hoch, um über Felsen zu springen und schwebende Edelsteine zu fangen.",
    },
    "id": {
        "rank": "Misi {n}",
        "missions": "Misi",
        "language": "Bahasa",
        "crates": "Pecahkan {count} peti",
        "streak": "Pecahkan peti di 16 baris beruntun",
        "dodge": "Hindari batu dari dekat 28 kali",
        "seconds": "{n} dtk",
        "endless": "Laju Tanpa Akhir",
        "note": "Tiga misi berbatas waktu dan laju tanpa akhir.",
        "ready": "Geser ke samping untuk memecah peti. Geser ke atas untuk melompati batu dan meraih permata di udara.",
    },
    "th": {
        "rank": "ภารกิจ {n}",
        "missions": "ภารกิจ",
        "language": "ภาษา",
        "crates": "ทำลายลัง {count} ใบ",
        "streak": "ทำลายลัง 16 แถวติดต่อกัน",
        "dodge": "หลบหินแบบเฉียด 28 ครั้ง",
        "seconds": "{n} วิ",
        "endless": "วิ่งไม่สิ้นสุด",
        "note": "สามภารกิจจับเวลาและการวิ่งไม่สิ้นสุด",
        "ready": "ปัดด้านข้างเพื่อชนลังทั้งแถว ปัดขึ้นเพื่อกระโดดข้ามหินและเก็บอัญมณีกลางอากาศ",
    },
    "vi": {
        "rank": "Nhiệm vụ {n}",
        "missions": "Nhiệm vụ",
        "language": "Ngôn ngữ",
        "crates": "Đập vỡ {count} thùng",
        "streak": "Đập thùng 16 hàng liên tiếp",
        "dodge": "Lách sát đá 28 lần",
        "seconds": "{n} giây",
        "endless": "Đường Đua Vô Tận",
        "note": "Ba nhiệm vụ tính giờ và đường đua vô tận.",
        "ready": "Vuốt ngang để phá thùng. Vuốt lên để nhảy qua đá và nhặt đá quý trên không.",
    },
    "tr": {
        "rank": "Görev {n}",
        "missions": "Görevler",
        "language": "Dil",
        "crates": "{count} sandık kır",
        "streak": "16 sıra boyunca sandık kır",
        "dodge": "28 kayayı teğet geç",
        "seconds": "{n} sn",
        "endless": "Sonsuz Koşu",
        "note": "Üç süreli görev ve sonsuz koşu.",
        "ready": "Sandıkları kırmak için yana, kayaları aşıp havadaki mücevherleri toplamak için yukarı kaydır.",
    },
}

# Real per-mission goals, straight from lib/game/run.dart:
# crates(45, 27) · streak(60, 16) · dodge(75, 28). Endless Rush has no time limit.
MISSIONS = (
    {"rank": 1, "goal": "crates", "count": 27, "seconds": 45},
    {"rank": 2, "goal": "streak", "count": 16, "seconds": 60},
    {"rank": 3, "goal": "dodge", "count": 28, "seconds": 75},
)

# Local, language-neutral compositions made from the app's actual art assets.
ART = {
    "hero": "public/assets/hero.webp",
    "scene1": "public/assets/scene-mission.webp",
    "scene2": "public/assets/scene-endless.webp",
    "scene3": "public/assets/scene-chain.webp",
    "icon": "public/assets/favicon-32.png",
    "og": "public/assets/og-image.png",
    "apple": "public/assets/apple-touch-icon.png",
}

ART_SIZE = {
    "hero": (1000, 1000),
    "scene1": (960, 720),
    "scene2": (960, 720),
    "scene3": (960, 720),
}

ART_ALT = {
    "en": {
        "hero": "A blue mine cart charging through an orange canyon.",
        "scene1": "A goggle-wearing bear in a cart beside a wooden crate in a lantern-lit cavern.",
        "scene2": "A blue mine cart racing toward a rock in a bright orange canyon.",
        "scene3": "A dizzy cart, wooden crates, and a rock inside a glowing mine tunnel.",
        "og": "A blue mine cart, wooden crates, and a rock in an orange, lantern-lit cavern.",
    },
    "ko": {
        "hero": "주황색 협곡을 힘차게 달리는 파란 광차.",
        "scene1": "랜턴이 밝힌 동굴에서 나무 상자 옆을 달리는 고글을 쓴 곰의 광차.",
        "scene2": "밝은 주황색 협곡에서 바위를 향해 질주하는 파란 광차.",
        "scene3": "빛나는 광산 갱도 안의 어지러운 광차와 나무 상자, 바위.",
        "og": "주황색 랜턴 조명이 있는 동굴 속 파란 광차와 나무 상자, 바위.",
    },
    "ja": {
        "hero": "オレンジ色の峡谷を力強く進む青いトロッコ。",
        "scene1": "ランプに照らされた洞窟で、木箱のそばを走るゴーグルを着けたクマのトロッコ。",
        "scene2": "明るいオレンジ色の峡谷で岩に向かって疾走する青いトロッコ。",
        "scene3": "輝く鉱山の坑道にある、目を回したトロッコと木箱、岩。",
        "og": "オレンジ色のランプに照らされた洞窟にある青いトロッコと木箱、岩。",
    },
    "zh-Hant": {
        "hero": "藍色礦車在橘色峽谷中全力奔馳。",
        "scene1": "戴護目鏡的熊搭著礦車，經過燈籠照亮的洞穴裡的木箱。",
        "scene2": "藍色礦車在明亮的橘色峽谷中朝岩石疾馳。",
        "scene3": "閃亮礦坑隧道裡頭暈的礦車、木箱與岩石。",
        "og": "橘色燈籠照亮的洞穴裡，有藍色礦車、木箱與岩石。",
    },
    "es": {
        "hero": "Una vagoneta azul avanza con fuerza por un cañón naranja.",
        "scene1": "Un oso con gafas pasa en su vagoneta junto a una caja de madera en una caverna iluminada por faroles.",
        "scene2": "Una vagoneta azul corre hacia una roca en un luminoso cañón naranja.",
        "scene3": "Una vagoneta mareada, cajas de madera y una roca dentro de un túnel de mina brillante.",
        "og": "Una vagoneta azul, cajas de madera y una roca en una caverna naranja iluminada por faroles.",
    },
    "pt-BR": {
        "hero": "Um carrinho de mina azul avança com força por um cânion laranja.",
        "scene1": "Um urso de óculos passa de carrinho por uma caixa de madeira em uma caverna iluminada por lanternas.",
        "scene2": "Um carrinho de mina azul corre em direção a uma rocha em um cânion laranja e iluminado.",
        "scene3": "Um carrinho tonto, caixas de madeira e uma rocha dentro de um túnel de mina brilhante.",
        "og": "Um carrinho de mina azul, caixas de madeira e uma rocha em uma caverna laranja iluminada por lanternas.",
    },
    "fr": {
        "hero": "Un wagonnet bleu fonce dans un canyon orange.",
        "scene1": "Un ours à lunettes passe en wagonnet près d'une caisse en bois dans une caverne éclairée par des lanternes.",
        "scene2": "Un wagonnet bleu fonce vers un rocher dans un canyon orange lumineux.",
        "scene3": "Un wagonnet étourdi, des caisses en bois et un rocher dans une galerie de mine lumineuse.",
        "og": "Un wagonnet bleu, des caisses en bois et un rocher dans une caverne orange éclairée par des lanternes.",
    },
    "de": {
        "hero": "Eine blaue Lore rast kraftvoll durch eine orangefarbene Schlucht.",
        "scene1": "Ein Bär mit Schutzbrille fährt in seiner Lore an einer Holzkiste in einer lampionsbeleuchteten Höhle vorbei.",
        "scene2": "Eine blaue Lore rast in einer leuchtend orangefarbenen Schlucht auf einen Felsen zu.",
        "scene3": "Eine benommene Lore, Holzkisten und ein Fels in einem leuchtenden Minenstollen.",
        "og": "Eine blaue Lore, Holzkisten und ein Fels in einer orangefarbenen, lampionsbeleuchteten Höhle.",
    },
    "id": {
        "hero": "Kereta tambang biru melaju kencang di ngarai jingga.",
        "scene1": "Beruang berkacamata pelindung lewat dengan keretanya di samping peti kayu di gua yang disinari lentera.",
        "scene2": "Kereta tambang biru melaju menuju batu di ngarai jingga yang terang.",
        "scene3": "Kereta yang pusing, peti kayu, dan batu di dalam terowongan tambang yang bercahaya.",
        "og": "Kereta tambang biru, peti kayu, dan batu di gua jingga yang disinari lentera.",
    },
    "th": {
        "hero": "รถรางเหมืองสีน้ำเงินแล่นผ่านหุบเขาสีส้มอย่างแข็งแกร่ง",
        "scene1": "หมีสวมแว่นกลางถ้ำที่มีโคมไฟส่องสว่าง นั่งรถรางผ่านกล่องไม้",
        "scene2": "รถรางเหมืองสีน้ำเงินแล่นเข้าหาหินก้อนใหญ่ในหุบเขาสีส้มสดใส",
        "scene3": "รถรางที่เวียนหัว กล่องไม้ และหินในอุโมงค์เหมืองที่เรืองแสง",
        "og": "รถรางเหมืองสีน้ำเงิน กล่องไม้ และหินในถ้ำสีส้มที่มีโคมไฟส่องสว่าง",
    },
    "vi": "Hình tạm thời của Railthump",
    "tr": {
        "hero": "Mavi bir maden vagonu turuncu bir kanyonda güçlüce ilerliyor.",
        "scene1": "Fenerlerle aydınlatılan mağarada gözlüklü ayı, vagonuyla tahta sandığın yanından geçiyor.",
        "scene2": "Mavi maden vagonu aydınlık turuncu kanyonda bir kayaya doğru hızla ilerliyor.",
        "scene3": "Başı dönen vagon, tahta sandıklar ve kaya, ışıldayan maden tünelinin içinde.",
        "og": "Turuncu, fenerlerle aydınlatılan mağarada mavi maden vagonu, tahta sandıklar ve kaya.",
    },
}

ART_ALT["vi"] = {
    "hero": "Chiếc xe goòng xanh lao mạnh qua hẻm núi màu cam.",
    "scene1": "Gấu đeo kính ngồi xe goòng đi qua thùng gỗ trong hang động được đèn lồng chiếu sáng.",
    "scene2": "Xe goòng xanh lao về phía tảng đá trong hẻm núi màu cam rực rỡ.",
    "scene3": "Xe goòng chóng mặt, những thùng gỗ và tảng đá trong đường hầm mỏ sáng rực.",
    "og": "Xe goòng xanh, thùng gỗ và tảng đá trong hang động màu cam được đèn lồng chiếu sáng.",
}


def copy_for(lang):
    c = dict(COPY[lang])
    c["brand"] = BRAND[lang]
    c["task"] = TASKS[lang]
    return c


def mission_label(lang, mission):
    """The localized one-line goal for a mission, from the app's ARB wording.

    Uses rank + the goal phrase (crates/streak/dodge keep their baked-in 16/28)
    plus the localized seconds unit. No new facts are invented."""
    t = TASKS[lang]
    goal = t[mission["goal"]].replace("{count}", str(mission["count"]))
    seconds = t["seconds"].replace("{n}", str(mission["seconds"]))
    return f'{t["rank"].replace("{n}", str(mission["rank"]))} \u00b7 {goal} \u00b7 {seconds}'


def route(lang, page=""):
    prefix = "" if lang == "en" else lang + "/"
    return "/" + prefix + (page + "/" if page else "")


def legal_url(lang, page):
    # Korean uses the Korean company pages; every other language the English ones.
    base = LEGAL_ROOT + ("/ko" if lang == "ko" else "/en") + "/legal/" + page + "/"
    return base


def art_block(lang, key, css_class="art-hero"):
    path = ROOT / ART[key]
    rel = "/" + ART[key].removeprefix("public/")
    digest = hashlib.sha256(path.read_bytes()).hexdigest()[:12]
    width, height = ART_SIZE[key]
    loading = "eager" if key == "hero" else "lazy"
    priority = ' fetchpriority="high"' if key == "hero" else ""
    return (f'<img class="{css_class}" src="{rel}?v={digest}" alt="{esc(ART_ALT[lang][key])}" '
            f'width="{width}" height="{height}" loading="{loading}" decoding="async"{priority}>')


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
            f'<meta property="og:image:alt" content="{esc(ART_ALT[lang]["og"])}">'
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
        figcaptions = "".join(
            f'<figure>{art_block(lang, key, "art-scene")}'
            f'<figcaption>{esc(mission_label(lang, m))}</figcaption></figure>'
            for key, m in zip(("scene1", "scene2", "scene3"), MISSIONS, strict=True))
        body = (
            f'<section class="hero"><div>'
            f'<p class="eyebrow">{esc(c["genre"])}</p>'
            f'<h1>{esc(c["tag"])}</h1>'
            f'<p>{esc(c["desc"])}</p>'
            f'<p class="store"><span class="badge">{esc(c["coming"])}</span></p>'
            f'<a class="button" href="{route(lang,"play")}">{esc(c["how"])}</a>'
            f'</div>{art_block(lang, "hero")}</section>'
            f'<section class="facts"><h2>{esc(c["how"])}</h2><ul>'
            f'<li>{esc(c["task"]["ready"])}</li>'
            f'<li>{esc(c["facts"])}</li>'
            f'<li>{esc(c["modes"])}</li>'
            f'</ul></section>'
            f'<section class="scenes">'
            f'<h2>{esc(c["task"]["missions"])}</h2>'
            f'<div class="scene-grid">'
            f'{figcaptions}'
            f'</div></section>'
            f'<section class="facts"><h2>{esc(c["modes"])}</h2><ul>'
            f'<li>{esc(c["task"]["endless"])}</li>'
            f'<li>{esc(c["task"]["note"])}</li>'
            f'</ul></section>'
        )
    elif page == "play":
        missions = "".join(
            f'<li>{esc(mission_label(lang, m))}</li>' for m in MISSIONS)
        body = (f'<article class="document"><h1>{esc(title)}</h1>'
                f'<p>{esc(c["task"]["ready"])}</p>'
                f'<ul>'
                f'<li>{esc(c["task"]["endless"])}</li>'
                f'{missions}'
                f'</ul>'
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
                f'<p><a href="mailto:{CONTACT}">{CONTACT}</a></p></article>')
    return (
        f'<!doctype html><html lang="{lang}"><head>{head_common(lang, page, full_title, desc, urls)}</head>'
        f'<body><header><a class="brand" href="{route(lang)}">● {esc(c["brand"])}</a>'
        f'<nav>{navigation}</nav>'
        f'<label class="sr-only" for="language">{esc(c["task"]["language"])}</label>'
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
