from __future__ import annotations

import hashlib
import hmac
import re
import time
import uuid
from io import BytesIO
from urllib.parse import quote

import requests
import streamlit as st
from PIL import Image, UnidentifiedImageError


CATEGORIES = ["jerseys", "gym outfits", "balls", "ladders", "football boots", "others"]
IMAGE_BUCKET = "product-images"
MAX_IMAGE_BYTES = 5 * 1024 * 1024
IMAGE_TYPES = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}

st.set_page_config(
    page_title="Trinixan Sports | Kampala",
    page_icon="🏆",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
    <style>
      :root { --ink:#f5f6f8; --muted:#aab2c0; --accent:#f2a65a; --accent-soft:#ffd19a; --night:#08090b; --wa:#20c968; }
      html { scroll-behavior:smooth; }
      .stApp { background:radial-gradient(ellipse at 14% 0%,rgba(80,87,101,.12),transparent 32%),linear-gradient(145deg,#070809 0%,#0b0d10 56%,#111317 100%); color:var(--ink); font-family:Inter,system-ui,-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif; }
      .block-container { max-width:1320px; padding-top:1.5rem; padding-bottom:4rem; }
      [data-testid="stHeader"] { background:rgba(9,11,16,.78); }
      .brand { color:#f5f6f8; font-family:'Trebuchet MS',Arial,sans-serif; font-size:1.1rem; font-weight:700; letter-spacing:.14em; display:flex; align-items:center; gap:.55rem; }
      .brand span:not(.brand-trophy) { color:var(--accent); }
      .brand-badge { width:36px; height:36px; display:inline-grid; place-items:center; flex:0 0 36px; border-radius:12px; background:linear-gradient(145deg,rgba(255,224,183,.16),rgba(242,166,90,.055) 58%,rgba(255,255,255,.035)); border:1px solid rgba(242,166,90,.52); box-shadow:0 5px 18px rgba(242,166,90,.13),inset 0 1px 0 rgba(255,255,255,.18); position:relative; overflow:hidden; }
      .brand-badge:after { content:''; position:absolute; inset:1px; border-radius:10px; border:1px solid rgba(255,255,255,.055); pointer-events:none; }
      .brand-badge svg { width:21px; height:21px; stroke:#ffd19a; fill:none; stroke-width:1.65; stroke-linecap:round; stroke-linejoin:round; filter:drop-shadow(0 0 5px rgba(242,166,90,.35)); }
      .brand-badge { animation:badge-glow 4s ease-in-out infinite; }
      @keyframes badge-glow { 0%,100% { box-shadow:0 5px 18px rgba(242,166,90,.13),inset 0 1px 0 rgba(255,255,255,.18); } 50% { box-shadow:0 6px 23px rgba(242,166,90,.24),inset 0 1px 0 rgba(255,255,255,.22); } }
      .hero { isolation:isolate; border:1px solid rgba(255,255,255,.12); border-radius:30px; padding:clamp(2.2rem,7vw,6rem); margin:1.2rem 0 2.8rem;
        background:radial-gradient(circle at 82% 16%,rgba(242,166,90,.13),transparent 28%),radial-gradient(circle at 8% 100%,rgba(76,91,122,.22),transparent 38%),linear-gradient(125deg,rgba(17,20,29,.98),rgba(14,17,25,.96) 58%,rgba(24,28,39,.98));
        box-shadow:0 28px 90px rgba(0,0,0,.38),inset 0 1px 0 rgba(255,255,255,.09); backdrop-filter:blur(18px); color:#fff; position:relative; overflow:hidden; }
      .hero:before { content:''; position:absolute; inset:0; z-index:-1; opacity:.16; background:linear-gradient(115deg,transparent 35%,rgba(255,255,255,.13) 50%,transparent 66%); }
      .hero:after { content:'TS'; position:absolute; right:5%; bottom:-.28em; z-index:-1; font-family:'Trebuchet MS',Arial,sans-serif; font-size:clamp(10rem,25vw,21rem); font-weight:700; letter-spacing:-.1em; line-height:1; color:rgba(255,209,154,.045); -webkit-text-stroke:1px rgba(255,209,154,.075); pointer-events:none; }
      @media (prefers-reduced-motion:no-preference) { .brand-badge { animation:badge-glow 4s ease-in-out infinite; } }
      .eyebrow { display:inline-flex; align-items:center; gap:.55rem; color:#ffd19a; background:rgba(242,166,90,.09); border:1px solid rgba(242,166,90,.25); border-radius:999px; padding:.55rem .9rem; font-weight:700; text-transform:uppercase; letter-spacing:.12em; font-size:.72rem; }
      .hero h1 { font-family:'Trebuchet MS',Arial,sans-serif; font-size:clamp(2.65rem,6.2vw,5.25rem); font-weight:700; color:#fbfcff; line-height:1.08; margin:1.25rem 0 1.05rem; letter-spacing:-.045em; max-width:850px; text-wrap:balance; }
      .hero h1 span { color:#f4b66f; background:linear-gradient(90deg,#ffe0b7,#f2a65a 60%,#e9c18e); -webkit-background-clip:text; background-clip:text; -webkit-text-fill-color:transparent; }
      .hero p { color:#c4cad5; font-family:Inter,system-ui,-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif; font-size:clamp(1rem,1.5vw,1.12rem); line-height:1.8; max-width:610px; }
      .hero-actions { display:flex; flex-wrap:wrap; gap:.8rem; margin-top:1.8rem; position:relative; z-index:2; }
      .hero-btn { display:inline-flex; align-items:center; justify-content:center; padding:.9rem 1.35rem; border-radius:999px; font-family:Inter,system-ui,-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif; font-size:.94rem; font-weight:700; text-decoration:none!important; transition:all .2s ease; }
      .hero-btn.primary { background:linear-gradient(110deg,#ffd19a,#efa454); color:#17120d!important; box-shadow:0 10px 30px rgba(242,166,90,.17); }
      .hero-btn.secondary { color:#f3f4f7!important; background:rgba(255,255,255,.055); border:1px solid rgba(255,255,255,.19); backdrop-filter:blur(12px); }
      .hero-btn:hover { transform:translateY(-3px); box-shadow:0 14px 34px rgba(242,166,90,.17); }
      .hero-stage { --hero-image:none; position:relative; isolation:isolate; min-height:360px; display:flex; align-items:center; overflow:hidden; border:1px solid rgba(255,255,255,.14); border-radius:28px; margin:1.2rem 0 .75rem; padding:clamp(2rem,5.4vw,4.7rem); background:#10131a; box-shadow:0 28px 85px rgba(0,0,0,.42),inset 0 1px 0 rgba(255,255,255,.12); }
      .hero-stage:before { content:''; position:absolute; inset:0; z-index:-2; background-image:var(--hero-image); background-size:cover; background-position:center 42%; transform:scale(1.025); animation:hero-drift 18s ease-in-out infinite alternate; }
      .hero-stage:after { content:''; position:absolute; inset:0; z-index:-1; background:linear-gradient(90deg,rgba(5,7,12,.96) 0%,rgba(5,7,12,.86) 36%,rgba(5,7,12,.36) 70%,rgba(5,7,12,.16) 100%),linear-gradient(0deg,rgba(5,7,12,.35),transparent 45%); }
      .hero-content { max-width:690px; animation:hero-enter .65s cubic-bezier(.2,.75,.25,1) both; }
      .hero-kicker { display:inline-flex; align-items:center; gap:.55rem; padding:.52rem .82rem; border:1px solid rgba(255,190,119,.38); border-radius:999px; background:rgba(12,14,20,.48); color:#ffd19a; font-size:.7rem; font-weight:800; letter-spacing:.15em; text-transform:uppercase; backdrop-filter:blur(12px); }
      .hero-stage h1 { color:#fff; font-family:'Trebuchet MS',Arial,sans-serif; font-size:clamp(2.45rem,5.6vw,4.8rem); line-height:1.03; letter-spacing:-.055em; font-weight:700; margin:1.1rem 0 .9rem; max-width:700px; text-wrap:balance; }
      .hero-stage h1 span { color:#ff9b3d; background:linear-gradient(90deg,#ffd19a,#ff8127 78%); -webkit-background-clip:text; background-clip:text; -webkit-text-fill-color:transparent; }
      .hero-stage p { color:rgba(246,248,252,.84); font-size:clamp(.98rem,1.4vw,1.1rem); line-height:1.75; max-width:570px; margin:0; }
      .hero-actions { display:flex; flex-wrap:wrap; gap:.75rem; margin-top:1.55rem; }
      .hero-btn { display:inline-flex; align-items:center; justify-content:center; padding:.88rem 1.25rem; border-radius:999px; font-family:Inter,system-ui,-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif; font-size:.9rem; font-weight:800; text-decoration:none!important; transition:transform .2s ease,box-shadow .2s ease,background .2s ease; }
      .hero-btn.primary { color:#17120d!important; background:linear-gradient(110deg,#ffd19a,#f47c20); box-shadow:0 9px 28px rgba(244,124,32,.28),inset 0 1px 0 rgba(255,255,255,.42); }
      .hero-btn.secondary { color:#fff!important; background:rgba(255,255,255,.09); border:1px solid rgba(255,255,255,.28); backdrop-filter:blur(12px); }
      .hero-btn:hover { transform:translateY(-3px); box-shadow:0 13px 34px rgba(244,124,32,.24); }
      .hero-controls { display:flex; align-items:center; justify-content:center; gap:.85rem; margin:0 0 2.35rem; }
      .hero-controls [data-testid="stButton"] button { min-height:2.35rem; width:2.65rem; padding:0; border-radius:999px; background:rgba(255,255,255,.055); border:1px solid rgba(255,255,255,.16); color:#f7f7f7; }
      .hero-controls [data-testid="stButton"] button:hover { border-color:rgba(255,177,100,.72); background:rgba(242,145,62,.16); }
      .hero-counter { color:#aeb6c4; font-size:.78rem; letter-spacing:.14em; font-weight:800; text-align:center; padding-top:.55rem; }
      .hero-counter strong { color:#ffd19a; }
      @keyframes hero-drift { from { transform:scale(1.025) translateX(0); } to { transform:scale(1.085) translateX(-.5%); } }
      @keyframes hero-enter { from { opacity:0; transform:translateY(12px); } to { opacity:1; transform:translateY(0); } }
      @media (max-width:700px) { .hero-stage { min-height:390px; border-radius:22px; padding:1.8rem 1.35rem; } .hero-stage:after { background:linear-gradient(90deg,rgba(5,7,12,.94),rgba(5,7,12,.64)),linear-gradient(0deg,rgba(5,7,12,.42),transparent); } .hero-stage h1 { font-size:clamp(2.25rem,11vw,3.4rem); } .hero-actions { align-items:stretch; } .hero-btn { width:100%; } }
      @media (prefers-reduced-motion:reduce) { .hero-stage:before,.hero-content { animation:none!important; } }
      [data-testid="stRadio"] > div[role="radiogroup"] { display:flex; flex-wrap:wrap; gap:.35rem; padding:.38rem; border:1px solid rgba(255,255,255,.10); border-radius:999px; background:rgba(255,255,255,.035); }
      [data-testid="stRadio"] > div[role="radiogroup"] label { border-radius:999px; padding:.42rem .9rem; transition:background .18s ease,color .18s ease; }
      [data-testid="stRadio"] > div[role="radiogroup"] label:has(input:checked) { background:linear-gradient(110deg,#ffd19a,#f47c20); color:#17120d!important; }
      [data-testid="stRadio"] > div[role="radiogroup"] label:has(input:checked) p { color:#17120d!important; font-weight:800; }
      .contact-panel { margin-top:1.5rem; }
      .section-title { color:#f5f6f8; font-family:'Trebuchet MS',Arial,sans-serif; font-size:1.9rem; font-weight:700; letter-spacing:-.035em; margin:1.8rem 0 .2rem; }
      .section-subtitle { color:#aab2c0; margin-bottom:1.2rem; }
      [data-testid="stVerticalBlockBorderWrapper"] { background:rgba(255,255,255,.045); border:1px solid rgba(255,255,255,.11); border-radius:22px; box-shadow:0 14px 38px rgba(0,0,0,.19); backdrop-filter:blur(16px); }
      [data-testid="stMarkdownContainer"] p, [data-testid="stCaptionContainer"] { color:#c0c6d1; }
      [data-testid="stRadio"] label, [data-testid="stSelectbox"] label, [data-testid="stTextInput"] label, [data-testid="stNumberInput"] label { color:#e0e4eb!important; }
      div.stButton > button, div.stFormSubmitButton > button, div.stLinkButton > a { border-radius:999px; font-weight:700; border:1px solid rgba(255,255,255,.16); transition:all .18s ease; }
      div.stButton > button[kind="primary"], div.stFormSubmitButton > button[kind="primary"] { background:linear-gradient(110deg,#ffd19a,#efa454); color:#17120d; border:0; }
      /* WhatsApp actions: premium emerald, a glass highlight and a restrained lift. */
      [data-testid="stLinkButton"] a, div.stLinkButton > a { position:relative; overflow:hidden; background:linear-gradient(112deg,#20c875 0%,#13a957 54%,#0d8d49 100%)!important; color:#04150b!important; border:1px solid rgba(124,255,180,.48)!important; border-radius:999px!important; font-weight:800!important; letter-spacing:.015em; min-height:3.05rem; box-shadow:0 7px 22px rgba(18,190,96,.2),inset 0 1px 0 rgba(255,255,255,.28),inset 0 -1px 0 rgba(0,0,0,.12)!important; transition:transform .22s ease,box-shadow .22s ease,filter .22s ease!important; }
      [data-testid="stLinkButton"] a:before, div.stLinkButton > a:before { content:''; position:absolute; inset:1px 1px auto; height:48%; border-radius:999px 999px 55% 55%; background:linear-gradient(180deg,rgba(255,255,255,.2),rgba(255,255,255,0)); pointer-events:none; }
      [data-testid="stLinkButton"] a:hover, div.stLinkButton > a:hover { background:linear-gradient(112deg,#35e58a 0%,#18bf66 54%,#109d52 100%)!important; color:#031109!important; transform:translateY(-2px); filter:saturate(1.08); box-shadow:0 12px 28px rgba(18,190,96,.3),inset 0 1px 0 rgba(255,255,255,.34)!important; }
      [data-testid="stLinkButton"] a:active, div.stLinkButton > a:active { transform:translateY(0) scale(.99); }
      [data-testid="stLinkButton"] a:focus-visible, div.stLinkButton > a:focus-visible { outline:2px solid #f5f6f8!important; outline-offset:3px; }
      div.stButton > button:hover, div.stFormSubmitButton > button:hover { transform:translateY(-2px); box-shadow:0 10px 26px rgba(242,166,90,.15); }
      .price { color:#ffc17e; font-size:1.25rem; font-weight:800; }
      .contact-panel { border-radius:22px; padding:1.4rem; background:rgba(255,255,255,.05); border:1px solid rgba(255,255,255,.12); }
      [data-testid="stTextInput"] input, [data-testid="stTextArea"] textarea, [data-testid="stNumberInput"] input { background:rgba(5,7,11,.68); color:#f5f6f8; border:1px solid rgba(255,255,255,.17); border-radius:12px; }
      [data-testid="stExpander"] { border:1px solid rgba(255,255,255,.14); border-radius:16px; }
      .footer { text-align:center; color:#929baa; padding:2rem 0 0; font-size:.9rem; }
      @media (max-width:700px) { .block-container { padding-top:.8rem; } .hero { border-radius:23px; padding:2rem 1.4rem; } .hero-actions { align-items:stretch; } .hero-btn { width:100%; } .hero:after { right:-2%; opacity:.07; } }
      @media (prefers-reduced-motion:reduce) { *,*::before,*::after { animation-duration:.01ms!important; animation-iteration-count:1!important; scroll-behavior:auto!important; } }
      /* High-contrast, theme-independent controls for every customer-facing action. */
      div[data-testid="stButton"] > button,
      div[data-testid="stFormSubmitButton"] > button,
      button[data-testid="stBaseButton-secondary"],
      button[data-testid="stBaseButton-primary"] {
        display:inline-flex!important; align-items:center!important; justify-content:center!important;
        min-height:2.85rem!important; padding:.72rem 1.2rem!important;
        border-radius:999px!important; font-weight:800!important; font-size:.92rem!important;
        line-height:1.25!important; letter-spacing:.01em!important; opacity:1!important;
        visibility:visible!important; text-shadow:none!important;
        transition:transform .18s ease,box-shadow .18s ease,background .18s ease!important;
      }
      div[data-testid="stButton"] > button:not([kind="primary"]),
      div[data-testid="stFormSubmitButton"] > button:not([kind="primary"]),
      button[data-testid="stBaseButton-secondary"] {
        color:#f8fafc!important;
        -webkit-text-fill-color:#f8fafc!important;
        background:linear-gradient(135deg,#303846 0%,#202733 100%)!important;
        border:1px solid rgba(255,255,255,.24)!important;
        box-shadow:0 5px 16px rgba(0,0,0,.22),inset 0 1px 0 rgba(255,255,255,.08)!important;
      }
      div[data-testid="stButton"] > button[kind="primary"],
      div[data-testid="stFormSubmitButton"] > button[kind="primary"],
      button[data-testid="stBaseButton-primary"] {
        color:#17120d!important;
        -webkit-text-fill-color:#17120d!important;
        background:linear-gradient(110deg,#ffd19a 0%,#f47c20 100%)!important;
        border:1px solid rgba(255,209,154,.75)!important;
        box-shadow:0 8px 22px rgba(244,124,32,.24),inset 0 1px 0 rgba(255,255,255,.45)!important;
      }
      div[data-testid="stButton"] > button p,
      div[data-testid="stFormSubmitButton"] > button p,
      button[data-testid^="stBaseButton-"] p { color:inherit!important; -webkit-text-fill-color:inherit!important; font-weight:800!important; }
      div[data-testid="stButton"] > button:hover,
      div[data-testid="stFormSubmitButton"] > button:hover { transform:translateY(-2px)!important; filter:brightness(1.08)!important; }
      div[data-testid="stButton"] > button:focus-visible,
      div[data-testid="stFormSubmitButton"] > button:focus-visible { outline:3px solid #fff!important; outline-offset:3px!important; }
      div[data-testid="stButton"] > button:disabled,
      div[data-testid="stFormSubmitButton"] > button:disabled { opacity:.48!important; cursor:not-allowed!important; }
      [data-testid="stLinkButton"] a, div.stLinkButton > a {
        display:inline-flex!important; align-items:center!important; justify-content:center!important;
        color:#03150b!important; -webkit-text-fill-color:#03150b!important;
        font-weight:850!important; opacity:1!important; visibility:visible!important;
      }
      /* Automatic three-slide hero: CSS animation keeps rotation smooth without rerunning Streamlit. */
      .hero-stage { position:relative; display:block; isolation:isolate; min-height:clamp(390px,42vw,500px); padding:0; margin:1.2rem 0 .7rem; overflow:hidden; border:1px solid rgba(255,255,255,.16); border-radius:30px; background:#10131a; box-shadow:0 28px 85px rgba(0,0,0,.42),inset 0 1px 0 rgba(255,255,255,.12); }
      .hero-stage:before,.hero-stage:after { content:none; }
      .hero-slide { position:absolute; inset:0; display:flex; align-items:center; padding:clamp(2rem,5.4vw,4.7rem); opacity:0; pointer-events:none; animation:trinixan-hero-cycle 21s infinite both; animation-delay:var(--hero-delay,0s); }
      .hero-slide:before { content:''; position:absolute; inset:0; z-index:0; background-image:var(--hero-image); background-size:cover; background-position:center 42%; transform:scale(1.025); animation:hero-drift 18s ease-in-out infinite alternate; }
      .hero-slide:after { content:''; position:absolute; inset:0; z-index:0; background:linear-gradient(90deg,rgba(5,7,12,.96) 0%,rgba(5,7,12,.84) 38%,rgba(5,7,12,.34) 72%,rgba(5,7,12,.16) 100%),linear-gradient(0deg,rgba(5,7,12,.42),transparent 48%); }
      .hero-slide.is-selected { opacity:1; }
      .hero-content { position:relative; z-index:1; width:100%; max-width:690px; animation:hero-enter .65s cubic-bezier(.2,.75,.25,1) both; }
      .hero-progress { position:absolute; z-index:3; left:clamp(1.2rem,5.4vw,4.7rem); right:clamp(1.2rem,5.4vw,4.7rem); bottom:1.35rem; display:flex; gap:.55rem; }
      .hero-progress-segment { display:block; position:relative; flex:1; height:4px; overflow:hidden; border-radius:999px; background:rgba(255,255,255,.3); }
      .hero-progress-segment:after { content:''; position:absolute; inset:0 auto 0 0; width:0; border-radius:inherit; background:linear-gradient(90deg,#ffd19a,#f47c20); animation:trinixan-hero-progress 21s linear infinite both; animation-delay:var(--hero-delay,0s); }
      .hero-auto-label { text-align:center; color:#aeb6c4; font-size:.68rem; font-weight:800; letter-spacing:.13em; padding:.55rem .2rem; }
      .hero-stage:hover .hero-slide,.hero-stage:focus-within .hero-slide,.hero-stage:hover .hero-progress-segment:after { animation-play-state:paused; }
      @keyframes trinixan-hero-cycle { 0%,28% { opacity:1; } 33%,100% { opacity:0; } }
      @keyframes trinixan-hero-progress { 0% { width:0; } 28% { width:100%; } 33%,100% { width:0; } }
      .trust-strip { display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:.85rem; margin:1.15rem 0 2.1rem; }
      .trust-tile { display:flex; align-items:center; gap:.85rem; min-height:86px; padding:1rem 1.1rem; border:1px solid rgba(255,255,255,.11); border-radius:19px; background:linear-gradient(135deg,rgba(255,255,255,.075),rgba(255,255,255,.025)); box-shadow:0 12px 30px rgba(0,0,0,.16),inset 0 1px 0 rgba(255,255,255,.07); backdrop-filter:blur(14px); }
      .trust-icon { display:grid; place-items:center; flex:0 0 42px; width:42px; height:42px; border-radius:14px; background:rgba(242,166,90,.12); border:1px solid rgba(242,166,90,.23); font-size:1.25rem; }
      .trust-tile strong { display:block; color:#f5f6f8; font-size:.76rem; letter-spacing:.055em; }
      .trust-tile small { display:block; margin-top:.22rem; color:#aab2c0; font-size:.74rem; line-height:1.45; }
      @media (max-width:700px) { .hero-stage { min-height:440px; border-radius:22px; } .hero-slide { padding:1.8rem 1.35rem 3.5rem; } .hero-slide:after { background:linear-gradient(90deg,rgba(5,7,12,.95),rgba(5,7,12,.62)),linear-gradient(0deg,rgba(5,7,12,.5),transparent); } .hero-progress { left:1.35rem; right:1.35rem; bottom:1rem; } .trust-strip { grid-template-columns:1fr; gap:.65rem; } .trust-tile { min-height:72px; } }
      @media (prefers-reduced-motion:reduce) { .hero-slide,.hero-progress-segment:after { animation:none!important; } .hero-slide { opacity:0!important; } .hero-slide.is-selected { opacity:1!important; } .hero-slide:before { animation:none!important; } }

      /* TRINIXAN ENERGY LAYER — mint glass, electric lime and match-day orange. */
      :root { --mint:#68f5c4; --mint-deep:#1bc995; --lime:#d8ff72; --sport-orange:#ff9654; --glass:rgba(104,245,196,.075); }
      .stApp { background:radial-gradient(ellipse at 8% 0%,rgba(104,245,196,.105),transparent 30%),radial-gradient(ellipse at 92% 14%,rgba(255,150,84,.075),transparent 27%),linear-gradient(145deg,#070b0e 0%,#0a1115 52%,#10171b 100%)!important; }
      .brand span:not(.brand-trophy) { color:var(--mint)!important; }
      .brand-badge { border-color:rgba(104,245,196,.55)!important; background:linear-gradient(145deg,rgba(104,245,196,.2),rgba(104,245,196,.045) 60%,rgba(255,255,255,.035))!important; box-shadow:0 5px 20px rgba(104,245,196,.15),inset 0 1px 0 rgba(255,255,255,.2)!important; }
      .brand-badge svg { stroke:var(--mint)!important; filter:drop-shadow(0 0 6px rgba(104,245,196,.4))!important; }
      .eyebrow,.hero-kicker { color:var(--mint)!important; border-color:rgba(104,245,196,.32)!important; background:rgba(104,245,196,.09)!important; }
      .hero-stage h1 span { background:linear-gradient(90deg,#d8ff72 0%,#68f5c4 55%,#a3ffe1 100%)!important; -webkit-background-clip:text!important; background-clip:text!important; -webkit-text-fill-color:transparent!important; }
      .hero-progress-segment:after { background:linear-gradient(90deg,var(--mint),var(--lime))!important; }
      .hero-controls [data-testid="stButton"] button:hover { border-color:rgba(104,245,196,.72)!important; background:rgba(104,245,196,.14)!important; }
      .hero-counter strong,.price { color:var(--mint)!important; }
      .section-title { background:linear-gradient(90deg,#f4fff9 0%,#68f5c4 62%,#d8ff72 100%); -webkit-background-clip:text; background-clip:text; -webkit-text-fill-color:transparent; }
      [data-testid="stVerticalBlockBorderWrapper"] { border-color:rgba(104,245,196,.13)!important; background:linear-gradient(145deg,rgba(255,255,255,.055),rgba(104,245,196,.025))!important; box-shadow:0 16px 42px rgba(0,0,0,.22),inset 0 1px 0 rgba(255,255,255,.055)!important; }
      [data-testid="stVerticalBlockBorderWrapper"]:hover { border-color:rgba(104,245,196,.3)!important; box-shadow:0 18px 44px rgba(0,0,0,.27),0 0 28px rgba(104,245,196,.045)!important; }
      [data-testid="stRadio"] > div[role="radiogroup"] label:has(input:checked) { background:linear-gradient(110deg,#d8ff72,#68f5c4)!important; color:#07120f!important; }
      [data-testid="stRadio"] > div[role="radiogroup"] label:has(input:checked) p { color:#07120f!important; }
      div.stButton > button[kind="primary"],div.stFormSubmitButton > button[kind="primary"],button[data-testid="stBaseButton-primary"] { background:linear-gradient(110deg,#d8ff72 0%,#68f5c4 100%)!important; color:#07120f!important; border:1px solid rgba(216,255,114,.72)!important; box-shadow:0 8px 24px rgba(104,245,196,.2),inset 0 1px 0 rgba(255,255,255,.48)!important; }
      div[data-testid="stButton"] > button[kind="primary"],div[data-testid="stFormSubmitButton"] > button[kind="primary"],button[data-testid="stBaseButton-primary"] { background:linear-gradient(110deg,#d8ff72 0%,#68f5c4 100%)!important; color:#07120f!important; -webkit-text-fill-color:#07120f!important; border-color:rgba(216,255,114,.72)!important; box-shadow:0 8px 24px rgba(104,245,196,.2),inset 0 1px 0 rgba(255,255,255,.48)!important; }
      div.stButton > button:hover,div.stFormSubmitButton > button:hover { box-shadow:0 12px 30px rgba(104,245,196,.22)!important; }
      .trust-tile { border-color:rgba(104,245,196,.16)!important; background:linear-gradient(135deg,rgba(104,245,196,.095),rgba(255,255,255,.025))!important; }
      .trust-icon { background:rgba(104,245,196,.12)!important; border-color:rgba(104,245,196,.25)!important; }
      .contact-panel { border-color:rgba(104,245,196,.2)!important; background:linear-gradient(135deg,rgba(104,245,196,.09),rgba(255,255,255,.025))!important; }
      .pulse-bar { display:flex; flex-wrap:wrap; align-items:center; justify-content:space-between; gap:.85rem; margin:1.1rem 0 1.35rem; padding:.9rem 1.15rem; border:1px solid rgba(104,245,196,.18); border-radius:18px; background:linear-gradient(100deg,rgba(104,245,196,.085),rgba(255,255,255,.035) 55%,rgba(255,150,84,.06)); box-shadow:inset 0 1px 0 rgba(255,255,255,.07),0 12px 30px rgba(0,0,0,.14); backdrop-filter:blur(16px); }
      .pulse-live { display:inline-flex; align-items:center; gap:.5rem; color:var(--mint); font-size:.68rem; font-weight:900; letter-spacing:.15em; text-transform:uppercase; }
      .pulse-dot { width:8px; height:8px; border-radius:50%; background:var(--lime); box-shadow:0 0 0 0 rgba(216,255,114,.55); animation:pulse-ring 1.8s infinite; }
      @keyframes pulse-ring { 0% { box-shadow:0 0 0 0 rgba(216,255,114,.5); } 70% { box-shadow:0 0 0 8px rgba(216,255,114,0); } 100% { box-shadow:0 0 0 0 rgba(216,255,114,0); } }
      .pulse-stat { color:#aebfc0; font-size:.76rem; font-weight:650; }
      .pulse-stat strong { color:#f4fff9; font-family:'Trebuchet MS',Arial,sans-serif; font-size:1rem; margin-right:.25rem; }
      .category-tile { min-height:124px; padding:1.05rem; border-radius:18px; border:1px solid rgba(104,245,196,.17); background:linear-gradient(145deg,rgba(104,245,196,.09),rgba(255,255,255,.025)); transition:transform .22s ease,border-color .22s ease,background .22s ease; }
      .category-tile:hover { transform:translateY(-4px); border-color:rgba(104,245,196,.48); background:linear-gradient(145deg,rgba(104,245,196,.15),rgba(255,255,255,.035)); }
      .category-emoji { font-size:1.9rem; margin-bottom:.5rem; filter:drop-shadow(0 5px 10px rgba(104,245,196,.14)); }
      .category-name { color:#f3fff9; font-weight:850; letter-spacing:.01em; }
      .category-copy { color:#aebfc0; font-size:.78rem; line-height:1.5; margin-top:.2rem; }
      .hero-auto-label { color:#a9c5bc!important; }
      .footer { border-top:1px solid rgba(104,245,196,.12); margin-top:2.5rem; }
      @media (max-width:700px) { .pulse-bar { align-items:flex-start; flex-direction:column; gap:.45rem; } .pulse-stat { font-size:.72rem; } }
      @media (prefers-reduced-motion:reduce) { .pulse-dot { animation:none!important; } .category-tile { transition:none!important; } }
      /* CHAMPAGNE & GOLD — warm sports-luxury identity across every page. */
      :root { color-scheme:light; --ink:#292722; --muted:#756f64; --accent:#b99a5b; --accent-soft:#eee2c8; --night:#f6f1e8; --wa:#159653; --luxury-border:#e7dece; }
      html, body, [data-testid="stAppViewContainer"] { background:#f6f1e8!important; color:#292722!important; }
      .stApp { background:radial-gradient(ellipse at 8% 0%,rgba(185,154,91,.10),transparent 32%),radial-gradient(ellipse at 96% 18%,rgba(255,255,255,.82),transparent 30%),linear-gradient(145deg,#fbf8f1 0%,#f6f1e8 58%,#eee7da 100%)!important; color:#292722!important; }
      [data-testid="stHeader"] { background:rgba(250,247,240,.92)!important; border-bottom:1px solid #e8dfd0!important; }
      [data-testid="stSidebar"] { background:#eee7da!important; border-right:1px solid #e3d8c5!important; }
      .block-container { color:#292722!important; }
      .brand { color:#292722!important; }
      .brand span:not(.brand-trophy) { color:#a88748!important; }
      .brand-badge { background:linear-gradient(145deg,#fffaf0,#eee1c6)!important; border:1px solid #c8ad76!important; box-shadow:0 5px 18px rgba(151,119,54,.13),inset 0 1px 0 #fff!important; }
      .brand-badge svg { stroke:#a88748!important; filter:none!important; }
      .section-title { color:#292722!important; background:none!important; -webkit-text-fill-color:#292722!important; }
      .section-subtitle, [data-testid="stMarkdownContainer"] p, [data-testid="stCaptionContainer"] { color:#756f64!important; }
      [data-testid="stVerticalBlockBorderWrapper"] { background:rgba(255,255,255,.82)!important; border:1px solid #e7dece!important; border-radius:20px!important; box-shadow:0 12px 34px rgba(66,52,29,.065)!important; backdrop-filter:blur(16px); }
      [data-testid="stVerticalBlockBorderWrapper"]:hover { border-color:#d5c29b!important; box-shadow:0 16px 38px rgba(66,52,29,.09)!important; }
      [data-testid="stRadio"] > div[role="radiogroup"] { background:#eee7da!important; border:1px solid #e1d6c3!important; }
      [data-testid="stRadio"] > div[role="radiogroup"] label { color:#5e584e!important; }
      [data-testid="stRadio"] > div[role="radiogroup"] label:has(input:checked) { background:linear-gradient(110deg,#d9c18f,#b99a5b)!important; color:#292722!important; }
      [data-testid="stRadio"] > div[role="radiogroup"] label:has(input:checked) p { color:#292722!important; font-weight:800!important; }
      [data-testid="stTextInput"] label, [data-testid="stTextArea"] label, [data-testid="stNumberInput"] label, [data-testid="stSelectbox"] label, [data-testid="stCheckbox"] label, [data-testid="stFileUploader"] label, [data-testid="stDateInput"] label, [data-testid="stTimeInput"] label { color:#49443b!important; }
      [data-testid="stTextInput"] input, [data-testid="stTextArea"] textarea, [data-testid="stNumberInput"] input, [data-testid="stSelectbox"] [data-baseweb="select"] > div, [data-testid="stDateInput"] input, [data-testid="stTimeInput"] input { background:#fffdf9!important; color:#292722!important; border:1px solid #ded3c0!important; border-radius:12px!important; }
      [data-testid="stTextInput"] input:focus, [data-testid="stTextArea"] textarea:focus, [data-testid="stNumberInput"] input:focus { border-color:#b99a5b!important; box-shadow:0 0 0 1px rgba(185,154,91,.22)!important; }
      [data-testid="stSelectbox"] [data-baseweb="select"] *, [data-testid="stMultiSelect"] [data-baseweb="select"] * { color:#292722!important; }
      div[data-testid="stButton"] > button, div[data-testid="stFormSubmitButton"] > button, button[data-testid^="stBaseButton-"] { color:#49443b!important; -webkit-text-fill-color:#49443b!important; background:linear-gradient(145deg,#fffefa,#f7f2e9)!important; border:1px solid #ded3c0!important; box-shadow:0 4px 13px rgba(66,52,29,.055)!important; }
      div[data-testid="stButton"] > button[kind="primary"], div[data-testid="stFormSubmitButton"] > button[kind="primary"], button[data-testid="stBaseButton-primary"] { color:#292722!important; -webkit-text-fill-color:#292722!important; background:linear-gradient(110deg,#dfc895,#b99a5b)!important; border:1px solid #b99a5b!important; box-shadow:0 8px 20px rgba(151,119,54,.18)!important; }
      div[data-testid="stButton"] > button p, div[data-testid="stFormSubmitButton"] > button p, button[data-testid^="stBaseButton-"] p { color:inherit!important; -webkit-text-fill-color:inherit!important; }
      div[data-testid="stButton"] > button:hover, div[data-testid="stFormSubmitButton"] > button:hover { border-color:#b99a5b!important; box-shadow:0 9px 22px rgba(151,119,54,.15)!important; }
      [data-testid="stExpander"] { background:#fffdf9!important; border:1px solid #e5dccd!important; border-radius:16px!important; }
      [data-testid="stExpander"] summary, [data-testid="stExpander"] summary p { color:#39352e!important; }
      [data-testid="stDataFrame"], [data-testid="stTable"] { background:#fffdf9!important; }
      [data-testid="stDataFrame"] *, [data-testid="stTable"] * { color:#39352e; }
      .price { color:#9a783b!important; }
      .contact-panel { background:linear-gradient(135deg,#f1e8d7,#fffdf9)!important; border:1px solid #e2d5bd!important; }
      .trust-tile, .category-tile { background:linear-gradient(145deg,#fffefa,#f1e9db)!important; border:1px solid #e5dac7!important; box-shadow:0 8px 22px rgba(66,52,29,.045)!important; }
      .trust-icon { background:#f1e5cb!important; border-color:#dfc99e!important; }
      .trust-tile strong, .category-name { color:#39352e!important; }
      .trust-tile small, .category-copy { color:#756f64!important; }
      .pulse-bar { background:linear-gradient(100deg,#f0e5cf,#fffdf9 58%,#f1eadf)!important; border:1px solid #e3d6bf!important; box-shadow:0 8px 24px rgba(66,52,29,.05)!important; }
      .pulse-live, .pulse-stat strong { color:#98783f!important; }
      .pulse-stat { color:#756f64!important; }
      .pulse-dot { background:#b99a5b!important; }
      .hero-stage { border:1px solid #d8c7a6!important; box-shadow:0 18px 48px rgba(66,52,29,.16)!important; }
      .hero-stage h1 span { background:linear-gradient(90deg,#f2dfb5,#d4b477 70%,#b99a5b)!important; -webkit-background-clip:text!important; background-clip:text!important; -webkit-text-fill-color:transparent!important; }
      .hero-kicker { color:#e4c78f!important; border-color:rgba(212,180,119,.55)!important; background:rgba(41,39,34,.48)!important; }
      .hero-progress-segment:after { background:linear-gradient(90deg,#e4c78f,#b99a5b)!important; }
      .hero-counter strong { color:#a88748!important; }
      .hero-auto-label { color:#756f64!important; }
      .hero-controls [data-testid="stButton"] button { color:#49443b!important; background:#fffdf9!important; border-color:#ded3c0!important; }
      .footer { color:#81796d!important; border-top:1px solid #e7dece!important; }
      [data-testid="stAlert"] { border-radius:14px!important; }
      [data-testid="stFileUploader"] section { background:#fffdf9!important; border:1px dashed #d5c6aa!important; }
      [data-testid="stFileUploader"] section, [data-testid="stFileUploader"] section * { color:#655d50!important; }
      /* Keep WhatsApp unmistakably green as a functional checkout action. */
      [data-testid="stLinkButton"] a, div.stLinkButton > a { color:#fff!important; -webkit-text-fill-color:#fff!important; background:linear-gradient(112deg,#20a861,#14864c)!important; border:1px solid #12834a!important; }
      [data-testid="stLinkButton"] a:hover, div.stLinkButton > a:hover { color:#fff!important; -webkit-text-fill-color:#fff!important; background:linear-gradient(112deg,#28bd70,#159653)!important; }
      @media (prefers-reduced-motion:reduce) { .brand-badge,.pulse-dot { animation:none!important; } }
    </style>
    """,
    unsafe_allow_html=True,
)


def setting(section: str, key: str, default: str = "") -> str:
    try:
        values = st.secrets
        for part in section.split("."):
            values = values[part]
        value = values[key]
        return str(value).strip()
    except Exception:
        # Streamlit raises StreamlitSecretNotFoundError when no secrets file exists.
        # Treat missing or malformed local secrets as an unset optional setting.
        return default


def google_auth_configured() -> bool:
    """Return true only when the complete Google OIDC configuration is present."""
    return all(setting("auth", key) for key in ("redirect_uri", "cookie_secret")) and all(setting("auth.google", key) for key in ("client_id", "client_secret", "server_metadata_url"))


def google_user() -> dict:
    """Return the authenticated OIDC claims without trusting user-editable metadata."""
    if not google_auth_configured():
        return {}
    try:
        user = st.user
        if not user.is_logged_in:
            return {}
        return user.to_dict()
    except Exception:
        return {}


def google_admin_authenticated() -> bool:
    claims = google_user()
    email = str(claims.get("email", "")).strip().casefold()
    verified = claims.get("email_verified") is True
    # Streamlit exposes the OIDC claims but does not itself enforce exp/iat.
    try:
        token_is_current = float(claims.get("exp", 0)) > time.time() and float(claims.get("iat", 0)) <= time.time() + 60
    except (TypeError, ValueError):
        token_is_current = False
    configured_admins = st.secrets.get("admin", {}).get("google_admin_emails", [])
    if isinstance(configured_admins, str):
        configured_admins = [configured_admins]
    single_admin = setting("admin", "google_admin_email", "trinixanstallion@gmail.com")
    allowed_admins = {str(item).strip().casefold() for item in configured_admins if str(item).strip()}
    if single_admin:
        allowed_admins.add(single_admin.casefold())
    return bool(verified and token_is_current and email and email in allowed_admins)


def supabase_auth_request(endpoint: str, payload: dict) -> dict:
    """Call Supabase Auth using only the project's public publishable/anon key."""
    project_url = setting("supabase", "url").rstrip("/")
    if project_url.endswith("/rest/v1"):
        project_url = project_url[:-len("/rest/v1")]
    public_key = setting("supabase", "publishable_key") or setting("supabase", "anon_key")
    if not project_url or not public_key:
        raise RuntimeError(
            "Email/password accounts need the Supabase publishable (or legacy anon) key. "
            "Add it as supabase.publishable_key in Streamlit Secrets."
        )
    response = requests.post(
        f"{project_url}/auth/v1/{endpoint.lstrip('/')}",
        headers={"apikey": public_key, "Content-Type": "application/json"},
        json=payload,
        timeout=20,
    )
    try:
        data = response.json()
    except ValueError:
        data = {}
    if not response.ok:
        message = data.get("msg") or data.get("message") or data.get("error_description") or data.get("error") or "Authentication request failed."
        raise ValueError(str(message))
    return data


def save_customer_session(auth_data: dict) -> None:
    """Keep the customer's Supabase session in Streamlit's server-side session state."""
    user = auth_data.get("user") or {}
    if not auth_data.get("access_token") or not user:
        return
    st.session_state["customer_auth"] = {
        "access_token": auth_data["access_token"],
        "refresh_token": auth_data.get("refresh_token", ""),
        "expires_at": time.time() + float(auth_data.get("expires_in", 3600)),
        "user": user,
    }


def customer_auth_user() -> dict:
    auth = st.session_state.get("customer_auth") or {}
    if not auth:
        return {}
    # Refresh the access token server-side when it is close to expiry.
    if auth.get("expires_at", 0) <= time.time() + 60 and auth.get("refresh_token"):
        try:
            refreshed = supabase_auth_request(
                "token?grant_type=refresh_token",
                {"refresh_token": auth["refresh_token"]},
            )
            save_customer_session(refreshed)
            auth = st.session_state.get("customer_auth") or {}
        except (RuntimeError, ValueError, requests.RequestException):
            st.session_state.pop("customer_auth", None)
            return {}
    return auth.get("user") or {}


@st.cache_resource(show_spinner=False)
def supabase_client():
    url = setting("supabase", "url")
    # Prefer the current Supabase secret-key setting, while retaining the
    # legacy setting name so existing deployments keep working during migration.
    service_key = setting("supabase", "secret_key") or setting("supabase", "service_role_key")
    if not url or not service_key:
        raise RuntimeError("Add the Supabase URL and API key in Streamlit secrets.")
    return SupabaseAPI(url.rstrip("/"), service_key)


class SupabaseAPI:
    """Small server-side client for the Supabase PostgREST and Storage APIs."""

    def __init__(self, url: str, secret_key: str):
        # Accept either the Supabase project URL or a URL copied with /rest/v1.
        # API paths below already include /rest/v1 and /storage/v1.
        self.url = url.rstrip("/")
        if self.url.endswith("/rest/v1"):
            self.url = self.url[:-len("/rest/v1")]
        # New sb_secret_ keys are API keys, not JWTs: send them as apikey only.
        # Legacy service_role keys are JWTs and still require the Bearer header.
        self.headers = {"apikey": secret_key}
        if not secret_key.startswith("sb_secret_"):
            self.headers["Authorization"] = f"Bearer {secret_key}"

    def request(self, method: str, path: str, **kwargs):
        response = requests.request(
            method,
            f"{self.url}{path}",
            headers={**self.headers, **kwargs.pop("headers", {})},
            timeout=(5, 10),
            **kwargs,
        )
        response.raise_for_status()
        return response

    def list_products(self) -> list[dict]:
        response = self.request("GET", "/rest/v1/products", params={"select": "*", "order": "created_at.desc"})
        return response.json() or []

    def insert_product(self, values: dict) -> None:
        self.request("POST", "/rest/v1/products", json=values, headers={"Prefer": "return=minimal"})

    def update_product(self, product_id: int, values: dict) -> None:
        self.request(
            "PATCH",
            "/rest/v1/products",
            params={"id": f"eq.{product_id}"},
            json=values,
            headers={"Prefer": "return=minimal"},
        )

    def delete_product(self, product_id: int) -> None:
        self.request(
            "DELETE",
            "/rest/v1/products",
            params={"id": f"eq.{product_id}"},
            headers={"Prefer": "return=minimal"},
        )

    def upload_image(self, path: str, data: bytes, content_type: str) -> None:
        self.request(
            "POST",
            f"/storage/v1/object/{IMAGE_BUCKET}/{quote(path, safe='/')}",
            data=data,
            headers={"Content-Type": content_type, "cache-control": "3600", "x-upsert": "false"},
        )

    def public_image_url(self, path: str) -> str:
        return f"{self.url}/storage/v1/object/public/{IMAGE_BUCKET}/{quote(path, safe='/')}"

    def delete_image(self, path: str) -> None:
        self.request("DELETE", f"/storage/v1/object/{IMAGE_BUCKET}", json={"prefixes": [path]})


@st.cache_data(ttl=45, show_spinner=False)
def load_products() -> list[dict]:
    """Cache the catalogue briefly so first navigation and reruns stay responsive."""
    return supabase_client().list_products()


def format_price(value: object) -> str:
    return f"UGX {float(value or 0):,.0f}"


def order_url(message: str) -> str:
    number = re.sub(r"\D", "", setting("store", "whatsapp_number", "256743923076"))
    return f"https://wa.me/{number}?text={quote(message)}"


def cart_state() -> dict:
    return st.session_state.setdefault("shopping_cart", {})


def wishlist_state() -> set:
    return st.session_state.setdefault("shopping_wishlist", set())


def add_to_cart(product: dict) -> None:
    cart = cart_state()
    product_id = str(product["id"])
    if product_id in cart:
        cart[product_id]["quantity"] = min(99, int(cart[product_id]["quantity"]) + 1)
    else:
        cart[product_id] = {"product": product, "quantity": 1}


def toggle_wishlist(product: dict) -> None:
    saved = wishlist_state()
    product_id = str(product["id"])
    if product_id in saved:
        saved.remove(product_id)
    else:
        saved.add(product_id)


def cart_totals() -> tuple[int, float]:
    quantity = 0
    total = 0.0
    for item in cart_state().values():
        count = int(item.get("quantity", 1))
        quantity += count
        total += float(item["product"].get("price", 0)) * count
    return quantity, total


def validate_password(password: str, encoded: str) -> bool:
    try:
        salt, expected = encoded.split(":", 1)
        candidate = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 600_000).hex()
        return hmac.compare_digest(candidate, expected)
    except (ValueError, TypeError):
        return False


def store_uploaded_image(uploaded_file) -> str:
    if uploaded_file is None:
        return ""
    data = uploaded_file.getvalue()
    content_type = uploaded_file.type or ""
    if len(data) > MAX_IMAGE_BYTES:
        raise ValueError("Choose an image smaller than 5 MB.")
    if content_type not in IMAGE_TYPES:
        raise ValueError("Use a JPG, PNG, or WebP image.")
    try:
        image = Image.open(BytesIO(data))
        actual_type = {"JPEG": "image/jpeg", "PNG": "image/png", "WEBP": "image/webp"}.get(image.format or "")
        if actual_type != content_type:
            raise ValueError("The file contents do not match the selected image type.")
        image.verify()
    except ValueError:
        raise
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as error:
        raise ValueError("That file is not a valid image.") from error

    path = f"{uuid.uuid4().hex}{IMAGE_TYPES[content_type]}"
    client = supabase_client()
    client.upload_image(path, data, content_type)
    return path


def public_image_url(path: str | None) -> str:
    if not path:
        return ""
    return supabase_client().public_image_url(path)


def delete_image(path: str | None) -> None:
    if path:
        supabase_client().delete_image(path)


def navigate_to_cart() -> None:
    st.session_state["main_navigation"] = "Cart"


def heading() -> None:
    left, account, cart = st.columns([3.1, 1.5, 1])
    with left:
        st.markdown('<div class="brand"><span class="brand-badge" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M8 4h8v4.5a4 4 0 0 1-8 0V4Z"/><path d="M8 6H5v2a3 3 0 0 0 3 3M16 6h3v2a3 3 0 0 1-3 3M12 12.5V17M8.5 20h7M10 17h4l1 3H9l1-3Z"/></svg></span> TRINIXAN <span>SPORTS</span></div>', unsafe_allow_html=True)
    with account:
        identity = google_user() or customer_auth_user()
        if identity:
            display_name = str(identity.get("name") or identity.get("full_name") or identity.get("email") or "My account")
            st.caption(f"👋 {display_name[:22]}")
        if st.button("My Account  ↗", key="header_account_button", use_container_width=True):
            st.session_state["main_navigation"] = "Account"
    with cart:
        quantity, _ = cart_totals()
        if st.button(f"🛒 Cart · {quantity}", key="header_cart_button", use_container_width=True):
            navigate_to_cart()



def render_hero() -> None:
    slides = [
        {
            "kicker": "YOUR LOCAL SPORTS PARTNER · KAMPALA, UGANDA",
            "title": "PLAY HARD.<br><span>SHOP SMART.</span>",
            "copy": "Step onto the pitch ready. Discover quality football boots, jerseys and match-day essentials selected for players who bring the energy.",
            "image": "https://images.unsplash.com/photo-1574629810360-7efbbe195018?auto=format&fit=crop&w=1200&q=72",
            "category": "FOOTBALL · MATCH DAY",
        },
        {
            "kicker": "TRAIN WITH PURPOSE",
            "title": "BUILT FOR THE<br><span>WORK YOU PUT IN.</span>",
            "copy": "From warm-ups to the final rep, find practical training wear and gym essentials that keep you comfortable and focused.",
            "image": "https://images.unsplash.com/photo-1534438327276-14e5300c3a48?auto=format&fit=crop&w=1200&q=72",
            "category": "FITNESS · TRAINING",
        },
        {
            "kicker": "BRING YOUR GAME",
            "title": "EVERY DAY IS<br><span>GAME DAY.</span>",
            "copy": "Get the gear that brings your team together. Explore sports essentials, accessories and everyday performance picks.",
            "image": "https://images.unsplash.com/photo-1519861531473-9200262188bf?auto=format&fit=crop&w=1200&q=72",
            "category": "SPORTS · ESSENTIALS",
        },
    ]
    slide_key = "trinixan_hero_slide"
    current = st.session_state.get(slide_key, 0)
    current = current if isinstance(current, int) and 0 <= current < len(slides) else 0

    slide_markup = []
    progress_markup = []
    for index, slide in enumerate(slides):
        # Start the chosen slide at the beginning of its seven-second slot.
        delay = -((current - index) % len(slides)) * 7
        selected = " is-selected" if index == current else ""
        slide_markup.append(
            f'<article class="hero-slide{selected}" '
            f"style=\"--hero-image:url('{slide['image']}');--hero-delay:{delay}s\">"
            f'<div class="hero-content"><div class="hero-kicker">✦ {slide["kicker"]}</div>'
            f'<h1>{slide["title"]}</h1><p>{slide["copy"]}</p></div></article>'
        )
        progress_markup.append(
            f'<span class="hero-progress-segment" style="--hero-delay:{delay}s" '
            f'aria-label="Slide {index + 1}"></span>'
        )

    st.markdown(
        '<section class="hero-stage" aria-label="Featured sports collections">'
        + "".join(slide_markup)
        + '<div class="hero-progress" aria-hidden="true">'
        + "".join(progress_markup)
        + '</div></section>',
        unsafe_allow_html=True,
    )

    cta_shop, cta_whatsapp = st.columns([1, 1], gap="small")
    with cta_shop:
        st.button(
            "Explore the shop  ↗",
            key="hero_explore_shop",
            type="primary",
            use_container_width=True,
            on_click=navigate_to_shop,
        )
    with cta_whatsapp:
        st.link_button(
            "Talk to our team on WhatsApp",
            order_url("Hello Trinixan Sports, please help me choose sports gear."),
            use_container_width=True,
        )

    prev_col, label_col, next_col = st.columns([1, 3, 1])
    with prev_col:
        if st.button("←", key="hero_previous", help="Previous featured collection", use_container_width=True):
            st.session_state[slide_key] = (current - 1) % len(slides)
            st.rerun()
    with label_col:
        st.markdown('<div class="hero-auto-label">AUTOPLAY · 7 SECOND ROTATION · HOVER TO PAUSE</div>', unsafe_allow_html=True)
    with next_col:
        if st.button("→", key="hero_next", help="Next featured collection", use_container_width=True):
            st.session_state[slide_key] = (current + 1) % len(slides)
            st.rerun()


def render_product_grid(products: list[dict], key_prefix: str = "catalogue") -> None:
    if not products:
        st.info("No products in this collection yet. Check another category or message us on WhatsApp.")
        return
    for start in range(0, len(products), 3):
        columns = st.columns(3, gap="large")
        for column, product in zip(columns, products[start : start + 3]):
            with column:
                with st.container(border=True):
                    image_url = public_image_url(product.get("image_path"))
                    if image_url:
                        st.image(image_url, use_container_width=True)
                    else:
                        st.markdown(
                            '<div style="height:170px;display:grid;place-items:center;border-radius:12px;'
                            'background:linear-gradient(135deg,#171b35,#393451);font-size:5rem">⚽</div>',
                            unsafe_allow_html=True,
                        )
                    st.caption(product["category"].title())
                    st.subheader(product["name"])
                    st.markdown(f'<div class="price">{format_price(product["price"])}</div>', unsafe_allow_html=True)
                    if product.get("description"):
                        with st.expander("Product details"):
                            st.write(product["description"])
                    saved = str(product["id"]) in wishlist_state()
                    add_col, save_col = st.columns([1.35, 1], gap="small")
                    with add_col:
                        if st.button(
                            "＋ Add to cart",
                            key=f"{key_prefix}_add_{product['id']}",
                            type="primary",
                            use_container_width=True,
                        ):
                            add_to_cart(product)
                            st.toast(f"{product['name']} added to your cart.", icon="🛒")
                    with save_col:
                        if st.button(
                            "♥ Saved" if saved else "♡ Save",
                            key=f"{key_prefix}_save_{product['id']}",
                            use_container_width=True,
                        ):
                            toggle_wishlist(product)
                            st.rerun()


def navigate_to_shop(category: str | None = None) -> None:
    """Switch to the Shop page before Streamlit recreates its navigation widget."""
    st.session_state["main_navigation"] = "Shop"
    if category is not None:
        st.session_state["shop_category"] = category.lower()
        st.session_state["shop_category_radio"] = category


def render_home(products: list[dict]) -> None:
    render_hero()
    category_count = len(CATEGORIES)
    st.markdown(
        f'<div class="pulse-bar">'
        f'<span class="pulse-live"><i class="pulse-dot"></i> THE GAME STARTS HERE</span>'
        f'<span class="pulse-stat"><strong>{len(products)}</strong> live store picks</span>'
        f'<span class="pulse-stat"><strong>{category_count}</strong> gear collections</span>'
        f'<span class="pulse-stat"><strong>KAMPALA</strong> locally connected</span>'
        f'</div>',
        unsafe_allow_html=True,
    )
    st.markdown(
        '<div class="trust-strip">'
        '<div class="trust-tile"><span class="trust-icon">⚡</span><div><strong>SPORTS-FIRST PICKS</strong><small>Gear for training, match day and everyday play.</small></div></div>'
        '<div class="trust-tile"><span class="trust-icon">💬</span><div><strong>EASY WHATSAPP ORDERS</strong><small>Ask questions and order directly with our team.</small></div></div>'
        '<div class="trust-tile"><span class="trust-icon">📍</span><div><strong>KAMPALA-BASED SUPPORT</strong><small>Local help when choosing your sports essentials.</small></div></div>'
        '</div>',
        unsafe_allow_html=True,
    )
    st.markdown('<div class="section-title">Shop by category</div>', unsafe_allow_html=True)
    st.markdown('<div class="section-subtitle">Find the right gear without digging through the whole store.</div>', unsafe_allow_html=True)
    category_details = [
        ("⚽", "Football boots", "Boots and match-day footwear"),
        ("👕", "Jerseys", "Rep your team and your game"),
        ("🏋️", "Gym outfits", "Training wear and active essentials"),
        ("🏀", "Balls", "Equipment for the court and pitch"),
        ("🪜", "Ladders", "Agility and training equipment"),
        ("🎒", "Others", "More sports accessories"),
    ]
    rows = st.columns(3, gap="medium")
    for index, (emoji, title, description) in enumerate(category_details):
        with rows[index % 3]:
            with st.container(border=True):
                st.markdown(f'<div class="category-tile"><div class="category-emoji">{emoji}</div><div class="category-name">{title}</div><div class="category-copy">{description}</div></div>', unsafe_allow_html=True)
                st.button(
                    "Explore category ↗",
                    key=f"home_category_{index}",
                    use_container_width=True,
                    on_click=navigate_to_shop,
                    args=(title,),
                )

    st.markdown('<div class="section-title">Featured gear</div>', unsafe_allow_html=True)
    st.markdown('<div class="section-subtitle">A quick look at what is available in the store.</div>', unsafe_allow_html=True)
    render_product_grid(products[:3], "home")
    st.button(
        "Explore the full shop  →",
        type="primary",
        use_container_width=False,
        on_click=navigate_to_shop,
    )

    st.markdown(
        '<div class="contact-panel"><div class="section-title" style="margin-top:0">Ready to gear up?</div>'
        '<p>Browse the collection or speak directly with our team for help choosing your next sports essential.</p></div>',
        unsafe_allow_html=True,
    )
    st.link_button("Chat with Trinixan Sports on WhatsApp", order_url("Hello Trinixan Sports, I would like help choosing sports gear."), type="primary")


def render_shop(products: list[dict]) -> None:
    st.markdown('<div class="section-title">The Shop</div>', unsafe_allow_html=True)
    st.markdown('<div class="section-subtitle">Discover your next favourite gear. Add products to your cart and send one combined order when you are ready.</div>', unsafe_allow_html=True)
    cart_quantity, cart_total = cart_totals()
    saved_count = len(wishlist_state())
    st.markdown(
        f'<div class="pulse-bar"><span class="pulse-live"><i class="pulse-dot"></i> YOUR GAME. YOUR GEAR.</span>'
        f'<span class="pulse-stat"><strong>{cart_quantity}</strong> items in cart</span>'
        f'<span class="pulse-stat"><strong>{format_price(cart_total)}</strong> cart value</span>'
        f'<span class="pulse-stat"><strong>{saved_count}</strong> saved picks</span></div>',
        unsafe_allow_html=True,
    )
    if saved_count:
        with st.expander(f"♥ Your saved gear ({saved_count})"):
            saved_ids = wishlist_state()
            saved_products = [item for item in products if str(item["id"]) in saved_ids]
            render_product_grid(saved_products, "saved")
    if cart_quantity:
        st.button("Review cart and checkout →", type="primary", on_click=navigate_to_cart)
    sidebar, catalogue = st.columns([1, 3.25], gap="large")
    with sidebar:
        with st.container(border=True):
            st.markdown("**SHOP CATEGORIES**")
            category_options = ["All gear"] + [category.title() for category in CATEGORIES]
            stored_category = st.session_state.get("shop_category", "all gear")
            category_lookup = {item.lower(): item for item in category_options}
            default_category = category_lookup.get(str(stored_category).lower(), "All gear")
            selected_category = st.radio(
                "Choose a collection",
                category_options,
                index=category_options.index(default_category),
                key="shop_category_radio",
                label_visibility="collapsed",
            )
            st.session_state["shop_category"] = selected_category.lower()
            st.divider()
            st.caption("Need help choosing?")
            st.link_button("Ask us on WhatsApp", order_url("Hello, please help me choose an item from your sports shop."), use_container_width=True)

    with catalogue:
        search_term = st.text_input("Search the catalogue", placeholder="Search boots, jerseys, balls...", label_visibility="collapsed")
        filtered = products
        if selected_category != "All gear":
            filtered = [item for item in filtered if item["category"] == selected_category.lower()]
        if search_term.strip():
            term = search_term.strip().lower()
            filtered = [
                item for item in filtered
                if term in item.get("name", "").lower()
                or term in (item.get("description") or "").lower()
                or term in item.get("category", "").lower()
            ]
        sort_order = st.selectbox("Sort products", ["Recently added", "Name: A to Z", "Price: low to high", "Price: high to low"], label_visibility="collapsed")
        if sort_order == "Name: A to Z":
            filtered = sorted(filtered, key=lambda item: item.get("name", "").lower())
        elif sort_order == "Price: low to high":
            filtered = sorted(filtered, key=lambda item: float(item.get("price", 0)))
        elif sort_order == "Price: high to low":
            filtered = sorted(filtered, key=lambda item: float(item.get("price", 0)), reverse=True)
        st.caption(f"{len(filtered)} item(s) found")
        render_product_grid(filtered, "shop")


def render_cart(products: list[dict]) -> None:
    st.markdown('<div class="section-title">Your shopping cart</div>', unsafe_allow_html=True)
    st.markdown('<div class="section-subtitle">Everything you picked, together in one place. Adjust quantities before sending your order.</div>', unsafe_allow_html=True)
    cart = cart_state()
    # Refresh product details from the live catalogue while retaining selected quantities.
    live_products = {str(item["id"]): item for item in products}
    for product_id in list(cart):
        if product_id not in live_products:
            cart.pop(product_id, None)
        else:
            cart[product_id]["product"] = live_products[product_id]
    if not cart:
        st.info("Your cart is waiting for its first pick. Explore the shop and add your favourite gear.")
        st.button("Explore the shop ↗", type="primary", on_click=navigate_to_shop)
        return

    for product_id, item in list(cart.items()):
        product = item["product"]
        with st.container(border=True):
            image_col, detail_col, quantity_col, remove_col = st.columns([1, 2.5, 1.2, .8], vertical_alignment="center")
            with image_col:
                image_url = public_image_url(product.get("image_path"))
                if image_url:
                    st.image(image_url, use_container_width=True)
                else:
                    st.markdown('<div class="cart-placeholder">⚽</div>', unsafe_allow_html=True)
            with detail_col:
                st.markdown(f"**{product['name']}**")
                st.caption(product["category"].title())
                st.markdown(f'<div class="price">{format_price(product["price"])}</div>', unsafe_allow_html=True)
            with quantity_col:
                new_quantity = st.number_input(
                    "Qty", min_value=1, max_value=99, value=int(item["quantity"]),
                    step=1, key=f"cart_quantity_{product_id}",
                )
                cart[product_id]["quantity"] = int(new_quantity)
            with remove_col:
                if st.button("✕", key=f"cart_remove_{product_id}", help="Remove this item"):
                    cart.pop(product_id, None)
                    st.rerun()

    quantity, total = cart_totals()
    st.markdown('<div class="section-title">Order summary</div>', unsafe_allow_html=True)
    summary_col, checkout_col = st.columns([1, 1.2], gap="large")
    with summary_col:
        with st.container(border=True):
            st.markdown(f"**{quantity} item(s)**")
            for item in cart.values():
                product = item["product"]
                line_total = float(product["price"]) * int(item["quantity"])
                st.write(f"{product['name']} × {item['quantity']} — {format_price(line_total)}")
            st.divider()
            st.markdown(f'<div class="price">TOTAL · {format_price(total)}</div>', unsafe_allow_html=True)
            st.caption("Final delivery fees and availability can be confirmed by our team.")
    with checkout_col:
        with st.container(border=True):
            st.markdown("**Send your combined WhatsApp order**")
            customer_name = st.text_input("Your name", key="cart_customer_name", placeholder="Enter your name")
            customer_phone = st.text_input("Your contact number", key="cart_customer_phone", placeholder="+256...")
            delivery = st.selectbox("How would you like to receive your order?", ["Please advise me", "Delivery", "Pickup"], key="cart_delivery")
            location = st.text_input("Delivery area / pickup notes", key="cart_location", placeholder="Area, landmark or any instructions")
            if customer_name.strip():
                lines = [
                    "Hello Trinixan Sports! I'd like to place one combined order:",
                    "",
                    f"Customer: {customer_name.strip()}",
                    f"Contact: {customer_phone.strip() or 'Not provided'}",
                    f"Preference: {delivery}",
                    f"Location / notes: {location.strip() or 'To be confirmed'}",
                    "",
                ]
                for item in cart.values():
                    product = item["product"]
                    line_total = float(product["price"]) * int(item["quantity"])
                    lines.append(f"- {product['name']} | Qty: {item['quantity']} | {format_price(line_total)}")
                lines.extend(["", f"Estimated items total: {format_price(total)}", "Please confirm availability and delivery details. Thank you!"])
                st.link_button(
                    "Send combined order on WhatsApp ↗",
                    order_url("\n".join(lines)),
                    type="primary",
                    use_container_width=True,
                )
            else:
                st.info("Enter your name to prepare your WhatsApp order.")
    st.button("← Continue shopping", on_click=navigate_to_shop)


def render_wishlist(products: list[dict]) -> None:
    st.markdown('<div class="section-title">Your saved gear</div>', unsafe_allow_html=True)
    saved_ids = wishlist_state()
    saved_products = [item for item in products if str(item["id"]) in saved_ids]
    if not saved_products:
        st.info("No saved gear yet. Tap ♡ Save on a product to keep it here.")
        st.button("Explore the shop ↗", type="primary", on_click=navigate_to_shop)
        return
    render_product_grid(saved_products, "wishlist")


def render_account() -> None:
    """Cinematic customer account experience; customer identity never grants admin access."""
    st.markdown(
        """
        <style>
          .account-stage {
            position:relative; isolation:isolate; overflow:hidden; min-height:690px;
            display:grid; grid-template-columns:minmax(0,1.08fr) minmax(360px,.82fr);
            align-items:center; gap:clamp(2rem,5vw,5rem); padding:clamp(1.5rem,4vw,3.6rem);
            margin:1rem 0 1.4rem; border:1px solid rgba(255,255,255,.13); border-radius:30px;
            background:#07100f url('https://images.unsplash.com/photo-1522778119026-d647f0596c20?auto=format&fit=crop&w=1400&q=72') center 48%/cover no-repeat;
            box-shadow:0 30px 90px rgba(0,0,0,.42),inset 0 1px 0 rgba(255,255,255,.1);
          }
          .account-stage:before { content:''; position:absolute; inset:0; z-index:-1; background:
            linear-gradient(90deg,rgba(3,9,10,.91) 0%,rgba(3,10,11,.78) 43%,rgba(3,10,11,.48) 100%),
            linear-gradient(0deg,rgba(3,9,10,.6),transparent 45%),
            radial-gradient(circle at 80% 12%,rgba(104,245,196,.2),transparent 30%); }
          .account-brand { display:flex; align-items:center; gap:.8rem; color:#f6fff9; font-family:'Trebuchet MS',Arial,sans-serif; font-size:1rem; font-weight:800; letter-spacing:.09em; }
          .account-brand-mark { display:grid; place-items:center; width:48px; height:48px; border:1px solid rgba(104,245,196,.55); border-radius:15px; color:#68f5c4; background:linear-gradient(145deg,rgba(104,245,196,.22),rgba(255,255,255,.035)); box-shadow:0 0 28px rgba(104,245,196,.13),inset 0 1px 0 rgba(255,255,255,.2); font-size:1.15rem; font-style:italic; }
          .account-brand span { display:block; color:#68f5c4; font-size:.72rem; letter-spacing:.22em; margin-top:.12rem; }
          .account-copy { max-width:650px; padding:clamp(2rem,4vw,3.2rem); margin:1.5rem 0; border:1px solid rgba(255,255,255,.14); border-radius:26px; background:linear-gradient(90deg,rgba(3,9,10,.88),rgba(3,10,11,.52)),linear-gradient(0deg,rgba(3,9,10,.24),transparent),url('https://images.unsplash.com/photo-1522778119026-d647f0596c20?auto=format&fit=crop&w=1000&q=70') center/cover; box-shadow:0 24px 65px rgba(0,0,0,.28),inset 0 1px 0 rgba(255,255,255,.12); backdrop-filter:blur(12px); }
          .account-kicker { display:inline-flex; align-items:center; gap:.5rem; padding:.52rem .82rem; border:1px solid rgba(104,245,196,.34); border-radius:999px; color:#9bffdc; background:rgba(5,18,17,.42); backdrop-filter:blur(12px); font-size:.68rem; font-weight:850; letter-spacing:.16em; text-transform:uppercase; }
          .account-copy h1 { margin:1.25rem 0 .9rem; max-width:620px; color:#f7fff9; font-family:'Trebuchet MS',Arial,sans-serif; font-size:clamp(2.8rem,6vw,5.4rem); line-height:.99; letter-spacing:-.065em; text-wrap:balance; }
          .account-copy h1 span { color:#68f5c4; background:linear-gradient(90deg,#d8ff72,#68f5c4 60%,#c1ffe9); -webkit-background-clip:text; background-clip:text; -webkit-text-fill-color:transparent; }
          .account-copy p { max-width:490px; color:rgba(235,247,241,.82); font-size:1rem; line-height:1.8; }
          .account-benefits { display:flex; flex-wrap:wrap; gap:.65rem; margin-top:1.5rem; }
          .account-benefits span { padding:.58rem .8rem; border:1px solid rgba(255,255,255,.14); border-radius:999px; color:#e5f5ed; background:rgba(5,14,14,.38); backdrop-filter:blur(12px); font-size:.74rem; }
          .account-footnote { margin-top:2rem; color:rgba(230,245,237,.62); font-size:.68rem; font-weight:750; letter-spacing:.2em; text-transform:uppercase; }
          div[data-testid="stVerticalBlockBorderWrapper"]:has(.account-card-marker) {
            background:linear-gradient(145deg,rgba(17,29,31,.82),rgba(7,15,18,.78))!important;
            border:1px solid rgba(210,255,238,.2)!important; border-radius:26px!important;
            box-shadow:0 24px 65px rgba(0,0,0,.38),inset 0 1px 0 rgba(255,255,255,.14),0 0 35px rgba(104,245,196,.055)!important;
            backdrop-filter:blur(24px) saturate(135%)!important; padding:clamp(1.15rem,2vw,1.8rem)!important;
          }
          .account-card-marker { height:0; overflow:hidden; }
          .account-card-title { color:#f5fff9; font-family:'Trebuchet MS',Arial,sans-serif; font-size:1.7rem; font-weight:750; letter-spacing:-.04em; margin:.15rem 0 .2rem; }
          .account-card-subtitle { color:#aebfb8; font-size:.82rem; margin-bottom:1rem; }
          .account-separator { display:flex; align-items:center; gap:.8rem; color:#9db2a9; font-size:.65rem; font-weight:850; letter-spacing:.16em; margin:1rem 0; }
          .account-separator:before,.account-separator:after { content:''; flex:1; height:1px; background:rgba(180,255,224,.2); }
          div[data-testid="stRadio"]:has(label) > div[role="radiogroup"] { display:flex; width:100%; gap:.3rem; padding:.3rem; border:1px solid rgba(255,255,255,.12); border-radius:999px; background:rgba(0,0,0,.24); }
          div[data-testid="stRadio"] > div[role="radiogroup"] label { flex:1; justify-content:center; border-radius:999px; padding:.45rem .6rem; }
          div[data-testid="stRadio"] > div[role="radiogroup"] label:has(input:checked) { background:linear-gradient(110deg,#d8ff72,#68f5c4)!important; color:#07120f!important; }
          div[data-testid="stRadio"] > div[role="radiogroup"] label:has(input:checked) p { color:#07120f!important; font-weight:850!important; }
          div[data-testid="stRadio"] > div[role="radiogroup"] label p { font-size:.72rem!important; font-weight:800!important; letter-spacing:.04em; }
          div[data-testid="stTextInput"] input { background:rgba(2,9,11,.52)!important; border:1px solid rgba(207,255,237,.17)!important; border-radius:12px!important; color:#f4fff9!important; min-height:3rem; }
          div[data-testid="stTextInput"] input:focus { border-color:rgba(104,245,196,.72)!important; box-shadow:0 0 0 1px rgba(104,245,196,.24)!important; }
          div[data-testid="stFormSubmitButton"] button, div[data-testid="stButton"] button { min-height:3rem!important; }
          .account-google-note { color:#aebfb8; text-align:center; font-size:.7rem; margin-top:.5rem; }
          @media(max-width:900px) { .account-stage { grid-template-columns:1fr; gap:1rem; min-height:unset; background-position:58% center; } .account-copy { padding:1.6rem; margin:.8rem 0; } .account-copy h1 { max-width:560px; font-size:clamp(2.7rem,9vw,4.5rem); } }
          @media(max-width:600px) { .account-stage { padding:1.15rem; border-radius:22px; } .account-brand-mark { width:42px;height:42px; } .account-benefits { gap:.4rem; } .account-benefits span { font-size:.68rem; } }
          @media(prefers-reduced-motion:reduce) { .account-stage * { animation:none!important; transition:none!important; } }
          /* Champagne & Gold account treatment */
          .account-copy { background:linear-gradient(110deg,rgba(250,247,240,.96),rgba(244,235,218,.88)),url('https://images.unsplash.com/photo-1522778119026-d647f0596c20?auto=format&fit=crop&w=1000&q=70') center/cover!important; border:1px solid rgba(255,255,255,.95)!important; box-shadow:0 20px 55px rgba(66,52,29,.12)!important; }
          .account-brand { color:#292722!important; }
          .account-brand-mark { color:#98783f!important; background:linear-gradient(145deg,#f4e8ce,#fffdf8)!important; border-color:#d8c18f!important; box-shadow:0 8px 22px rgba(151,119,54,.12)!important; }
          .account-brand span { color:#98783f!important; }
          .account-kicker { color:#8d6e37!important; background:#f3e9d5!important; border-color:#dfc99e!important; }
          .account-copy h1 { color:#292722!important; }
          .account-copy h1 span { background:linear-gradient(90deg,#a88748,#c5a66a)!important; -webkit-background-clip:text!important; background-clip:text!important; -webkit-text-fill-color:transparent!important; }
          .account-copy p { color:#665e51!important; }
          .account-benefits span { color:#514a3f!important; background:rgba(255,253,248,.88)!important; border-color:#e5dac7!important; }
          .account-footnote { color:#81796d!important; }
          div[data-testid="stVerticalBlockBorderWrapper"]:has(.account-card-marker) { background:rgba(255,253,249,.96)!important; border:1px solid #e6dccb!important; box-shadow:0 22px 58px rgba(66,52,29,.12),inset 0 1px 0 #fff!important; backdrop-filter:blur(22px) saturate(125%)!important; }
          .account-card-title { color:#292722!important; }
          .account-card-subtitle, .account-google-note { color:#756f64!important; }
          .account-separator { color:#8b8171!important; }
          .account-separator:before,.account-separator:after { background:#e6dccb!important; }
          div[data-testid="stRadio"] > div[role="radiogroup"] { background:#f1eadf!important; border-color:#e3d6bf!important; }
          div[data-testid="stRadio"] > div[role="radiogroup"] label { color:#62594b!important; }
          div[data-testid="stRadio"] > div[role="radiogroup"] label:has(input:checked) { background:linear-gradient(110deg,#dfc895,#b99a5b)!important; color:#292722!important; }
          div[data-testid="stRadio"] > div[role="radiogroup"] label:has(input:checked) p { color:#292722!important; }
          div[data-testid="stTextInput"] input { background:#fffdf9!important; border:1px solid #ded3c0!important; color:#292722!important; }
          div[data-testid="stTextInput"] input:focus { border-color:#b99a5b!important; box-shadow:0 0 0 1px rgba(185,154,91,.22)!important; }
          div[data-testid="stTextInput"] label { color:#49443b!important; }
          div[data-testid="stButton"] > button[kind="primary"], div[data-testid="stFormSubmitButton"] > button[kind="primary"] { background:linear-gradient(110deg,#dfc895,#b99a5b)!important; color:#292722!important; -webkit-text-fill-color:#292722!important; border-color:#b99a5b!important; }
          @media(max-width:900px) { .account-copy { padding:1.6rem; } }
        </style>

        """,
        unsafe_allow_html=True,
    )

    google_identity = google_user()
    email_identity = customer_auth_user()
    if google_identity or email_identity:
        identity = google_identity or email_identity
        display_name = identity.get("name") or identity.get("full_name") or identity.get("email") or "Trinixan member"
        with st.container(border=True):
            st.markdown('<div class="account-card-marker"></div>', unsafe_allow_html=True)
            st.markdown("<div class=\"account-card-title\">You are in the team.</div>", unsafe_allow_html=True)
            st.success(f"You're signed in as {display_name}.")
            st.caption("Your customer account is separate from administrator permissions.")
            if email_identity and st.button("Sign out of email account", key="customer_email_signout"):
                st.session_state.pop("customer_auth", None)
                st.rerun()
            if google_identity and st.button("Sign out of Google", key="customer_google_account_signout"):
                st.logout()
        return

    left, right = st.columns([1.08, .82], gap="large")
    with left:
        st.markdown(
            '<div class="account-brand"><div class="account-brand-mark">TS</div><div>TRINIXAN<span>SPORTS</span></div></div>'
            '<div class="account-copy"><div class="account-kicker">✦ MORE THAN A STORE</div>'
            '<h1>A SPORTS<br>LIFESTYLE<br><span>EXPERIENCE.</span></h1>'
            '<p>Gear up for every challenge. Discover quality sports essentials, stay connected to the game and make every move count.</p>'
            '<div class="account-benefits"><span>✓ Premium quality</span><span>✓ Secure shopping</span><span>✓ Local support</span></div></div>'
            '<div class="account-footnote">TRINIXAN SPORTS&nbsp;&nbsp; • &nbsp;&nbsp;PLAY BOLDER</div>',
            unsafe_allow_html=True,
        )
    with right:
        with st.container(border=True):
            st.markdown('<div class="account-card-marker"></div>', unsafe_allow_html=True)
            st.markdown('<div class="account-card-title">Welcome to Trinixan</div>', unsafe_allow_html=True)
            st.markdown('<div class="account-card-subtitle">Sign in or create an account to continue.</div>', unsafe_allow_html=True)
            mode = st.radio("Account action", ["SIGN IN", "SIGN UP"], horizontal=True, label_visibility="collapsed", key="customer_account_mode")
            if mode == "SIGN IN":
                st.markdown('<div class="account-card-title" style="font-size:1.18rem">Welcome back</div>', unsafe_allow_html=True)
                with st.form("customer_signin_form", clear_on_submit=False):
                    email = st.text_input("Email address", placeholder="you@example.com", key="customer_login_email")
                    password = st.text_input("Password", type="password", placeholder="Your password", key="customer_login_password")
                    submitted = st.form_submit_button("Sign in  →", type="primary", use_container_width=True)
                if submitted:
                    if not email.strip() or not password:
                        st.error("Enter your email address and password.")
                    else:
                        try:
                            result = supabase_auth_request(
                                "token?grant_type=password",
                                {"email": email.strip().lower(), "password": password},
                            )
                            save_customer_session(result)
                            if customer_auth_user():
                                st.success("You're signed in. Welcome back!")
                                st.rerun()
                            st.error("We couldn't start your session. Please try again.")
                        except RuntimeError as error:
                            st.warning(str(error))
                        except ValueError as error:
                            st.error(str(error))
                        except requests.RequestException:
                            st.error("We couldn't reach the account service. Please try again shortly.")
                st.caption("Need help accessing your account?")
                st.link_button("Contact our team", order_url("Hello Trinixan Sports, I need help accessing my customer account."), use_container_width=True)
            else:
                st.markdown('<div class="account-card-title" style="font-size:1.18rem">Join the team</div>', unsafe_allow_html=True)
                with st.form("customer_signup_form", clear_on_submit=True):
                    full_name = st.text_input("Full name", placeholder="Your full name")
                    signup_email = st.text_input("Email address", placeholder="you@example.com")
                    signup_password = st.text_input("Create password", type="password", placeholder="At least 8 characters")
                    confirm_password = st.text_input("Confirm password", type="password")
                    accepted = st.checkbox("I agree to receive account verification and security emails.")
                    create_account = st.form_submit_button("Create account  →", type="primary", use_container_width=True)
                if create_account:
                    valid_email = re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", signup_email.strip())
                    if not full_name.strip() or not valid_email:
                        st.error("Enter your name and a valid email address.")
                    elif len(signup_password) < 8:
                        st.error("Choose a password with at least 8 characters.")
                    elif signup_password != confirm_password:
                        st.error("Your passwords do not match.")
                    elif not accepted:
                        st.error("Please confirm the account email notice to continue.")
                    else:
                        try:
                            email_redirect = setting("supabase", "email_redirect_url", "https://trinixan-sports.streamlit.app")
                            result = supabase_auth_request(
                                f"signup?redirect_to={quote(email_redirect, safe='')}",
                                {"email": signup_email.strip().lower(), "password": signup_password,
                                 "data": {"full_name": full_name.strip(), "name": full_name.strip()}},
                            )
                            if result.get("access_token"):
                                save_customer_session(result)
                                st.success("Your account is ready. Welcome to Trinixan Sports!")
                                st.rerun()
                            st.success("Account created! Check your email for a verification link before signing in.")
                        except RuntimeError as error:
                            st.warning(str(error))
                        except ValueError as error:
                            st.error(str(error))
                        except requests.RequestException:
                            st.error("We couldn't reach the account service. Please try again shortly.")
            if google_auth_configured():
                st.markdown('<div class="account-separator"><span>OR CONTINUE WITH</span></div>', unsafe_allow_html=True)
                google_icon, google_action = st.columns([0.16, 0.84], vertical_alignment="center", gap="small")
                with google_icon:
                    st.markdown(
                        """<div style="display:flex;justify-content:center;align-items:center;min-height:3rem">
                        <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48" width="25" height="25" aria-label="Google logo" role="img">
                          <path fill="#4285F4" d="M43.6 24.5c0-1.4-.1-2.8-.4-4.1H24v7.8h11c-.5 2.5-1.9 4.6-4.1 6v5h6.6c3.9-3.6 6.1-8.8 6.1-14.7z"/>
                          <path fill="#34A853" d="M24 44c5.5 0 10.1-1.8 13.5-4.8l-6.6-5c-1.8 1.2-4.1 2-6.9 2-5.3 0-9.8-3.6-11.4-8.4H5.8v5.2C9.2 39.6 16.1 44 24 44z"/>
                          <path fill="#FBBC05" d="M12.6 27.8c-.4-1.2-.7-2.5-.7-3.8s.2-2.6.7-3.8V15H5.8C4.4 17.7 3.6 20.8 3.6 24s.8 6.3 2.2 9l6.8-5.2z"/>
                          <path fill="#EA4335" d="M24 11.6c3 0 5.7 1 7.8 3.1l5.8-5.8C34.1 5.7 29.5 4 24 4 16.1 4 9.2 8.4 5.8 15l6.8 5.2c1.6-4.8 6.1-8.6 11.4-8.6z"/>
                        </svg></div>""",
                        unsafe_allow_html=True,
                    )
                with google_action:
                    if st.button("Continue with Google", key="account_google_login", use_container_width=True):
                        st.login("google")
            st.markdown('<div class="account-google-note">Your customer account never grants store administrator access.</div>', unsafe_allow_html=True)

def render_about() -> None:
    st.markdown('<div class="section-title">More than gear. It is a mindset.</div>', unsafe_allow_html=True)
    st.markdown('<div class="section-subtitle">The Trinixan Sports story.</div>', unsafe_allow_html=True)
    st.markdown(
        '<section class="hero"><div class="eyebrow">✦ OUR STORY</div>'
        '<h1>PLAY HARD.<br><span>SHOP SMART.</span></h1>'
        '<p>Trinixan Sports is here for athletes, teams and everyday sports lovers who want to show up prepared. We bring sportswear and training essentials together in one convenient place in Kampala.</p></section>',
        unsafe_allow_html=True,
    )
    values = [
        ("⚡", "Performance", "Gear and essentials for the effort you put into your game."),
        ("🤝", "Community", "A local sports partner that values players, teams and supporters."),
        ("🎯", "Convenience", "A simple way to discover products and order directly with our team."),
    ]
    cols = st.columns(3, gap="large")
    for col, (emoji, title, copy) in zip(cols, values):
        with col:
            with st.container(border=True):
                st.markdown(f'<div style="font-size:2rem">{emoji}</div>', unsafe_allow_html=True)
                st.subheader(title)
                st.write(copy)
    st.markdown("**Our promise**")
    st.write("We aim to make finding sports essentials straightforward, welcoming and convenient — whether you are preparing for match day, training or supporting your team.")
    st.button("Explore our collection  →", type="primary", on_click=navigate_to_shop)


def render_support() -> None:
    st.markdown('<div class="section-title">We are here to help.</div>', unsafe_allow_html=True)
    st.markdown('<div class="section-subtitle">Questions about products, orders or choosing the right gear? Reach our team.</div>', unsafe_allow_html=True)
    contact, inquiry = st.columns([1, 1.15], gap="large")
    with contact:
        with st.container(border=True):
            st.subheader("Trinixan Sports")
            st.write("📍 Kirinya Namboole, Kampala, Uganda")
            contact_number = re.sub(r"D", "", setting("store", "whatsapp_number", "256743923076"))
            st.write(f"📞 +{contact_number}" if contact_number else "📞 Contact us on WhatsApp")
            st.write("🕘 Mon–Sat: 9:00 AM–7:00 PM · Sun: 10:00 AM–4:00 PM")
            st.link_button("Chat with us on WhatsApp", order_url("Hello, I'd like to ask about your sports gear."), type="primary", use_container_width=True)
    with inquiry:
        with st.container(border=True):
            st.subheader("Send an enquiry")
            st.caption("We’ll open WhatsApp with your message ready to send.")
            with st.form("inquiry_form"):
                name = st.text_input("Your name")
                email = st.text_input("Email address")
                message = st.text_area("How can we help?")
                submitted = st.form_submit_button("Continue to WhatsApp", type="primary", use_container_width=True)
            if submitted:
                if not name.strip() or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email.strip()) or not message.strip():
                    st.error("Add your name, a valid email address and a message.")
                else:
                    inquiry_text = f"Hello, my name is {name.strip()}. My email is {email.strip()}. {message.strip()}"
                    st.link_button("Open your WhatsApp message", order_url(inquiry_text), type="primary")
    st.markdown('<div class="section-title">Quick answers</div>', unsafe_allow_html=True)
    with st.expander("How do I place an order?"):
        st.write("Open the Shop, choose your item and select its WhatsApp order button. Our team will help you complete the order.")
    with st.expander("Can I ask about a product before ordering?"):
        st.write("Absolutely. Use the WhatsApp support link or send an enquiry above.")
    with st.expander("Where is Trinixan Sports located?"):
        st.write("We are based in Kirinya Namboole, Kampala, Uganda.")

def save_product(product_id: int | None, name: str, category: str, price: float, description: str, uploaded_image) -> None:
    if not name.strip() or category not in CATEGORIES or price <= 0:
        raise ValueError("Enter a product name, choose a category, and use a price greater than zero.")
    if len(description) > 5000:
        raise ValueError("Keep descriptions under 5,000 characters.")

    client = supabase_client()
    new_path = store_uploaded_image(uploaded_image)
    values = {
        "name": name.strip(),
        "category": category,
        "price": price,
        "description": description.strip(),
    }
    if new_path:
        values["image_path"] = new_path
    old_image_path = None
    if product_id is not None:
        old = next((item for item in load_products() if item["id"] == product_id), {})
        old_image_path = old.get("image_path")

    try:
        if product_id is None:
            client.insert_product(values)
        else:
            client.update_product(product_id, values)
    except Exception:
        if new_path:
            try:
                delete_image(new_path)
            except Exception:
                pass
        raise

    # The database update has succeeded. A cleanup failure must never delete
    # the newly referenced image or make a successful save look unsuccessful.
    if new_path and old_image_path:
        try:
            delete_image(old_image_path)
        except Exception:
            st.warning("Product updated, but its previous image could not be removed from storage.")


def render_admin(products: list[dict]) -> None:
    st.markdown('<div class="section-title">Store admin</div>', unsafe_allow_html=True)
    google_admin = google_admin_authenticated()
    # A normal customer identity must never inherit an earlier password-admin session.
    password_admin = bool(st.session_state.get("admin_authenticated")) and not google_user()
    if not (google_admin or password_admin):
        claims = google_user()
        if claims and not google_admin:
            st.info("You are signed in as a customer. Store administration is restricted to the verified Trinixan administrator account.")
        username_config = setting("admin", "username")
        password_hash = setting("admin", "password_hash")
        if not username_config or not password_hash:
            st.info("Admin access is not configured yet. Add an admin username and password hash to Streamlit secrets.")
            return
        with st.form("admin_login", clear_on_submit=True):
            username = st.text_input("Username")
            password = st.text_input("Password", type="password")
            submitted = st.form_submit_button("Sign in", type="primary")
        if submitted:
            if hmac.compare_digest(username, username_config) and validate_password(password, password_hash):
                st.session_state["admin_authenticated"] = True
                st.rerun()
            st.error("The username or password is incorrect.")
        return

    top_left, top_right = st.columns([5, 1])
    with top_left:
        access_label = "Verified Google administrator" if google_admin else "Password-authenticated administrator"
        st.caption(f"{access_label} · Manage the products shown in your public store.")
    with top_right:
        if password_admin and st.button("Sign out", key="admin_password_sign_out"):
            st.session_state.pop("admin_authenticated", None)
            st.rerun()

    with st.expander("Add a product", expanded=not products):
        with st.form("add_product", clear_on_submit=True):
            name = st.text_input("Product name", max_chars=255)
            category = st.selectbox("Category", CATEGORIES)
            price = st.number_input("Price (UGX)", min_value=1.0, step=1000.0)
            description = st.text_area("Description", max_chars=5000)
            image = st.file_uploader("Product image (JPG, PNG or WebP; max 5 MB)", type=["jpg", "jpeg", "png", "webp"])
            submitted = st.form_submit_button("Add product", type="primary")
        if submitted:
            try:
                save_product(None, name, category, price, description, image)
                load_products.clear()
                st.success("Product added.")
                st.rerun()
            except ValueError as error:
                st.error(str(error))
            except Exception:
                st.error("The product could not be saved. Check your Supabase configuration and try again.")

    if not products:
        st.info("Your catalogue is empty. Add your first product above.")
        return

    st.markdown('<div class="section-title">Current products</div>', unsafe_allow_html=True)
    for product in products:
        with st.expander(f"{product['name']} · {format_price(product['price'])}"):
            with st.form(f"edit_product_{product['id']}"):
                name = st.text_input("Name", value=product["name"], max_chars=255)
                category = st.selectbox("Category", CATEGORIES, index=CATEGORIES.index(product["category"]))
                price = st.number_input("Price (UGX)", min_value=1.0, value=float(product["price"]), step=1000.0)
                description = st.text_area("Description", value=product.get("description") or "", max_chars=5000)
                image = st.file_uploader("Replace image", type=["jpg", "jpeg", "png", "webp"], key=f"image_{product['id']}")
                save = st.form_submit_button("Save changes", type="primary")
            if save:
                try:
                    save_product(product["id"], name, category, price, description, image)
                    load_products.clear()
                    st.success("Product updated.")
                    st.rerun()
                except ValueError as error:
                    st.error(str(error))
                except Exception:
                    st.error("The product could not be updated. Check your Supabase configuration and try again.")
            confirm_delete = st.checkbox("I confirm that I want to permanently delete this product.", key=f"confirm_delete_{product['id']}")
            if st.button("Delete product", key=f"delete_{product['id']}", disabled=not confirm_delete):
                try:
                    supabase_client().delete_product(product["id"])
                    delete_image(product.get("image_path"))
                    load_products.clear()
                    st.success("Product deleted.")
                    st.rerun()
                except Exception:
                    st.error("The product could not be deleted. Try again.")



def main() -> None:
    heading()
    page = st.radio(
        "Main navigation",
        ["Home", "Shop", "Cart", "Wishlist", "Account", "About", "Support", "Admin"],
        horizontal=True,
        label_visibility="collapsed",
        key="main_navigation",
    )
    try:
        products = load_products()
    except Exception as error:
        st.error("The store database connection failed. Check the Supabase project URL, secret key and API access.")
        if isinstance(error, requests.HTTPError) and error.response is not None:
            st.caption(f"Supabase returned HTTP {error.response.status_code}. Check the Streamlit app logs for the detailed diagnostic.")
        else:
            st.caption(f"Connection diagnostic: {type(error).__name__}. Check the Streamlit app logs for details.")
        return

    if page == "Home":
        render_home(products)
    elif page == "Shop":
        render_shop(products)
    elif page == "Cart":
        render_cart(products)
    elif page == "Wishlist":
        render_wishlist(products)
    elif page == "Account":
        render_account()
    elif page == "About":
        render_about()
    elif page == "Support":
        render_support()
    else:
        render_admin(products)

    st.markdown(
        f'<div class="footer">© {__import__("datetime").datetime.now().year} Trinixan Sports · '
        "Orders and enquiries are completed with our team on WhatsApp.</div>",
        unsafe_allow_html=True,
    )


main()
