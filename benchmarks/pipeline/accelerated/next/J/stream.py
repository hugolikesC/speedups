"""Immediate loan counts and multilingual previews for a fictional library."""
from functools import lru_cache
from json.encoder import encode_basestring_ascii as quote
from operator import itemgetter
from random import Random


class _Permuted:
    def __init__(self, names, ordered, writer):
        positions = {key: i for i, key in enumerate(names)}
        self.take = itemgetter(*(positions[key] for key in ordered))
        self.write = writer.encode

    def encode(self, values):
        return self.write(self.take(values))


def _factory(names, build):
    ordered = tuple(sorted(names))
    writer = build(tuple(map(quote, ordered)))
    return writer if names == ordered else _Permuted(names, ordered, writer)


class _Counts:
    """Patch all one-digit counts in the same positions on every refresh."""

    def __init__(self, labels):
        self.last = None
        if len(set(map(len, labels))) == 1:
            self.page = bytearray("[[" + ",0],[".join(labels) + ",0]]\n", "ascii")
            width = len(labels[0])  # Includes the two quotes.
            self.slots = slice(width + 3, None, width + 5)
            self.digits = bytes.maketrans(bytes(range(10)), b"0123456789")
        else:
            self.slots = None
            keys = (s.replace("%", "%%") for s in labels)
            self.pattern = "[[" + ",%d],[".join(keys) + ",%d]]\n"

    def encode(self, values):
        if values != self.last:
            if self.slots is None:
                self.reply = (self.pattern % values).encode("ascii")
            else:
                self.page[self.slots] = bytes(values).translate(self.digits)
                self.reply = bytes(self.page)
            self.last = values
        return self.reply


def _count_writer(names):
    return _factory(names, _Counts)


class _Preview:
    def __init__(self, labels):
        # Codes use a restricted ASCII alphabet. Collection, excerpt and title
        # can contain arbitrary Unicode, including literal quotes and newlines.
        tokens = ('"%s"', '%d', '"%s"', '%s', '%s', '"%s"', '%d', '"%s"', '%s', '%d')
        pairs = ("[" + key.replace("%", "%%") + "," + token + "]"
                 for key, token in zip(labels, tokens))
        pattern = "[" + ",".join(pairs) + "]\n"

        @lru_cache(maxsize=8)
        def encode(values):
            book, count, branch, collection, excerpt, language, pages, shelf, title, year = values
            return (pattern % (book, count, branch, quote(collection), quote(excerpt),
                               language, pages, shelf, quote(title), year)).encode("ascii")

        self.encode = encode


def _preview_writer(names):
    return _factory(names, _Preview)


def _picker(seed):
    # Use only the seeded random() sequence for portable synthetic choices.
    random = Random(seed).random

    def pick(size):
        return int(random() * size)

    return pick


def _availability(pick):
    names = tuple(f"B{b:02d}/T{t:02d}" for b in range(1, 13) for t in range(1, 21))
    copies = [4 + pick(6) for _ in names]
    free = [pick(n + 1) for n in copies]
    frames = []
    for _ in range(15):
        for slot in range(8):
            if slot in (0, 4):
                # Overnight check-ins and an afternoon batch of reservations.
                delta = 1 if slot == 0 else -1
                for i, limit in enumerate(copies):
                    if pick(4) == 0:
                        free[i] = min(limit, max(0, free[i] + delta))
            elif slot != 7:
                # Ordinary loans and returns between the two batch updates.
                for _ in range(14 + pick(23)):
                    i = pick(len(free))
                    delta = 1 if pick(2) else -1
                    free[i] = min(copies[i], max(0, free[i] + delta))
            frames.append(tuple(free))  # Closing refresh repeats the latest counts.
    return names, frames, _count_writer


def _stories():
    # Four scenes and five discoveries make twenty original two-line excerpts.
    return (
        ("en", "Little night stories",
         (("The last ferry", "The last ferry slipped away in silence."),
          ("Glass garden", "Rain tapped on the roof of the greenhouse."),
          ("Snow station", "Snow covered every track but one."),
          ("Rooftop radio", "An old radio hummed above the city.")),
         (("Paper compass", 'My paper compass pointed to the word "tomorrow".'),
          ("Glass key", "A glass key turned in the moon's reflection."),
          ("Pocket tide", "A tiny tide rose in my coat pocket."),
          ("Moon stamp", "The envelope bore a stamp from the moon."),
          ("Seed of light", "One seed of light fell into my hand."))),
        ("es", "Pequeños cuentos nocturnos",
         (("El último ferry", "El último ferry se alejó en silencio."),
          ("Jardín de cristal", "La lluvia golpeaba el techo del invernadero."),
          ("Estación nevada", "La nieve cubría todas las huellas menos una."),
          ("Radio en la azotea", "Una radio vieja zumbaba sobre la ciudad.")),
         (("Brújula de papel", "Mi brújula de papel apuntaba a la palabra «mañana»."),
          ("Llave de cristal", "Una llave de cristal giró en el reflejo de la luna."),
          ("Marea de bolsillo", "Una pequeña marea subió en el bolsillo de mi abrigo."),
          ("Sello lunar", "El sobre llevaba un sello de la luna."),
          ("Semilla de luz", "Una semilla de luz cayó en mi mano."))),
        ("fr", "Petites histoires de nuit",
         (("Le dernier bac", "Le dernier bac s’éloigna sans bruit."),
          ("Jardin de verre", "La pluie tambourinait sur le toit de la serre."),
          ("Gare sous la neige", "La neige recouvrait toutes les traces sauf une."),
          ("Radio sur le toit", "Un vieux poste grésillait au-dessus de la ville.")),
         (("Boussole de papier", "Ma boussole de papier indiquait le mot « demain »."),
          ("Clé de verre", "Une clé de verre tourna dans le reflet de la lune."),
          ("Marée de poche", "Une petite marée monta dans la poche de mon manteau."),
          ("Timbre lunaire", "L’enveloppe portait un timbre de la lune."),
          ("Graine de lumière", "Une graine de lumière tomba dans ma main."))),
        ("ja", "小さな夜の物語",
         (("最終の渡し船", "最後の渡し船が静かに遠ざかった。"),
          ("ガラスの庭", "雨が温室の屋根をたたいていた。"),
          ("雪の駅", "足跡は一つを残して雪に埋もれた。"),
          ("屋上のラジオ", "街の上で古いラジオが低く鳴っていた。")),
         (("紙の羅針盤", "紙の羅針盤は「明日」という言葉を指していた。"),
          ("ガラスの鍵", "月の映る水面でガラスの鍵が回った。"),
          ("ポケットの潮", "コートのポケットで小さな潮が満ちた。"),
          ("月の切手", "封筒には月の切手が貼ってあった。"),
          ("光の種", "手のひらに光の種が一つ落ちてきた。"))),
        ("ar", "حكايات ليلية صغيرة",
         (("العبّارة الأخيرة", "ابتعدت العبّارة الأخيرة في صمت."),
          ("حديقة الزجاج", "كان المطر يطرق سقف الدفيئة."),
          ("محطة الثلج", "غطّى الثلج كل الآثار إلا واحدًا."),
          ("مذياع السطح", "كان مذياع قديم يطنّ فوق المدينة.")),
         (("بوصلة ورقية", "أشارت بوصلتي الورقية إلى كلمة «غدًا»."),
          ("مفتاح زجاجي", "دار مفتاح زجاجي في انعكاس القمر."),
          ("مدّ في الجيب", "ارتفع مدّ صغير في جيب معطفي."),
          ("طابع القمر", "حمل الظرف طابعًا من القمر."),
          ("بذرة ضوء", "سقطت بذرة ضوء في يدي."))),
    )


def _previews(pick):
    names = ("accession", "available", "branch", "collection", "excerpt",
             "language", "pages", "shelf", "title", "year")
    languages = _stories()
    order = list(range(20))
    for i in range(19, 0, -1):
        j = pick(i + 1)
        order[i], order[j] = order[j], order[i]
    frames = []
    for visit in range(20):
        branch = f"B{1 + pick(12):02d}"
        cards = []
        for position in range(5):
            lang = (visit + position) % 5
            code, collection, scenes, objects = languages[lang]
            work = order[(visit + 4 * lang) % 20]
            setting, opening = scenes[work // 5]
            discovery, closing = objects[work % 5]
            book = f"T{work + 1:02d}-{code}"
            shelf = f"FIC/{code}/{work + 1:02d}"
            cards.append([book, pick(5), branch, collection, opening + "\n" + closing,
                          code, 24 + 4 * pick(25), shelf, setting + " — " + discovery,
                          2000 + pick(26)])
        # Browse the five recommendations, then step back one to three cards.
        frames.extend(tuple(card) for card in cards)
        # A hold can change availability before the previous card reopens.
        if visit % 4 == 0 and cards[-2][1] > 0:
            cards[-2][1] -= 1
        for back in range(1, 2 + pick(3)):
            frames.append(tuple(cards[-1 - back]))
    return names, frames, _preview_writer


def cases(seed: int) -> dict[str, tuple]:
    return {
        "j-loan-counts": _availability(_picker(2 * seed)),
        "j-edition-previews": _previews(_picker(2 * seed + 1)),
    }
