"""Visual building blocks: styles, hero banner, KPI cards and the theme switch.

Any text placed inside HTML goes through escape(), so a complaint can never
inject code into the page.
"""
import base64
import random
from html import escape

import streamlit as st

# light-dark() uses the first colour in the light theme and the second in the dark theme.
STYLES = """<style>
.stApp {
  --card: light-dark(#FFFFFF, #13201F);
  --line: light-dark(#D5DFDD, #263836);
  --muted: light-dark(#556663, #9DB0AD);
  --teal: light-dark(#0B6B64, #4FC4B8);
  --teal-soft: light-dark(#DDF0ED, #16322F);
  --red: light-dark(#B3261E, #FF9A91);
  --red-soft: light-dark(#FBE5E3, #3D1B18);
  --amber: light-dark(#8A5200, #F5BE6B);
  --amber-soft: light-dark(#FCEFD9, #38290F);
  --grey: light-dark(#4C5B59, #A9BAB7);
  --grey-soft: light-dark(#E8EEEC, #21302E);
  --shadow: light-dark(0 1px 2px rgb(18 33 31 / .05), none);
}
[data-testid="stMainBlockContainer"] { padding-top: 4.6rem; max-width: 1180px; }
[class*="st-key-card"], [data-testid="stForm"], [data-testid="stMetric"] { background: var(--card); }
.ms { font-family: "Material Symbols Rounded"; font-size: 1.35rem; line-height: 1;
      font-weight: 400; font-style: normal; text-transform: none; white-space: nowrap; }

/* Hero: stays deep green in both themes */
.st-key-hero { position: relative; overflow: hidden; border-radius: 20px; color-scheme: dark;
  background: linear-gradient(105deg, #072B29 0%, #0B4A45 62%, #0E5C55 100%);
  padding: 2.6rem 2.8rem 2.4rem; gap: 1.3rem; }
.hero h1 { color: #FFFFFF; font-family: "Anek Devanagari", sans-serif; font-weight: 800; font-size: clamp(2.1rem, 4.6vw, 3.5rem); line-height: 1.08;
  letter-spacing: -.01em; margin: 0; padding: 0; max-width: 13em; text-wrap: balance; }
.hero h1 em { font-style: normal; color: #FFB84D; }
.hero p { color: #C9E0DC; font-size: 1.06rem; line-height: 1.55; max-width: 33rem; margin: .9rem 0 0; }
.hero.small h1 { font-size: clamp(1.9rem, 3.6vw, 2.6rem); }
.hero-top { display: flex; justify-content: space-between; align-items: center; gap: 1rem;
  flex-wrap: wrap; margin-bottom: 1.5rem; position: relative; z-index: 2; }
.status { display: inline-flex; align-items: center; gap: .5rem; color: #DCEDEA; font-size: .88rem; font-weight: 500; }
.status i { width: .55rem; height: .55rem; border-radius: 50%; background: #5BE0A6; }
.status.off i { background: #FFB84D; }
.switch { display: inline-flex; padding: 3px; border-radius: 99px; background: rgb(255 255 255 / .12); }
.switch button { border: 0; background: transparent; color: #DCEDEA; font: 500 .85rem Inter, sans-serif;
  display: inline-flex; gap: .35rem; align-items: center; padding: .38rem .8rem; border-radius: 99px; cursor: pointer; }
.switch button .ms { font-size: 1.05rem; }
.switch button:hover { background: rgb(255 255 255 / .12); }
.switch button:focus-visible { outline: 2px solid #FFB84D; outline-offset: 2px; }
.stApp[data-jan-theme="light"] .switch [data-pick="Light"],
.stApp[data-jan-theme="dark"] .switch [data-pick="Dark"] { background: #FFFFFF; color: #072B29; }
.st-key-hero:has(.hero.big) { background: HERO_ART right bottom / auto 90% no-repeat, linear-gradient(105deg, #072B29 0%, #0B4A45 62%, #0E5C55 100%); }
.st-key-hero > * { position: relative; z-index: 1; }
.st-key-hero [class*="st-key-hero_second"] button { background: transparent; border-color: rgb(255 255 255 / .45); color: #FFFFFF; }
.st-key-hero [class*="st-key-hero_second"] button:hover { background: rgb(255 255 255 / .12); }
.st-key-hero [class*="st-key-hero_main"] button { background: #FFB84D; border-color: #FFB84D; color: #2B1B00; }
.st-key-hero [class*="st-key-hero_main"] button:hover { background: #FFC772; border-color: #FFC772; }

/* KPI cards */
.kpis { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 1rem; }
.kpi { background: var(--card); border: 1px solid var(--line); border-radius: 16px;
  padding: 1.15rem 1.2rem; box-shadow: var(--shadow); }
.kpi .chip { width: 2.5rem; height: 2.5rem; border-radius: 12px; display: grid; place-items: center; }
.kpi b { display: block; font: 800 2.3rem/1 "Anek Devanagari", sans-serif; margin-top: .95rem;
  font-variant-numeric: tabular-nums; }
.kpi span.name { display: block; font-weight: 600; margin-top: .3rem; }
.kpi small { display: block; color: var(--muted); font-size: .84rem; margin-top: .15rem; line-height: 1.4; }
.teal { color: var(--teal); background: var(--teal-soft); }
.red { color: var(--red); background: var(--red-soft); }
.amber { color: var(--amber); background: var(--amber-soft); }
.grey { color: var(--grey); background: var(--grey-soft); }

/* Priority cards */
.tops { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 1rem; }
.top { background: var(--card); border: 1px solid var(--line); border-radius: 16px;
  padding: 1.2rem 1.25rem 1.25rem; box-shadow: var(--shadow); }
.top-row { display: flex; justify-content: space-between; align-items: center; }
.pill { display: inline-flex; align-items: center; gap: .3rem; border-radius: 99px;
  padding: .22rem .65rem .22rem .5rem; font-size: .82rem; font-weight: 600; }
.pill .ms { font-size: 1rem; }
.top .score { color: var(--muted); font-size: .84rem; }
.top h4 { font: 700 1.3rem/1.2 "Anek Devanagari", sans-serif; margin: .95rem 0 0; padding: 0; }
.top .where { color: var(--muted); margin: .1rem 0 0; }
.meter { height: 8px; border-radius: 99px; background: var(--grey-soft); margin: 1rem 0 .6rem; display: flex; overflow: hidden; gap: 2px; }
.meter i { background: light-dark(#C9403A, #E8655C); }
.meter u { background: light-dark(#9DB7B3, #4C6B67); }
.top small { color: var(--muted); font-size: .84rem; }

/* Action brief */
.brief h4 { font: 700 1.35rem/1.2 "Anek Devanagari", sans-serif; margin: .7rem 0 .35rem; padding: 0; }
.brief p { margin: 0; line-height: 1.55; }
.brief ol { list-style: none; margin: 1.1rem 0 0; padding: 0; counter-reset: s; display: grid; gap: .75rem; }
.brief li { counter-increment: s; display: grid; grid-template-columns: 1.75rem 1fr; gap: .7rem; line-height: 1.5; margin: 0; }
.brief li::before { content: counter(s); width: 1.75rem; height: 1.75rem; border-radius: 50%; display: grid;
  place-items: center; font-weight: 700; font-size: .85rem; color: var(--teal); background: var(--teal-soft); }
.voice { border-bottom: 1px solid var(--line); padding: .85rem 0; line-height: 1.55; }
.voice:last-child { border-bottom: 0; }
.voice div { display: flex; gap: .45rem; margin-bottom: .45rem; flex-wrap: wrap; }

/* Sign-in panel */
.perk { display: grid; grid-template-columns: 2.5rem 1fr; gap: .9rem; margin-top: 1.25rem; }
.perk .chip { width: 2.5rem; height: 2.5rem; border-radius: 12px; display: grid; place-items: center; }
.perk b { display: block; } .perk span.t { color: var(--muted); line-height: 1.5; }

@media (max-width: 820px) {
  .kpis { grid-template-columns: repeat(2, minmax(0, 1fr)); gap: .7rem; }
  .tops { grid-template-columns: 1fr; gap: .7rem; }
  .st-key-hero { padding: 1.6rem 1.3rem 1.6rem; border-radius: 16px; }
  .st-key-hero:has(.hero.big) { background: linear-gradient(105deg, #072B29 0%, #0B4A45 62%, #0E5C55 100%); }
  .kpi { padding: 1rem; } .kpi b { font-size: 1.9rem; }
}
</style>"""

# The switch presses Streamlit's own theme buttons, so tables and charts change too.
THEME_SCRIPT = """<script>
if (!window.janTheme) {
  window.janTheme = true;
  const app = () => document.querySelector('.stApp');
  const mark = () => { const a = app(); if (a) {
    const now = getComputedStyle(a).colorScheme.includes('dark') ? 'dark' : 'light';
    if (a.dataset.janTheme !== now) a.dataset.janTheme = now; } };
  setInterval(mark, 300); mark();
  document.addEventListener('click', (event) => {
    const button = event.target.closest('[data-pick]');
    if (!button) return;
    const menu = document.querySelector('[data-testid="stMainMenuButton"]');
    if (!menu) return;
    menu.click();
    let tries = 0;
    const wait = setInterval(() => {
      const item = document.querySelector('[data-testid="stMainMenuItem-theme-' + button.dataset.pick + '"]');
      if (item) { item.click(); clearInterval(wait);
        setTimeout(() => { if (menu.getAttribute('aria-expanded') === 'true') menu.click(); mark(); }, 60); }
      else if (++tries > 40) clearInterval(wait);
    }, 25);
  });
}
</script>"""

LEVEL_STYLE = {"Critical": ("red", "error"), "High": ("amber", "warning"), "Normal": ("grey", "check_circle")}


def icon(name):
    return f'<span class="ms" aria-hidden="true">{name}</span>'


def pill(text, color, icon_name):
    return f'<span class="pill {color}">{icon(icon_name)}{escape(text)}</span>'


def level_pill(level):
    color, name = LEVEL_STYLE[level]
    return pill(level, color, name)


def apply_styles():
    st.html(STYLES.replace("HERO_ART", _hero_art()) + THEME_SCRIPT, unsafe_allow_javascript=True)


def _hero_art():
    """Many scattered complaints on the left become a few bright signals on the right."""
    rng = random.Random(4)
    parts = []
    for _ in range(150):
        x = 70 + rng.random() * 330
        spread = 190 * (1 - x / 460)
        y = 210 + rng.uniform(-spread, spread)
        parts.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{rng.uniform(1.6, 3.6):.1f}" '
                     f'fill="#8FD3CA" opacity="{0.18 + x / 900:.2f}"/>')
    for x, y, r in ((452, 128, 17), (500, 222, 23), (440, 312, 14)):
        for ring, fade in ((2.1, .30), (3.2, .15)):
            parts.append(f'<circle cx="{x}" cy="{y}" r="{r * ring:.0f}" fill="none" '
                         f'stroke="#FFB84D" stroke-width="1.5" opacity="{fade}"/>')
        parts.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="#FFB84D"/>')
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="580" height="420" viewBox="0 0 580 420">'
           + "".join(parts) + "</svg>")
    return f'url("data:image/svg+xml;base64,{base64.b64encode(svg.encode()).decode()}")'


def hero(title_html, text, online, small=False):
    """title_html must be written by us. Never pass text typed by a visitor."""
    status = ('<span class="status"><i></i>Live from Snowflake</span>' if online
              else '<span class="status off"><i></i>Offline copy</span>')
    switch = ('<div class="switch" role="group" aria-label="Theme">'
              f'<button type="button" data-pick="Light">{icon("light_mode")}Light</button>'
              f'<button type="button" data-pick="Dark">{icon("dark_mode")}Dark</button></div>')
    st.html(f'<div class="hero {"small" if small else "big"}"><div class="hero-top">{status}{switch}</div>'
            f"<h1>{title_html}</h1><p>{escape(text)}</p></div>")


def kpi_cards(cards):
    """cards: list of (icon, colour, value, name, note)"""
    html = "".join(
        f'<div class="kpi"><div class="chip {color}">{icon(name)}</div>'
        f"<b>{escape(str(value))}</b><span class='name'>{escape(label)}</span><small>{escape(note)}</small></div>"
        for name, color, value, label, note in cards)
    st.html(f'<div class="kpis">{html}</div>')


def priority_cards(rows):
    html = ""
    for row in rows:
        safe = row["complaints"] - row["safety_complaints"]
        html += (
            f'<div class="top"><div class="top-row">{level_pill(row["level"])}'
            f'<span class="score">Score {row["priority_score"]}</span></div>'
            f'<h4>{escape(row["category"])}</h4><p class="where">{escape(row["place"])}</p>'
            f'<div class="meter"><i style="flex:{row["safety_complaints"]}"></i><u style="flex:{safe}"></u></div>'
            f'<small>{row["safety_complaints"]} of {row["complaints"]} complaints mention a safety risk</small></div>')
    st.html(f'<div class="tops">{html}</div>')


def brief_card(brief, level):
    steps = "".join(f"<li>{escape(step)}</li>" for step in brief["steps"])
    st.html(f'<div class="brief">{level_pill(level)} {pill(brief["deadline"], "teal", "schedule")}'
            f'<h4>{escape(brief["title"])}</h4><p>{escape(brief["summary"])}</p><ol>{steps}</ol></div>')


def voices(groups):
    """groups: list of (number of reports, has safety risk, example text)"""
    html = ""
    for count, unsafe, text in groups:
        tags = pill(f"{count} report{'s' if count != 1 else ''}", "grey", "group")
        if unsafe:
            tags += pill("Safety risk", "red", "error")
        html += f'<div class="voice"><div>{tags}</div>{escape(text)}</div>'
    st.html(html)


def perks(items):
    st.html("".join(
        f'<div class="perk"><div class="chip teal">{icon(name)}</div>'
        f'<div><b>{escape(title)}</b><span class="t">{escape(text)}</span></div></div>'
        for name, title, text in items))
