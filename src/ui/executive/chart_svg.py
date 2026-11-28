"""Self-contained SVG shapes for executive charts rendered with st.html."""
from decimal import Decimal
from urllib.parse import quote


def svg_image(body, cls, *, stretch=False):
    # Streamlit's HTML-only sanitizer allows image data URLs and strips SVG nodes.
    aspect = ' preserveAspectRatio="none"' if stretch else ''
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"{aspect}>{body}</svg>'
    return f'<img class="{cls}" src="data:image/svg+xml,{quote(svg, safe="")}" alt="" aria-hidden="true">'


def ring_image(segments, cls):
    """Draw positive shares clockwise from noon, with smaller gaps on thin arcs."""
    segments = [(key, color, share) for key, color, share in segments if share is not None and share > 0]
    circle = '<circle cx="50" cy="50" r="41" fill="none" stroke-width="12"'
    if not segments:
        return svg_image(circle + ' stroke="#e4ebe7"/>', cls)
    arcs = []
    start = Decimal(0)
    for key, color, share in segments:
        gap = min(Decimal(".55"), share / 5) if len(segments) > 1 else Decimal(0)
        arcs.append(
            f'{circle} pathLength="100" stroke="{color}" transform="rotate(-90 50 50)" '
            f'stroke-dasharray="{share - gap:f} 100" stroke-dashoffset="{-(start + gap / 2):f}" '
            f'data-category="{key}" data-share="{share:f}"/>'
        )
        start += share
    return svg_image("".join(arcs), cls)
