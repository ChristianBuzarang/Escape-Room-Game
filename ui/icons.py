from urllib.parse import quote

ICONS: dict[str, str] = {
    # tapered candle in a brass chamberstick
    "candle": """
      <path d="M16 2.8c2.4 2.7 3.2 4.6 3.2 6.2a3.2 3.2 0 0 1-6.4 0c0-1.6.8-3.5 3.2-6.2z"/>
      <path d="M16 7.4c.9 1.1 1.3 1.9 1.3 2.5a1.3 1.3 0 0 1-2.6 0c0-.6.4-1.4 1.3-2.5z" fill="currentColor" stroke="none" opacity=".55"/>
      <path d="M16 12.2v1.8"/>
      <path d="M12.6 14h6.8v10.4h-6.8z"/>
      <path d="M12.6 16.2c.9 0 .9 2.4 1.8 2.4s.6-1.6 1.4-1.6"/>
      <path d="M17.6 16v6.8M18.6 17v5.4" stroke-width=".8" opacity=".6"/>
      <path d="M6.5 24.4h19c0 2.1-4.3 3.4-9.5 3.4s-9.5-1.3-9.5-3.4z"/>
      <path d="M25.5 25.2c2 0 2.6 2.4.8 3"/>
    """,
    "lock": """
      <path d="M10.5 14v-3.4a5.5 5.5 0 0 1 11 0V14"/>
      <path d="M12.8 14v-3.4a3.2 3.2 0 0 1 6.4 0V14" stroke-width=".8" opacity=".55"/>
      <rect x="7" y="14" width="18" height="14" rx="2"/>
      <path d="M9.2 16.2h13.6M9.2 25.8h13.6" stroke-width=".7" opacity=".5"/>
      <circle cx="16" cy="19.8" r="1.9"/>
      <path d="M15 21.4l-.6 3h3.2l-.6-3"/>
    """,
    "lock_open": """
      <path d="M10.5 14V8.6a5.5 5.5 0 0 1 10.6-2"/>
      <path d="M12.8 14V8.6a3.2 3.2 0 0 1 6-1.4" stroke-width=".8" opacity=".55"/>
      <rect x="7" y="14" width="18" height="14" rx="2"/>
      <path d="M9.2 16.2h13.6M9.2 25.8h13.6" stroke-width=".7" opacity=".5"/>
      <circle cx="16" cy="19.8" r="1.9"/>
      <path d="M15 21.4l-.6 3h3.2l-.6-3"/>
    """,
    # quill-drawn tick with a flourish
    "check": """
      <path d="M5.5 17.5c2 .6 4.2 2.8 6.6 6.5C15 16.6 19.8 10 27 5.5"/>
      <path d="M8 18.4c1.4.8 2.8 2.2 4.1 4" stroke-width=".8" opacity=".55"/>
    """,
    # compass rose star (current stage)
    "compass_star": """
      <path d="M16 2.5l2.6 10.9L29.5 16l-10.9 2.6L16 29.5l-2.6-10.9L2.5 16l10.9-2.6z"/>
      <path d="M16 2.5v13.5H29.5" stroke-width=".8" opacity=".6"/>
      <path d="M16 16l2.6-2.6L16 2.5zM16 16l-2.6 2.6L16 29.5zM16 16l2.6 2.6L29.5 16zM16 16l-2.6-2.6L2.5 16z" fill="currentColor" stroke="none" opacity=".35"/>
      <circle cx="16" cy="16" r="1.6" fill="currentColor"/>
    """,
    "compass": """
      <circle cx="16" cy="16" r="12.5"/>
      <circle cx="16" cy="16" r="10" stroke-width=".7" opacity=".55"/>
      <path d="M16 3.5v2.2M16 26.3v2.2M3.5 16h2.2M26.3 16h2.2" />
      <path d="M16 7.5l3 8.5-3 8.5-3-8.5z"/>
      <path d="M16 7.5l3 8.5h-6z" fill="currentColor"/>
      <circle cx="16" cy="16" r="1" fill="currentColor" stroke="none"/>
    """,
    "matchbox": """
      <path d="M8.8 11V5.4M12 11V6.4M15.2 11V4.8"/>
      <ellipse cx="8.8" cy="4.6" rx="1.2" ry="1.5" fill="currentColor"/>
      <ellipse cx="12" cy="5.6" rx="1.2" ry="1.5" fill="currentColor"/>
      <ellipse cx="15.2" cy="4" rx="1.2" ry="1.5" fill="currentColor"/>
      <path d="M4 11h20v14H4z"/>
      <path d="M24 13h4v10h-4"/>
      <path d="M4 13.5h20" stroke-width=".7" opacity=".55"/>
      <path d="M14 16l3.5 2.8L14 21.6l-3.5-2.8z"/>
      <path d="M25 15l2 1.4M25 17.4l2 1.4M25 19.8l2 1.4" stroke-width=".7"/>
    """,
    "bookmark": """
      <path d="M10 3h12v25l-6-5.2-6 5.2z"/>
      <path d="M11.8 5.2h8.4v19l-4.2-3.6-4.2 3.6z" stroke-width=".7" opacity=".55"/>
      <circle cx="16" cy="10.4" r="1.9"/>
      <path d="M15.1 12l-.6 3.6h3l-.6-3.6"/>
    """,
    "magnifier": """
      <circle cx="13" cy="13" r="8.2"/>
      <circle cx="13" cy="13" r="6.2" stroke-width=".7" opacity=".55"/>
      <path d="M8.8 11.2a4.6 4.6 0 0 1 3.4-3" stroke-width="1.1"/>
      <path d="M19 19l2.2 2.2"/>
      <path d="M21.2 21.2l5.6 5.6" stroke-width="3.4"/>
    """,
    "quill": """
      <path d="M27.5 3.5C17.5 5.5 11 13 8 22.5l2.2 1C14.5 15.5 20.5 9 27.5 3.5z"/>
      <path d="M13.5 16.4l3.4.8M15.6 13.4l3.4.8M18 10.6l3.2.8M11.6 19.4l3 .8" stroke-width=".8"/>
      <path d="M9.1 23l-3.6 6"/>
      <path d="M4 29.5h9" stroke-width=".8" opacity=".6"/>
    """,
    "envelope": """
      <rect x="3" y="8" width="26" height="17" rx="1.2"/>
      <path d="M3 9l13 9 13-9"/>
      <path d="M3 25l9.4-8.4M29 25l-9.4-8.4" stroke-width=".8" opacity=".55"/>
      <circle cx="16" cy="18.2" r="3.4" fill="currentColor"/>
    """,
    "hourglass": """
      <path d="M8 3.5h16M8 28.5h16"/>
      <path d="M10 3.5c0 6.2 6 8.2 6 12.5s-6 6.3-6 12.5M22 3.5c0 6.2-6 8.2-6 12.5s6 6.3 6 12.5"/>
      <path d="M12.6 26c1.1-1.7 2.2-2.4 3.4-2.4s2.3.7 3.4 2.4z" fill="currentColor"/>
      <path d="M13.2 8.6h5.6" stroke-width=".8"/>
      <path d="M16 17.4v4.6" stroke-width=".8" stroke-dasharray="1 1.4"/>
    """,
    "match": """
      <path d="M7 27.5L20.4 12.2" stroke-width="2"/>
      <ellipse cx="21.6" cy="10.8" rx="1.9" ry="2.3" transform="rotate(41 21.6 10.8)" fill="currentColor"/>
      <path d="M23.2 8.6c-1.6-1.6-1.6-3.6 0-6.1 1 1.6 3 2.6 3 4.6a2.7 2.7 0 0 1-3 2.6z"/>
      <path d="M27.6 10.6l1.8-.6M26.6 13l1.6.8M18.6 5.4l-.8-1.6" stroke-width="1"/>
    """,
    "scroll": """
      <path d="M8.5 5h14.8a3 3 0 0 1 3 3v15"/>
      <path d="M8.5 5a3 3 0 0 0-3 3c0 1.7 1.3 3 3 3h2.3"/>
      <path d="M10.8 8v16.5a3 3 0 0 1-3 3h15.5a3 3 0 0 0 3-3V23H13.8v1.5a3 3 0 0 1-3 3"/>
      <path d="M14 11.5h8.5M14 14.5h8.5M14 17.5h6" stroke-width=".9"/>
    """,
    "key": """
      <circle cx="8" cy="16" r="4.8"/>
      <circle cx="8" cy="16" r="1.9"/>
      <path d="M12.8 16H28.5"/>
      <path d="M24.5 16v4.2h2.2M28.5 16v3.2M20.5 16v2.4"/>
      <path d="M14.5 14.4v3.2" stroke-width=".8"/>
    """,
    "keyhole": """
      <circle cx="16" cy="16" r="13" stroke-width="1.1"/>
      <circle cx="16" cy="16" r="10.6" stroke-width=".7" opacity=".55"/>
      <circle cx="16" cy="12.6" r="3.6" fill="currentColor" stroke="none"/>
      <path d="M14 14.6l-1.4 8.2h6.8L18 14.6z" fill="currentColor" stroke="none"/>
      <circle cx="16" cy="4.6" r=".7" fill="currentColor" stroke="none"/>
      <circle cx="16" cy="27.4" r=".7" fill="currentColor" stroke="none"/>
    """,
    "paperclip": """
      <path d="M12 8v15.5a4 4 0 0 0 8 0V6.6a2.8 2.8 0 0 0-5.6 0V22a1.4 1.4 0 0 0 2.8 0V9"/>
    """,
    "gem": """
      <path d="M9 5h14l5 7-12 15L4 12z"/>
      <path d="M4 12h24M12 5l-3 7 7 15 7-15-3-7" stroke-width=".8"/>
    """,
    "satchel": """
      <path d="M11 10V8a5 5 0 0 1 10 0v2"/>
      <path d="M5 10h22l-1.5 17h-19z"/>
      <path d="M5 10c2 5 20 5 22 0" />
      <rect x="14" y="14" width="4" height="4" rx=".6"/>
      <path d="M8 22.5h16" stroke-width=".7" opacity=".55"/>
    """,
    # crescent moon + a little star (dark mode)
    "moon": """
      <path d="M24.5 20.2A11 11 0 0 1 11.8 7.5a11 11 0 1 0 12.7 12.7z"/>
      <path d="M23.5 5v4.4M21.3 7.2h4.4" stroke-width="1.2"/>
    """,
    # sun with rays (light mode)
    "sun": """
      <circle cx="16" cy="16" r="5.5"/>
      <path d="M16 3.5v3M16 25.5v3M3.5 16h3M25.5 16h3M7.2 7.2l2.1 2.1M22.7 22.7l2.1 2.1M24.8 7.2l-2.1 2.1M9.3 22.7l-2.1 2.1"/>
    """,
}


def icon(name: str, cls: str = "") -> str:
    """Inline SVG markup. Unknown names fall back to the gem."""
    body = ICONS.get(name, ICONS["gem"])
    body = " ".join(body.split())
    return (
        f'<svg class="vi {cls}" viewBox="0 0 32 32" fill="none" stroke="currentColor" stroke-width="1.5" '
        f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{body}</svg>'
    )


def icon_mask_url(name: str) -> str:
    """CSS url() for use as mask-image (shape only; colour comes from background-color)."""
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32" fill="none" stroke="black" stroke-width="1.6" '
        f'stroke-linecap="round" stroke-linejoin="round">{" ".join(ICONS[name].split()).replace("currentColor", "black")}</svg>'
    )
    return f'url("data:image/svg+xml;utf8,{quote(svg)}")'
