"""Flat event messages from fictional exhibition-guide publishing jobs."""
from html import escape
from random import Random


def _programme():
    # Native source-column labels followed by the four programme entries.
    return {
        "en": (("Title", "Summary", "Room"), (
            ("Paper birds", 'Fold one sheet into a flock of "swifts".'),
            ("The blue hour", "Watch a lantern draw shadows across the ceiling."),
            ("Pocket radio 📻", "Build a city of sound using three small dials."),
            ("Garden café", "Draw the leaves reflected in a teacup."))),
        "fr": (("Titre", "Résumé", "Salle"), (
            ("Oiseaux de papier", "Une seule feuille devient une nuée de martinets."),
            ("L’heure bleue", "Une lanterne dessine des ombres au plafond."),
            ("Radio de poche 📻", "Trois boutons suffisent pour créer une ville sonore."),
            ("Café du jardin", "Dessinez les feuilles qui se reflètent dans une tasse."))),
        "ja": (("見出し", "概要", "会場"), (
            ("紙の鳥", "一枚の紙を折って、鳥の群れを作ります。"),
            ("青の時間", "ランタンの光が天井に影を描きます。"),
            ("ポケットラジオ 📻", "三つのつまみで音の街を作ります。"),
            ("庭のカフェ", "カップに映る葉を描いてみましょう。"))),
        "ar": (("العنوان", "الملخص", "القاعة"), (
            ("طيور ورقية", "اطوِ ورقة واحدة لتصنع سربًا من الطيور."),
            ("الساعة الزرقاء", "شاهد الفانوس يرسم الظلال على السقف."),
            ("مذياع الجيب 📻", "اصنع مدينة من الأصوات بثلاثة أزرار صغيرة."),
            ("مقهى الحديقة", "ارسم أوراق الشجر المنعكسة في فنجان الشاي."))),
    }


def _layout(emit, lang, title, lead):
    if lang == "ar":
        emit("layout.rtl", "typesetter", lang=lang, direction="rtl", align="right",
             isolated_clock=True, title_length=len(title), number_style="latin")
    elif lang == "ja":
        emit("layout.cjk", "typesetter", lang=lang, column_width=18, vertical=False,
             heading_units=len(title), stop_count=lead.count("。"), wrap="character")
    else:
        words = lead.split()
        emit("layout.wrap", "typesetter", lang=lang, wrap="word", word_count=len(words),
             longest_word=max(map(len, words)), combining_marks=title.count("\u0301"),
             double_quotes='"' in lead)


def cases(seed: int) -> dict[str, list]:
    unit = Random(seed).random

    def pick(n):
        return int(unit() * n)

    def shuffled(items):
        items = list(items)
        for i in range(len(items) - 1, 0, -1):
            j = pick(i + 1)
            items[i], items[j] = items[j], items[i]
        return items

    content, records, live = _programme(), [], {}
    retry_page = pick(4)
    job = 0

    def emit(tag, process, **fields):
        # The supervisor writes an envelope first. Worker messages arrive
        # with their own payload first and get context appended by the relay.
        header = {"seq": len(records) + 1, "job": job, "tag": tag, "process": process}
        if process in ("queue", "release"):
            records.append(header | fields)
        else:
            records.append(fields | header)

    for revision in (1, 2):
        for page in shuffled(range(4)):
            room = 1 + pick(12)
            opens = f"{9 + pick(10):02d}:{15 * pick(4):02d}"
            width, height = 520 + pick(1300), 420 + pick(800)
            poster = f"poster-{page}-{revision}.webp"
            retry = revision == 2 and page == retry_page
            for attempt in range(1, 3 if retry else 2):
                job += 1
                previous = live.get(page, {})
                order = shuffled(content)
                broken = order[1] if retry and attempt == 1 else None
                emit("job.retry" if attempt == 2 else "job.queued", "queue",
                     section=page, revision=revision, attempt=attempt, batch_size=len(order),
                     parent_job=job - 1 if attempt == 2 else None, priority=attempt == 2)
                emit("worker.started", "builder", slot=1 + pick(3), existing=len(previous),
                     importer="editor" if revision == 1 else "sheet", room=room, opens=opens,
                     draft=False, shared_poster=poster)
                output_width = min(width, 900)
                emit("image.fit" if width > 900 else "image.copy", "media",
                     original_width=width, original_height=height, output_width=output_width,
                     output_height=(height * output_width + width // 2) // width,
                     decorative=True, alt="", asset=poster)

                staged = {}
                for lang in order:
                    labels, entries = content[lang]
                    heading, description, location = labels
                    title, lead = entries[page]
                    if revision == 2 and lang == "fr":
                        # A second exporter supplies decomposed acute accents.
                        description = description.replace("é", "e\u0301")
                        title = title.replace("é", "e\u0301")
                    summary = lead + "\n" + location + " " + str(room) + " · " + opens
                    source = {heading: title, description: summary, location: room}
                    if revision == 2:
                        source = dict(reversed(source.items()))
                    emit("copy.loaded", "reader", lang=lang, encoding="UTF-8",
                         delimiter="\t" if revision == 2 else None, **source)
                    _layout(emit, lang, title, lead)

                    asset = "retired.webp" if lang == broken else poster
                    direction = "rtl" if lang == "ar" else "ltr"
                    paragraph = escape(summary)
                    if lang == "ar":
                        paragraph = paragraph.replace(opens, f'<bdi dir="ltr">{opens}</bdi>')
                    body = (f'<article lang="{lang}" dir="{direction}"><h1>{escape(title)}</h1>'
                            f'<img src="{asset}" alt=""><p>{paragraph}</p></article>')
                    size = len(body.encode("utf-8"))
                    emit("page.rendered", "renderer", lang=lang, direction=direction,
                         markup=body, characters=len(body), utf8_bytes=size, image=asset)
                    emit("search.staged", "indexer", lang=lang, document=f"{page}/{lang}",
                         display=title, snippet=lead, snippet_chars=len(lead),
                         stored_fields=2, published=False)
                    old = previous.get(lang)
                    staged[lang] = size
                    emit("file.added" if old is None else "file.replaced", "stager",
                         lang=lang, target=f"{lang}/show-{page}.html", previous_bytes=old,
                         bytes_written=size, byte_delta=size - (old or 0), temporary=True)
                    if lang == broken:
                        emit("asset.missing", "checker", lang=lang, wanted=poster,
                             actual=asset, severity="error", field="img.src",
                             message='No file for "retired.webp" in the staged bundle.',
                             field_pattern=r"img\.src")

                total = sum(staged.values())
                # Per-language counters retain worker completion order.
                emit("manifest.checked", "release", pages=len(staged), total_bytes=total,
                     failed_locale=broken, valid=broken is None,
                     **{f"{lang}.bytes": size for lang, size in staged.items()})
                if broken is None:
                    live[page] = staged
                    emit("release.activated", "release", active_revision=revision,
                         replaced=bool(previous), new_bytes=total,
                         previous_total=sum(previous.values()), live_pages=4 * len(live),
                         searchable=True)
                else:
                    emit("release.discarded", "release", reason="missing asset",
                         kept_revision=revision - 1, retained_bytes=sum(previous.values()),
                         discarded_files=len(staged), retry_allowed=True)
                # The inventory holds only live HTML. Paths arrive as flat
                # labels in section order and then in language completion order.
                sizes = {f"{lang}/show-{section}.html": n for section, files in live.items()
                         for lang, n in files.items()}
                emit("site.inventory", "release", sections=len(live),
                     pages_online=len(sizes), html_bytes=sum(sizes.values()), **sizes)
                emit("worker.exited", "builder", status=0 if broken is None else 1,
                     committed=broken is None, cleanup=True, requeue=broken is not None,
                     error=None if broken is None else "asset.missing")
    return {"guide-build-events": records}
