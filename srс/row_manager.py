# row_manager.py

def _get_nui():
    return parent(3)

def _get_launcher():
    return _get_nui().op('UI/body/section_L/launchpad/clip_launcher')

def _get_controller():
    nui = _get_nui()
    systems = nui.fetch('systems', None)
    if not systems:
        return None
    return nui.op(systems['controller_path']).module.controller_instance

def _get_rows(launcher):
    rows = [c for c in launcher.children if c.name.startswith('row')]
    return sorted(rows, key=lambda r: r.par.alignorder.val)

def _get_total_rows(launcher):
    return len(_get_rows(launcher))

def _get_master_row():
    launcher = _get_launcher()
    return launcher.op('components/row_master')

def insert_row(at_index: int):
    launcher = _get_launcher()
    rows = _get_rows(launcher)
    total = len(rows)

    # clamp index
    at_index = max(0, min(at_index, total))

    # shift all rows at >= at_index up by 1
    for row in rows:
        if row.par.alignorder.val >= at_index:
            row.par.alignorder = row.par.alignorder.val + 1

    # find next available row name
    existing_names = {r.name for r in rows}
    new_index = 0
    while f'row{new_index}' in existing_names:
        new_index += 1
    new_name = f'row{new_index}'

    # clone master row
    master = _get_master_row()
    if not master:
        print('insert_row: master row not found')
        return

    new_row = launcher.copy(master, name=new_name)
    new_row.par.alignorder = at_index
    new_row.par.display = 1



    # after creating new_row, add scene button
    scene_launcher = _get_nui().op('UI/body/section_L/launchpad/scene_launcher')
    scene_master = scene_launcher.op('components/scene_button_master')
    if scene_master and scene_launcher:
        # shift existing scene buttons
        for btn in scene_launcher.children:
            if btn.name.startswith('scene_row') and btn.par.alignorder.val >= at_index:
                btn.par.alignorder.val += 1
        # find new name
        existing = {c.name for c in scene_launcher.children}
        si = 0
        while f'scene_row{si}' in existing:
            si += 1
        new_scene_btn = scene_launcher.copy(scene_master, name=f'scene_row{si}')
        new_scene_btn.par.alignorder.val = at_index
        new_scene_btn.par.display = 1
        print(f'Scene button scene_row{si} created at index {at_index}')



    # clear all slots in new row
    for btn in new_row.children:
        if btn.name.startswith('button_col'):
            _reset_new_slot(btn)



    # update model
    controller = _get_controller()
    if controller:
        # insert empty row in virtual grid at at_index
        _renumber_all()
        _sync_virtual_grid()
        controller.view.refresh()

    print(f'Inserted {new_name} at index {at_index}, total rows: {_get_total_rows(launcher)}')

def _reset_new_slot(btn):
    table_dat = btn.op('table1')
    if table_dat:
        table_dat[0, 1] = ''
        if table_dat.numRows < 2:
            table_dat.appendRow(['mode', 'stop'])
        else:
            table_dat[1, 1] = 'stop'
    text_op = btn.op('text')
    if text_op:
        text_op.par.text = '█'
        text_op.par.fontsizex = 10
        text_op.par.horzstretch = 1.6
        text_op.par.fontcolorr = 0.375
        text_op.par.fontcolorg = 0.375
        text_op.par.fontcolorb = 0.375
    cache = btn.op('cache1')
    if cache:
        cache.lock = False
        cache.par.replacespulse.pulse()
    insert = btn.op('insert')
    if insert:
        parent().op('slot_data_manager').module.reset_insert(btn)

def delete_row(at_index: int):
    launcher = _get_launcher()
    rows = _get_rows(launcher)
    total = len(rows)
    controller = _get_controller()

    if total <= controller.model.GRID_ROWS:
        print('delete_row: cannot delete — minimum rows reached')
        return

    target = None
    for row in rows:
        if row.par.alignorder.val == at_index:
            target = row
            break

    if not target:
        print(f'delete_row: row at index {at_index} not found')
        return

    # stop any playing slots in this row
    if controller:
        for col in range(controller.model.GRID_COLS):
            if at_index < len(controller.model.virtual_grid) and controller.model.virtual_grid[at_index][col]:
                current_name = controller.model.name_from_coords(col, at_index)
                controller.view.button_off(current_name)

    # destroy the row
    target.destroy()

    # also destroy corresponding scene button
    scene_launcher = _get_nui().op('UI/body/section_L/launchpad/scene_launcher')
    if scene_launcher:
        # print all before
        print('Before delete:')
        for btn in scene_launcher.children:
            if btn.name.startswith('scene_row'):
                print(f'  {btn.name}: alignorder={btn.par.alignorder.val}')
        
        found = False
        for btn in list(scene_launcher.children):
            if btn.name.startswith('scene_row') and int(btn.par.alignorder.val) == at_index:
                print(f'Destroying scene button {btn.name} at index {at_index}')
                btn.destroy()
                found = True
                break
        if not found:
            print(f'delete_row: scene button at index {at_index} not found')

        # shift remaining scene buttons down
        for btn in scene_launcher.children:
            if btn.name.startswith('scene_row') and btn.par.alignorder.val > at_index:
                btn.par.alignorder.val -= 1

        print('After delete:')
        for btn in scene_launcher.children:
            if btn.name.startswith('scene_row'):
                print(f'  {btn.name}: alignorder={btn.par.alignorder.val}')

    _renumber_all()

    # sync virtual grid AFTER physical destroy
    _sync_virtual_grid()

    if controller:
        controller.model.update_offset(controller.model.offset)  # re-clamp
        controller.view.refresh()

    print(f'Deleted row at index {at_index}')

def reorder_row(from_index: int, to_index: int):
    launcher = _get_launcher()
    rows = _get_rows(launcher)

    source = None
    for row in rows:
        if row.par.alignorder.val == from_index:
            source = row
            break

    if not source:
        print(f'reorder_row: row {from_index} not found')
        return

    # remove from current position, insert at new
    if from_index < to_index:
        for row in rows:
            idx = row.par.alignorder.val
            if from_index < idx <= to_index:
                row.par.alignorder = idx - 1
    else:
        for row in rows:
            idx = row.par.alignorder.val
            if to_index <= idx < from_index:
                row.par.alignorder = idx + 1

    source.par.alignorder = to_index

    # update virtual grid
    controller = _get_controller()
    if controller:
        grid = controller.model.virtual_grid
        row_data = grid.pop(from_index)
        grid.insert(to_index, row_data)
        controller.view.refresh()

    print(f'Reordered row {from_index} -> {to_index}')

def _sync_virtual_grid():
    launcher = _get_launcher()
    controller = _get_controller()
    if not controller:
        return
    physical = sum(1 for c in launcher.children if c.name.startswith('row'))
    current = len(controller.model.virtual_grid)
    if physical > current:
        for _ in range(physical - current):
            controller.model.virtual_grid.append([False] * controller.model.GRID_COLS)
    elif physical < current:
        controller.model.virtual_grid = controller.model.virtual_grid[:physical]
    print(f'Virtual grid synced: {len(controller.model.virtual_grid)} rows')

def _renumber_all():
    launcher = _get_launcher()
    scene_launcher = _get_nui().op('UI/body/section_L/launchpad/scene_launcher')
    
    # renumber rows
    rows = sorted([c for c in launcher.children if c.name.startswith('row')],
                  key=lambda r: r.par.alignorder.val)
    for i, row in enumerate(rows):
        row.par.alignorder.val = i
    
    # renumber scene buttons
    btns = sorted([c for c in scene_launcher.children if c.name.startswith('scene_row')],
                  key=lambda b: b.par.alignorder.val)
    for i, btn in enumerate(btns):
        btn.par.alignorder.val = i
    
    print(f'Renumbered: {len(rows)} rows, {len(btns)} scene buttons')