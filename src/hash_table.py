"""개별 체이닝 해시 테이블. 해시는 호너 방식, 연결 리스트는 직접 만든다.

표준 라이브러리의 해시 자료구조나 내장 해시 함수는 쓰지 않는다.
탐색 비용은 last_probes에 남긴다 (체이닝: 비교한 노드 수).
"""

MULT = 31


def horner_index(key, capacity):
    """h <- (31 * h + 글자 코드) mod capacity 를 글자마다 반복."""
    h = 0
    for ch in key:
        h = (MULT * h + ord(ch)) % capacity
    return h


def horner_trace(key, capacity):
    """계산 근거: (글자, 글자 코드, 이전 h, 새 h) 목록."""
    steps = []
    h = 0
    for ch in key:
        new = (MULT * h + ord(ch)) % capacity
        steps.append((ch, ord(ch), h, new))
        h = new
    return steps


class _Node:
    __slots__ = ("key", "value", "next")

    def __init__(self, key, value):
        self.key = key
        self.value = value
        self.next = None


class HashTable:
    kind = "chaining"

    def __init__(self, capacity=16, max_load=0.75):
        if capacity < 1:
            raise ValueError("capacity는 1 이상")
        if max_load is not None and max_load <= 0:
            raise ValueError("max_load는 양수 또는 None")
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
        """새 키면 True, 기존 키의 값을 바꾸면 False."""
        i = horner_index(key, len(self._slots))
        node = self._slots[i]
        tail = None
        probes = 0
        while node is not None:
            probes += 1
            if node.key == key:
                node.value = value
                self.last_probes = probes
                return False
            tail = node
            node = node.next
        new = _Node(key, value)
        if tail is None:
            self._slots[i] = new
        else:
            tail.next = new
        self._size += 1
        self.last_probes = probes
        if self._max_load is not None and self.load_factor > self._max_load:
            self._grow()
        return True

    def get(self, key, default=None):
        i = horner_index(key, len(self._slots))
        node = self._slots[i]
        probes = 0
        while node is not None:
            probes += 1
            if node.key == key:
                self.last_probes = probes
                return node.value
            node = node.next
        self.last_probes = probes
        return default

    def contains(self, key):
        node = self._slots[horner_index(key, len(self._slots))]
        probes = 0
        while node is not None:
            probes += 1
            if node.key == key:
                self.last_probes = probes
                return True
            node = node.next
        self.last_probes = probes
        return False

    def probe_path(self, key):
        """들여다본 칸 번호 목록. 체이닝은 항상 칸 하나."""
        return [horner_index(key, len(self._slots))]

    def slot_entries(self, i):
        """i번 칸의 (키, 값) 목록. 연결 리스트 순서."""
        out = []
        node = self._slots[i]
        while node is not None:
            out.append((node.key, node.value))
            node = node.next
        return out

    def _grow(self):
        saved = self.last_probes
        old = self._slots
        self._slots = [None] * (2 * len(old) + 1)
        self._size = 0
        for head in old:
            node = head
            while node is not None:
                self.put(node.key, node.value)
                node = node.next
        self.last_probes = saved
