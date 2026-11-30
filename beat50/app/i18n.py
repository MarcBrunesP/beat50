"""The app's texts in Spanish and English, and how dates, reasons and errors are written in each.

The language comes from the `beatcrate_lang` cookie (the ES / EN switch) or else from the browser:
Spanish if it prefers Spanish, English otherwise.
"""
import re
from datetime import date, datetime

LANGS = ("en", "es")
COOKIE = "beatcrate_lang"  # named before 3.0 (beatcrate); kept so the choice survives the rename
CODE = re.compile(r"^(\d{4})(\d{2})(\d{2})_(\d{2})(\d{2})\d{2}$")

MONTHS = {
    "en": ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
           "November", "December"],
    "es": ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
           "noviembre", "diciembre"],
}

TEXTS = {
    "en": {
        "session_active": "Beatport session active",
        "session_expired": "Beatport session expired",
        "session_unchecked": "Session not checked",
        "last_ok": "Last selection: {when} ✓",
        "last_failed": "Last selection: {when} ✗",
        "making": "Making a selection… {step}/{of} · {phase}",
        "phase_library": "reading your library",
        "phase_discover": "looking for new releases",
        "phase_rank": "picking the 50",
        "since": "From",
        "until": "To",
        "new_selection": "New selection",
        "check_session": "Check",
        "help_open": "Help",
        "help_title": "How beat50 works",
        "help_prev": "Back",
        "help_next": "Next",
        "help_done": "Got it",
        "help_s1_t": "50 new releases, for your taste",
        "help_s1_b": "beat50 reads your Beatport purchases and playlists and picks 50 new tracks you are likely to want.",
        "help_s2_t": "Permission and sign in",
        "help_s2_b": "The first time, beat50 asks permission to read your Beatport session and opens a window to sign in. Nothing is shared.",
        "help_s3_t": "Make a selection",
        "help_s3_b": "Choose a period and click New selection. A card shows how it goes, step by step; in about a minute you get 50 tracks, each with the reason it was picked.",
        "help_s4_t": "How it picks",
        "help_s4_b": "Your taste comes from all your purchases and playlists, with no date limit: the newer, the more "
                     "they count (half every {months} months), and purchases more than playlists. Then it scores the "
                     "releases of the chosen period (the last {days} days by default, up to a year) by label, artist, "
                     "genre, BPM and key, and skips what you already have or were already shown. With Genres you "
                     "give each genre more or less room, or keep only one.",
        "genres_open": "Genres",
        "genres_title": "Genres of the next selection",
        "genres_hint": "Give each genre more or less room. The share is an estimate of the 50 slots; “Only” leaves "
                       "the others out, and the selection may then be shorter.",
        "genres_none": "Your genres appear here after your first selection.",
        "genre_level_0": "Off",
        "genre_only": "Only",
        "genres_reset": "Reset",
        "genres_done": "Done",
        "only_genre": "only {name}",
        "genre_off": "{name} off",
        "help_s5_t": "Listen and star",
        "help_s5_b": "Play the previews (▶) and star (★) the ones you like. Filter by genre to focus.",
        "help_s6_t": "Create a private playlist",
        "help_s6_b": "Turn your starred tracks into an always-private Beatport playlist, or add them to one of your private playlists without repeating any, and edit it whenever you want.",
        "help_s7_t": "Tidy up your selections",
        "help_s7_b": "Delete a selection you no longer need with its bin, in the sidebar or next to its title. It goes to the Trash, its playlists stay on Beatport and its tracks may come back in new selections.",
        "login": "Sign in",
        "login_hint": "Sign in to Beatport in the window that opened. It closes by itself once you are in.",
        "playlists_here": "Playlists from this selection",
        "empty": "Click “New selection”: beat50 reads your Beatport purchases and playlists and picks 50 new "
                 "releases of the period, each with its reason.",
        "empty_title": "No selections yet",
        "step_consent": "Allow reading your session",
        "step_login": "Sign in to Beatport",
        "step_wait": "About a minute and it is ready",
        "tagline": "Beatport new releases picked for your taste",
        "selections": "beat50 lists",
        "delete_selection": "Delete selection",
        "delete_named": "Delete the selection of {name}",
        "created": "Selection created successfully · {n} tracks",
        "js_delete": "Delete the selection of {name}?\n\nIt goes to the Trash with its stars and the record of its "
                     "playlists. The playlists stay on Beatport, and its tracks may show up again in new selections.",
        "picked_for": "Picked for {reasons}",
        "private_tag": "Private on Beatport",
        "tracks": "{n} tracks",
        "period": "releases from {start} to {end}",
        "candidates": "{n} candidates",
        "short": "Only {n} new releases match your profile in this period.",
        "create_playlist": "Create Beatport playlist {count}",
        "all": "All",
        "listen": "Listen",
        "pause": "Pause",
        "star": "Star",
        "in_playlists": "in {names}",
        "reason_label": "label {v}",
        "reason_artist": "artist {v}",
        "reason_genre": "genre {v}",
        "reason_bpm": "{v} BPM",
        "reason_key": "{v}",
        "js_closed": "beat50 has closed. Open it again from Applications.",
        "js_error": "Error {status}",
        "playlist_created": "“{name}” created on Beatport (private) with {n} tracks.",
        "playlist_partial": " Beatport only accepted {n} of {total}.",
        "playlist_added": "{n} tracks added to “{name}” on Beatport.",
        "playlist_already": " {n} were already in it and were not added again.",
        "playlist_all_already": "All {n} tracks were already in “{name}”: nothing was added.",
        "pl_dialog_title": "Starred tracks to Beatport",
        "pl_mode_new": "New playlist",
        "pl_mode_into": "Add to one of mine",
        "pl_new_hint": "It is created private on Beatport.",
        "pl_into_hint": "Tracks already in it are not added again. Public playlists cannot be chosen.",
        "pl_ok_new": "Create",
        "pl_ok_into": "Add",
        "pl_listing": "Reading your playlists on Beatport…",
        "pl_none": "You have no playlists on Beatport.",
        "pl_public": "Public",
        "pl_search": "Search by name",
        "pl_no_match": "No playlist matches “{q}”.",
        "adding": "Adding the tracks on Beatport…",
        "edit_hint_external": "beat50 did not create this playlist: it only adds tracks to it. Mark what to add, then save.",
        "error_list_failed": "Beatport did not answer properly while listing your playlists: {detail}",
        "error_not_owner": "“{name}” is not one of your playlists: beat50 does not add to it.",
        "error_playlist_public": "“{name}” is public: beat50 only adds tracks to private playlists.",
        "error_add_only": "beat50 did not create that playlist: it only adds tracks to it.",
        "warn_add_failed": " The tracks could not be added: {detail}",
        "warn_count_unknown": " Could not check how many tracks were added; check it on beatport.com.",
        "playlist_saved": "“{name}” saved on Beatport: {n} tracks.",
        "warn_rename_failed": " The name could not be changed: {detail}",
        "warn_remove_failed": " Some tracks could not be removed: {detail}",
        "error_playlist_gone": "That playlist no longer exists on Beatport.",
        "drafts": "Draft lists",
        "drafts_none": "None yet. Use the “Add to a draft” button on any track.",
        "add_to_draft": "Add to a draft",
        "stars_to_draft": "To a draft",
        "draft_dialog_title": "Add to a draft",
        "draft_new": "Or to a new draft, called",
        "draft_hint": "A draft stays on this Mac until you upload it to Beatport.",
        "draft_ok": "Add",
        "draft_added": "{n} tracks added to the draft “{name}”.",
        "draft_all_already": "The {n} tracks were already in the draft “{name}”: nothing was added.",
        "draft_name": "Draft name",
        "draft_local_tag": "Only on this Mac",
        "draft_uploaded_tag": "Uploaded",
        "draft_remove": "Remove from the draft",
        "delete_draft": "Delete the draft",
        "js_delete_draft": "Delete the draft “{name}”?\n\nIt goes to the Trash. If it was uploaded, the playlist stays "
                           "on Beatport.",
        "upload_draft": "Upload to Beatport",
        "js_upload_draft": "Upload “{name}” to Beatport?\n\nA new private playlist is created with its {n} tracks in "
                           "this order. After that the draft no longer changes.",
        "draft_open_playlist": "Open in Beatport lists",
        "draft_page_hint": "Drag the tracks (or press ↑ ↓ on their handle), sort them or remove them: every change is "
                           "saved on this Mac. “Upload to Beatport” creates a new private playlist in this order.",
        "draft_uploaded_note": "Uploaded to Beatport on {when} as “{name}” (private) with {n} tracks. “Edit again” "
                               "opens it here as it is on Beatport now.",
        "draft_edit_again": "Edit again",
        "draft_pick_linked": "Updates the playlist on Beatport",
        "draft_search": "Search drafts",
        "draft_no_match": "No draft matches “{q}”.",
        "edit_as_draft": "Edit as draft",
        "draft_linked_tag": "Changes on this Mac",
        "draft_reload": "Reload from Beatport",
        "update_draft": "Update on Beatport",
        "draft_linked_hint": "Add tracks from any selection or playlist with “Add to a draft”; drag, sort, remove or "
                             "rename: it is saved on this Mac. “Update on Beatport” changes this same playlist. Tracks "
                             "Beatport withdrew stay, at the end.",
        "js_update_draft": "Update “{name}” on Beatport?\n\nThe same playlist is left with this name and these {n} "
                           "tracks, in this order.",
        "js_reload_draft": "Reload “{name}” from Beatport?\n\nThe changes made in this draft are lost.",
        "playlist_updated": "“{name}” updated on Beatport: {n} tracks.",
        "draft_still_linked": " The draft stays open: check it and update again.",
        "warn_order_failed": " The order could not be saved: {detail}",
        "error_not_owner_edit": "“{name}” is not one of your playlists: beat50 does not change it.",
        "error_public_edit": "“{name}” is public: beat50 only changes private playlists.",
        "error_draft_changed": "“{name}” changed on Beatport since you opened it as a draft. Use “Reload from "
                               "Beatport” and redo the changes.",
        "error_draft_playlist_gone": "That playlist no longer exists on Beatport. The draft is now only on this Mac: "
                                     "uploading it creates a new playlist.",
        "error_draft_uploaded": "“{name}” was already uploaded to Beatport: it no longer changes.",
        "error_draft_empty": "The draft has no tracks yet.",
        "error_not_loaded": "Open that playlist again before adding its tracks to a draft.",
        "my_playlists": "Beatport lists",
        "my_detail": "Your playlists on Beatport. Open one to listen to it and put its tracks in order.",
        "my_load": "Load from Beatport",
        "my_loading": "Reading your playlists from Beatport…",
        "my_none": "You have no playlists of your own on Beatport yet.",
        "minutes": "{n} min",
        "bpm_range": "{low}–{high} BPM",
        "public_tag": "Public on Beatport",
        "back_my": "Back to Beatport lists",
        "sort_bpm": "Sort by BPM",
        "sort_key": "Sort by key",
        "order_reset": "Undo changes",
        "save_order": "Save order",
        "move_track": "Move (drag it, or ↑ ↓)",
        "withdrawn": "Track no longer available on Beatport",
        "order_hint": "Drag the tracks (or press ↑ ↓ on their handle) or sort them by BPM or key, then save. "
                      "Nothing changes on Beatport until you save.",
        "order_public": "This playlist is public: beat50 does not change it. You can listen to it.",
        "order_not_owner": "This playlist is not yours: beat50 does not change it. You can listen to it.",
        "order_saved": "Order of “{name}” saved on Beatport.",
        "warn_order_unknown": " Could not check the new order; check it on beatport.com.",
        "error_not_owner_order": "“{name}” is not one of your playlists: beat50 does not reorder it.",
        "error_public_order": "“{name}” is public: beat50 only reorders private playlists.",
        "error_playlist_changed": "“{name}” changed on Beatport since you opened it. Open it again and redo the order.",
        "error_order_failed": "Beatport did not save the order of “{name}”: {detail}",
        "error_no_changes": "There is nothing to save.",
        "error_not_gone": "That playlist still exists on Beatport.",
        "forget_playlist": "Remove from this list",
        "gone_tag": "deleted on Beatport",
        "outside_note": "Added on beatport.com; not in this selection",
        "syncing": "Reading playlist from Beatport…",
        "creating": "Creating the playlist on Beatport…",
        "saving": "Saving the changes on Beatport…",
        "checking": "Checking the Beatport session…",
        "error_edit_failed": "Beatport did not answer properly while reading the playlist: {detail}",
        "back": "Back to the selection",
        "playlist_name": "Playlist name",
        "save_changes": "Save changes",
        "in_playlist": "In the playlist ({n})",
        "add_from_selection": "Add from the selection",
        "remove_track": "Remove from the playlist",
        "add_track": "Add to the playlist",
        "edit_hint": "Mark what to remove or add, then save. Nothing changes on Beatport until you save.",
        "error_busy": "beat50 is already busy. Try again in a moment.",
        "error_session_expired": "Your Beatport session has expired: click “Sign in”.",
        "error_name_required": "The playlist needs a name.",
        "error_name_too_long": "The name cannot be longer than {max} characters.",
        "error_no_starred": "No visible tracks are starred.",
        "error_create_unsure": "Beatport did not answer properly while creating “{name}”; it may have been created. "
                               "Check beatport.com before trying again.",
        "error_create_rejected": "Beatport refused to create “{name}”: {detail}",
        "error_created_public": "Beatport created “{name}” as public. Nothing was added to it: make it private or "
                                "delete it on beatport.com.",
        "error_period_format": "Dates must be YYYY-MM-DD.",
        "error_period_future": "“To” cannot be later than today.",
        "error_period_order": "“From” cannot be later than “To”.",
        "error_period_too_long": "The period cannot be longer than a year.",
        "error_not_in_selection": "That track is not in this selection.",
        "error_bad_request": "Invalid request.",
        "error_login_already": "A sign-in is already in progress.",
        "error_not_found": "Not found.",
        "error_consent_required": "beat50 needs your permission to read your Beatport session.",
        "error_interrupted": "beat50 closed before it finished.",
        "error_trash_failed": "It could not be moved to the Trash: {detail}",
        "consent_title": "Before reading your Beatport session",
        "consent_window": "beat50 opens Beatport in a window of its own, hidden except when you sign in, "
                          "and closes it when done.",
        "consent_reads": "It only reads your Beatport session (the access token), to read your purchases and "
                         "playlists, create private playlists and change your private ones: add or remove tracks, "
                         "put them in another order or rename them.",
        "consent_never": "It never buys, never deletes a playlist, never changes public ones or anyone else's, "
                         "never makes one public, and sends nothing anywhere except to Beatport.",
        "consent_where": "Your session stays on this Mac, in beat50's own data: it is not shared with Safari "
                         "or your other browsers.",
        "consent_ok": "Accept and continue",
        "consent_cancel": "Cancel",
        "consent_revoke": "Withdraw permission",
        "quit_busy": "beat50 is making a selection. If you quit now, it stops. Quit anyway?",
        "quit": "Quit",
    },
    "es": {
        "session_active": "Sesión de Beatport activa",
        "session_expired": "Sesión de Beatport caducada",
        "session_unchecked": "Sesión sin comprobar",
        "last_ok": "Última selección: {when} ✓",
        "last_failed": "Última selección: {when} ✗",
        "making": "Haciendo la selección… {step}/{of} · {phase}",
        "phase_library": "leyendo tu librería",
        "phase_discover": "buscando novedades",
        "phase_rank": "eligiendo los 50",
        "since": "Desde",
        "until": "Hasta",
        "new_selection": "Nueva selección",
        "check_session": "Comprobar",
        "help_open": "Ayuda",
        "help_title": "Cómo funciona beat50",
        "help_prev": "Atrás",
        "help_next": "Siguiente",
        "help_done": "Entendido",
        "help_s1_t": "50 novedades, a tu gusto",
        "help_s1_b": "beat50 lee tus compras y playlists de Beatport y elige 50 novedades que probablemente te interesen.",
        "help_s2_t": "Permiso e inicio de sesión",
        "help_s2_b": "La primera vez, beat50 te pide permiso para leer tu sesión de Beatport y abre una ventana para iniciar sesión. No se comparte nada.",
        "help_s3_t": "Haz una selección",
        "help_s3_b": "Elige un periodo y pulsa Nueva selección. Una tarjeta te muestra el avance paso a paso; en aproximadamente un minuto tienes 50 temas, cada uno con su motivo.",
        "help_s4_t": "Cómo elige",
        "help_s4_b": "Tu gusto sale de todas tus compras y playlists, sin límite de fechas: cuanto más recientes, más "
                     "cuentan (la mitad cada {months} meses), y las compras más que las playlists. Luego puntúa las "
                     "novedades del periodo elegido (por defecto los últimos {days} días, hasta un año) por sello, "
                     "artista, género, BPM y tonalidad, y descarta lo que ya tienes o ya te salió. En Géneros le "
                     "das más o menos sitio a cada género, o te quedas solo con uno.",
        "genres_open": "Géneros",
        "genres_title": "Géneros de la próxima selección",
        "genres_hint": "Dale más o menos sitio a cada género. El reparto es una estimación de los 50 huecos; «Solo» "
                       "deja fuera a los demás, y la selección puede salir más corta.",
        "genres_none": "Tus géneros aparecerán aquí tras tu primera selección.",
        "genre_level_0": "Apagado",
        "genre_only": "Solo",
        "genres_reset": "Restablecer",
        "genres_done": "Listo",
        "only_genre": "solo {name}",
        "genre_off": "{name} apagado",
        "help_s5_t": "Escucha y marca",
        "help_s5_b": "Escucha las previews (▶) y marca (★) las que te gusten. Filtra por género para centrarte.",
        "help_s6_t": "Crea una playlist privada",
        "help_s6_b": "Convierte tus favoritos en una playlist de Beatport siempre privada, o añádelos a una de tus playlists privadas sin repetir ninguno, y edítala cuando quieras.",
        "help_s7_t": "Ordena tus selecciones",
        "help_s7_b": "Elimina una selección que ya no necesites con su papelera, en la barra lateral o junto a su título. Va a la Papelera, sus playlists siguen en Beatport y sus temas podrán volver a salir en nuevas selecciones.",
        "login": "Iniciar sesión",
        "login_hint": "Inicia sesión en Beatport en la ventana que se ha abierto. Se cierra sola cuando entras.",
        "playlists_here": "Playlists de esta selección",
        "empty": "Pulsa «Nueva selección»: beat50 lee tus compras y playlists de Beatport y elige 50 novedades "
                 "del periodo, cada una con su motivo.",
        "empty_title": "Aún no hay ninguna selección",
        "step_consent": "Permiso para leer la sesión",
        "step_login": "Iniciar sesión en Beatport",
        "step_wait": "Un minuto y lista",
        "tagline": "Novedades de Beatport elegidas para tu gusto",
        "selections": "beat50 lists",
        "delete_selection": "Eliminar selección",
        "delete_named": "Eliminar la selección del {name}",
        "created": "Selección creada con éxito · {n} temas",
        "js_delete": "¿Eliminar la selección del {name}?\n\nVa a la Papelera con sus estrellas y el registro de sus "
                     "playlists. Las playlists siguen en Beatport y sus tracks podrán volver a salir en nuevas selecciones.",
        "picked_for": "Elegido por {reasons}",
        "private_tag": "Privada en Beatport",
        "tracks": "{n} tracks",
        "period": "novedades del {start} al {end}",
        "candidates": "{n} candidatos",
        "short": "En este periodo solo hay {n} novedades que encajen con tu perfil.",
        "create_playlist": "Crear playlist en Beatport {count}",
        "all": "Todos",
        "listen": "Escuchar",
        "pause": "Pausar",
        "star": "Marcar",
        "in_playlists": "en {names}",
        "reason_label": "sello {v}",
        "reason_artist": "artista {v}",
        "reason_genre": "género {v}",
        "reason_bpm": "{v} BPM",
        "reason_key": "{v}",
        "js_closed": "beat50 se ha cerrado. Vuelve a abrirla desde Aplicaciones.",
        "js_error": "Error {status}",
        "playlist_created": "«{name}» creada en Beatport (privada) con {n} tracks.",
        "playlist_partial": " Beatport solo aceptó {n} de {total}.",
        "playlist_added": "{n} tracks añadidos a «{name}» en Beatport.",
        "playlist_already": " {n} ya estaban y no se han vuelto a añadir.",
        "playlist_all_already": "Los {n} tracks ya estaban en «{name}»: no se ha añadido nada.",
        "pl_dialog_title": "Favoritos a Beatport",
        "pl_mode_new": "Playlist nueva",
        "pl_mode_into": "Añadir a una mía",
        "pl_new_hint": "Se crea privada en Beatport.",
        "pl_into_hint": "Los tracks que ya estén no se vuelven a añadir. Las playlists públicas no se pueden elegir.",
        "pl_ok_new": "Crear",
        "pl_ok_into": "Añadir",
        "pl_listing": "Leyendo tus playlists en Beatport…",
        "pl_none": "No tienes playlists en Beatport.",
        "pl_public": "Pública",
        "pl_search": "Buscar por nombre",
        "pl_no_match": "Ninguna playlist coincide con «{q}».",
        "adding": "Añadiendo los tracks en Beatport…",
        "edit_hint_external": "Esta playlist no la creó beat50: solo le añade tracks. Marca lo que quieras añadir y guarda.",
        "error_list_failed": "Beatport no respondió bien al listar tus playlists: {detail}",
        "error_not_owner": "«{name}» no es una playlist tuya: beat50 no añade nada en ella.",
        "error_playlist_public": "«{name}» es pública: beat50 solo añade tracks a playlists privadas.",
        "error_add_only": "Esa playlist no la creó beat50: solo le añade tracks.",
        "warn_add_failed": " No se pudieron añadir los tracks: {detail}",
        "warn_count_unknown": " No se pudo comprobar cuántos tracks entraron; revísalo en beatport.com.",
        "playlist_saved": "«{name}» guardada en Beatport: {n} tracks.",
        "warn_rename_failed": " No se pudo cambiar el nombre: {detail}",
        "warn_remove_failed": " No se pudieron quitar algunos tracks: {detail}",
        "error_playlist_gone": "Esa playlist ya no existe en Beatport.",
        "drafts": "Draft lists",
        "drafts_none": "Aún no hay ninguno. Usa el botón «Añadir a un borrador» de cualquier track.",
        "add_to_draft": "Añadir a un borrador",
        "stars_to_draft": "A un borrador",
        "draft_dialog_title": "Añadir a un borrador",
        "draft_new": "O a un borrador nuevo, llamado",
        "draft_hint": "Un borrador se queda en este Mac hasta que lo subes a Beatport.",
        "draft_ok": "Añadir",
        "draft_added": "{n} tracks añadidos al borrador «{name}».",
        "draft_all_already": "Los {n} tracks ya estaban en el borrador «{name}»: no se ha añadido nada.",
        "draft_name": "Nombre del borrador",
        "draft_local_tag": "Solo en este Mac",
        "draft_uploaded_tag": "Subido",
        "draft_remove": "Quitar del borrador",
        "delete_draft": "Eliminar el borrador",
        "js_delete_draft": "¿Eliminar el borrador «{name}»?\n\nVa a la Papelera. Si se subió, la playlist sigue en "
                           "Beatport.",
        "upload_draft": "Subir a Beatport",
        "js_upload_draft": "¿Subir «{name}» a Beatport?\n\nSe crea una playlist privada nueva con sus {n} tracks en "
                           "este orden. Después el borrador ya no cambia.",
        "draft_open_playlist": "Abrir en Beatport lists",
        "draft_page_hint": "Arrastra los tracks (o pulsa ↑ ↓ en su asa), ordénalos o quítalos: cada cambio se guarda "
                           "en este Mac. «Subir a Beatport» crea una playlist privada nueva con este orden.",
        "draft_uploaded_note": "Subido a Beatport el {when} como «{name}» (privada) con {n} tracks. «Volver a "
                               "editar» lo abre aquí tal como está ahora en Beatport.",
        "draft_edit_again": "Volver a editar",
        "draft_pick_linked": "Actualiza la playlist en Beatport",
        "draft_search": "Buscar borrador",
        "draft_no_match": "Ningún borrador coincide con «{q}».",
        "edit_as_draft": "Editar como borrador",
        "draft_linked_tag": "Cambios en este Mac",
        "draft_reload": "Recargar desde Beatport",
        "update_draft": "Actualizar en Beatport",
        "draft_linked_hint": "Añade tracks de cualquier selección o playlist con «Añadir a un borrador»; arrastra, "
                             "ordena, quita o renombra: se guarda en este Mac. «Actualizar en Beatport» cambia esta "
                             "misma playlist. Los tracks que Beatport retiró se quedan, al final.",
        "js_update_draft": "¿Actualizar «{name}» en Beatport?\n\nLa misma playlist queda con este nombre y estos {n} "
                           "tracks, en este orden.",
        "js_reload_draft": "¿Recargar «{name}» desde Beatport?\n\nSe pierden los cambios hechos en este borrador.",
        "playlist_updated": "«{name}» actualizada en Beatport: {n} tracks.",
        "draft_still_linked": " El borrador sigue abierto: revísalo y actualiza de nuevo.",
        "warn_order_failed": " No se pudo guardar el orden: {detail}",
        "error_not_owner_edit": "«{name}» no es una playlist tuya: beat50 no la cambia.",
        "error_public_edit": "«{name}» es pública: beat50 solo cambia playlists privadas.",
        "error_draft_changed": "«{name}» ha cambiado en Beatport desde que la abriste como borrador. Usa «Recargar "
                               "desde Beatport» y rehaz los cambios.",
        "error_draft_playlist_gone": "Esa playlist ya no existe en Beatport. El borrador queda solo en este Mac: al "
                                     "subirlo se crea una playlist nueva.",
        "error_draft_uploaded": "«{name}» ya se subió a Beatport: ya no cambia.",
        "error_draft_empty": "El borrador aún no tiene tracks.",
        "error_not_loaded": "Abre de nuevo esa playlist antes de añadir sus tracks a un borrador.",
        "my_playlists": "Beatport lists",
        "my_detail": "Tus playlists de Beatport. Abre una para escucharla y ordenar sus tracks.",
        "my_load": "Cargar desde Beatport",
        "my_loading": "Leyendo tus playlists en Beatport…",
        "my_none": "Aún no tienes playlists propias en Beatport.",
        "minutes": "{n} min",
        "bpm_range": "{low}–{high} BPM",
        "public_tag": "Pública en Beatport",
        "back_my": "Volver a Beatport lists",
        "sort_bpm": "Ordenar por BPM",
        "sort_key": "Ordenar por tonalidad",
        "order_reset": "Deshacer cambios",
        "save_order": "Guardar orden",
        "move_track": "Mover (arrástralo, o ↑ ↓)",
        "withdrawn": "Track que ya no está disponible en Beatport",
        "order_hint": "Arrastra los tracks (o pulsa ↑ ↓ en su asa) u ordénalos por BPM o tonalidad, y guarda. "
                      "Nada cambia en Beatport hasta que guardes.",
        "order_public": "Esta playlist es pública: beat50 no la cambia. Puedes escucharla.",
        "order_not_owner": "Esta playlist no es tuya: beat50 no la cambia. Puedes escucharla.",
        "order_saved": "Orden de «{name}» guardado en Beatport.",
        "warn_order_unknown": " No se pudo comprobar el nuevo orden; revísalo en beatport.com.",
        "error_not_owner_order": "«{name}» no es una playlist tuya: beat50 no la reordena.",
        "error_public_order": "«{name}» es pública: beat50 solo reordena playlists privadas.",
        "error_playlist_changed": "«{name}» ha cambiado en Beatport desde que la abriste. Ábrela de nuevo y rehaz el orden.",
        "error_order_failed": "Beatport no guardó el orden de «{name}»: {detail}",
        "error_no_changes": "No hay cambios que guardar.",
        "error_not_gone": "Esa playlist todavía existe en Beatport.",
        "forget_playlist": "Quitar de la lista",
        "gone_tag": "borrada en Beatport",
        "outside_note": "Añadido en beatport.com; no está en esta selección",
        "syncing": "Leyendo la playlist en Beatport…",
        "creating": "Creando la playlist en Beatport…",
        "saving": "Guardando los cambios en Beatport…",
        "checking": "Comprobando la sesión de Beatport…",
        "error_edit_failed": "Beatport no respondió bien al leer la playlist: {detail}",
        "back": "Volver a la selección",
        "playlist_name": "Nombre de la playlist",
        "save_changes": "Guardar cambios",
        "in_playlist": "En la playlist ({n})",
        "add_from_selection": "Añadir de la selección",
        "remove_track": "Quitar de la playlist",
        "add_track": "Añadir a la playlist",
        "edit_hint": "Marca lo que quieras quitar o añadir y guarda. Nada cambia en Beatport hasta que guardes.",
        "error_busy": "beat50 ya está trabajando. Prueba de nuevo en un momento.",
        "error_session_expired": "Tu sesión de Beatport ha caducado: pulsa «Iniciar sesión».",
        "error_name_required": "La playlist necesita un nombre.",
        "error_name_too_long": "El nombre no puede pasar de {max} caracteres.",
        "error_no_starred": "No hay tracks marcados con ★ a la vista.",
        "error_create_unsure": "Beatport no respondió bien al crear «{name}»; puede que se haya creado. "
                               "Revisa beatport.com antes de reintentar.",
        "error_create_rejected": "Beatport rechazó crear «{name}»: {detail}",
        "error_created_public": "Beatport creó «{name}» como pública. No se le ha añadido nada: hazla privada o "
                                "bórrala en beatport.com.",
        "error_period_format": "Las fechas deben ser AAAA-MM-DD.",
        "error_period_future": "«Hasta» no puede ser posterior a hoy.",
        "error_period_order": "«Desde» no puede ser posterior a «Hasta».",
        "error_period_too_long": "El periodo no puede pasar de un año.",
        "error_not_in_selection": "Ese track no está en esta selección.",
        "error_bad_request": "Petición no válida.",
        "error_login_already": "Ya hay un inicio de sesión en curso.",
        "error_not_found": "No existe.",
        "error_consent_required": "Falta tu permiso para leer tu sesión de Beatport.",
        "error_interrupted": "beat50 se cerró antes de terminar.",
        "error_trash_failed": "No se pudo mover a la Papelera: {detail}",
        "consent_title": "Antes de leer tu sesión de Beatport",
        "consent_window": "beat50 abre Beatport en una ventana propia, oculta salvo al iniciar sesión, "
                          "y la cierra al terminar.",
        "consent_reads": "Solo lee tu sesión de Beatport (el token de acceso), para leer tus compras y "
                         "playlists, crear playlists privadas y cambiar tus playlists privadas: añadir o quitar "
                         "tracks, cambiar su orden o renombrarlas.",
        "consent_never": "Nunca compra, nunca borra una playlist, nunca cambia las públicas ni las de otros, nunca "
                         "hace pública ninguna y no envía nada a ningún sitio que no sea Beatport.",
        "consent_where": "Tu sesión se queda en este Mac, en los datos propios de beat50: no se comparte con "
                         "Safari ni con tus otros navegadores.",
        "consent_ok": "Aceptar y continuar",
        "consent_cancel": "Cancelar",
        "consent_revoke": "Retirar permiso",
        "quit_busy": "beat50 está haciendo una selección. Si sales ahora, se detendrá. ¿Salir igualmente?",
        "quit": "Salir",
    },
}

JS_KEYS = ("making", "phase_library", "phase_discover", "phase_rank", "js_closed", "js_error",
           "listen", "pause", "creating", "saving", "checking", "js_delete", "created", "adding", "pl_ok_new",
           "pl_ok_into", "pl_listing", "pl_none", "pl_public", "pl_no_match", "my_loading", "js_delete_draft",
           "js_upload_draft", "js_update_draft", "js_reload_draft", "syncing", "tracks", "draft_no_match")


def pick(cookie_header, accept_language):
    """The language for a request: the switch's cookie, else the browser's preference."""
    for part in (cookie_header or "").split(";"):
        name, _, value = part.strip().partition("=")
        if name == COOKIE and value in LANGS:
            return value
    first = (accept_language or "").split(",")[0].strip().lower()
    return "es" if first.startswith("es") else "en"


def t(lang, key, **params):
    text = TEXTS.get(lang, TEXTS["en"]).get(key) or TEXTS["en"][key]
    return text.format(**params) if params else text


def error(lang, code, params=None, fallback=""):
    """The message for an error code; unknown codes keep their original text."""
    key = f"error_{code}"
    if code and key in TEXTS["en"]:
        return t(lang, key, **{k: v for k, v in (params or {}).items()})
    return fallback or t(lang, "error_bad_request")


def _month(lang, n, short=False):
    name = MONTHS[lang][n - 1]
    return name[:3].capitalize() if short and lang == "en" else name[:3] if short else name


def title(selection, lang):
    """'1 October 2026, 07:45' for a coded selection; 'September 2026' for an old monthly one."""
    m = CODE.match(selection)
    if not m:
        year, month = selection.split("-")
        return f"{MONTHS[lang][int(month) - 1].capitalize()} {year}"
    year, month, day, h, mi = m.groups()
    if lang == "es":
        return f"{int(day)} de {MONTHS['es'][int(month) - 1]} de {year}, {h}:{mi}"
    return f"{int(day)} {MONTHS['en'][int(month) - 1]} {year}, {h}:{mi}"


def short_title(selection, lang):
    m = CODE.match(selection)
    if not m:
        year, month = selection.split("-")
        return f"{_month(lang, int(month), short=True).capitalize()} {year}"
    year, month, day, h, mi = m.groups()
    return f"{int(day)} {_month(lang, int(month), short=True)} · {h}:{mi}"


def day(iso, lang):
    d = date.fromisoformat(iso[:10])
    return f"{d.day} {_month(lang, d.month, short=True)}"


def moment(iso, lang):
    d = datetime.fromisoformat(iso).astimezone()
    return f"{d.day} {_month(lang, d.month, short=True)} {d:%H:%M}"


OLD_REASON_PREFIXES = {"sello ": "label", "artista ": "artist", "genero ": "genre", "género ": "genre"}


def _old_reasons(sentence):
    """Older selections stored a ready-made Spanish sentence such as "sello X · 124 BPM"."""
    found = []
    for part in filter(None, sentence.split(" · ")):
        prefix = next((p for p in OLD_REASON_PREFIXES if part.startswith(p)), None)
        if prefix:
            found.append({"kind": OLD_REASON_PREFIXES[prefix], "value": part[len(prefix):]})
        elif part.endswith(" BPM"):
            found.append({"kind": "bpm", "value": part[:-len(" BPM")]})
        else:
            found.append({"kind": "key", "value": part})
    return found


def reasons(track, lang):
    """Why a track was picked, in the user's language."""
    found = track["reasons"] if "reasons" in track else _old_reasons(track.get("reason") or "")
    return " · ".join(t(lang, f"reason_{r['kind']}", v=r["value"]) for r in found)


def js_texts(lang):
    return {k: t(lang, k) for k in JS_KEYS}
