"""Offline geometry for screenshot comparisons. No automatic game UI scaling."""
from dataclasses import dataclass
from math import isfinite


@dataclass(frozen=True)
class Viewport:
    """Fit one identified logical canvas uniformly inside a pixel rectangle."""
    width: int
    height: int
    pixels_x: int
    pixels_y: int

    def __post_init__(self):
        if any(type(n) is not int or n <= 0 for n in
               (self.width, self.height, self.pixels_x, self.pixels_y)):
            raise ValueError("positive integer dimensions required")

    @property
    def transform(self):
        scale = min(self.pixels_x/self.width, self.pixels_y/self.height)
        left = (self.pixels_x-self.width*scale)/2
        top = (self.pixels_y-self.height*scale)/2
        return scale, 0, 0, scale, left, top

    def local(self, x, y):
        """Return logical coordinates or reject a click in a letterbox margin."""
        scale, _, _, _, left, top = self.transform
        if not (isfinite(x) and isfinite(y) and
                left <= x <= self.pixels_x-left and top <= y <= self.pixels_y-top):
            return None
        return (x-left)/scale, (y-top)/scale


def radar_cell(x, y, bounds):
    """Reference inverse using the complete fitted map rectangle, Y up.

    Bounds are measured integer edges. Compare with retail after its
    radarToWorld clamp. Do not feed this directly to a live window.
    """
    left, top, right, bottom = bounds
    if not (left < right and top < bottom and
            left <= x <= right and top <= y <= bottom):
        return None
    return (min(127, (x-left)*128//(right-left)),
            min(127, (bottom-y)*128//(bottom-top)))


def hud_region(viewport, left, top, width, height, *, right=False, bottom=False):
    """Project a measured HUD rectangle with optional screen-edge anchoring.

    Insets are measured from the selected edges in logical units.
    The returned pixel bounds serve both drawing and hit testing.
    """
    if (min(left, top) < 0 or width <= 0 or height <= 0 or
            left + width > viewport.width or top + height > viewport.height):
        raise ValueError("HUD rectangle outside logical canvas")
    scale = viewport.transform[0]
    x = viewport.pixels_x - (left + width)*scale if right else left*scale
    y = viewport.pixels_y - (top + height)*scale if bottom else top*scale
    return x, y, x + width*scale, y + height*scale
