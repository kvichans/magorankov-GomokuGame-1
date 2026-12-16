import argparse
import json
import string
import sys
from pathlib import Path
from typing import NamedTuple

EMPTY = chr(183)
STONES = ("X", "O")
MIN_SIZE = 3
MAX_SIZE = 25
DEFAULT_SIZE = 15
MIN_WIN = 3
MAX_WIN = 5
DEFAULT_WIN = 5
AUTOSAVE_NAME = "_autosave"
SAVE_DIR = Path(".")
DIRECTIONS = ((0, 1), (1, 0), (1, 1), (1, -1))
HELP = """Доступные команды:
q        - завершить игру
sq       - сохранить игру в авто-сохранение и выйти
?        - показать эту справку
=        - начать новую игру
-        - отменить последний ход
-N       - отменить N последних ходов
b2       - поставить очередной камень в ячейку b2
c3 x     - поставить камень X в ячейку c3
s имя    - сохранить игру в файл
l имя    - загрузить игру из файла
l        - показать список сохранений"""


class Move(NamedTuple):
    row: int
    col: int
    stone: str


def find_win_in_line(win_len, line):
    chain = []
    for item in line:
        stone = item.stone if isinstance(item, Move) else item
        if stone not in STONES:
            chain = []
            continue
        chain = chain + [item] if chain and (chain[0].stone if isinstance(chain[0], Move) else chain[0]) == stone else [item]
        if len(chain) == win_len:
            return chain
    return []


class Desk:
    def save(self, name):
        path = SAVE_DIR / f"{name}.json"
        data = {
            "size": self.size,
            "win_len": self.win_len,
            "history": [list(m) for m in self.history],
        }
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    @staticmethod
    def load(name):
        path = SAVE_DIR / f"{name}.json"
        if not path.exists():
            return None
        data = json.loads(path.read_text(encoding="utf-8"))
        desk = Desk(data["size"], data["win_len"])
        desk.board = [[EMPTY] * desk.size for _ in range(desk.size)]
        desk.history = [Move(r, c, s) for r, c, s in data["history"]]
        for m in desk.history:
            desk.board[m.row][m.col] = m.stone
        return desk

    @staticmethod
    def list_saves():
        return sorted(p.stem for p in SAVE_DIR.glob("*.json") if p.stem != AUTOSAVE_NAME)

    def __init__(self, size=DEFAULT_SIZE, win_len=DEFAULT_WIN):
        if not (MIN_SIZE <= size <= MAX_SIZE and size % 2 == 1):
            raise ValueError(f"Размер поля должен быть нечётным от {MIN_SIZE} до {MAX_SIZE}")
        if not (MIN_WIN <= win_len <= MAX_WIN and win_len <= size):
            raise ValueError(f"Длина цепочки должна быть от {MIN_WIN} до {min(MAX_WIN, size)}")
        self.size = size
        self.win_len = win_len
        self.board = []
        self.history = []
        self.start()

    def to_coords(self, text):
        text = text.strip().upper()
        if len(text) < 2 or text[0] not in string.ascii_uppercase[:self.size] or not text[1:].isdigit():
            raise ValueError("Некорректные координаты")
        col = string.ascii_uppercase.index(text[0])
        row = self.size - int(text[1:])
        if not (0 <= row < self.size and 0 <= col < self.size):
            raise ValueError("Координаты вне поля")
        return row, col

    def from_coords(self, row, col):
        return f"{string.ascii_uppercase[col]}{self.size - row}"

    def show(self):
        cols = "   " + " ".join(string.ascii_uppercase[:self.size])
        rows = "\n".join(
            f"{self.size - r:2d} " + " ".join(self.board[r]) + f" {self.size - r:<2d}"
            for r in range(self.size)
        )
        print(cols)
        print(rows)
        print(cols)

    def start(self):
        self.board = [[EMPTY] * self.size for _ in range(self.size)]
        mid = self.size // 2
        self.board[mid][mid] = STONES[0]
        self.history = [Move(mid, mid, STONES[0])]

    def undo(self, count=1):
        if count < 1:
            raise ValueError("Количество отмен должно быть положительным")
        steps = min(count, len(self.history) - 1)
        for _ in range(steps):
            last = self.history.pop()
            self.board[last.row][last.col] = EMPTY

    def move(self, coord, stone=None):
        row, col = self.to_coords(coord)
        if self.board[row][col] != EMPTY:
            raise ValueError("Ячейка уже занята")
        if stone is None:
            stone = STONES[1] if self.history[-1].stone == STONES[0] else STONES[0]
        else:
            stone = stone.upper()
            if stone not in STONES:
                raise ValueError("Допустимы только камни X и O")
        self.board[row][col] = stone
        self.history.append(Move(row, col, stone))

    def find_win_line(self):
        last = self.history[-1]
        for dr, dc in DIRECTIONS:
            line = []
            for k in range(-(self.win_len - 1), self.win_len):
                r, c = last.row + dr * k, last.col + dc * k
                if 0 <= r < self.size and 0 <= c < self.size:
                    line.append(Move(r, c, self.board[r][c]))
            win = find_win_in_line(self.win_len, line)
            if win:
                return win
        return []


def main(size=DEFAULT_SIZE, win_len=DEFAULT_WIN, use_autosave=False):
    autosave_path = SAVE_DIR / f"{AUTOSAVE_NAME}.json"
    desk = Desk.load(AUTOSAVE_NAME) if use_autosave else None
    if autosave_path.exists():
        autosave_path.unlink()
    desk = desk or Desk(size, win_len)
    while True:
        try:
            desk.show()
            last = desk.history[-1]
            raw = input(f"[{desk.from_coords(last.row, last.col)} {last.stone}] > ").strip()
            if not raw:
                continue
            parts = raw.split()
            match parts:
                case ["q" | "Q"]:
                    break
                case ["sq" | "SQ"]:
                    desk.save(AUTOSAVE_NAME)
                    break
                case ["?"]:
                    print(HELP)
                case ["="]:
                    desk.start()
                case ["-"]:
                    desk.undo(1)
                case [cmd] if cmd.startswith("-") and cmd[1:].isdigit():
                    desk.undo(int(cmd[1:]))
                case ["s" | "S", name]:
                    desk.save(name)
                case ["l" | "L"]:
                    saves = Desk.list_saves()
                    print("Сохранения:", ", ".join(saves) if saves else "нет")
                case ["l" | "L", name]:
                    loaded = Desk.load(name)
                    if loaded is None:
                        raise ValueError("Файл сохранения не найден")
                    desk = loaded
                case [coord]:
                    desk.move(coord)
                    win = desk.find_win_line()
                    if win:
                        coords = " ".join(desk.from_coords(m.row, m.col) for m in win)
                        print(f"Победа: {coords}")
                case [coord, stone]:
                    desk.move(coord, stone)
                    win = desk.find_win_line()
                    if win:
                        coords = " ".join(desk.from_coords(m.row, m.col) for m in win)
                        print(f"Победа: {coords}")
                case _:
                    raise ValueError("Неизвестная команда")
        except (ValueError, OSError, json.JSONDecodeError) as err:
            print(f"Ошибка: {err}")
        except (EOFError, KeyboardInterrupt):
            break


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("-s", type=int, default=DEFAULT_SIZE)
    parser.add_argument("-w", type=int, default=DEFAULT_WIN)
    args = parser.parse_args()
    main(args.s, args.w, use_autosave=len(sys.argv) == 1)
