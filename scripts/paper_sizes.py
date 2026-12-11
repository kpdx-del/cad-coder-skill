"""Nominal drawing sheet dimensions in millimetres (landscape order)."""

PAPERS = {"A0": (1189, 841), "A1": (841, 594), "A2": (594, 420),
          "A3": (420, 297), "A4": (297, 210)}


def paper_size(paper, orientation="landscape"):
    if paper not in PAPERS:
        raise ValueError(f"Unsupported paper {paper!r}; choose from {', '.join(PAPERS)}")
    if orientation not in ("landscape", "portrait"):
        raise ValueError("orientation must be landscape or portrait")
    width, height = PAPERS[paper]
    return (width, height) if orientation == "landscape" else (height, width)
