# SPDX-License-Identifier: GPL-3.0-or-later
"""Render supplied evidence for people. No scene access, translation service, or file I/O."""
from html import escape
from re import fullmatch, sub
from urllib.parse import quote

VIEWS = ("front", "back", "left", "right", "top", "three_quarter")
HEADERS = ("item", "before", "after", "action", "result")
STATES = ("CHECKED", "REVIEW", "FAIL", "UNVERIFIED", "WAIT_FOR_USER")
KEYS = (*VIEWS, *HEADERS, *STATES)
_WORDS = {
    "en": ("Front", "Back", "Left", "Right", "Top", "Three-quarter",
           "Check", "Before", "After", "Action", "Result",
           "Checked", "Needs review", "Failed", "Not verified", "Awaiting your approval"),
    "zh-hant": ("正面", "背面", "左側", "右側", "頂面", "斜視",
                "檢查項目", "修正前", "修正後", "處理方式", "結果",
                "已檢查", "需複核", "未通過", "未驗證", "等待你確認"),
    "zh-hans": ("正面", "背面", "左侧", "右侧", "顶面", "斜视",
                "检查项目", "修正前", "修正后", "处理方式", "结果",
                "已检查", "需复核", "未通过", "未验证", "等待你确认"),
    "ja": ("正面", "背面", "左側面", "右側面", "上面", "斜め",
           "検査項目", "修正前", "修正後", "対応内容", "結果",
           "確認済み", "要確認", "不合格", "未検証", "承認待ち"),
    "ko": ("정면", "후면", "좌측면", "우측면", "윗면", "사선",
           "검사 항목", "수정 전", "수정 후", "조치", "결과",
           "검사 완료", "검토 필요", "실패", "미검증", "승인 대기 중"),
    "es": ("Frontal", "Posterior", "Izquierda", "Derecha", "Superior", "Tres cuartos",
           "Comprobación", "Antes", "Después", "Acción", "Resultado",
           "Comprobado", "Requiere revisión", "Fallo", "Sin verificar", "Pendiente de aprobación"),
    "fr": ("Face", "Dos", "Gauche", "Droite", "Dessus", "Trois quarts",
           "Contrôle", "Avant", "Après", "Intervention", "Résultat",
           "Vérifié", "À revoir", "Échec", "Non vérifié", "En attente de votre accord"),
    "de": ("Vorne", "Hinten", "Links", "Rechts", "Oben", "Dreiviertelansicht",
           "Prüfpunkt", "Vorher", "Nachher", "Maßnahme", "Ergebnis",
           "Geprüft", "Prüfung erforderlich", "Fehlgeschlagen", "Nicht geprüft", "Freigabe ausstehend"),
}
_STYLE = """
*{box-sizing:border-box}body{max-width:1100px;margin:auto;padding:4% 5%;color:#1a3029;background:#fff;
font:16px/1.55 system-ui,'Noto Sans TC','Noto Sans JP',sans-serif;overflow-wrap:anywhere}
h1{font-size:clamp(1.5rem,4vw,2.3rem);line-height:1.2}p{max-width:75ch}
.gallery{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:1rem}
.pair{grid-template-columns:repeat(2,minmax(0,1fr))}
figure{margin:0}img{width:100%;height:auto;display:block}figcaption{padding:.35rem 0 .75rem}
table{width:100%;border-collapse:collapse;margin:1.6rem 0;font-size:.93rem}
th,td{vertical-align:top;padding:.65rem;text-align:start;border-bottom:1px solid #d3dfd9}
th{border-block:1px solid #50736a;color:#29594d}td:last-child{font-weight:600}
@media screen and (max-width:640px){.gallery{grid-template-columns:repeat(2,minmax(0,1fr))}
th,td{padding:.3rem;font-size:.78rem}}
@media print{body{padding:0;font-size:10pt}tr,figure{break-inside:avoid}thead{display:table-header-group}}
"""

def _text(s):
    if not isinstance(s, str) or not s.strip() or any(ord(c)<32 or 127<=ord(c)<=159 for c in s):
        raise ValueError("Supply nonempty single-line display strings")
    return s


def glossary(locale, labels=None):
    """Pass a resolved BCP 47 language tag. Missing translations are never filled from another language."""
    if not fullmatch(r"[A-Za-z]{2,8}(?:-[A-Za-z0-9]{1,8})*", locale):
        raise ValueError("Expected a language tag")
    if labels is not None:
        if set(labels) != set(KEYS):
            raise ValueError("Provide the complete label set")
        return {k:_text(labels[k]) for k in KEYS}
    parts = locale.lower().split("-")
    key = parts[0]
    if key == "zh":
        if "hans" in parts or ("hant" not in parts and {"cn","sg"} & set(parts)):
            key = "zh-hans"
        elif "hant" in parts or {"tw","hk","mo"} & set(parts):
            key = "zh-hant"
    if key not in _WORDS:
        raise ValueError("Resolve the language or supply all labels in the target language")
    return dict(zip(KEYS, _WORDS[key], strict=True))


def _link(path):
    parts = _text(path).split("/")
    if not path.lower().endswith(".png") or any(
            p.startswith(".") or p.endswith((".", " ")) or not fullmatch(r"[\w. +()-]+", p)
            for p in parts):
        raise ValueError("Use a project-relative PNG path without traversal")
    return quote(path, safe="/-._")


def _md(s):
    return sub(r"([\\\x60*_{}\[\]()#+.!|~$>-])", r"\\\1", escape(s, quote=False))


def render(locale, *, title, summary, rows=(), views=None, pair=None, labels=None, rtl=False):
    """Return Markdown and a printable HTML document. Caller supplies localized prose and checked evidence."""
    words = glossary(locale, labels)
    _text(title)
    _text(summary)
    direction = "rtl" if rtl else "ltr"
    md = ["# " + _md(title), "", _md(summary), ""]
    html = [f'<!doctype html><html lang="{locale}" dir="{direction}"><head><meta charset="utf-8">',
            '<meta name="viewport" content="width=device-width,initial-scale=1">',
            '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; img-src \'self\' file:; style-src \'unsafe-inline\'; base-uri \'none\'">',
            f'<title>{escape(title)}</title><style>{_STYLE}</style></head><body>',
            f'<h1>{escape(title)}</h1><p>{escape(summary)}</p>']
    for keys, files, cls in ((VIEWS, views, "gallery"), (("before", "after"), pair, "gallery pair")):
        if files is None:
            continue
        if set(files) != set(keys) or len(set(files.values())) != len(keys):
            raise ValueError("Each view needs a distinct file and the correct key")
        html.append(f'<div class="{cls}">')
        for key in keys:
            caption, src = words[key], _link(files[key])
            html.append(f'<figure><img src="{src}" alt="{escape(caption)}"><figcaption>{escape(caption)}</figcaption></figure>')
            md.extend([f'**{_md(caption)}**', "", f'![{_md(caption)}]({src})', ""])
        html.append('</div>')
    rows = list(rows)
    if rows:
        def line(cells):
            return "| " + " | ".join(_md(x) for x in cells) + " |"
        heads = [words[k] for k in HEADERS]
        md += [line(heads), "|" + "---|" * len(heads)]
        html.append('<table><thead><tr>' + ''.join(f'<th scope="col">{escape(h)}</th>' for h in heads) +
                    '</tr></thead><tbody>')
        for item, before, after, action, state in rows:
            if state not in STATES:
                raise ValueError("Never infer a human decision or a new QA status")
            if (before is None or after is None) and state == "CHECKED":
                raise ValueError("Missing comparison evidence")
            values = [_text(item), *[words["UNVERIFIED"] if x is None else _text(x)
                                   for x in (before, after)], _text(action), words[state]]
            md.append(line(values))
            html.append('<tr>' + ''.join(f'<td><bdi>{escape(x)}</bdi></td>' for x in values) + '</tr>')
        html.append('</tbody></table>')
    html.append('</body></html>')
    return {"md":"\n".join(md).rstrip()+"\n", "html":"\n".join(html)+"\n"}
