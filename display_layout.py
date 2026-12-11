"""Aspect-preserving presentation, independent of the game simulation."""
BEZEL_SIZE = (1920, 1080)
# Fully transparent rectangle measured in the supplied Bezel Project asset.
BEZEL_OPENING = (290, 37, 1340, 1005)

def layout(width, height, bezel=False):
    """Return (artwork rect or None, exact 4:3 viewport rect)."""
    width, height = max(1, width), max(1, height)
    if bezel:
        ratio = min(width / 1920, height / 1080)
        aw, ah = max(1, round(1920*ratio)), max(1, round(1080*ratio))
        ax, ay = (width-aw)//2, (height-ah)//2
        x,y,w,h = BEZEL_OPENING
        # Round inward: never expose the image outside the transparent opening.
        import math
        left, top = math.ceil(x*aw/1920), math.ceil(y*ah/1080)
        right, bottom = math.floor((x+w)*aw/1920), math.floor((y+h)*ah/1080)
        n = min((right-left)//4, (bottom-top)//3)
        if n >= 1:
            vw,vh = 4*n,3*n
            return (ax,ay,aw,ah), (ax+left+(right-left-vw)//2,ay+top+(bottom-top-vh)//2,vw,vh)
    n=min(width//4,height//3)
    if n<1:return None,(0,0,width,height)
    vw,vh=4*n,3*n
    return None,((width-vw)//2,(height-vh)//2,vw,vh)
