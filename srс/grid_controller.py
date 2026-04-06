# grid_controller.py

from grid_model import GridModel
from grid_view import GridView


class GridController:
    def __init__(self):
        self.model = GridModel()
        self.view = GridView(self.model)

    def refresh_all(self):
        self.view.refresh()
        self.update_debug()

    def _parse_scene_button_name(self, button_comp):
        return int(button_comp.par.alignorder.val)

    # === BUTTON CLICK ===

    def handle_button_click(self, button_comp):
        try:
            col = int(button_comp.name.replace('button_col', ''))
            row = int(button_comp.parent().par.alignorder.val)  # ← use alignorder
            name = self.model.name_from_coords(col, row)

            if col == self.model.SCENE_TRIGGER_COL:
                self.handle_scene_button_click(button_comp)
                return

            # check if slot is empty
            path = button_comp.op('table1')[0, 1].val
            if not path:
                mode = self._get_slot_mode(button_comp)
                if mode == 'bypass':
                        print(f'Bypass slot -> col {col} unchanged')
                        return
                current_name = self.model.get_active_name(col)
                if current_name:
                    self.view.button_off(current_name)
                    self.model.clear_column(col)
                    self.view.clear_player(col)
                    self.view.refresh()
                    self.update_debug()
                    print(f'Empty slot -> stopped col {col}')
                return

            current_name = self.model.get_active_name(col)
    
            if current_name is None:
                self.model.set_active_exclusive(row, col)
                self.view.button_on(name)
                self.view.assign_slot_insert_to_channel(col, row)
                button_comp.op('slot_logic').module.play_slot(button_comp)
                dbg = f'activate {name}'

            elif current_name == name:
                channel = parent(3).op(f'player/channel_{col+1}')
                if channel:
                    channel.op('channel_logic').module.retrigger_active(channel)
                dbg = f'retrigger {name}'

            else:
                self.view.button_off(current_name)
                self.model.set_active_exclusive(row, col)
                self.view.button_on(name)
                self.view.assign_slot_insert_to_channel(col, row)  # ← missing!
                button_comp.op('slot_logic').module.play_slot(button_comp)
                dbg = f'switch {current_name} -> {name}'
    
            self.view.refresh()
            self.update_debug()
            print(f"Clicked {name} -> {dbg}")

        except Exception as e:
            import traceback
            print(f"Error processing button click: {e}")
            print(traceback.format_exc())
    
    # === DRAG DROP ===

    def handle_drop(self, button_comp):
        try:
            col = int(button_comp.name.replace('button_col', ''))
            row = int(button_comp.parent().par.alignorder.val)
            name = self.model.name_from_coords(col, row)

            current_name = self.model.get_active_name(col)
            if current_name is not None and current_name != name:
                self.view.button_off(current_name)

            self.model.set_active_exclusive(row, col)
            self.view.button_on(name)
            self.view.assign_slot_insert_to_channel(col, row)
            button_comp.op('slot_logic').module.play_slot(button_comp)

            self.view.refresh()
            self.update_debug()
            print(f"Drop -> {name}")

        except Exception as e:
            import traceback
            print(f"Error processing drop: {e}")
            print(traceback.format_exc())

    # === OFFSET ===

    def handle_offset_change(self, new_offset: int):
        self.model.update_offset(new_offset)
        self.view.refresh()
        print(f"Offset set -> {self.model.offset}")

    def nudge_offset(self, delta: int):
        self.model.update_offset(self.model.offset + delta)
        self.view.refresh()
        self.update_debug()
        print(f"Offset nudged -> {self.model.offset}")

    def vertical_offset_up(self):
        self.nudge_offset(-1)

    def vertical_offset_down(self):
        self.nudge_offset(1)

    # === SCENE BUTTONS ===

    def handle_scene_button_click(self, button_comp):
        name = button_comp.name
        try:
            row = int(button_comp.par.alignorder.val)

            if not (0 <= row < self.model.TOTAL_ROWS):
                print(f"Scene click ignored, out of range: {row}")
                return

            for col in range(self.model.GRID_COLS):
                new_name = self.model.name_from_coords(col, row)
                current_name = self.model.get_active_name(col)
                btn = self.view._btn(col, row)

                # handle empty slots
                if btn and not btn.op('table1')[0, 1].val:
                    mode = self._get_slot_mode(btn)
                    if mode == 'bypass':
                        print(f'Scene: bypass -> col {col} unchanged')
                        continue
                    # stop mode
                    if current_name:
                        self.view.button_off(current_name)
                        self.model.clear_column(col)
                        self.view.clear_player(col)
                    print(f'Scene: empty -> stopped col {col}')
                    continue

                if current_name is None:
                    self.model.set_active_exclusive(row, col)
                    self.view.button_on(new_name)
                    if btn:
                        btn.op('slot_logic').module.play_slot(btn)
    
                elif current_name == new_name:
                    channel = parent(3).op(f'player/channel_{col+1}')
                    if channel:
                        channel.op('channel_logic').module.retrigger_active(channel)
    
                else:
                    self.view.button_off(current_name)
                    self.model.set_active_exclusive(row, col)
                    self.view.button_on(new_name)
                    self.view.assign_slot_insert_to_channel(col, row)
                    if btn:
                        btn.op('slot_logic').module.play_slot(btn)

            self.view.refresh()
            self.update_debug()
            print(f"Scene clicked {name} -> row {row}")

        except Exception as e:
            import traceback
            print(f"Error processing scene click: {e}")
            print(traceback.format_exc())

    # === STOP BUTTONS ===

    def handle_stop_button_click(self, button_comp):
        try:
            col = int(button_comp.name.replace('off_col', ''))

            if not (0 <= col < self.model.GRID_COLS):
                print(f"Stop click ignored, out of range: {col}")
                return

            current_name = self.model.get_active_name(col)

            if current_name is None:
                print(f"Stop clicked -> nothing active in col {col}")
                return

            self.view.button_off(current_name)
            self.model.clear_column(col)
            self.view.clear_player(col)

            self.view.refresh()
            self.update_debug()
            print(f"Stop clicked -> stopped {current_name}")

        except Exception as e:
            print(f"Error processing stop click: {e}")

    # === MASTER STOP ===

    def handle_master_stop_click(self, button_comp=None):
        try:
            stopped = []

            for col in range(self.model.GRID_COLS):
                current_name = self.model.get_active_name(col)

                if current_name is None:
                    continue

                self.view.button_off(current_name)
                self.model.clear_column(col)
                self.view.clear_player(col)
                stopped.append(current_name)

            self.view.refresh()
            self.update_debug()
            print(f"Master stop -> stopped {len(stopped)} clips: {stopped}")

        except Exception as e:
            print(f"Error processing master stop click: {e}")

    # === UI GRID ===

    def handle_ui_grid_press(self, row: int, col: int):
        try:
            self.model.toggle_exclusive(row, col, allow_clear=True)
            self.view.refresh()
            self.update_debug()
            print(f"UI Grid: row={row} col={col} -> {self.model.virtual_grid[row][col]}")
        except Exception as e:
            print(f"handle_ui_grid_press error: {e}")

    # === HELPERS ===

    def _get_slot_mode(self, btn):
        if not btn:
            return 'stop'
        table_dat = btn.op('table1')
        if not table_dat or table_dat.numRows < 2:
            return 'stop'
        return table_dat[1, 1].val or 'stop'

    # === DEBUG ===

    def update_debug(self):
        parent().op('debug_state').module.build()


controller_instance = GridController()