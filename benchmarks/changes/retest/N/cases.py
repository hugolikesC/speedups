"""Two publishing views over a fixed sequence of public Git blobs."""

from hashlib import sha1
from io import BytesIO
import json
import os
from pathlib import Path
import subprocess

TOPICS = ("arithmetic", "batch", "exact", "history", "image",
          "native", "rank", "replay", "search", "update")


def outline(lab, read):
    """Display a navigator for the most recent detailed write-up available."""
    for leaf in ("NEXT.md", "HYBRID.md", "TRANSFER.md", "README.md"):
        path = f"labs/{lab}/{leaf}"
        text = read(path)
        if type(text) is str:
            break
    else:
        return None
    rows = [path]
    fence = ""
    for number, line in enumerate(text.splitlines(), 1):
        if line.startswith(("```", "~~~")):
            if not fence:
                fence = line[:3]
            elif line.startswith(fence):
                fence = ""
        elif not fence and line.startswith(("# ", "## ", "### ")):
            rows.append(f"{number}\t{line.rstrip()}")
    return "\n".join(rows)


def cards(topic, read):
    """Find matching catalog entries and show a short excerpt for each one."""
    raw = read("labs/catalog.json")
    if type(raw) is not str:
        return None
    try:
        catalog = json.loads(raw)
    except (ValueError, RecursionError, OverflowError):
        return None
    if type(catalog) is not dict:
        return None
    rows = []
    needle = topic.casefold()
    for lab in sorted(catalog):
        entry = catalog[lab]
        if type(entry) is not dict or type(entry.get("description")) is not str:
            continue
        blurb = entry["description"]
        if needle not in lab.replace("_", " ").casefold() and needle not in blurb.casefold():
            continue
        for leaf in ("TRANSFER_SUMMARY.md", "SUMMARY.md"):
            path = f"labs/{lab}/{leaf}"
            text = read(path)
            if type(text) is str:
                break
        else:
            path, text = "labs/catalog.json", blurb
        excerpt = " ".join(text.lstrip("# \t\r\n").split(None, 24)[:24])
        rows.append(f"{lab}\t{path}\t{excerpt}")
    return "\n".join(rows)


def _streams(editions):
    """Only filenames determine which lab navigators the site asks for."""
    initial = editions[0]
    live, menus, searches = set(), [], []
    for i, edits in enumerate(editions):
        for path, body in edits.items():
            if path.endswith("/README.md"):
                lab = path.split("/")[1]
                if body is None:
                    live.discard(lab)
                else:
                    live.add(lab)
        menus.append((edits.copy() if i else {}, sorted(live)))
        searches.append((edits.copy() if i else {}, list(TOPICS)))
    yield "n-edition-outline", outline, initial.copy(), menus
    yield "n-topic-cards", cards, initial.copy(), searches


def _load(root):
    """Read the literal blob IDs below in one local Git process."""
    groups = [[line.split() for line in block.splitlines()[1:]]
              for block in _PINS.split("# ")[1:]]
    ids = [oid.encode("ascii") for group in groups for oid, path in group]
    env = dict(PATH=os.environ.get("PATH", os.defpath), LC_ALL="C",
               GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
               GIT_OPTIONAL_LOCKS="0", GIT_ALLOW_PROTOCOL="",
               GIT_NO_LAZY_FETCH="1", GIT_TERMINAL_PROMPT="0")
    if "SystemRoot" in os.environ:
        env["SystemRoot"] = os.environ["SystemRoot"]
    error = "Pinned blobs unavailable. Use a full local checkout or run check.py --synthetic."
    if not (root / ".git").exists():
        raise RuntimeError(error)
    try:
        result = subprocess.run(["git", "--no-replace-objects", "-C", str(root),
                                 "cat-file", "--batch"], input=b"\n".join(ids) + b"\n",
                                env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                check=True)
    except (OSError, subprocess.CalledProcessError):
        raise RuntimeError(error) from None
    stream = BytesIO(result.stdout)
    editions = []
    for group in groups:
        edits = {}
        for oid, path in group:
            fields = stream.readline().split()
            if len(fields) != 3 or fields[:2] != [oid.encode(), b"blob"]:
                raise RuntimeError(error)
            size = fields[2]
            data = stream.read(int(size))
            identity = sha1(b"blob " + size + b"\0" + data, usedforsecurity=False)
            if stream.read(1) != b"\n" or identity.hexdigest() != oid:
                raise RuntimeError(error)
            edits[path] = data.decode("utf-8")
        editions.append(edits)
    return editions


def cases(seed, *, repo=None):
    """The seed is unused. Local Git loading precedes evaluation."""
    root = Path(__file__).resolve().parents[4] if repo is None else Path(repo).resolve()
    yield from _streams(_load(root))


# Group labels identify the publication commits for provenance only.
# Each line below a label is a Git blob ID and its repository-relative path.
_PINS = """\
# f34d785521a2c9675adda6ca8a60ce2e87bd1e12
7b6f1a8daf2c7c31dced19210a1ef24f66ac9281 labs/arithmetic/README.md
ea323e6eee10c6a6eed061264aadff6e76b2389c labs/arithmetic/SUMMARY.md
ee289d31b469529deb061a2ad4e43e44a41f2419 labs/bulk/README.md
b82962894603f54d8c25da9aad11d8f6da9a107f labs/bulk/SUMMARY.md
08befd0194ed1f63a6a8b0332f0da26debc686f1 labs/byte_scan/README.md
63919a87be323e25f6a472c82e2eaf79c091b3e7 labs/byte_scan/SUMMARY.md
80643d22dad350b0fa5d8c6e4dd5c479da4ffbc8 labs/cascade/README.md
bcd1e70357fe820f69dc31687dbb8eff2a4e4d70 labs/cascade/SUMMARY.md
04245c5033c1f0903c630c05a97425e761cc7d05 labs/catalog.json
dc1824e8d777492aa2e7aafd50e2e0636d362f89 labs/clock/README.md
e74cc1c366b84ab8078cf96842e47163fcd7c8e9 labs/clock/SUMMARY.md
cf65c9750b824745eed9bc75ca4247c392a30b9c labs/concurrency/README.md
db4f27158c913b1cf17325f5470064d3478a6267 labs/concurrency/SUMMARY.md
7b0f3398923d5a371e274c3af4c3f496f77257e3 labs/connectivity/README.md
61fdb9b47105b4479185a367ac9bf5a272e52a45 labs/connectivity/SUMMARY.md
31702057c5f823a28cb4a91b2d02a0794b4e96f9 labs/delta/README.md
db85e652ea3c21c7f02d396e9fb86cc9e2327025 labs/delta/SUMMARY.md
20718573182be29aef37838e32069146748fee7e labs/dependencies/README.md
3ecae86db238282759d4ec9c1d47a5bf97cb0abf labs/dependencies/SUMMARY.md
fd0802cee99856c8d7ba71a289534be622eeb040 labs/documents/README.md
ee06875b54c07a4247b47771e62048c19bf6f3d1 labs/documents/SUMMARY.md
8d76426d3b3e0f79e06b088635b252b8d2af265c labs/edit_search/README.md
fe63e3aaa13807903d0a2e56a777c338bfdf1f6f labs/edit_search/SUMMARY.md
f8eedd094300846730780411f8546a0dae29dc62 labs/evaluation/README.md
9153019aba7b48531acad0084923bf71cabfc60e labs/evaluation/SUMMARY.md
6a05b90a0c4f5bc255946bba2961d8ec594084e2 labs/grammar/README.md
4afeba2baaa8b6b851c028ba8cdfdb5db268185c labs/grammar/SUMMARY.md
9810e6840b81ed5f8b6dc04ee406ee4e20e03820 labs/image_windows/README.md
0a84505c3eb3513ce503ecfda9577dc183fc3ea5 labs/image_windows/SUMMARY.md
f7823742ea503da7d5bb30f69a62c9a5f39d9b78 labs/means/README.md
85d4a7d052d27b71f7617ee8d8c46450f25430fe labs/means/SUMMARY.md
f2d11faf6e3d1826c4065c88ed37716ba9c77fb9 labs/orbits/README.md
e0e814697fd9fdbfbccba123e332ec3408c3409a labs/orbits/SUMMARY.md
a9dd23de79fc56bfc5d99623d88c53bd2f231880 labs/portfolio/README.md
2e927e0ab3f33ea9e2f5dbd239134dd0af950d0f labs/portfolio/SUMMARY.md
0d4ca73b76d4e9771fb5e795d90c695dc5d843d8 labs/range_native/README.md
d7a04b8a84c90f585a2c4e0311283ed866941729 labs/range_native/SUMMARY.md
af556720d7cc8f0f95b099be92726a5fa1e40cda labs/records/README.md
156cd58843a006dd6c56926fc1a72698bd55a384 labs/records/SUMMARY.md
5bd05574fe21b491b8b8585ff1ceb188c1705993 labs/replay/README.md
6211cfb52eb35d54e78cdb047defc68ed6680b48 labs/replay/SUMMARY.md
3b7661f02ae8759bbe191b23baf5f4f106c0c04e labs/retrieval/README.md
b7442d928af8264f889df9cc4328ae7a7e2ec2be labs/retrieval/SUMMARY.md
47554b0355140a7187ff20c94c3935cd4fe2eed1 labs/scheduling/README.md
75330a25a930e9709a6a61fb62f6fa8dd4ac7225 labs/scheduling/SUMMARY.md
b70b29ccefcf24e9876156aedf0df2040cf65da0 labs/shared_search/README.md
c225ac0f3688eeafe587e29f2b8feabce63fe7b5 labs/shared_search/SUMMARY.md
746e2a366bc41317735b945c5c8ce251bc0904ca labs/streaming/README.md
b04654e72275a525d7288fb6f706e182d3836c24 labs/streaming/SUMMARY.md
4deb036ef82541c798bc866973546aecf0ce40c4 labs/structured/README.md
34d064ada7b30c51fd0c1b316fbbb2832f93925d labs/structured/SUMMARY.md
382f08fe38c191e1b42f220d8c559c2551527a1c labs/tape/README.md
1ebc2beb42ef4c7200f8a7c79e4fd720df86bb70 labs/tape/SUMMARY.md
fc3820f3c390eb5922d72823e0cbd1a98e24673d labs/threadmap/README.md
150efbbbcc17634c316ee7fdad8a64049d515835 labs/threadmap/SUMMARY.md
9369b0b53138c459e6f39a4855966100f85d39a9 labs/tools/README.md
59ba5a3f3f4accf52d4162e0f6152326d7dfdaa7 labs/tools/SUMMARY.md
76f23871b19bddc35abb920dfb9718c2da64f5c4 labs/validation/README.md
6fdffd7c0dda208c10901fa0a579e5fa89d298ab labs/validation/SUMMARY.md
928ad81075ece96b5f6e5f7805d82df759766729 labs/vectors/README.md
97d0502adb7ef040aa2e37789ad581946e361987 labs/vectors/SUMMARY.md
# 1777367ce852a1925c1afd4be20baca9cc12f8d1
558f63f5f47e7334b53fb8942b555dfdf7d78b7e labs/validation/README.md
f65efa80c12af94e2aef8871f3ef56970df3c6db labs/validation/TRANSFER.md
# 08e8024004d3b195487244767094e876218f1fe8
ad0cb78ddb28549cb87f5d18f454fa024daf361f labs/catalog.json
4ae75412bc5751b1677c13f855c5067133fbab6d labs/history/README.md
2a74e1ba4c9182a511fce40a45e8ed1069b0ed34 labs/history/SUMMARY.md
bd8396079a6a861a7e8444a9a97c98986ccff171 labs/validation/HYBRID.md
3b12272d03c97e24de653ae5c90d3f21d67cb8e2 labs/validation/README.md
# 018df65fb36552cd63cbce4a94feaa0e63c1b53f
d82a00eba88ffe531d162dcc92bb6682c02b42a4 labs/history/README.md
# e953383a6b54df0d28c252319fab9c2094264683
dd976fd1c858a5178189a99b6eb0a15e5c572fc6 labs/retrieval/README.md
021ac53e041f6b6a66ee3a7ab5ae2c62c58d6c61 labs/retrieval/TRANSFER.md
8c684b742f34858b44d753e5892711a02b06f84e labs/retrieval/TRANSFER_SUMMARY.md
# c8ea2869221236028e9d372eb028732ab0fef8a5
2f8fa8b57159809e7c29b45295f5526e1be8d4fd labs/image_windows/README.md
5e94cf88ee7f257a4b182d37cc1484ea169cc41d labs/image_windows/TRANSFER.md
eb567070635e8ddc4dda296b6d1f4fdac820478e labs/image_windows/TRANSFER_SUMMARY.md
96f958f265db6ee059e7c841605b2e7cf1a9fe07 labs/replay/README.md
ad4ca35b836779b2e1f515012a6f1432914a3d2b labs/replay/TRANSFER.md
5f4ee5b9bd401772d9cdc7fa35dd235df0f63d52 labs/replay/TRANSFER_SUMMARY.md
# 8b1e1db3713e5b589c04254feacbc006b995a55a
4a4805a61a15cc544ee9ce0dbd1e36344bba2a95 labs/arithmetic/README.md
3cadd42509399bff17a305cd63ead652bc4f3468 labs/arithmetic/TRANSFER.md
da8d0a8a31cd74996bdd8e369219bd998166c794 labs/arithmetic/TRANSFER_SUMMARY.md
# fd28fe86deb2fb28d8fc890bbe93596e67a454b6
7c7bd6855d2f109d63003687a00ec9e460e58b40 labs/aggregates/README.md
d044e191099b4e7cfc435919bb0f609ab413193e labs/aggregates/SUMMARY.md
755efdbfae60cea6a129c774ea5c313ef61d8243 labs/catalog.json
# 9430489908d62364be160d781c4f01407ad97f06
a0db6f8c5fd7c6be8f7dc9f96cfaee51d85b7764 labs/catalog.json
c8f63f98620cfa315dd17515c37a51d8cb804fbf labs/ranked_search/README.md
95a8c6877e8a730e92d8bd9321c097e49e690729 labs/ranked_search/SUMMARY.md
# ab847a25b0c89038ebb4b7791e176624e8da1d65
ae8086f0e197c36ee5c1763fa4efea4ea5605417 labs/catalog.json
56ce29b7b6ca0b5719a07229baead0d3ab53e61a labs/certificates/README.md
8a841b4ae84be12927288fe430a7a674e97a4506 labs/certificates/SUMMARY.md
d517df5976765569d05473839456126191a84984 labs/gate/README.md
41449c66db96dbf26449a47deff36fbb199e4940 labs/gate/SUMMARY.md
d1abe7bac4c601a26e5545f25c3f1fa56a618139 labs/native_batch/README.md
4058b88f13b0ee5e7363c8e46576436a2c1ecc8d labs/native_batch/SUMMARY.md
# 428e1ef1caf7d4b4105a931afece2fa5b359fa3f
9780e543a95b170cf1f1b423df7578894e9d9945 labs/validation/NEXT.md
d3ac8a57dcd94c67ac97efe0543f983e2ababba3 labs/validation/README.md
# 1ac061c03cfde87375e3f89939e8b21a02732208
52343580c55500f3235096210fa5446d5544f80f labs/ranked_search/README.md
"""
