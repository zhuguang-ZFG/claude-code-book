"""Front-matter page builders: cover, imprint, revisions, routes, TOC."""
from __future__ import annotations

from .labels import esc, note, route_map_lead, ui

_PRODUCT_SEALS: dict[str, str] = {
    "book": "御舆",
    "collected": "合订",
    "llm": "模型",
    "prompt": "提示",
    "omp": "OMP",
    "pi": "PI",
    "kimi": "KIMI",
    "vibe": "VIBE",
    "t3code": "T3",
}


def cover(manifest: dict, lang: str) -> str:
    from .art import cover_plate
    from .style import wheel
    title = manifest["title"][lang]
    main, _, tail = title.partition("：")
    if main == title:
        main, _, tail = title.partition(":")
        tail = tail.strip()
    epigraph = manifest["epigraph"][lang]
    epi, _, epi_src = epigraph.rpartition("——")
    if not epi:
        epi, epi_src = epigraph, ""
    lic = manifest["license"]
    product = manifest.get("product", "book")
    is_agent = product in {"opencode", "deepseek", "hermes", "codex"}
    plate = cover_plate(lang, product)
    # the plate carries a 30-spoke wheel of its own; a second one under the
    # title would be the same motif twice within a hand's width
    mark = "" if plate else wheel(26)
    src_line = (f'<span class="epi-src">——{esc(epi_src.strip())}</span>'
                if epi_src else "")
    seal_text = (manifest.get("seal") or {}).get(lang) or _PRODUCT_SEALS.get(product) or main.strip()[:2]
    is_latin_seal = seal_text.isascii()
    seal_cls = "cover-seal cover-seal-latin" if is_latin_seal else "cover-seal"
    seal = (f'<span class="{seal_cls}" aria-hidden="true">{esc(seal_text)}</span>'
            if lang == "zh" and seal_text and not is_agent else "")
    kicker = (manifest.get("kicker") or {}).get(lang) or ui("cover_kicker", lang)
    volume_class = f" agent-volume av-{product}" if is_agent else ""
    tail_html = f'<span class="bt-tail">{esc(tail.strip())}</span>' if tail.strip() else ""
    return (f'<section class="front-page cover{volume_class}" id="cover">'
            f'<div class="cover-inner">{seal}'
            f'<p class="cover-kicker">{esc(kicker)}</p>'
            f'<h1 class="book-title"><span class="bt-main">{esc(main.strip())}</span>'
            f'{tail_html}</h1>'
            f'<div class="cover-rule"><i></i>{mark}<i></i></div>'
            f'{plate}'
            f'<p class="book-sub">{esc(manifest["subtitle"][lang])}</p>'
            f'<p class="book-epi">{esc(epi.strip())}{src_line}</p>'
            f'<div class="cover-foot">'
            f'<span class="book-author">{esc(manifest["author"])}</span>'
            f'<span class="cover-ver">v{esc(manifest["version"])} · '
            f'{esc(manifest["date"])} · <b>{esc(lic["name"])}</b></span>'
            f'</div></div></section>')


def imprint(manifest: dict, lang: str) -> str:
    lic = manifest["license"]
    rows = [
        (ui("author", lang), esc(manifest["author"])),
        (ui("edition", lang), f'v{esc(manifest["version"])}'),
        (ui("date", lang), esc(manifest["date"])),
        (ui("license", lang),
         f'<a class="ext" href="{lic["url"]}" rel="noopener">{esc(lic["name"])}</a>'),
    ]
    dl = "".join(f'<div class="ip-row"><dt>{k}</dt><dd>{v}</dd></div>'
                 for k, v in rows)
    notice = (manifest.get("notice") or {}).get(lang) or ui("notice_body", lang)
    return (f'<section class="front-page" id="imprint">'
            f'<h1 class="page-title">{esc(ui("imprint", lang))}</h1>'
            f'<dl class="imprint-list">{dl}</dl>'
            f'<h2 class="ip-notice-t">{esc(ui("notice", lang))}</h2>'
            f'<p class="ip-notice">{esc(notice)}</p></section>')


def revisions_page(entries: list[dict], lang: str) -> str:
    items = []
    for e in entries:
        lis = "".join(f"<li>{note(x)}</li>" for x in e.get(lang, []))
        items.append(f'<h2 class="rev-v">v{esc(e["version"])}'
                     f'<span class="rev-d">{esc(e["date"])}</span></h2><ul>{lis}</ul>')
    return (f'<section class="front-page revisions" id="revisions">'
            f'<h1 class="page-title">{esc(ui("revisions", lang))}</h1>'
            f'{"".join(items)}</section>')


def how_to_read(manifest: dict, lang: str, paths: dict | None = None) -> str:
    from .pages import tier_legend

    # a volume may ship without curated routes (`start_reading` absent): the
    # page then opens straight on the part list instead of an empty card grid
    cards = "".join(
        f'<div class="route-card"><h3>{esc(r["label"][lang])}</h3>'
        f'<p>{esc(r["body"][lang])}</p></div>'
        for r in (manifest.get("start_reading") or []))
    grid = f'<div class="route-grid">{cards}</div>' if cards else ""
    parts = "".join(
        f'<li><a class="xref" href="#{p["units"][0]["id"]}">'
        f'{esc(p["no"][lang])} · {esc(p["title"][lang])}</a>'
        f'<span class="route-goal">{esc(p["goal"][lang])}</span></li>'
        for p in manifest["parts"])
    return (f'<section class="front-page" id="how-to-read">'
            f'<h1 class="page-title">{esc(ui("how", lang))}</h1>'
            f'{grid}'
            f'<ul class="route-parts">{parts}</ul>{tier_legend(paths, lang)}</section>')


def route_map_page(manifest: dict, lang: str, nos: dict[str, str]) -> str:
    """The whole book as one road, for the reader who wants to know how far it
    goes before opening it. The drawing is the ornament; the list under it is
    the thing itself, because the numbers written inside an `aria-hidden`
    picture are unreachable to a screen reader and carry no link."""
    from .style import itinerary, key_mark

    front = manifest["front"]["id"]
    front_stop = (front, nos.get(front, ""))
    side = [(a["id"], nos.get(a["id"], "")) for a in manifest["appendices"]]
    siding = f'{ui("appendix", lang)} · {ui("rm_side", lang)}'
    legs = [(f'{p["no"][lang]} · {p["title"][lang]}',
             [(u["id"], nos.get(u["id"], "")) for u in p["units"]])
            for p in manifest["parts"]]
    # the foreword is the wheel at the head of the road rather than a ring on
    # it: it is where the team harnesses up, not a station you travel to
    rows = [(front, ui("front", lang), [front_stop], ui("rm_why_front", lang))]
    rows += [(p["id"], head, stops, p["goal"][lang])
             for p, (head, stops) in zip(manifest["parts"], legs)]
    # A preview volume may ship no appendices at all. The road then ends at
    # its last part instead of raising on an empty siding list.
    if side:
        rows.append((side[0][0], siding, side, ui("rm_why_apx", lang)))

    def li(anchor: str, head: str, stops: list[tuple[str, str]], why: str) -> str:
        numbers = " ".join(n for _a, n in stops if n)
        return (f'<li><p class="rm-head"><a class="xref" href="#{anchor}">'
                f'{esc(head)}</a><span class="rm-nos">{esc(numbers)}</span></p>'
                f'<p class="rm-why">{esc(why)}</p></li>')

    kinds = [("wheel", "rm_key_wheel"), ("ring", "rm_key_ring")]
    if side:
        kinds.append(("siding", "rm_key_siding"))
    keys = "".join(f'<li>{key_mark(kind)}{esc(ui(label, lang))}</li>'
                   for kind, label in kinds)
    route = [(esc(head), stops) for head, stops in legs]
    if side:
        route.append((esc(siding), side))
    map_svg = itinerary("route", route,
                        start_label=esc(nos.get(front, "")))
    chapters = sum(len(p["units"]) for p in manifest["parts"])
    return (f'<section class="front-page route-map" id="route-map">'
            f'<h1 class="page-title">{esc(ui("route_map", lang))}</h1>'
            f'<p class="rm-lead">{esc(route_map_lead(lang, chapters, manifest.get("product", "")))}</p>'
            f'{map_svg}'
            f'<ul class="rm-key">{keys}</ul>'
            f'<ul class="rm-legs">{"".join(li(*r) for r in rows)}</ul></section>')


def part_divider(part: dict, lang: str, idx: int,
                 rows: list[tuple[str, str, str]]) -> str:
    from .style import route_map, wheel
    from . import art
    items = "".join(
        f'<li><a class="xref" href="#{anchor}" data-no="{esc(no)}">'
        f'{esc(label)}</a></li>'
        for anchor, no, label in rows)
    return (f'<section class="part-divider" id="{part["id"]}">'
            f'<span class="pd-ghost" aria-hidden="true">{wheel(360)}</span>'
            f'<div class="pd-inner">{art.headpiece(part["id"], lang)}'
            f'<p class="pd-no">{esc(part["no"][lang])}</p>'
            f'<h1 class="pd-title">{esc(part["title"][lang])}</h1>'
            f'<div class="cover-rule"><i></i>{wheel(24)}<i></i></div>'
            f'<p class="pd-motto">{esc(part["motto"][lang])}</p>'
            f'<p class="pd-goal">{esc(part["goal"][lang])}</p>'
            f'{route_map(part["id"], len(rows))}'
            f'<ol class="pd-list">{items}</ol>'
            f'</div></section>')


def volume_divider(volume: dict, lang: str, idx: int,
                   rows: list[tuple[str, str, str]], counts: str = "") -> str:
    """The door of one volume inside a collected edition.

    It borrows the part divider's sheet: a volume and a part are both "you are
    entering a larger thing", and giving the volume its own layout would make
    the first part of every volume look like a demotion. `rows` are the parts
    the volume opens, so the reader can see the whole volume before its first
    chapter. `counts` is the volume's size (parts · chapters), which lets a
    reader choose a volume without opening its contents."""
    from .style import route_map, wheel
    items = "".join(
        f'<li><a class="xref" href="#{anchor}" data-no="{esc(no)}">'
        f'{esc(label)}</a></li>'
        for anchor, no, label in rows)
    motto = (volume.get("motto") or {}).get(lang, "")
    goal = (volume.get("goal") or {}).get(lang, "")
    title = volume["title"][lang]
    main, separator, tail = title.partition("：")
    if not separator:
        main, separator, tail = title.partition(":")
    title_html = esc(title)
    if separator and tail.strip():
        title_html = (f'<span class="vd-title-main">{esc(main + separator)}</span>'
                      f'<span class="vd-title-tail">{esc(tail)}</span>')
    list_cls = "pd-list pd-list-cols" if len(rows) > 6 else "pd-list"
    return (f'<section class="part-divider volume-divider" id="{volume["id"]}">'
            f'<span class="pd-ghost" aria-hidden="true">{wheel(360)}</span>'
            f'<div class="pd-inner">'
            f'<p class="pd-no">{esc(volume["no"][lang])}</p>'
            f'<h1 class="pd-title">{title_html}</h1>'
            + (f'<p class="pd-count">{esc(counts)}</p>' if counts else "")
            + f'<div class="cover-rule"><i></i>{wheel(24)}<i></i></div>'
            + (f'<p class="pd-motto">{esc(motto)}</p>' if motto else "")
            + (f'<p class="pd-goal">{esc(goal)}</p>' if goal else "")
            + f'{route_map("vol-" + volume["id"], len(rows))}'
            f'<ol class="{list_cls}">{items}</ol>'
            f'</div></section>')


_ROMAN = ["", "Ⅰ", "Ⅱ", "Ⅲ", "Ⅳ", "Ⅴ", "Ⅵ", "Ⅶ", "Ⅷ", "Ⅸ", "Ⅹ", "Ⅺ", "Ⅻ"]


def toc_html(entries: list[dict], lang: str) -> str:
    """entries: {'kind': 'part'|'row'|'hr', 'anchor', 'no', 'title'}.
    Parts link to their divider page; rows carry a page-ref placeholder
    that the PDF pass stamps with the printed folio. Each part and its rows
    form one group, so a heading never strands itself on the previous page."""
    chunks: list[list[str]] = [[]]

    def close() -> None:
        if any(c.strip() for c in chunks[-1]):
            chunks.append([])

    for e in entries:
        kind = e["kind"]
        if kind in ("part", "hr", "volume"):
            close()
        if kind in ("part", "volume"):
            no = (f'<span class="tp-no">{esc(e["no"])}</span>'
                  if e["no"] else "")
            # a bound volume outranks a part: in a nine-volume omnibus the
            # part rows repeat Ⅰ–Ⅶ in every volume, so the volume row has to
            # look like a different rank or the contents reads as one list
            cls = "toc-vol" if kind == "volume" else "toc-part"
            chunks[-1].append(
                f'<a class="{cls}" href="#{e["anchor"]}">{no}'
                f'<span class="tp-tx">{esc(e["title"])}</span>'
                f'<span class="page-ref" data-ref="{e["anchor"]}"></span></a>')
        elif kind == "hr":
            chunks[-1].append('<hr class="toc-hr">')
        else:
            no_html = (f'<span class="toc-n">{esc(e["no"])}</span>'
                       if e["no"] else '<span class="toc-n toc-n-guide">导</span>')
            chunks[-1].append(
                f'<a class="toc-row" href="#{e["anchor"]}">'
                f'{no_html}'
                f'<span class="toc-t">{esc(e["title"])}</span>'
                f'<span class="leader"></span>'
                f'<span class="page-ref" data-ref="{e["anchor"]}"></span></a>')
    groups = "".join(f'<div class="toc-group">{"".join(c)}</div>'
                     for c in chunks if any(x.strip() for x in c))
    return (f'<section class="front-page toc" id="toc">'
            f'<h1 class="page-title">{esc(ui("toc", lang))}</h1>'
            f'{groups}</section>')


