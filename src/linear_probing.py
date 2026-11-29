"""선형 탐지 해시 테이블. HashTable과 같은 인터페이스.

충돌하면 (i + 1) mod M 칸으로 한 칸씩 이동한다.
탐색 비용은 last_probes에 남긴다 (선형 탐지: 들여다본 칸 수, 빈 칸 포함).
"""

from src.hash_table import horner_index


class TableFullError(Exception):
    """빈 칸이 없어 새 키를 넣을 수 없다."""


class LinearProbingTable:
    kind = "linear"

    def __init__(self, capacity=16, max_load=0.5):
        if capacity < 1:
            raise ValueError("capacity는 1 이상")
        if max_load is not None and not (0 < max_load < 1):
            raise ValueError("max_load는 0과 1 사이 또는 None")
        self._slots = [None] * capacity
        self._size = 0
        self._max_load = max_load
        self.last_probes = 0

    @property
    def capacity(self):
        return len(self._slots)

    @property
    def load_factor(self):
        return self._size / len(self._slots)

    def __len__(self):
        return self._size

    def __contains__(self, key):
        return self.contains(key)

    def put(self, key, value):
        """새 키면 True, 기존 키의 값을 바꾸면 False. 가득 차면 TableFullError."""
        added = self._place(key, value)
        if added:
            self._size += 1
            if self._max_load is not None and self.load_factor > self._max_load:
                self._grow()
        return added

    def _place(self, key, value):
        m = len(self._slots)
        start = horner_index(key, m)
        for step in range(m):
            i = (start + step) % m
            slot = self._slots[i]
            if slot is None:
                self._slots[i] = (key, value)
                self.last_probes = step + 1
                return True
            if slot[0] == key:
                self._slots[i] = (key, value)
                self.last_probes = step + 1
                return False
        self.last_probes = m
        raise TableFullError("테이블이 가득 찼다")

    def _find(self, key):
        """(칸 번호 또는 None, 들여다본 칸 수)."""
        m = len(self._slots)
        start = horner_index(key, m)
        for step in range(m):
            i = (start + step) % m
            slot = self._slots[i]
            if slot is None:
                return None, step + 1
            if slot[0] == key:
                return i, step + 1
        return None, m

    def get(self, key, default=None):
        i, probes = self._find(key)
        self.last_probes = probes
        if i is None:
            return default
        return self._slots[i][1]

    def contains(self, key):
        i, probes = self._find(key)
        self.last_probes = probes
        return i is not None

    def probe_path(self, key):
        """들여다본 칸 번호 목록 (찾거나 빈 칸을 만날 때까지)."""
        m = len(self._slots)
        start = horner_index(key, m)
        path = []
        for step in range(m):
            i = (start + step) % m
            path.append(i)
            slot = self._slots[i]
            if slot is None or slot[0] == key:
                break
        return path

    def slot_entries(self, i):
        slot = self._slots[i]
        return [] if slot is None else [slot]

    def _grow(self):
        saved = self.last_probes
        old = self._slots
        self._slots = [None] * (2 * len(old) + 1)
        for slot in old:
            if slot is not None:
                self._place(slot[0], slot[1])
        self.last_probes = saved
