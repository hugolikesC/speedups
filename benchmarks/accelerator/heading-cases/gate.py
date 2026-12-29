"""An opt-in routing decision for the frozen DL and reference scanners."""


def prefer_reference(text):
    if "#" not in text:
        return False
    head = text[:4096]
    count = head.count("#") + head.count("```") + head.count("~~~")
    return 64 * count >= len(head)
