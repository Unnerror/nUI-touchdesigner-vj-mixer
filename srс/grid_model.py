# grid_model.py

class GridModel:
    GRID_ROWS = 5
    GRID_COLS = 8
    SCENE_TRIGGER_COL = 8

    def __init__(self):
        self.virtual_grid = [
            [False for _ in range(self.GRID_COLS)]
            for _ in range(20)  # initial rows, grows dynamically
        ]
        self.offset = 0

    @property
    def TOTAL_ROWS(self):
        return len(self.virtual_grid)

    def update_offset(self, new_offset: int):
        self.offset = max(
            0,
            min(self.TOTAL_ROWS - self.GRID_ROWS, int(new_offset))
        )

    def _clear_column(self, col: int):
        for r in range(len(self.virtual_grid)):
            self.virtual_grid[r][col] = False

    def clear_column(self, col: int):
        self._clear_column(col)

    def set_active_exclusive(self, row: int, col: int):
        if 0 <= col < self.GRID_COLS and 0 <= row < len(self.virtual_grid):
            self._clear_column(col)
            self.virtual_grid[row][col] = True

    def toggle_exclusive(self, row: int, col: int, allow_clear: bool = True):
        if not (0 <= col < self.GRID_COLS and 0 <= row < len(self.virtual_grid)):
            return
        cur = self.virtual_grid[row][col]
        if cur and allow_clear:
            self.virtual_grid[row][col] = False
        else:
            self.set_active_exclusive(row, col)

    def trigger_scene(self, virtual_row: int):
        if 0 <= virtual_row < self.TOTAL_ROWS:
            for col in range(self.GRID_COLS):
                self.set_active_exclusive(virtual_row, col)

    def get_active_row(self, col: int):
        for row in range(len(self.virtual_grid)):
            if self.virtual_grid[row][col]:
                return row
        return None

    def get_active_name(self, col: int):
        row = self.get_active_row(col)
        if row is None:
            return None
        return self.name_from_coords(col, row)

    def is_active(self, col: int, row: int) -> bool:
        if row >= len(self.virtual_grid):
            return False
        return self.virtual_grid[row][col]

    @staticmethod
    def name_from_coords(col: int, row: int):
        return f'button_col{col}_row{row}'

    @staticmethod
    def coords_from_name(name: str):
        col = int(name.split('button_col')[1].split('_row')[0])
        row = int(name.split('_row')[1])
        return col, row