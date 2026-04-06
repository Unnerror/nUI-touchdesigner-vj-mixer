# slot_logic.py

# === STORE/LOAD PLAYER SETTINGS ===
SKIP_PARS = {'file', 'reload', 'reloadpulse', 'play', 'cuepulse', 
             'prereadpulse', 'cuepoint', 'cuepointunit'}

def save_player_settings(button_comp, movie):
    table2 = button_comp.op('table2')
    if not table2:
        return
    table2.clear()
    for p in movie.pars():
        if p.name in SKIP_PARS:
            continue
        if p.isDefault:
            continue
        table2.appendRow([p.name, p.eval()])
    print(f'{button_comp.name}: saved {table2.numRows} non-default settings')

def load_player_settings(button_comp, movie):
    table2 = button_comp.op('table2')
    if not table2 or table2.numRows == 0:
        return
    for r in range(table2.numRows):
        par_name = table2[r, 0].val
        par_val = table2[r, 1].val
        if hasattr(movie.par, par_name):
            try:
                setattr(movie.par, par_name, par_val)
            except Exception as e:
                print(f'load: failed {par_name}={par_val}: {e}')
    print(f'{button_comp.name}: loaded {table2.numRows} settings')



# === PLAY SLOT ===

def play_slot(button_comp):
    name = button_comp.name
    col = int(name.replace('button_col', ''))
    path = button_comp.op('table1')[0,1].val
    if not path:
        print(f'No file in {name}')
        return False
    channel = parent(8).op(f'player/channel_{col+1}')
    if not channel:
        print(f'channel_{col+1} not found')
        return False
    logic = channel.op('channel_logic').module
    connect_insert_to_channel(button_comp)  # ← add this
    result = logic.play_clip(channel, path)
    if result:
        active = logic.get_active_player(channel)
        movie = logic.get_movie_in_player(channel, active)
        if movie:
            load_player_settings(button_comp, movie)
    return result


# === UPDATE PREVIEW ==

def update_preview_from_channel(button_comp):
    name = button_comp.name
    col = int(name.replace('button_col', ''))
    channel = parent(8).op(f'player/channel_{col+1}')
    if not channel:
        print(f'channel_{col+1} not found')
        return False
    switch1 = channel.op('switch1')
    if not switch1:
        print(f'switch1 not found in channel_{col+1}')
        return False
    sel = button_comp.op('select1')
    cache = button_comp.op('cache1')
    transform = button_comp.op('transform1')
    if not all([sel, cache, transform]):
        print(f'update_preview: missing op in {name}')
        return False
    cache.lock = False
    transform.bypass = False
    sel.par.top = switch1.path
    cache.par.activepulse.pulse()
    run("""
sel = op('{}')
transform = op('{}')
cache = op('{}')
if sel: sel.par.top = ''
#if transform: transform.bypass = True
if cache: cache.lock = True
""".format(sel.path, transform.path, cache.path), delayFrames=2)
    print(f'{name}: preview updated and locked')
    return True

# === ON ACTIVATION CONNECT SELECT TO CHANNELS PLAYER ===

def disconnect_insert(button_comp):
    insert = button_comp.op('insert')
    if not insert:
        return
    sel = insert.op('select_in')
    if sel:
        sel.par.top = ''
    
    # set slot inactive
    slot_status = insert.op('slot_status')
    if slot_status:
        slot_status.par.value0 = 0

# === SLOT STATUS ===

def connect_insert_to_channel(button_comp):
    col = int(button_comp.name.replace('button_col', ''))
    channel = parent(8).op(f'player/channel_{col+1}')
    if not channel:
        return False
    switch1 = channel.op('switch1')
    if not switch1:
        return False
    insert = button_comp.op('insert')
    if not insert:
        return False
    sel = insert.op('select_in')
    if sel:
        sel.par.top = switch1.path

    # set slot active status
    slot_status = insert.op('slot_status')
    if slot_status:
        slot_status.par.value0 = 1

    print(f'{button_comp.name}: insert/select_in -> channel_{col+1}/switch1')
    return True