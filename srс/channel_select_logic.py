# channel_select_logic.py

def select_channel(col):
    # col = 0-7 for channels, 'master' for master
    nui = parent(3)
    nui.store('selected_channel', col)
    _update_preview(nui, col)
    _update_button_states(nui, col)

def _update_preview(nui, col):
    channel_view = nui.op('UI/body/section_0/channel_view')
    if not channel_view:
        print('channel_select_logic: channel_view not found')
        return
    if col == 'master':
        channel_view.par.top = nui.op('player/out1').path
    else:
        channel_view.par.top = nui.op(f'player/channel_{col+1}/preview').path

def _update_button_states(nui, col):
    select_container = nui.op('UI/body/section_L/channel_controls/select_stop/select')
    if select_container:
        for btn in select_container.children:
            if btn.name.startswith('select_col'):
                btn.par.value0 = 0

    master_main = nui.op('UI/body/section_L/channel_controls/select_ms/select_master/MAIN')
    if master_main:
        master_main.par.value0 = 0

    if col == 'master':
        if master_main:
            master_main.par.value0 = 1
    else:
        btn = nui.op(f'UI/body/section_L/channel_controls/select_stop/select/select_col{col}')
        if btn:
            btn.par.value0 = 1