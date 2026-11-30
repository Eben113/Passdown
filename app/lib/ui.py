"""Visual layer: CSS and small HTML components for the Passdown app."""
from html import escape

from .seed import style

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@500;600;700&family=Inter:wght@400;500;600&display=swap');
html, body, [class*="css"], .stMarkdown, .stText, p, li, label, input, textarea, button { font-family: 'Inter', sans-serif; }
h1, h2, h3, .pd-display { font-family: 'Space Grotesk', sans-serif !important; letter-spacing: -0.5px; color: #13233F; }
.block-container { padding-top: 1.6rem; padding-bottom: 3rem; max-width: 1240px; }
footer, [data-testid="stDecoration"] { display: none !important; }
[data-testid="stSidebar"] { background: #13233F; }
[data-testid="stSidebar"] * { color: #E9EEF6 !important; }
[data-testid="stSidebar"] [data-baseweb="select"] * { color: #13233F !important; }
[data-testid="stSidebar"] .stButton button { background: transparent; border: 1px solid #3A527A; }

/* top navigation pills */
div[role="radiogroup"] { gap: 6px; flex-wrap: wrap; }
div[role="radiogroup"] > label { background: #FFFFFF; border: 1px solid #E3E1DA; border-radius: 999px; padding: 6px 16px 6px 12px; margin: 0 !important; }
div[role="radiogroup"] > label:has(input:checked) { background: #13233F; border-color: #13233F; }
div[role="radiogroup"] > label:has(input:checked) p { color: #FFFFFF !important; }
div[role="radiogroup"] > label > div:first-child { display: none; }
div[role="radiogroup"] p { font-weight: 600; font-size: 15px; }

.stButton > button { border-radius: 999px; font-weight: 600; border: 1px solid #E3E1DA; }
.stButton > button[kind="primary"] { border: none; }

/* cards */
.pd-card { background: #FFFFFF; border: 1px solid #ECEAE3; border-radius: 18px; padding: 20px 22px; }
.pd-hero { background: linear-gradient(120deg, #13233F 0%, #1F3A66 70%, #2A4C80 100%); color: #F7F5F0; border-radius: 22px; padding: 28px 32px; position: relative; overflow: hidden; }
.pd-hero h2 { color: #FFFFFF !important; font-size: 34px; margin: 4px 0 6px 0; }
.pd-hero p { color: #C9D6EA; font-size: 17px; margin: 0; }
.pd-hero .pd-eyebrow { color: #F5A46A; }
.pd-hero .pd-bar { background: rgba(255,255,255,0.15); border-radius: 99px; height: 10px; margin: 18px 0 8px 0; overflow: hidden; }
.pd-hero .pd-bar > div { background: #E8772E; height: 100%; border-radius: 99px; }
.pd-hero .pd-blob { position: absolute; right: -40px; top: -40px; width: 220px; height: 220px; border-radius: 50%; background: rgba(232,119,46,0.18); }
.pd-eyebrow { font-family: 'Space Grotesk', sans-serif; font-size: 12px; font-weight: 700; letter-spacing: 2px; text-transform: uppercase; color: #E8772E; }

.pd-tile { background: #FFFFFF; border: 1px solid #ECEAE3; border-radius: 18px; padding: 18px 20px; height: 100%; }
.pd-tile .v { font-family: 'Space Grotesk', sans-serif; font-size: 30px; font-weight: 700; color: #13233F; line-height: 1.1; }
.pd-tile .l { font-size: 13px; color: #5B6577; margin-top: 4px; }
.pd-tile .i { font-size: 20px; }

.pd-book { background: #FFFFFF; border: 1px solid #ECEAE3; border-radius: 18px; overflow: hidden; margin-bottom: 8px; }
.pd-cover { height: 118px; padding: 14px; display: flex; flex-direction: column; justify-content: space-between; position: relative; }
.pd-cover .s { font-family: 'Space Grotesk', sans-serif; font-weight: 700; font-size: 22px; color: #FFFFFF; letter-spacing: 1px; }
.pd-cover .c { font-size: 12px; font-weight: 600; color: rgba(255,255,255,0.9); background: rgba(0,0,0,0.18); padding: 2px 8px; border-radius: 99px; align-self: flex-start; }
.pd-cover .spine { position: absolute; left: 0; top: 0; bottom: 0; width: 8px; background: rgba(0,0,0,0.18); }
.pd-meta { padding: 12px 14px 14px 14px; }
.pd-meta .t { font-weight: 600; font-size: 15px; color: #13233F; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.pd-meta .p { font-family: 'Space Grotesk', sans-serif; font-size: 20px; font-weight: 700; color: #13233F; margin-top: 4px; }
.pd-meta .p s { font-family: 'Inter', sans-serif; font-size: 13px; color: #8A93A3; font-weight: 400; margin-left: 6px; }
.pd-meta .who { font-size: 12.5px; color: #5B6577; margin-top: 4px; }

.pd-chip { display: inline-block; font-size: 12px; font-weight: 600; padding: 3px 10px; border-radius: 99px; margin-right: 4px; }
.chip-new { background: #E7F0FD; color: #1757AC; }
.chip-good { background: #E3F5EE; color: #0B7A55; }
.chip-fair { background: #FFF2DE; color: #9A5B00; }
.chip-poor { background: #F6E7E7; color: #9B2C2C; }
.chip-swap { background: #EFE9FF; color: #5B3CC4; }
.chip-donate { background: #FCE8F1; color: #A32563; }
.chip-status-swap { background: #EFE9FF; color: #5B3CC4; }
.chip-status-used { background: #E3F5EE; color: #0B7A55; }
.chip-status-new { background: #F1F1EE; color: #5B6577; }

.pd-chain { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; margin: 10px 0 4px 0; }
.pd-node { display: flex; flex-direction: column; align-items: center; gap: 4px; min-width: 64px; }
.pd-av { width: 42px; height: 42px; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-weight: 700; color: #FFFFFF; font-family: 'Space Grotesk', sans-serif; }
.pd-node .n { font-size: 12px; color: #13233F; font-weight: 600; }
.pd-arrow { display: flex; flex-direction: column; align-items: center; font-size: 11px; color: #5B6577; max-width: 150px; text-align: center; }
.pd-arrow .a { font-size: 20px; color: #E8772E; line-height: 1; }

.pd-row { display: flex; align-items: center; justify-content: space-between; padding: 12px 0; border-bottom: 1px solid #F0EEE8; gap: 12px; }
.pd-row:last-child { border-bottom: none; }
.pd-row .left { display: flex; align-items: center; gap: 12px; min-width: 0; }
.pd-mini { width: 36px; height: 46px; border-radius: 6px; display: flex; align-items: flex-end; justify-content: center; padding-bottom: 4px; color: #FFFFFF; font-size: 9px; font-weight: 700; font-family: 'Space Grotesk', sans-serif; flex: none; }
.pd-row .t { font-weight: 600; color: #13233F; font-size: 15px; }
.pd-row .d { font-size: 12.5px; color: #5B6577; }
.pd-row .amt { font-family: 'Space Grotesk', sans-serif; font-weight: 700; color: #13233F; white-space: nowrap; }

.pd-banner { background: #FFF4EC; border: 1px solid #F8D9C2; border-radius: 16px; padding: 14px 18px; color: #7A3E12; font-size: 14px; }
.pd-why { background: #FFFFFF; border-left: 4px solid #E8772E; border-radius: 12px; padding: 14px 18px; }
.pd-why .v { font-family: 'Space Grotesk', sans-serif; font-size: 28px; font-weight: 700; color: #13233F; }
.pd-why .l { font-size: 13px; color: #5B6577; }
.pd-balance { background: linear-gradient(120deg, #E8772E, #F29A5B); color: #13233F; border-radius: 22px; padding: 26px 30px; }
.pd-balance .v { font-family: 'Space Grotesk', sans-serif; font-size: 46px; font-weight: 700; color: #13233F; }
.pd-balance .l { font-size: 14px; color: #3B2A1D; }
.pd-logo { font-family: 'Space Grotesk', sans-serif; font-size: 28px; font-weight: 700; color: #FFFFFF; }
.pd-logo span { color: #E8772E; }
.pd-me { display: flex; gap: 12px; align-items: center; background: rgba(255,255,255,0.06); border-radius: 14px; padding: 12px; margin: 10px 0 14px 0; }
.pd-demo { font-size: 12px; color: #9FB0C9 !important; }
</style>
"""

AV_COLOURS = ["#E8772E", "#257DE0", "#00A383", "#7B5CE6", "#D9467A", "#C98A00"]


def av_colour(name):
    return "#13233F" if name == "You" else AV_COLOURS[sum(map(ord, name)) % len(AV_COLOURS)]


def tile(icon, value, label):
    return f'<div class="pd-tile"><div class="i">{icon}</div><div class="v">{escape(str(value))}</div><div class="l">{escape(label)}</div></div>'


def book_card(l, money, new_price):
    colour, short = style(l["subject"])
    chip = f'<span class="pd-chip chip-{l["condition"]}">{l["condition"].title()}</span>'
    if l.get("mode") == "swap":
        chip += '<span class="pd-chip chip-swap">Swap</span>'
    if l.get("mode") == "donate":
        price = '<div class="p">Free <s>donation</s></div>'
        chip += '<span class="pd-chip chip-donate">Free</span>'
    else:
        price = f'<div class="p">{money(l["price"])}<s>{money(new_price)}</s></div>'
    return (f'<div class="pd-book"><div class="pd-cover" style="background:{colour}"><div class="spine"></div>'
            f'<span class="c">{escape(l["class"])}</span><span class="s">{escape(short)}</span></div>'
            f'<div class="pd-meta"><div class="t" title="{escape(l["subject"])}">{escape(l["subject"])}</div>'
            f'<div style="margin-top:6px">{chip}</div>{price}'
            f'<div class="who">{escape(l["seller"])} · {escape(l["area"])} · {l["km"]} km</div></div></div>')


def chain(steps):
    parts = []
    for i, s in enumerate(steps):
        parts.append(f'<div class="pd-node"><div class="pd-av" style="background:{av_colour(s["from"])}">{escape(s["from"][0])}</div>'
                     f'<div class="n">{escape(s["from"])}</div></div>')
        parts.append(f'<div class="pd-arrow"><span class="a">→</span>{escape(s["book"])}</div>')
    last = steps[0]["from"]
    parts.append(f'<div class="pd-node"><div class="pd-av" style="background:{av_colour(last)}">{escape(last[0])}</div>'
                 f'<div class="n">{escape(last)}</div></div>')
    return '<div class="pd-chain">' + "".join(parts) + "</div>"


def row(subject, title, detail, amount_html, chip_html=""):
    colour, short = style(subject)
    return (f'<div class="pd-row"><div class="left"><div class="pd-mini" style="background:{colour}">{escape(short[:5])}</div>'
            f'<div><div class="t">{escape(title)} {chip_html}</div><div class="d">{escape(detail)}</div></div></div>'
            f'<div class="amt">{amount_html}</div></div>')


def chip(text, kind):
    return f'<span class="pd-chip chip-{kind}">{escape(text)}</span>'
