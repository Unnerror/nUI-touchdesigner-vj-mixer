# grid_view.py

class GridView:
    def __init__(self, model):
        self.model = model

        self.player_base = parent(3).op('player')
        self.ui_base = parent(3).op('UI/body/section_L/launchpad/clip_launcher')
        self.scene_base = parent(3).op('UI/body/section_L/launchpad/scene_launcher')
        self.offset_chop = parent().op('verticalOffsetConst')

        self.up_button = parent(3).op('UI/body/section_R/navigation/Up_button')
        self.down_button = parent(3).op('UI/body/section_R/navigation/Down_button')

# === OPERATIONS WITH CLIPLAUNCH BUTTONS ===

    def _get_row_by_index(self, row_index: int):
        if not self.ui_base:
            return None
        for child in self.ui_base.children:
            if child.name.startswith('row') and child.par.alignorder == row_index:
                return child
        return None

    def _btn(self, col: int, row: int):
        row_comp = self._get_row_by_index(row)
        if not row_comp:
            return None
        return row_comp.op(f'button_col{col}')

    def _btn_by_name(self, name: str):
        # name format: button_col{col}_row{row}
        col = int(name.split('button_col')[1].split('_row')[0])
        row = int(name.split('_row')[1])
        return self._btn(col, row)

    # поиск scene button
    def _scene_btn(self, row: int):
        if not self.scene_base:
            return None
        return self.scene_base.op(f'scene_row{row}')

    def _player_select(self, col: int):
        if not self.player_base:
            return None
        return self.player_base.op(f'select{col+1}')

    def button_on(self, name: str):
        btn = self._btn_by_name(name)
        if not btn:
            print(f'button_on: not found {name}')
            return

        if hasattr(btn.par, 'value0'):
            btn.par.value0 = 1
        elif hasattr(btn.par, 'buttondown'):
            btn.par.buttondown = 1

        active_switch = btn.op('activeSwitch')
        if active_switch and hasattr(active_switch.par, 'index'):
            active_switch.par.index = 1

    # === BUTTON OFF ===

    def button_off(self, name: str):
        btn = self._btn_by_name(name)
        if not btn:
            print(f'button_off: not found {name}')
            return

        if hasattr(btn.par, 'value0'):
            btn.par.value0 = 0
        elif hasattr(btn.par, 'buttondown'):
            btn.par.buttondown = 0

        active_switch = btn.op('activeSwitch')
        if active_switch and hasattr(active_switch.par, 'index'):
            active_switch.par.index = 0

        col = int(name.split('button_col')[1].split('_row')[0])
        channel = parent(3).op(f'player/channel_{col+1}')
        if not channel:
            print(f'button_off: channel_{col+1} not found')
            return

        logic = channel.op('channel_logic').module
        active = logic.get_active_player(channel)

        # save player settings back to slot before stopping
        slot_logic = btn.op('slot_logic')
        if slot_logic:
            movie = logic.get_movie_in_player(channel, active)
            if movie:
                slot_logic.module.save_player_settings(btn, movie)
    
        logic.stop_player(channel, active)

        if slot_logic:
            slot_logic.module.disconnect_insert(btn)
    

    # === RETRIGGER ACTIVE BUTTON ===

    def button_retrigger(self, name: str):
        btn = self._btn_by_name(name)
        if not btn:
            print(f'button_retrigger: not found {name}')
            return

        col = int(name.split('button_col')[1].split('_row')[0])  # parse from name
        channel = parent(3).op(f'player/channel_{col+1}')
        if not channel:
            print(f'button_retrigger: channel_{col+1} not found')
            return

        logic = channel.op('channel_logic').module
        logic.retrigger_active(channel)
    
    # === TRIGGER BUTTON ===

    def assign_button_to_player(self, col: int, button_name: str):
        # button_name format: button_col{col}_row{row}
        row = int(button_name.split('_row')[1])
    
        btn = self._btn(col, row)
        if not btn:
            print(f'assign_button_to_player: button not found {button_name}')
            return

        source_path = f"{btn.path}/out2"
        src = op(source_path)
        if not src:
            print(f'assign_button_to_player: out2 not found at {source_path}')
            return

        slot_logic = btn.op('slot_logic')
        if not slot_logic:
            print(f'assign_button_to_player: slot_logic not found in {button_name}')
            return

        slot_logic.module.play_slot(btn)
        print(f'assign_button_to_player: played {button_name}')

    # === UPDATE LEDS ===

    def update_leds(self):
        pass

    def update_ui_grid(self):
        o = self.model.offset
        for child in self.ui_base.children:
            if not child.name.startswith('row'):
                continue
            row_index = child.par.alignorder.val
            visible = (o <= row_index < o + self.model.GRID_ROWS)
            child.par.display = 1 if visible else 0



    # === hide/show scene buttons по offset ===

    def update_scene_grid(self):
        o = self.model.offset
        scene_launcher = self.scene_base
        if not scene_launcher:
            return
        for btn in scene_launcher.children:
            if not btn.name.startswith('scene_row'):
                continue
            row_index = int(btn.par.alignorder.val)
            visible = (o <= row_index < o + self.model.GRID_ROWS)
            btn.par.display = 1 if visible else 0

    # === STOP BUTTONS ===

    def clear_player(self, col: int):
        sel = self._player_select(col)
        if not sel:
            print(f'clear_player: select not found for col {col}')
            return

        if hasattr(sel.par, 'top'):
            sel.par.top = ''

    def update_offset_display(self):
        if self.offset_chop and hasattr(self.offset_chop.par, 'value0'):
            self.offset_chop.par.value0 = self.model.offset

    def update_offset_buttons(self):
        max_offset = self.model.TOTAL_ROWS - self.model.GRID_ROWS

        if self.up_button:
            self.up_button.par.enable = 0 if self.model.offset <= 0 else 1

        if self.down_button:
            self.down_button.par.enable = 0 if self.model.offset >= max_offset else 1

    # === 2 player per channel ===
    def _channel_comp(self, col: int):
        return self.player_base.op(f'channel_{col+1}')

    def _channel_player(self, col: int, player_index: int):
        ch = self._channel_comp(col)
        if not ch:
            return None
        return ch.op(f'player_{player_index+1}')

    def _channel_switch(self, col: int):
        ch = self._channel_comp(col)
        if not ch:
            return None
        return ch.op('switch1')

    # === ASSIGN SLOT TO CHANNEL ===

    def assign_slot_insert_to_channel(self, col: int, row: int):
        btn = self._btn(col, row)
        if not btn:
            return
        insert = btn.op('insert')
        if not insert:
            print(f'assign_slot_insert: insert not found in col{col} row{row}')
            return
        out1 = insert.op('out1')
        if not out1:
            print(f'assign_slot_insert: out1 not found')
            return
        channel = self.player_base.op(f'channel_{col+1}')
        if not channel:
            return
        sel = channel.op('select_insert')
        if not sel:
            print(f'assign_slot_insert: select_insert not found in channel_{col+1}')
            return
        sel.par.top = out1.path
        print(f'channel_{col+1}/select_insert <- col{col} row{row}/insert/out1')




    # === REFRESH UI ===

    def refresh(self):
        self.update_ui_grid()
        self.update_scene_grid()
        self.update_offset_display()
        self.update_offset_buttons()
        self.update_leds()