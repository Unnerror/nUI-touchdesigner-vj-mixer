# slot_data_manager.py

import os

def _get_nui():
    return parent(3)

def _get_launcher():
    nui = _get_nui()
    return nui.op('UI/body/section_L/launchpad/clip_launcher')

def _get_clipboard():
    return _get_launcher().op('clipboard')

def _get_all_slots(launcher):
    slots = []
    if not launcher:
        return slots
    for row_comp in launcher.children:
        if not row_comp.name.startswith('row'):
            continue
        for btn in row_comp.children:
            if btn.name.startswith('button_col'):
                slots.append(btn)
    return slots

def _filename_from_path(file_path: str):
    if not file_path:
        return ''
    base = os.path.basename(file_path)
    name, _ext = os.path.splitext(base)
    return name

# === SLOT PATH ===

def get_slot_path(slot):
    if not slot:
        return ''
    table_dat = slot.op('table1')
    if not table_dat or table_dat.numRows < 1:
        return ''
    return table_dat[0, 1].val

def set_slot_path(slot, path):
    if not slot:
        return
    table_dat = slot.op('table1')
    if not table_dat:
        return
    table_dat[0, 1] = path

# === SLOT MODE ===

def get_slot_mode(slot):
    if not slot:
        return 'stop'
    table_dat = slot.op('table1')
    if not table_dat or table_dat.numRows < 2:
        return 'stop'
    return table_dat[1, 1].val or 'stop'

def set_slot_mode(slot, mode):
    if not slot:
        return
    table_dat = slot.op('table1')
    if not table_dat:
        return
    if table_dat.numRows < 2:
        table_dat.appendRow(['mode', mode])
    else:
        table_dat[1, 0] = 'mode'
        table_dat[1, 1] = mode

def toggle_slot_mode(slot):
    current = get_slot_mode(slot)
    new_mode = 'bypass' if current == 'stop' else 'stop'
    set_slot_mode(slot, new_mode)
    verify = get_slot_mode(slot)
    print(f'{slot.name}: mode {current} -> {new_mode} (verified: {verify})')
    _apply_mode_visual(slot, new_mode)
    return new_mode

def _apply_mode_visual(slot, mode):
    text_op = slot.op('text')
    if not text_op:
        return
    path = get_slot_path(slot)
    if mode == 'bypass' and not path:
        text_op.par.text = ''
    elif not path:
        text_op.par.text = '█'
        text_op.par.fontsizex = 10
        text_op.par.horzstretch = 1.6
        text_op.par.fontcolorr = 0.375
        text_op.par.fontcolorg = 0.375
        text_op.par.fontcolorb = 0.375

# === SLOT LABEL ===

def apply_slot_label(slot):
    if not slot:
        return
    path = get_slot_path(slot)
    text_op = slot.op('text')
    if text_op:
        text_op.par.text = _filename_from_path(path)

# === PREVIEW CLIPBOARD ===

def copy_preview_to_clipboard(slot):
    src_cache = slot.op('cache1')
    clipboard = _get_clipboard()
    if not src_cache or not clipboard:
        return
    cb_movie = clipboard.op('moviefilein1')
    cb_cache = clipboard.op('cache1')
    if not cb_movie or not cb_cache:
        print('copy_preview_to_clipboard: clipboard ops not found')
        return
    import tempfile
    tmp = tempfile.gettempdir() + '/slot_preview_cache.tif'
    src_cache.save(tmp)
    if not os.path.exists(tmp) or os.path.getsize(tmp) < 100:
        print('copy_preview_to_clipboard: save failed')
        return
    cb_cache.lock = False
    cb_movie.par.file = tmp
    cb_movie.par.reloadpulse.pulse()
    # delay activepulse to let moviefilein decode
    run("""
op('{}').par.activepulse.pulse()
op('{}').lock = True
""".format(cb_cache.path, cb_cache.path), delayFrames=3)
    print(f'Preview copied to clipboard from {slot.name}')

def paste_preview_from_clipboard(slot):
    clipboard = _get_clipboard()
    if not clipboard:
        return
    cb_cache = clipboard.op('cache1')
    dst_cache = slot.op('cache1')
    if not all([cb_cache, dst_cache]):
        print('paste_preview_from_clipboard: missing ops')
        return
    import tempfile
    tmp = tempfile.gettempdir() + '/slot_preview_paste.tif'
    cb_cache.save(tmp)
    if not os.path.exists(tmp) or os.path.getsize(tmp) < 100:
        print('paste_preview_from_clipboard: clipboard empty')
        return

    tmp_movie = slot.create(moviefileinTOP, 'tmp_preview')
    tmp_movie.par.file = tmp
    tmp_movie.par.reloadpulse.pulse()

    # Wire tmp_movie into cache1 directly — never touch transform1
    dst_cache.lock = False
    dst_cache.inputConnectors[0].connect(tmp_movie)
    dst_cache.par.activepulse.pulse()

    run("""
dst_cache = op('{}')
tmp_movie = op('{}')
# cache1's upstream (fit2→cache1 wire) will reconnect automatically
# since we're only destroying tmp_movie
if dst_cache: dst_cache.lock = True
if tmp_movie: tmp_movie.destroy()
""".format(dst_cache.path, tmp_movie.path), delayFrames=3)

    print(f'Preview pasted from clipboard to {slot.name}')

# === SLOT COPY/PASTE/CUT ===

def _get_table2_data(slot):
    table2 = slot.op('table2')
    if not table2:
        return []
    return [[table2[r,0].val, table2[r,1].val] for r in range(table2.numRows)]

def _set_table2_data(slot, data):
    table2 = slot.op('table2')
    if not table2:
        return
    table2.clear()
    for row in data:
        table2.appendRow(row)

def copy_selected_slot():
    nui = _get_nui()
    slot = nui.fetch('selected_slot', None)
    if not slot:
        print('copy: no selected slot')
        return

    # save current player state to table2 first
    col = int(slot.name.replace('button_col', ''))
    channel = parent(3).op(f'player/channel_{col+1}')
    if channel:
        logic = channel.op('channel_logic').module
        active = logic.get_active_player(channel)
        movie = logic.get_movie_in_player(channel, active)
        if movie:
            slot.op('slot_logic').module.save_player_settings(slot, movie)

    nui.store('copied_slot_path', get_slot_path(slot))
    nui.store('clipboard_table2', _get_table2_data(slot))
    copy_insert_to_clipboard(slot)
    copy_preview_to_clipboard(slot)
    print(f'Copied from {slot.name}: {get_slot_path(slot)}')

def paste_to_selected_slot():
    nui = _get_nui()
    slot = nui.fetch('selected_slot', None)
    if not slot:
        return
    path = nui.fetch('copied_slot_path', None)
    if not path:
        print('paste: clipboard empty')
        return

    set_slot_path(slot, path)
    reset_slot(slot)
    set_slot_path(slot, path)
    set_slot_mode(slot, 'stop')
    apply_slot_label(slot)

    # restore table2
    t2_data = nui.fetch('clipboard_table2', [])
    if t2_data:
        _set_table2_data(slot, t2_data)

    paste_insert_from_clipboard(slot)
    paste_preview_from_clipboard(slot)

    systems = nui.fetch('systems', None)
    if systems:
        controller = nui.op(systems['controller_path']).module.controller_instance
        controller.handle_drop(slot)
    else:
        slot_logic = slot.op('slot_logic')
        if slot_logic:
            slot_logic.module.play_slot(slot)

    print(f'Pasted into {slot.name}')

def cut_selected_slot():
    nui = _get_nui()
    slot = nui.fetch('selected_slot', None)
    if not slot:
        print('cut: no selected slot')
        return

    # save current player state to table2 first
    col = int(slot.name.replace('button_col', ''))
    channel = parent(3).op(f'player/channel_{col+1}')
    if channel:
        logic = channel.op('channel_logic').module
        active = logic.get_active_player(channel)
        movie = logic.get_movie_in_player(channel, active)
        if movie:
            slot.op('slot_logic').module.save_player_settings(slot, movie)

    path = get_slot_path(slot)
    if not path:
        print('cut: slot is empty')
        return

    nui.store('copied_slot_path', path)
    nui.store('clipboard_table2', _get_table2_data(slot))
    copy_insert_to_clipboard(slot)
    copy_preview_to_clipboard(slot)

    print(f'Cut from {slot.name}: {path}')

    col = int(slot.name.replace('button_col', ''))
    channel = parent(3).op(f'player/channel_{col+1}')
    if channel:
        logic = channel.op('channel_logic').module
        active = logic.get_active_player(channel)
        logic.reset_player(channel, active)

    reset_slot(slot)

    nui_systems = nui.fetch('systems', None)
    if nui_systems:
        controller = nui.op(nui_systems['controller_path']).module.controller_instance
        row = int(slot.parent().par.alignorder.val)
        name = f'button_col{col}_row{row}'
        controller.view.button_off(name)
        controller.model.clear_column(col)
        controller.view.refresh()

def copy_insert_to_clipboard(slot):
    insert = slot.op('insert')
    if not insert:
        return
    children = list(insert.children)
    if children:
        ui.copyOPs(children)
    print(f'Insert contents copied from {slot.name}')

def paste_insert_from_clipboard(slot):
    insert = slot.op('insert')
    if not insert:
        return
    for child in list(insert.children):
        child.destroy()
    ui.pasteOPs(insert)
    print(f'Insert contents pasted into {slot.name}')

# === RESET SLOT DATA ===

def reset_slot(slot):
    if not slot:
        return
    mode = get_slot_mode(slot)
    text_op = slot.op('text')
    cache = slot.op('cache1')
    table2 = slot.op('table2')      # ← add
    if text_op:
        text_op.par.text = ''
    if cache:
        cache.lock = False
        cache.par.replacespulse.pulse()
    if table2:
        table2.clear()              # ← add
    set_slot_path(slot, '')
    set_slot_mode(slot, mode)
    _apply_mode_visual(slot, mode)
    reset_insert(slot)

# === RESET SLOT INSERT ===

def reset_insert(slot):
    if not slot:
        return
    insert = slot.op('insert')
    if not insert:
        print(f'reset_insert: insert not found in {slot.name}')
        return
    for child in list(insert.children):
        child.destroy()
    # recreate default network
    sel = insert.create(selectTOP, 'select_in')
    out = insert.create(outTOP, 'out1')
    out.inputConnectors[0].connect(sel)
    sel.nodeX = -200
    sel.nodeY = 0
    out.nodeX = 200
    out.nodeY = 0
    # recreate slot_status constant
    status = insert.create(constantCHOP, 'slot_status')
    status.par.name0 = 'active'
    status.par.value0 = 0
    status.nodeX = -200
    status.nodeY = -150
    print(f'reset_insert: rebuilt in {slot.name}/insert')

# === SNAPSHOT / RESTORE ===

def snapshot_all_slots():
    nui = _get_nui()
    launcher = _get_launcher()
    snapshot = {}
    for slot in _get_all_slots(launcher):
        snapshot[slot.name] = {
            'path': get_slot_path(slot),
            'mode': get_slot_mode(slot)
        }
    nui.store('all_slots_snapshot', snapshot)
    print(f'Snapshot saved: {len(snapshot)} slots')

def restore_all_slots():
    nui = _get_nui()
    launcher = _get_launcher()
    snapshot = nui.fetch('all_slots_snapshot', None)
    if not snapshot:
        print('restore: no snapshot found')
        return
    restored = 0
    for slot in _get_all_slots(launcher):
        data = snapshot.get(slot.name)
        if not data:
            continue
        path = data.get('path', '')
        mode = data.get('mode', 'stop')
        reset_slot(slot)
        set_slot_path(slot, path)
        set_slot_mode(slot, mode)
        if path:
            apply_slot_label(slot)
            slot_logic = slot.op('slot_logic')
            if slot_logic and hasattr(slot_logic.module, 'play_slot'):
                slot_logic.module.play_slot(slot)
            run(
                "args[0].module.update_preview_from_channel(args[1])",
                slot.op('slot_logic'),
                slot,
                delayFrames=2
            )
        else:
            _apply_mode_visual(slot, mode)
        restored += 1
    print(f'Restored {restored} slots')