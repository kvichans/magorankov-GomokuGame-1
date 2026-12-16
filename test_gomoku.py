from gomoku import Desk, find_win_in_line


def test_logic_1():
    cases = [
        (4, " X·XXXX·X", True),
        (5, " X·XXXX·X", False),
        (5, "·XOOOOOX·", True),
        (5, "····OOOOXXXXX", True),
        (3, "XXX", True),
        (3, "XOXOX", False),
        (4, "OOOO·XXXX", True),
        (5, "·········", False),
        (3, "··OO·OO··", False),
        (4, "X·O·OOOO·X", True),
    ]
    for win_len, line, expected in cases:
        assert bool(find_win_in_line(win_len, line)) == expected


def test_logic_2():
    cases = [
        ([("a1", "X"), ("b1", "X")], "c1", "X", "Победа"),
        ([("a3", "O"), ("a2", "O")], "a1", "O", "Победа"),
        ([("a1", "X"), ("c3", "X")], "a2", "O", ""),
        ([("a3", "X"), ("c1", "X")], "b1", "O", ""),
        ([("c3", "O"), ("c2", "O")], "c1", "O", "Победа"),
    ]
    for setup_moves, coord, stone, expected in cases:
        desk = Desk(3, 3)
        for c, s in setup_moves:
            desk.move(c, s)
        desk.move(coord, stone)
        win = desk.find_win_line()
        result = "Победа" if win else ""
        assert result == expected


if __name__ == "__main__":
    test_logic_1()
    test_logic_2()
