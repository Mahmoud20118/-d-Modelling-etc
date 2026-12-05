"""Mirror centre of a front or back view. Copied from rei-test/toolkits/faceted-creature-kit/midline.py
(mirror_match and centre_of, unchanged); the rest of that file needs the old job format and was left out."""
import numpy as np

SEARCH = (.3, .7)        # the centre is looked for between these shares of the box width


def mirror_match(mask: np.ndarray, twice_centre: int) -> float:
    """overlap of the shape with its own reflection about column twice_centre / 2"""
    width = mask.shape[1]
    columns = twice_centre - np.arange(width)
    inside = (columns >= 0) & (columns < width)
    flipped = np.zeros_like(mask)
    flipped[:, inside] = mask[:, columns[inside]]
    union = np.logical_or(mask, flipped).sum()
    return float(np.logical_and(mask, flipped).sum() / union) if union else 0.0


def centre_of(mask: np.ndarray) -> tuple:
    """(centre column, match), searched in half-pixel steps"""
    width = mask.shape[1]
    tries = range(int(width * SEARCH[0] * 2), int(width * SEARCH[1] * 2) + 1)
    best = max(tries, key=lambda t: mirror_match(mask, t))
    return best / 2, mirror_match(mask, best)
