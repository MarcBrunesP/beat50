"""HTML for the app's page. Everything that comes from Beatport is escaped."""
import json
from datetime import timedelta
from html import escape

from .. import config
from . import drafts as drafts_mod, i18n

# Inline SVG icons on a 24 px grid, drawn with a 2 px stroke; play, pause and the playlist glyph fill their own
# shapes. The page embeds them once as <symbol>s and every icon is a <use> of one, so the app never loads a font.
# A name missing here renders nothing: add the drawing and its use together.
ICONS = {
    "add": '<path d="M12 6v12M6 12h12"/>',
    "arrow_back": '<path d="M15 5l-7 7 7 7"/>',
    "auto_awesome": '<path d="M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8z"/>'
                    '<path d="M19 17l.7 2 2 .7-2 .7-.7 2-.7-2-2-.7 2-.7z"/>',
    "block": '<circle cx="12" cy="12" r="9"/><path d="M5.5 5.5l13 13"/>',
    "check": '<path d="M5 12l5 5L20 7"/>',
    "check_circle": '<circle cx="12" cy="12" r="9"/><path d="M8 12l3 3 5-6"/>',
    "close": '<path d="M6 6l12 12M18 6L6 18"/>',
    "drag": '<path d="M9 6v.5M15 6v.5M9 12v.5M15 12v.5M9 18v.5M15 18v.5"/>',
    "edit": '<path d="M4 20h4l10.5-10.5a2.1 2.1 0 0 0-3-3L5 17z"/><path d="M13.5 6.5l3 3"/>',
    "error": '<circle cx="12" cy="12" r="9"/><path d="M12 8v5M12 16v.5"/>',
    "eye": '<circle cx="12" cy="12" r="3"/><path d="M2 12s3.5-6 10-6 10 6 10 6-3.5 6-10 6-10-6-10-6z"/>',
    "help": '<circle cx="12" cy="12" r="9"/><path d="M9.5 9.5a2.5 2.5 0 1 1 3.5 2.3c-.7.3-1 .8-1 1.5M12 17v.5"/>',
    "info": '<circle cx="12" cy="12" r="9"/><path d="M12 11v6M12 7.5v.5"/>',
    "lock": '<rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/>',
    "login": '<path d="M10 17l5-5-5-5M15 12H3"/><path d="M14 4h5a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2h-5"/>',
    "mac": '<rect x="4" y="3" width="16" height="18" rx="2"/><path d="M9 21v-4h6v4"/>',
    "pause": '<rect x="6" y="5" width="4" height="14" rx="1" fill="currentColor" stroke="none"/>'
             '<rect x="14" y="5" width="4" height="14" rx="1" fill="currentColor" stroke="none"/>',
    "play_arrow": '<path d="M8 5.5v13l10-6.5z" fill="currentColor" stroke="none"/>',
    "playlist_add": '<path d="M4 6h12M4 12h12M4 18h7"/><path d="M18 14v6M15 17h6"/>',
    "playlist_remove": '<path d="M4 6h12M4 12h12M4 18h7"/><path d="M15 17h6"/>',
    "remove": '<path d="M6 12h12"/>',
    "remove_moderator": '<path d="M12 3l7 3v5c0 4.5-3 8-7 10-4-2-7-5.5-7-10V6z"/><path d="M5 5l14 14"/>',
    "save": '<path d="M5 12l5 5L20 7"/>',
    "queue_music": '<path d="M4 6h11M4 11h11M4 16h7"/><circle cx="17" cy="17" r="3"/><path d="M20 17V5h2"/>',
    "search": '<circle cx="11" cy="11" r="6"/><path d="M15.5 15.5L20 20"/>',
    "star": '<path d="M12 2.5l2.9 6.1 6.7.8-4.9 4.6 1.3 6.6L12 17.4l-6 3.2 1.3-6.6L2.4 9.4l6.7-.8z"/>',
    "swap_vert": '<path d="M8 4v15M4 15l4 4 4-4M16 20V5M12 9l4-4 4 4"/>',
    "sync": '<path d="M20 12a8 8 0 0 1-14 5.3M4 12a8 8 0 0 1 14-5.3"/><path d="M18 3v4h-4M6 21v-4h4"/>',
    "upload": '<path d="M12 16V5M7 10l5-5 5 5M5 19h14"/>',
    "trash": '<path d="M4 7h16M10 11v6M14 11v6"/><path d="M6 7l1 12.2a2 2 0 0 0 2 1.8h6a2 2 0 0 0 2-1.8L18 7"/>'
             '<path d="M9 7V4.5a.5.5 0 0 1 .5-.5h5a.5.5 0 0 1 .5.5V7"/>',
    "tune": '<path d="M4 7h9M17 7h3M4 17h3M11 17h9"/><circle cx="15" cy="7" r="2"/><circle cx="9" cy="17" r="2"/>',
    "verified_user": '<path d="M12 3l7 3v5c0 4.5-3 8-7 10-4-2-7-5.5-7-10V6z"/><path d="M9 12l2 2 4-4"/>',
    "window": '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="M3 9h18"/>',
}


def _icon(name):
    """An icon never carries meaning on its own: it sits next to a label or inside a button with aria-label."""
    return f'<svg class="icon" aria-hidden="true"><use href="#i-{name}"></use></svg>'


def _sprite():
    """Every icon once, as a hidden <symbol>; the icons on the page are <use>s of these."""
    symbols = "".join(f'<symbol id="i-{name}" viewBox="0 0 24 24">{paths}</symbol>' for name, paths in ICONS.items())
    return f'<svg class="sprite" aria-hidden="true">{symbols}</svg>'


# The app icon (scripts/make_icon.py) drawn small for the sidebar: its own colours in both schemes.
BRAND_MARK = ('<svg class="mark" viewBox="0 0 824 824" aria-hidden="true"><clipPath id="brand-clip">'
              '<rect width="824" height="824" rx="184"/></clipPath><g clip-path="url(#brand-clip)">'
              '<rect width="824" height="824" fill="#0A1F44"/>'
              '<circle cx="412" cy="412" r="534" fill="#0B5FB8"/><circle cx="412" cy="412" r="499" fill="#0A1F44"/>'
              '<circle cx="412" cy="412" r="464" fill="#0B5FB8"/><circle cx="412" cy="412" r="429" fill="#0A1F44"/>'
              '<circle cx="412" cy="412" r="394" fill="#0B5FB8"/><circle cx="412" cy="412" r="359" fill="#0A1F44"/>'
              '<circle cx="412" cy="412" r="324" fill="#0B5FB8"/><circle cx="412" cy="412" r="289" fill="#0A1F44"/>'
              '<circle cx="412" cy="412" r="254" fill="#0B5FB8"/>'
              '<circle cx="412" cy="412" r="229" fill="#F0B12E"/>'
              '<path fill="#0A1F44" d="M274 450.2Q268.7 450.2 264.8 448.2Q260.9 446.2 258.4 442.2'
              'Q255.9 438.2 255.1 432.4H253.1L252.8 448.8H238.9V421.6V373.1H255.8V391.5Q255.8 394 255.4 396.8'
              'Q255.1 399.6 254.5 402.7Q253.9 405.7 253.3 409.2H255.7Q257.2 403.5 259.6 399.7Q262 395.9 265.6 394'
              'Q269.3 392.1 274.2 392.1Q281.1 392.1 286.2 395.6Q291.3 399.2 294.1 405.8Q297 412.3 297 421.4'
              'Q297 430.3 294.2 436.7Q291.4 443.2 286.3 446.7Q281.1 450.2 274 450.2ZM267.7 436.6'
              'Q271.1 436.6 273.8 434.6Q276.4 432.7 277.8 429.2Q279.2 425.6 279.2 420.9Q279.2 416.1 277.9 412.7'
              'Q276.5 409.3 274 407.4Q271.6 405.5 268.1 405.5Q265.8 405.5 263.8 406.3Q261.9 407.2 260.4 408.6'
              'Q259 410.1 257.9 411.9Q256.9 413.8 256.3 415.8Q255.8 417.9 255.8 419.9V422.1Q255.8 424.3 256.4 426.8'
              'Q257.1 429.3 258.5 431.5Q259.9 433.7 262.2 435.2Q264.4 436.6 267.7 436.6ZM331.2 450.2'
              'Q324.3 450.2 318.8 448.4Q313.4 446.5 309.5 443Q305.7 439.4 303.7 434.2Q301.7 428.9 301.7 422.1'
              'Q301.7 415.5 303.6 409.9Q305.6 404.3 309.2 400.3Q312.8 396.2 318.1 394Q323.4 391.8 330 391.8'
              'Q336.8 391.8 341.9 394Q347 396.1 350.3 400.3Q353.6 404.5 355.1 410.6Q356.7 416.6 356.2 424.4'
              'L312.8 424.7V415.9L346.5 415.6L340.5 419.7Q341.3 414.4 339.9 411.1Q338.6 407.8 335.9 406.3'
              'Q333.3 404.8 330.3 404.8Q326.6 404.8 323.8 406.8Q321 408.7 319.4 412.5Q317.9 416.3 317.9 421.8'
              'Q317.9 430.4 321.6 434.3Q325.3 438.1 331.1 438.1Q333.9 438.1 335.8 437.4Q337.7 436.6 338.9 435.4'
              'Q340.1 434.2 340.8 432.7Q341.5 431.2 341.9 429.9L356.6 433Q355.8 436.9 353.9 440'
              'Q352.1 443.2 349 445.5Q345.9 447.8 341.5 449Q337.2 450.2 331.2 450.2ZM377.4 450.2'
              'Q372.8 450.2 369.2 448.4Q365.6 446.5 363.6 443Q361.7 439.5 361.7 434.5Q361.7 429.7 363.5 426.6'
              'Q365.3 423.6 368.8 421.7Q372.4 419.9 377.3 418.7Q382.2 417.5 388.5 416.5Q391.6 416 393.6 415.5'
              'Q395.7 415 396.7 414Q397.8 412.9 397.8 410.9Q397.8 408.3 395.9 406.4Q394 404.5 389.8 404.5'
              'Q386.9 404.5 384.5 405.6Q382.1 406.6 380.4 408.6Q378.8 410.6 377.9 413.5L363 409.1'
              'Q364.4 404.6 366.9 401.4Q369.3 398.1 372.8 396Q376.2 393.8 380.7 392.8Q385.2 391.8 390.2 391.8'
              'Q398.6 391.8 403.9 394.5Q409.2 397.2 411.8 402.8Q414.4 408.4 414.4 417.2V425.8'
              'Q414.4 429.5 414.5 433.4Q414.7 437.2 414.9 441Q415.2 444.9 415.6 448.8H400.7Q400.3 446.3 399.9 442.9'
              'Q399.5 439.5 399.2 435.9H397.2Q395.8 439.9 393 443.2Q390.2 446.5 386.3 448.4Q382.3 450.2 377.4 450.2'
              'ZM385.1 438.2Q387 438.2 388.9 437.6Q390.8 436.9 392.6 435.7Q394.4 434.5 395.9 432.7'
              'Q397.4 430.9 398.1 428.8L397.9 420.5L400.2 421Q398.2 422.3 395.8 423Q393.4 423.8 390.9 424.2'
              'Q388.4 424.6 386.1 425.1Q383.7 425.5 381.9 426.3Q380 427 379 428.3Q377.9 429.5 377.9 431.7'
              'Q377.9 434.7 379.9 436.5Q381.9 438.2 385.1 438.2ZM446.4 450.1Q436.6 450.1 432 444.9'
              'Q427.4 439.7 427.4 428.3V406.5H419.5L419.8 393.4H425.5Q428.9 393.3 430.6 392.4'
              'Q432.3 391.4 432.7 388.8L434.1 381H443.7V393.3H457V407.1H443.7V427.5Q443.7 431.1 445.4 432.8'
              'Q447.1 434.5 450.7 434.5Q452.7 434.5 454.5 434.1Q456.3 433.6 457.4 432.9V448.5'
              'Q454.1 449.6 451.3 449.9Q448.5 450.1 446.4 450.1ZM490.7 450.2Q482.6 450.2 476.4 447.9'
              'Q470.2 445.6 466.8 441.3Q463.3 437.1 463.4 431L479.5 428Q480 432.5 483.2 434.7'
              'Q486.5 436.9 490.7 436.9Q495.8 436.9 498.6 433.9Q501.4 431 501.4 425.2Q501.4 422.4 500.8 420.1'
              'Q500.1 417.9 498.9 416.3Q497.6 414.7 495.7 413.9Q493.7 413.2 491.1 413.2Q489.6 413.2 488.3 413.5'
              'Q486.9 413.9 485.7 414.6Q484.4 415.4 483.3 416.6Q482.2 417.9 481 419.7H464.4'
              'L467.2 379.4H515.9V393.4H481.1L479.7 411.6H480.8Q483 406.5 487.8 403.9Q492.5 401.2 498.3 401.2'
              'Q505.1 401.2 509.6 404.1Q514.2 407 516.5 412.3Q518.8 417.6 518.8 424.9Q518.8 433.6 515.3 439.2'
              'Q511.8 444.9 505.5 447.5Q499.1 450.2 490.7 450.2ZM556.2 450.2Q549.4 450.2 543.8 447.9'
              'Q538.2 445.5 534.2 441Q530.2 436.5 528.1 429.7Q526 423 526 414.4Q526 402.2 530 394.2'
              'Q534 386.2 540.9 382.1Q547.9 378.1 556.7 378.1Q565.8 378.1 572.6 382.2Q579.4 386.3 583.2 394.3'
              'Q587 402.2 587 414Q587 422.9 584.7 429.7Q582.5 436.6 578.3 441.1Q574.2 445.6 568.6 447.9'
              'Q562.9 450.2 556.2 450.2ZM556.6 437Q558.9 437 561.3 435.9Q563.7 434.8 565.7 432.3'
              'Q567.7 429.7 568.8 425.5Q570 421.2 570 414.8Q570 407.2 568.3 401.9Q566.6 396.7 563.6 393.9'
              'Q560.5 391.2 556.4 391.2Q553.5 391.2 550.3 393.2Q547.2 395.2 545.1 400.1Q543 405.1 543 414.1'
              'Q543 420.4 544.1 424.8Q545.2 429.1 547.1 431.8Q549.1 434.5 551.5 435.7Q554 437 556.6 437Z"/>'
              '</g></svg>')


def _url(u):
    """Only https URLs in src and href: no javascript: or odd schemes."""
    return u if isinstance(u, str) and u.startswith("https://") else None


def _consent(lang):
    """The notice shown before the first action that reads the session; the JS opens it and posts the answer."""
    points = "".join(f'<li>{_icon(icon)}<span>{i18n.t(lang, key)}</span></li>' for key, icon in
                     (("consent_window", "window"), ("consent_reads", "eye"), ("consent_never", "block"),
                      ("consent_where", "mac")))
    return (f'<dialog id="consent" aria-labelledby="consent-title"><h2 id="consent-title">{_icon("verified_user")}'
            f'{i18n.t(lang, "consent_title")}</h2><ul>{points}</ul><div class="buttons">'
            f'<button data-consent-cancel>{_icon("close")}{i18n.t(lang, "consent_cancel")}</button>'
            f'<button class="main" data-consent-ok>{_icon("check")}{i18n.t(lang, "consent_ok")}</button></div></dialog>')


def _player():
    # A thin player the page moves under the row being played: the seek bar and the time, nothing else.
    return ('<div id="player-bar" hidden><div class="player-progress"><div class="bar" id="player-seek"><i></i></div>'
            '<span id="player-time">0:00 / 0:00</span></div></div>')


def _toast():
    # A message the JS shows for a few seconds at the bottom of the content column: "Selection created".
    return ('<div class="toast" id="toast" role="status" aria-live="polite" hidden>'
            f'<span class="box">{_icon("check_circle")}<span class="msg"></span></span></div>')


def _delete_button(selection, lang, off, cls, label_key):
    """The bin that deletes a selection, in its toolbar (`delete`) and on its sidebar row (`sel-del`)."""
    name = i18n.title(selection, lang)
    return (f'<button class="{cls}" data-action="delete-selection" data-selection="{escape(selection)}" '
            f'data-name="{escape(name)}" aria-label="{escape(i18n.t(lang, label_key, name=name))}" '
            f'title="{i18n.t(lang, "delete_selection")}"{off}>{_icon("trash")}</button>')


def _action_loading():
    # A centred overlay the JS shows while an action talks to Beatport; the JS sets its message (creating,
    # saving, checking the session). Rendered once per page, so it is there wherever those actions are.
    return ('<div class="loading" id="action-loading" hidden role="status" aria-live="polite">'
            f'<span class="box">{_icon("sync")}<span class="msg"></span></span></div>')


# Material Symbols (Outlined, 24 px, © Google, Apache License 2.0) for the help slides: filled paths on the
# 0 -960 960 960 grid, drawn in the current colour. Only the help slides use them; the rest of the page uses ICONS.
MATERIAL = {
    "album": "M480-300q75 0 127.5-52.5T660-480q0-75-52.5-127.5T480-660q-75 0-127.5 52.5T300-480q0 75 52.5 127.5T480-300Zm-28.5-151.5Q440-463 440-480t11.5-28.5Q463-520 480-520t28.5 11.5Q520-497 520-480t-11.5 28.5Q497-440 480-440t-28.5-11.5ZM480-80q-83 0-156-31.5T197-197q-54-54-85.5-127T80-480q0-83 31.5-156T197-763q54-54 127-85.5T480-880q83 0 156 31.5T763-763q54 54 85.5 127T880-480q0 83-31.5 156T763-197q-54 54-127 85.5T480-80Zm0-80q134 0 227-93t93-227q0-134-93-227t-227-93q-134 0-227 93t-93 227q0 134 93 227t227 93Zm0-320Z",
    "arrow_forward": "M647-440H160v-80h487L423-744l57-56 320 320-320 320-57-56 224-224Z",
    "auto_awesome": "m760-600-50-110-110-50 110-50 50-110 50 110 110 50-110 50-50 110Zm0 560-50-110-110-50 110-50 50-110 50 110 110 50-110 50-50 110ZM360-160 260-380 40-480l220-100 100-220 100 220 220 100-220 100-100 220Zm0-194 40-86 86-40-86-40-40-86-40 86-86 40 86 40 40 86Zm0-126Z",
    "date_range": "M291.5-411.5Q280-423 280-440t11.5-28.5Q303-480 320-480t28.5 11.5Q360-457 360-440t-11.5 28.5Q337-400 320-400t-28.5-11.5Zm160 0Q440-423 440-440t11.5-28.5Q463-480 480-480t28.5 11.5Q520-457 520-440t-11.5 28.5Q497-400 480-400t-28.5-11.5Zm160 0Q600-423 600-440t11.5-28.5Q623-480 640-480t28.5 11.5Q680-457 680-440t-11.5 28.5Q657-400 640-400t-28.5-11.5ZM200-80q-33 0-56.5-23.5T120-160v-560q0-33 23.5-56.5T200-800h40v-80h80v80h320v-80h80v80h40q33 0 56.5 23.5T840-720v560q0 33-23.5 56.5T760-80H200Zm0-80h560v-400H200v400Zm0-480h560v-80H200v80Zm0 0v-80 80Z",
    "delete": "M280-120q-33 0-56.5-23.5T200-200v-520h-40v-80h200v-40h240v40h200v80h-40v520q0 33-23.5 56.5T680-120H280Zm400-600H280v520h400v-520ZM360-280h80v-360h-80v360Zm160 0h80v-360h-80v360ZM280-720v520-520Z",
    "filter_alt": "M440-160q-17 0-28.5-11.5T400-200v-240L168-736q-15-20-4.5-42t36.5-22h560q26 0 36.5 22t-4.5 42L560-440v240q0 17-11.5 28.5T520-160h-80Zm40-308 198-252H282l198 252Zm0 0Z",
    "history": "M480-120q-138 0-240.5-91.5T122-440h82q14 104 92.5 172T480-200q117 0 198.5-81.5T760-480q0-117-81.5-198.5T480-760q-69 0-129 32t-101 88h110v80H120v-240h80v94q51-64 124.5-99T480-840q75 0 140.5 28.5t114 77q48.5 48.5 77 114T840-480q0 75-28.5 140.5t-77 114q-48.5 48.5-114 77T480-120Zm112-192L440-464v-216h80v184l128 128-56 56Z",
    "lock": "M240-80q-33 0-56.5-23.5T160-160v-400q0-33 23.5-56.5T240-640h40v-80q0-83 58.5-141.5T480-920q83 0 141.5 58.5T680-720v80h40q33 0 56.5 23.5T800-560v400q0 33-23.5 56.5T720-80H240Zm0-80h480v-400H240v400Zm296.5-143.5Q560-327 560-360t-23.5-56.5Q513-440 480-440t-56.5 23.5Q400-393 400-360t23.5 56.5Q447-280 480-280t56.5-23.5ZM360-640h240v-80q0-50-35-85t-85-35q-50 0-85 35t-35 85v80ZM240-160v-400 400Z",
    "login": "M480-120v-80h280v-560H480v-80h280q33 0 56.5 23.5T840-760v560q0 33-23.5 56.5T760-120H480Zm-80-160-55-58 102-102H120v-80h327L345-622l55-58 200 200-200 200Z",
    "play_circle": "m380-300 280-180-280-180v360ZM480-80q-83 0-156-31.5T197-197q-54-54-85.5-127T80-480q0-83 31.5-156T197-763q54-54 127-85.5T480-880q83 0 156 31.5T763-763q54 54 85.5 127T880-480q0 83-31.5 156T763-197q-54 54-127 85.5T480-80Zm0-80q134 0 227-93t93-227q0-134-93-227t-227-93q-134 0-227 93t-93 227q0 134 93 227t227 93Zm0-320Z",
    "playlist_add": "M120-320v-80h280v80H120Zm0-160v-80h440v80H120Zm0-160v-80h440v80H120Zm520 480v-160H480v-80h160v-160h80v160h160v80H720v160h-80Z",
    "queue_music": "M640-160q-50 0-85-35t-35-85q0-50 35-85t85-35q11 0 21 1.5t19 6.5v-328h200v80H760v360q0 50-35 85t-85 35ZM120-320v-80h320v80H120Zm0-160v-80h480v80H120Zm0-160v-80h480v80H120Z",
    "star": "m354-287 126-76 126 77-33-144 111-96-146-13-58-136-58 135-146 13 111 97-33 143ZM233-120l65-281L80-590l288-25 112-265 112 265 288 25-218 189 65 281-247-149-247 149Zm247-350Z",
    "verified_user": "m438-338 226-226-57-57-169 169-84-84-57 57 141 141Zm42 258q-139-35-229.5-159.5T160-516v-244l320-120 320 120v244q0 152-90.5 276.5T480-80Zm0-84q104-33 172-132t68-220v-189l-240-90-240 90v189q0 121 68 220t172 132Zm0-316Z",
}

# Each help slide's picture: a main icon in the accent and a second one in amber, joined by an arrow when the
# slide is a step from one thing to the other.
HELP_ART = [
    ("album", "auto_awesome"),
    ("verified_user", "login"),
    ("date_range", "arrow_forward", "queue_music"),
    ("history", "arrow_forward", "filter_alt"),
    ("play_circle", "star"),
    ("playlist_add", "lock"),
    ("queue_music", "arrow_forward", "delete"),
]


def _material(name, cls):
    return f'<svg class="mi {cls}" viewBox="0 -960 960 960" aria-hidden="true"><path d="{MATERIAL[name]}"/></svg>'


def _help_art(names):
    main, *rest = names
    return _material(main, "mi-main") + "".join(
        _material(n, "mi-arrow" if n == "arrow_forward" else "mi-amber") for n in rest)


def _help(lang):
    """The onboarding: graphical slides on how the app works. Auto-opened on first launch, reopened with Help."""
    params = {"days": config.WINDOW_DAYS, "months": config.HALFLIFE_MONTHS}  # the slide on how it picks
    slides = "".join(
        f'<section class="help-slide"{" hidden" if n > 1 else ""}><div class="help-art">{_help_art(art)}</div>'
        f'<h2>{i18n.t(lang, f"help_s{n}_t")}</h2><p>{i18n.t(lang, f"help_s{n}_b", **params)}</p></section>'
        for n, art in enumerate(HELP_ART, 1))
    dots = "".join(f'<button class="dot{" on" if k == 0 else ""}" data-help-go="{k}" aria-label="{k + 1}"></button>'
                   for k in range(len(HELP_ART)))
    return (f'<dialog id="help" aria-label="{i18n.t(lang, "help_title")}"><div class="help-slides">{slides}</div>'
            f'<div class="help-nav"><button class="back" data-help-prev hidden>{i18n.t(lang, "help_prev")}</button>'
            f'<div class="help-dots">{dots}</div>'
            f'<button class="main" data-help-next>{i18n.t(lang, "help_next")}</button>'
            f'<button class="main" data-help-done hidden>{i18n.t(lang, "help_done")}</button></div></dialog>')


def _row(i, t, lang, starred=False, in_playlists=(), control=None, attrs="", end=""):
    """One track. `control` (the playlist editor's remove / add, the manager's handle) goes first and replaces the
    star; `attrs` are extra attributes of the row (the manager's item id, BPM and key); `end` is a button of the
    row's own at its end (add to a draft, remove from the draft)."""
    preview, cover = _url(t.get("sample_url")), _url(t.get("image"))
    artists = escape(", ".join(t.get("artists") or []))
    name = escape((t.get("name") or "").strip())
    play = (f'<button class="play" data-src="{escape(preview)}" '
            f'aria-label="{i18n.t(lang, "listen")}">{_icon("play_arrow")}</button>' if preview else "")
    img = f'<img src="{escape(cover)}" alt="" loading="lazy">' if cover else '<span class="no-cover"></span>'
    mix = f'<span class="mix">{escape(t["mix_name"])}</span>' if t.get("mix_name") else ""
    meta = "".join(f'<span class="{cls}">{escape(str(x))}</span>' for cls, x in
                   (("genre-name", t.get("genre")), ("label", t.get("label")),
                    ("chip", f"{t['bpm']} BPM" if t.get("bpm") else None), ("chip", t.get("key")),
                    ("chip", t.get("length")),
                    ("date", i18n.day(t["publish_date"], lang) if t.get("publish_date") else None)) if x)
    star = "" if control else (f'<button class="star{" on" if starred else ""}" data-star="{t["id"]}" '
                               f'aria-pressed="{"true" if starred else "false"}" aria-label="{i18n.t(lang, "star")}">'
                               f'{_icon("star")}</button>')
    tag = (f'<span class="in">{i18n.t(lang, "in_playlists", names=escape(", ".join(in_playlists)))}</span>'
           if in_playlists else "")
    reasons = escape(i18n.reasons(t, lang))
    picked = f'{_icon("auto_awesome")}<span>{i18n.t(lang, "picked_for", reasons=reasons)}</span>' if reasons else ""
    why = f'<div class="r">{picked}{tag}</div>' if reasons or tag else ""
    return (f'<li class="track" data-genre="{escape(t.get("genre") or "")}"{attrs}><span class="num">{i}</span>{control or ""}'
            f'<span class="cover">{img}{play}</span><div class="t"><div class="n"><span class="name">{name}</span>{mix}</div>'
            f'<div class="a">{artists}</div>{why}</div><div class="m">{meta}</div>{end}{star}</li>')


def _genres(crate, lang):
    """Genre filter buttons, most tracks first. Several at once; the JS does the filtering."""
    counts = {}
    for t in crate["tracks"]:
        if t.get("genre"):
            counts[t["genre"]] = counts.get(t["genre"], 0) + 1
    buttons = "".join(f'<button class="genre" data-genre="{escape(g)}">{escape(g)} <small>{n}</small></button>'
                      for g, n in sorted(counts.items(), key=lambda x: -x[1]))
    return (f'<nav class="genres"><button class="genre on" data-all>{i18n.t(lang, "all")} '
            f'<small>{len(crate["tracks"])}</small></button>{buttons}</nav>')


def _playlists(marks, lang, selection, current=None):
    """The playlists made from this selection; each one opens its editor."""
    if not marks["playlists"]:
        return ""
    def item(p):
        on = " on" if current and p["id"] == current["id"] else ""
        gone = p.get("gone")
        tag = f'<small>{i18n.t(lang, "gone_tag")}</small>' if gone else f'<small>{len(p["track_ids"])}</small>'
        return (f'<li><a class="pl{on}{" gone" if gone else ""}" href="/crate/{escape(selection)}/playlist/{p["id"]}">'
                f'<span>{escape(p["name"])}</span> {tag}</a></li>')
    items = "".join(item(p) for p in marks["playlists"])
    return f'<section class="playlists"><h2>{i18n.t(lang, "playlists_here")}</h2><ul>{items}</ul></section>'


def _language_switch(lang):
    return ('<div class="langs">' + " ".join(
        f'<a href="#" data-lang="{code}" class="{"on" if code == lang else ""}">{code.upper()}</a>'
        for code in ("es", "en")) + "</div>")


def _toggle(kind, track_id, lang):
    label, icon = {"remove": ("remove_track", "remove"), "add": ("add_track", "add")}[kind]
    return (f'<button class="toggle {kind}" data-{kind}="{track_id}" aria-pressed="false" '
            f'aria-label="{i18n.t(lang, label)}">{_icon(icon)}</button>')


def _outside_row(i, track_id, info, lang, removable=True):
    """A track added on beatport.com that is not in the selection: only its title, so it can be removed."""
    if info:
        title = f'{escape(", ".join(info.get("artists") or []))} — {escape(info.get("name") or "")}'
    else:
        title = f"Track {track_id}"
    toggle = _toggle("remove", track_id, lang) if removable else ""
    return (f'<li class="track outside"><span class="num">{i}</span>{toggle}'
            f'<span class="cover"><span class="no-cover"></span></span><div class="t"><div class="n"><span class="name">'
            f'{title}</span></div><div class="r"><span>{i18n.t(lang, "outside_note")}</span></div></div></li>')


def _gone(selection, playlist, lang):
    return (f'<header class="head editor"><a class="back" href="/crate/{escape(selection)}" '
            f'aria-label="{i18n.t(lang, "back")}">{_icon("arrow_back")}</a>'
            f'<div class="title"><h1>{escape(playlist["name"])}</h1></div></header>'
            f'<p class="notice">{_icon("info")}{i18n.error(lang, "playlist_gone")}</p>'
            f'<p class="notice"><button class="create" data-action="forget-playlist" data-playlist="{playlist["id"]}">'
            f'{_icon("playlist_remove")}{i18n.t(lang, "forget_playlist")}</button></p>')


def _status(state, lang):
    """The sidebar's foot: the session, the last selection, the sign-in and the permission."""
    session = (state.get("session") or {}).get("status")
    off = " disabled" if state.get("running") or state.get("login_pending") else ""
    check = (f'<button class="small" data-action="check"{off}>{_icon("verified_user")}'
             f'{i18n.t(lang, "check_session")}</button>')
    icon, text, cls = {"active": ("check_circle", "session_active", "ok"),
                       "expired": ("error", "session_expired", "bad")}.get(session, ("help", "session_unchecked", "muted"))
    parts = [f'<p class="session {cls}">{_icon(icon)}<span>{i18n.t(lang, text)}</span>{check}</p>']
    last = state.get("last_run") or {}
    if last.get("finished_at"):
        when = i18n.moment(last["finished_at"], lang)
        if last.get("ok"):
            parts.append(f'<p class="last">{i18n.t(lang, "last_ok", when=when)}</p>')
        else:
            message = i18n.error(lang, last.get("error_code"), last.get("error_params"), last.get("error") or "")
            parts.append(f'<p class="last bad">{i18n.t(lang, "last_failed", when=when)}<br>'
                         f'<span class="error">{escape(message)}</span></p>')
    if state.get("login_pending"):
        parts.append(f'<p class="working">{i18n.t(lang, "login_hint")}</p>')
    elif session != "active":
        parts.append(f'<button class="warn" data-action="login-start"{off}>{_icon("login")}{i18n.t(lang, "login")}</button>')
    revoke = (f'<button class="link" data-action="revoke">{_icon("remove_moderator")}{i18n.t(lang, "consent_revoke")}</button>'
              if state.get("consent") else "")
    parts.append(f'<div class="side-foot">{_language_switch(lang)}{revoke}</div>')
    return f'<section class="status">{"".join(parts)}</section>'


def _toolbar(title, detail, state, today, lang, selection=None):
    """The top of the main column: the title (with a delete button on a selection), the period, the Genres button
    (with how many genres are adjusted) and the action that makes a new selection."""
    off = " disabled" if state.get("running") or state.get("login_pending") else ""
    since = (today - timedelta(days=config.WINDOW_DAYS)).isoformat()
    delete = _delete_button(selection, lang, off, "delete", "delete_selection") if selection else ""
    prefs = state.get("genre_prefs") or {}
    adjusted = 1 if prefs.get("only") is not None else len(prefs.get("levels") or {})
    return (f'<header class="head"><div class="title"><h1>{title}</h1><span class="detail">{detail}</span></div>{delete}'
            f'<div class="period"><label>{i18n.t(lang, "since")} '
            f'<input type="date" id="since" value="{since}" max="{today}"></label>'
            f'<label>{i18n.t(lang, "until")} <input type="date" id="until" value="{today}" max="{today}"></label></div>'
            f'<button class="create" data-genres-open aria-haspopup="dialog"{off}>{_icon("tune")}'
            f'{i18n.t(lang, "genres_open")}<span class="n"{"" if adjusted else " hidden"}>{adjusted}</span></button>'
            f'<button class="main" data-action="generate"{off}>{_icon("auto_awesome")}{i18n.t(lang, "new_selection")}'
            '</button></header>')


# How a level reads next to a genre's name in the selection's heading; 0 and "only" have their own sentence.
LEVEL_MARKS = {0.5: "−", 2: "+", 4: "++"}


def _prefs_detail(prefs, lang):
    """The genre preferences a selection was made with, for its heading: "only Techno" or "Techno ++ · House −"."""
    parts = []
    for p in prefs or []:
        name = escape(p.get("name") or "")
        if p["level"] == "only":
            parts.append(i18n.t(lang, "only_genre", name=name))
        elif p["level"] == 0:
            parts.append(i18n.t(lang, "genre_off", name=name))
        else:
            parts.append(f"{name} {LEVEL_MARKS[p['level']]}")
    return " · ".join(parts)


def _genres_dialog(profile, state, lang):
    """The Genres dialog: the profile's top genres, each with its share of the slots now and with the choices made
    (the JS keeps the second one up to date), a segmented level control and an "Only" button. Every change is
    saved at once (POST /api/genres); the choices apply to the next selection."""
    prefs = state.get("genre_prefs") or {}
    levels, only = prefs.get("levels") or {}, prefs.get("only")
    top = (profile.get("genres") or [])[:config.TOP_GENRES]
    total = sum(g["weight"] for g in top) or 1
    shares = {g["id"]: round(100 * g["weight"] / total) for g in top}
    rows = []
    for g in (profile.get("genres") or [])[:config.GENRES_SHOWN]:
        level = levels.get(str(g["id"]), 1)
        seg = "".join(
            f'<button data-level="{lv:g}" aria-pressed="{"true" if lv == level else "false"}">'
            f'{i18n.t(lang, "genre_level_0") if lv == 0 else {0.5: "−", 1: "=", 2: "+", 4: "++"}[lv]}</button>'
            for lv in config.GENRE_LEVELS)
        name = escape(g.get("name") or "")
        rows.append(
            f'<li class="gp" data-genre="{g["id"]}" data-weight="{g["weight"]}"><span class="gp-name">{name}</span>'
            f'<span class="gp-share"><span class="now">{shares.get(g["id"], 0)} %</span> → <span class="then"></span></span>'
            f'<div class="seg" role="group" aria-label="{name}">{seg}</div>'
            f'<button class="only" data-only aria-pressed="{"true" if g["id"] == only else "false"}">'
            f'{i18n.t(lang, "genre_only")}</button></li>')
    body = f'<ul class="gps">{"".join(rows)}</ul>' if rows else f'<p class="hint">{i18n.t(lang, "genres_none")}</p>'
    return (f'<dialog id="genres" aria-labelledby="genres-title" data-top="{config.TOP_GENRES}">'
            f'<h2 id="genres-title">{_icon("tune")}{i18n.t(lang, "genres_title")}</h2>'
            f'<p class="hint">{i18n.t(lang, "genres_hint")}</p>{body}<div class="buttons">'
            f'<button class="reset" data-genres-reset{"" if rows else " hidden"}>{i18n.t(lang, "genres_reset")}</button>'
            f'<button class="main" data-genres-done>{i18n.t(lang, "genres_done")}</button></div></dialog>')


def _playlist_dialog(lang):
    """Where the starred tracks go: a new private playlist (its name) or one of the user's playlists, which the JS
    lists from Beatport when that tab opens. Tracks already in it are left out (by the server)."""
    return (f'<dialog id="pl-dialog" aria-labelledby="pl-dialog-title">'
            f'<h2 id="pl-dialog-title">{_icon("playlist_add")}{i18n.t(lang, "pl_dialog_title")}</h2>'
            f'<div class="seg pl-mode" role="group" aria-label="{i18n.t(lang, "pl_dialog_title")}">'
            f'<button data-pl-mode="new" aria-pressed="true">{i18n.t(lang, "pl_mode_new")}</button>'
            f'<button data-pl-mode="into" aria-pressed="false">{i18n.t(lang, "pl_mode_into")}</button></div>'
            f'<div data-pl-pane="new"><label class="pl-field"><span>{i18n.t(lang, "playlist_name")}</span>'
            f'<input id="pl-new-name" maxlength="100"></label>'
            f'<p class="hint">{_icon("lock")}{i18n.t(lang, "pl_new_hint")}</p></div>'
            f'<div data-pl-pane="into" hidden><label class="pl-search" hidden>{_icon("search")}'
            f'<input type="search" id="pl-search" placeholder="{i18n.t(lang, "pl_search")}" '
            f'aria-label="{i18n.t(lang, "pl_search")}" autocomplete="off"></label>'
            f'<p class="hint" id="pl-list-status" role="status"></p>'
            f'<ul class="pl-pick" id="pl-list"></ul><p class="hint">{i18n.t(lang, "pl_into_hint")}</p></div>'
            f'<div class="buttons"><button data-pl-cancel>{i18n.t(lang, "consent_cancel")}</button>'
            f'<button class="main" data-pl-ok>{i18n.t(lang, "pl_ok_new")}</button></div></dialog>')


# The record drawn as a spinning vinyl for the picking card: navy disc, blue grooves, amber label and a
# light highlight arc so the rotation reads. Echoes the brand mark's colours; it spins through CSS only.
PICK_DISC = ('<svg class="disc" viewBox="0 0 120 120" aria-hidden="true">'
             '<circle cx="60" cy="60" r="59" fill="#0A1F44"/>'
             '<circle cx="60" cy="60" r="52" fill="none" stroke="#0B5FB8" stroke-width="2"/>'
             '<circle cx="60" cy="60" r="45" fill="none" stroke="#0B5FB8" stroke-width="2"/>'
             '<circle cx="60" cy="60" r="38" fill="none" stroke="#0B5FB8" stroke-width="2"/>'
             '<circle cx="60" cy="60" r="31" fill="none" stroke="#0B5FB8" stroke-width="2"/>'
             '<path d="M60 4 A56 56 0 0 1 112 40" fill="none" stroke="#FFFFFF" stroke-opacity=".16" stroke-width="7"/>'
             '<circle cx="60" cy="60" r="22" fill="#F0B12E"/>'
             '<circle cx="60" cy="60" r="11" fill="none" stroke="#0A1F44" stroke-width="1.5"/>'
             '<circle cx="60" cy="60" r="3.5" fill="#0A1F44"/></svg>')


# Where the bar starts in each phase (%); app.js (PICK_BANDS) creeps it from there towards the next phase.
_PICK_FROM = (2, 35, 85)


def _progress(state, lang):
    """The selection under way: a centred card over the whole window with the record spinning, the step, a bar
    and the three phases. app.js moves the bar little by little, updates the phases and, at the end, opens the
    new selection with a "created" message."""
    running = state.get("running")
    if not running:
        return ""
    step = running["step"]
    pct = _PICK_FROM[min(max(step, 1), len(_PICK_FROM)) - 1]
    phase = i18n.t(lang, f"phase_{running.get('phase', 'library')}")
    phases = "".join(
        f'<li class="{"done" if n < step else "now" if n == step else "next"}">'
        f'{i18n.t(lang, f"phase_{p}")}</li>' for n, p in enumerate(("library", "discover", "rank"), 1))
    return (f'<div id="picking" role="status" aria-live="polite">'
            f'<section id="progress" data-step="{step}" data-since="{escape(running.get("since") or "")}">'
            f'<div class="pick-head">{PICK_DISC}<p class="working step">'
            f'{escape(i18n.t(lang, "making", step=step, of=running["of"], phase=phase))}</p></div>'
            f'<div class="pick-bar"><div class="prog"><i style="width:{pct}%"></i></div>'
            f'<span class="pct">{pct}%</span></div><ol class="phases">{phases}</ol></section></div>')


def _empty(lang):
    steps = "".join(f'<li><span class="step-n">{n}</span>{i18n.t(lang, key)}</li>'
                    for n, key in enumerate(("step_consent", "step_login", "step_wait"), 1))
    return (f'<div class="empty">{BRAND_MARK}<h2>{i18n.t(lang, "empty_title")}</h2><p>{i18n.t(lang, "empty")}</p>'
            f'<ol class="steps">{steps}</ol></div>')


def _editor(selection, crate, playlist, starred, lang, refresh):
    """A created playlist: its name, its tracks to remove and the selection's other tracks to add.

    The page only marks the changes; "Save changes" sends them together. With refresh, the page first asks
    the server to check the playlist on Beatport and reloads if it changed there. In one of the user's own
    playlists (`external`) beat50 only adds: the name cannot be changed and nothing can be removed.
    """
    by_id = {t["id"]: t for t in crate["tracks"]}
    outside = playlist.get("outside") or {}
    own = not playlist.get("external")
    rows_in = "".join(
        _row(i, by_id[t], lang, control=_toggle("remove", t, lang) if own else '<span class="toggle-gap"></span>')
        if t in by_id else _outside_row(i, t, outside.get(str(t)), lang, own)
        for i, t in enumerate(playlist["track_ids"], 1))
    others = [t for t in crate["tracks"] if t["id"] not in set(playlist["track_ids"])]
    others.sort(key=lambda t: t["id"] not in starred)  # starred first, then selection order
    rows_add = "".join(_row(i, t, lang, control=_toggle("add", t["id"], lang)) for i, t in enumerate(others, 1))
    sync = (f'<div class="loading" id="syncing" role="status" aria-live="polite">'
            f'<span class="box">{_icon("sync")}{i18n.t(lang, "syncing")}</span></div>'
            if refresh else "")
    return (f'<header class="head editor"><a class="back" href="/crate/{escape(selection)}" '
            f'aria-label="{i18n.t(lang, "back")}">{_icon("arrow_back")}</a>'
            f'<label class="pl-name">{_icon("edit")}<input id="pl-name" value="{escape(playlist["name"])}" '
            f'maxlength="100" aria-label="{i18n.t(lang, "playlist_name")}"{"" if own else " readonly"}></label>'
            f'<span class="private">{_icon("lock")}{i18n.t(lang, "private_tag")}</span>'
            f'<button class="main" data-action="save-playlist" data-playlist="{playlist["id"]}" disabled>'
            f'{_icon("save")}{i18n.t(lang, "save_changes")}</button></header>'
            f'{sync}<p class="notice">{_icon("info")}{i18n.t(lang, "edit_hint" if own else "edit_hint_external")}</p>'
            f'<h2 class="section">{i18n.t(lang, "in_playlist", n=len(playlist["track_ids"]))}</h2>'
            f'<ol class="tracks">{rows_in}</ol>'
            f'<h2 class="section">{i18n.t(lang, "add_from_selection")}</h2><ol class="tracks">{rows_add}</ol>'
            '<audio id="player" preload="none"></audio>')


def _to_draft(track_id, lang):
    """The button that sends a track to a draft; the JS opens the dialog to choose which."""
    label = i18n.t(lang, "add_to_draft")
    return (f'<button class="to-draft" data-draft-add="{int(track_id)}" aria-label="{label}" title="{label}">'
            f'{_icon("playlist_add")}</button>')


def _drafts(drafts, lang, current=None):
    """The sidebar's drafts, newest first; with none yet, how to start one."""
    def item(d):
        on = " on" if current and d["id"] == current["id"] else ""
        tag = len(d["tracks"]) if drafts_mod.editable(d) else i18n.t(lang, "draft_uploaded_tag")
        return (f'<li><a class="pl{on}" href="/drafts/{escape(d["id"])}" data-draft="{escape(d["id"])}">'
                f'<span>{escape(d["name"])}</span> <small>{tag}</small></a></li>')
    none = "" if drafts else f'<p>{i18n.t(lang, "drafts_none")}</p>'
    return (f'<section class="playlists drafts"><h2>{i18n.t(lang, "drafts")}</h2>'
            f'<ul>{"".join(item(d) for d in drafts)}</ul>{none}</section>')


# The draft dialog shows its search box only from this many drafts on: fewer fit in view at a glance.
DRAFT_SEARCH_FROM = 5


def _draft_pick(d, lang, on):
    """A draft in the dialog: its name and, below, how many tracks it has and where uploading it goes (the same
    playlist on Beatport for a linked one, a new one otherwise); a check marks the chosen one."""
    linked = bool(d.get("linked"))
    icon, where = ("sync", "draft_pick_linked") if linked else ("mac", "draft_local_tag")
    return (f'<li><button class="pl-draft" data-draft-pick="{escape(d["id"])}" '
            f'aria-pressed="{"true" if on else "false"}">'
            f'<span class="pl-t"><span class="pl-n">{escape(d["name"])}</span><span class="pl-sub">{_icon(icon)}'
            f'<span class="pl-c">{i18n.t(lang, "tracks", n=len(d["tracks"]))}</span> · {i18n.t(lang, where)}</span>'
            f'</span>{_icon("check")}</button></li>')


def _draft_dialog(drafts, lang):
    """Which draft the tracks go to: one of the drafts that can still change, the last one changed first and chosen,
    or a new one, by its name. With more than DRAFT_SEARCH_FROM of them a search box filters them by name. The
    server leaves out the tracks already in it."""
    still = sorted((d for d in drafts if drafts_mod.editable(d)), key=lambda d: d["updated_at"], reverse=True)
    items = "".join(_draft_pick(d, lang, n == 0) for n, d in enumerate(still))
    search = (f'<label class="pl-search"{"" if len(still) > DRAFT_SEARCH_FROM else " hidden"}>{_icon("search")}'
              f'<input type="search" id="draft-search" placeholder="{i18n.t(lang, "draft_search")}" '
              f'aria-label="{i18n.t(lang, "draft_search")}" autocomplete="off"></label>'
              f'<p class="hint" id="draft-list-status" role="status"></p>')
    return (f'<dialog id="draft-dialog" aria-labelledby="draft-dialog-title">'
            f'<h2 id="draft-dialog-title">{_icon("playlist_add")}{i18n.t(lang, "draft_dialog_title")}</h2>'
            f'{search}<ul class="pl-pick" id="draft-list">{items}</ul>'
            # The row the JS copies for a draft made from the dialog: always one only on this Mac.
            f'<template id="draft-pick-new">{_draft_pick({"id": "", "name": "", "tracks": []}, lang, True)}</template>'
            f'<label class="pl-field"><span>{i18n.t(lang, "draft_new")}</span>'
            f'<input id="draft-new-name" maxlength="100"></label>'
            f'<p class="hint">{_icon("mac")}{i18n.t(lang, "draft_hint")}</p>'
            f'<div class="buttons"><button data-draft-cancel>{i18n.t(lang, "consent_cancel")}</button>'
            f'<button class="main" data-draft-ok>{i18n.t(lang, "draft_ok")}</button></div></dialog>')


def draft_detail(draft, lang):
    """"12 tracks · 58 min"; the minutes only when every track says how long it is (those of a selection do not)."""
    tracks = draft["tracks"]
    detail = i18n.t(lang, "tracks", n=len(tracks))
    if tracks and all(t.get("length_ms") for t in tracks):
        detail += " · " + i18n.t(lang, "minutes", n=_minutes(sum(t["length_ms"] for t in tracks)))
    return detail


def _draft(draft, lang):
    """A draft: its tracks with preview, BPM and key, to drag, sort or remove, and its name; every change is saved
    at once on this Mac. "Upload to Beatport" creates a new private playlist with them; once uploaded, the draft
    is a record: nothing in it changes, it links to the playlist in the manager and "Edit again" opens it again from
    that playlist. A draft opened from a playlist (`linked`) changes like any other, and "Update on Beatport" changes
    that same playlist; "Reload from Beatport" drops its changes."""
    linked = draft.get("linked")
    up = None if linked else draft.get("uploaded")
    rows = "".join(
        _row(i, t, lang, control='<span class="toggle-gap"></span>' if up else _handle(lang),
             attrs=(f' data-item="{int(t["id"])}" data-bpm="{escape(str(t.get("bpm") or ""))}"'
                    f' data-key="{escape(t.get("key") or "")}"' + ("" if up else ' draggable="true"')),
             end="" if up else (f'<button class="to-draft" data-draft-remove aria-label="{i18n.t(lang, "draft_remove")}" '
                                f'title="{i18n.t(lang, "draft_remove")}">{_icon("close")}</button>'))
        for i, t in enumerate(draft["tracks"], 1))
    name = escape(draft["name"])
    delete = (f'<button class="delete" data-action="delete-draft" data-draft="{escape(draft["id"])}" data-name="{name}" '
              f'aria-label="{i18n.t(lang, "delete_draft")}" title="{i18n.t(lang, "delete_draft")}">{_icon("trash")}</button>')
    draft_id = escape(draft["id"])
    tools = "" if up else (f'<div class="filters"><button class="create" data-sort="bpm">{_icon("swap_vert")}'
                           f'{i18n.t(lang, "sort_bpm")}</button><button class="create" data-sort="key">'
                           f'{_icon("swap_vert")}{i18n.t(lang, "sort_key")}</button></div>')
    upload = (f'<button class="main" data-action="upload-draft" data-draft="{draft_id}"'
              f'{" data-linked" if linked else ""}{"" if draft["tracks"] else " disabled"}>{_icon("upload")}'
              f'{i18n.t(lang, "update_draft" if linked else "upload_draft")}</button>')
    if up:
        tag = f'<span class="private">{_icon("check_circle")}{i18n.t(lang, "draft_uploaded_tag")}</span>'
        action = (f'<a class="create" href="/playlists/{int(up["playlist_id"])}">{_icon("queue_music")}'
                  f'{i18n.t(lang, "draft_open_playlist")}</a><button class="main" data-action="reopen-draft" '
                  f'data-draft="{draft_id}">{_icon("edit")}{i18n.t(lang, "draft_edit_again")}</button>')
        hint = i18n.t(lang, "draft_uploaded_note", name=escape(up["name"]), n=up["tracks"],
                      when=i18n.moment(up["at"], lang))
    elif linked:
        tag = f'<span class="private">{_icon("sync")}{i18n.t(lang, "draft_linked_tag")}</span>'
        action = (f'<button class="create" data-action="reopen-draft" data-draft="{draft_id}" data-reload>'
                  f'{_icon("sync")}{i18n.t(lang, "draft_reload")}</button>{upload}')
        hint = i18n.t(lang, "draft_linked_hint")
    else:
        tag = f'<span class="private">{_icon("mac")}{i18n.t(lang, "draft_local_tag")}</span>'
        action = upload
        hint = i18n.t(lang, "draft_page_hint")
    return (f'<header class="head editor"><label class="pl-name">{_icon("edit")}<input id="draft-name" value="{name}" '
            f'maxlength="100" aria-label="{i18n.t(lang, "draft_name")}"{" readonly" if up else ""}></label>'
            f'<span class="detail" id="draft-detail">{escape(draft_detail(draft, lang))}</span>{tag}{delete}{action}'
            f'</header>{tools}<p class="notice">{_icon("info")}<span>{hint}</span></p>'
            f'<ol class="tracks" id="order"{"" if up else " data-editable"} data-draft="{escape(draft["id"])}">{rows}</ol>'
            '<audio id="player" preload="none"></audio>')


def _minutes(ms):
    return round((ms or 0) / 60000)


def my_list(playlists, lang):
    """The user's own playlists on Beatport (playlists.list_playlists), each opening its page in the manager."""
    if not playlists:
        return f'<p class="notice">{_icon("info")}{i18n.t(lang, "my_none")}</p>'
    def item(p):
        cover = _url(p.get("image"))
        img = f'<img src="{escape(cover)}" alt="" loading="lazy">' if cover else '<span class="no-cover"></span>'
        bpm = p.get("bpm_range") or []
        parts = [i18n.t(lang, "tracks", n=p["track_count"]), i18n.t(lang, "minutes", n=_minutes(p.get("length_ms")))]
        if len(bpm) == 2 and bpm[0] and bpm[1]:
            parts.append(i18n.t(lang, "bpm_range", low=bpm[0], high=bpm[1]))
        genres = escape(", ".join(p.get("genres") or []))
        tag = (f'<span class="private">{_icon("eye")}{i18n.t(lang, "public_tag")}</span>' if p["is_public"] else
               f'<span class="private">{_icon("lock")}{i18n.t(lang, "private_tag")}</span>')
        # Two lines like a track row (name, summary), with the genres on the right where a track has its label.
        return (f'<li><a class="track my-pl" href="/playlists/{int(p["id"])}"><span class="cover">{img}</span>'
                f'<div class="t"><div class="n"><span class="name">{escape(p["name"])}</span></div>'
                f'<div class="a">{escape(" · ".join(parts))}</div></div>'
                f'<div class="m"><span class="genre-name" title="{genres}">{genres}</span></div>{tag}</a></li>')
    return f'<ul class="my-pls">{"".join(item(p) for p in playlists)}</ul>'


def _handle(lang):
    return (f'<button class="handle" data-move aria-label="{i18n.t(lang, "move_track")}" '
            f'title="{i18n.t(lang, "move_track")}">{_icon("drag")}</button>')


def _withdrawn_row(i, item_id, control, lang):
    """An item whose track Beatport withdrew: it keeps its place, so it can be moved but not played."""
    return (f'<li class="track outside" data-item="{item_id}"><span class="num">{i}</span>{control}'
            f'<span class="cover"><span class="no-cover"></span></span><div class="t"><div class="n">'
            f'<span class="name">{i18n.t(lang, "withdrawn")}</span></div></div></li>')


def my_tracks(pl, lang):
    """One of the user's playlists in the manager: its tracks with preview, BPM, key and length, in the order they
    are on Beatport. In a private playlist of the user's the rows can be dragged (or moved with ↑ ↓ on their
    handle) and sorted by BPM or key; "Save order" sends the new order, and "Edit as draft" opens it as a draft to add,
    remove or rename before updating it. Any other playlist is only listened to."""
    editable = pl["owner"] and pl["private"]
    gap = '<span class="toggle-gap"></span>'
    rows = []
    for i, item in enumerate(pl["items"], 1):
        control = _handle(lang) if editable else gap
        t = item["track"]
        if t is None:
            rows.append(_withdrawn_row(i, int(item["item_id"]), control, lang))
            continue
        attrs = (f' data-item="{int(item["item_id"])}" data-bpm="{escape(str(t.get("bpm") or ""))}"'
                 f' data-key="{escape(t.get("key") or "")}"')
        rows.append(_row(i, t, lang, control=control, attrs=attrs, end=_to_draft(t["id"], lang)))
    tracks = [x["track"] for x in pl["items"] if x["track"]]
    detail = " · ".join((i18n.t(lang, "tracks", n=len(pl["items"])),
                         i18n.t(lang, "minutes", n=_minutes(sum(t.get("length_ms") or 0 for t in tracks)))))
    tag = (f'<span class="private">{_icon("lock")}{i18n.t(lang, "private_tag")}</span>' if pl["private"] else
           f'<span class="private">{_icon("eye")}{i18n.t(lang, "public_tag")}</span>')
    save = (f'<button class="create" data-action="edit-draft" data-playlist="{int(pl["id"])}">{_icon("edit")}'
            f'{i18n.t(lang, "edit_as_draft")}</button><button class="main" data-action="save-order" '
            f'data-playlist="{int(pl["id"])}" disabled>{_icon("save")}{i18n.t(lang, "save_order")}</button>'
            if editable else "")
    tools = (f'<div class="filters"><button class="create" data-sort="bpm">{_icon("swap_vert")}{i18n.t(lang, "sort_bpm")}'
             f'</button><button class="create" data-sort="key">{_icon("swap_vert")}{i18n.t(lang, "sort_key")}</button>'
             f'<button class="create" data-order-reset disabled>{i18n.t(lang, "order_reset")}</button></div>'
             if editable else "")
    hint = ("order_hint" if editable else "order_public" if pl["owner"] else "order_not_owner")
    return (f'<header class="head editor"><a class="back" href="/playlists" aria-label="{i18n.t(lang, "back_my")}">'
            f'{_icon("arrow_back")}</a><div class="title"><h1>{escape(pl["name"] or "")}</h1>'
            f'<span class="detail">{escape(detail)}</span></div>{tag}{save}</header>{tools}'
            f'<p class="notice">{_icon("info")}{i18n.t(lang, hint)}</p>'
            f'<ol class="tracks" id="order"{" data-editable" if editable else ""}>{"".join(rows)}</ol>')


def _my(my, lang):
    """The manager's page: the list of the user's playlists or one of them. Both come from Beatport, so the page
    holds a place the JS fills (my_list, my_tracks) once it has read them; it asks for consent first."""
    head = ("" if my != "list" else
            f'<header class="head"><div class="title"><h1>{i18n.t(lang, "my_playlists")}</h1>'
            f'<span class="detail">{i18n.t(lang, "my_detail")}</span></div></header>')
    return (f'{head}<div id="my" data-my="{escape(str(my))}"><p class="notice">'
            f'<button class="create" data-action="my-load">{_icon("sync")}{i18n.t(lang, "my_load")}</button></p></div>'
            '<audio id="player" preload="none"></audio>')


def render_page(selection, crate, selections, state, token, today, marks=None, lang="en", playlist=None,
                profile=None, my=None, drafts=(), draft=None):
    marks = marks or {"starred": [], "playlists": []}
    off = " disabled" if state.get("running") or state.get("login_pending") else ""
    links = "".join(
        f'<div class="sel-row"><a class="sel{" on" if s == selection else ""}" href="/crate/{escape(s)}">'
        f'{i18n.short_title(s, lang)} <small>{n}</small></a>'
        f'{_delete_button(s, lang, off, "sel-del", "delete_named")}</div>'
        for s, n in selections)
    help_btn = (f'<button class="brand-help" data-help-open aria-label="{i18n.t(lang, "help_open")}" '
                f'title="{i18n.t(lang, "help_open")}">{_icon("help")}</button>')
    mine = (f'<nav class="sels mine"><a class="sel{" on" if my is not None else ""}" href="/playlists">'
            f'<span>{_icon("queue_music")}{i18n.t(lang, "my_playlists")}</span></a></nav>')
    side = (f'<aside class="side"><div class="brand">{BRAND_MARK}<span>beat50</span>{help_btn}</div>{mine}'
            f'{_drafts(drafts, lang, draft)}'
            f'<h2 class="side-h">{i18n.t(lang, "selections")}</h2><nav class="sels">{links}</nav>'
            f'{_playlists(marks, lang, selection, playlist)}{_status(state, lang)}</aside>')
    marker = player = pl_dialog = ""
    if draft is not None:
        page_title = f"beat50 · {draft['name']}"
        inner = _draft(draft, lang)
        player = _player()
    elif my is not None:
        page_title = f'beat50 · {i18n.t(lang, "my_playlists")}'
        inner = _my(my, lang)
        player = _player()
        pl_dialog = _draft_dialog(drafts, lang)
    elif playlist is not None:
        page_title = f"beat50 · {playlist['name']}"
        if playlist.get("gone"):
            inner = _gone(selection, playlist, lang)
        else:
            refresh = bool(state.get("consent"))
            marker = ' data-refresh="1"' if refresh else ""
            inner = _editor(selection, crate, playlist, set(marks["starred"]), lang, refresh)
            player = _player()
    elif crate is None:
        page_title = "beat50"
        inner = _toolbar("beat50", i18n.t(lang, "tagline"), state, today, lang) + _empty(lang)
    else:
        page_title = f"beat50 · {i18n.title(selection, lang)}"
        w = crate.get("window") or {}
        detail = i18n.t(lang, "tracks", n=len(crate["tracks"]))
        if i18n.CODE.match(selection):
            detail = f'{escape(selection)} · {detail}'
        if w.get("from") and w.get("to"):
            detail += " · " + i18n.t(lang, "period", start=i18n.day(w["from"], lang), end=i18n.day(w["to"], lang))
        if crate.get("candidates_seen"):
            detail += " · " + i18n.t(lang, "candidates", n=crate["candidates_seen"])
        if crate.get("genre_prefs"):
            detail += " · " + _prefs_detail(crate["genre_prefs"], lang)
        notice = (f'<p class="notice">{_icon("info")}{i18n.t(lang, "short", n=len(crate["tracks"]))}</p>'
                  if crate.get("short") else "")
        ids = {t["id"] for t in crate["tracks"]}
        starred = set(marks["starred"]) & ids
        in_playlists = {}
        for p in marks["playlists"]:
            for tid in p["track_ids"]:
                in_playlists.setdefault(tid, []).append(p["name"])
        suggested = escape(selection) if i18n.CODE.match(selection) else selection.replace("-", "")
        count = f'<span class="count"><span id="n-star">{len(starred)}</span>{_icon("star")}</span>'
        create = (f'<button class="create" data-action="playlist" data-suggested="{suggested} "'
                  f'{"" if starred else " disabled"}>{_icon("playlist_add")}'
                  f'{i18n.t(lang, "create_playlist", count=count)}</button>')
        to_draft = (f'<button class="create" data-draft-stars{"" if starred else " disabled"}>{_icon("star")}'
                    f'{i18n.t(lang, "stars_to_draft")}</button>')
        rows = "".join(_row(i, t, lang, t["id"] in starred, in_playlists.get(t["id"], ()),
                            end=_to_draft(t["id"], lang)) for i, t in enumerate(crate["tracks"], 1))
        inner = (_toolbar(i18n.title(selection, lang), detail, state, today, lang, selection)
                 + f'<div class="filters">{_genres(crate, lang)}{to_draft}{create}</div>{notice}'
                 f'<ol class="tracks">{rows}</ol>'
                 '<audio id="player" preload="none"></audio>')
        player = _player()
        pl_dialog = _playlist_dialog(lang) + _draft_dialog(drafts, lang)
    main = f'<main class="list"{marker}>{inner}</main>{player}'
    # While a selection is made the whole window waits: the app underneath is inert and the card sits on top.
    inert = " inert" if state.get("running") else ""
    texts = json.dumps(i18n.js_texts(lang), ensure_ascii=False).replace("</", "<\\/")
    return (f'<!doctype html><html lang="{lang}"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width, initial-scale=1">'
            f'<meta name="bc-token" content="{escape(token)}"><title>{escape(page_title)}</title>'
            '<link rel="stylesheet" href="/static/app.css"></head>'
            f'<body data-selection="{escape(selection or "")}" data-running="{"1" if state.get("running") else "0"}"'
            f' data-consent="{"1" if state.get("consent") else "0"}" data-login="{"1" if state.get("login_pending") else "0"}"'
            f' data-help="{"0" if state.get("help_seen") else "1"}">'
            f'{_sprite()}<div class="app"{inert}>{side}{main}</div>{_progress(state, lang)}{_action_loading()}{_toast()}'
            f'{_help(lang)}{_consent(lang)}{_genres_dialog(profile or {}, state, lang)}{pl_dialog}'
            f'<script id="texts" type="application/json">{texts}</script>'
            '<script src="/static/app.js"></script></body></html>')
