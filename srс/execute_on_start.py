# execute_on_start

def onStart():
    nui = parent(3)
    nui.store('systems', {
        'controller_path': 'controller/logic/grid_controller',
        'model_path': 'controller/logic/grid_model',
        'view_path': 'controller/logic/grid_view',
    })
    nui.unstore('copied_slot_ref')
    nui.unstore('copied_slot_data')
    
    systems = nui.fetch('systems')
    controller = nui.op(systems['controller_path']).module.controller_instance
    
    launcher = nui.op('UI/body/section_L/launchpad/clip_launcher')
    physical_rows = sum(1 for c in launcher.children if c.name.startswith('row'))
    current_rows = len(controller.model.virtual_grid)
    
    if physical_rows > current_rows:
        for _ in range(physical_rows - current_rows):
            controller.model.virtual_grid.append([False] * controller.model.GRID_COLS)
    elif physical_rows < current_rows:
        controller.model.virtual_grid = controller.model.virtual_grid[:physical_rows]
    
    print(f'Virtual grid synced: {len(controller.model.virtual_grid)} rows')
    controller.refresh_all()
    print('nUI systems initialized')

    run("""
nui = op('/project1/nUI')
master_view = nui.op('UI/body/section_0/master_view')
if master_view:
    master_view.par.top = nui.op('player/out1').path
logic = nui.op('controller/logic/channel_select_logic').module
logic.select_channel('master')
""", delayFrames=5)
