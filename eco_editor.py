# -*- coding: utf-8 -*-
"""
에코 에디터: DNA로 지키는 생태계  (v4)
- 6라운드 동안 인위적 환경변화가 일어나고, 4종의 개체 수가 변합니다.
- 준비 단계(시간 정지)에서 유전자를 편집하거나 환경을 복원하고,
  진행 단계(20초)에서 외래종을 잡고 돌연변이에 대응하세요.
- F11: 전체화면 전환

실행 방법:
    IDLE에서 이 파일을 열고 F5 (pygame이 없으면 자동 설치됨)
    또는 터미널에서: python eco_editor.py

과학 안내: 코돈 해석(전사·번역)은 실제 표준 유전 암호입니다.
아미노산과 형질의 관계, 개체 수 변화는 학습용 가상 규칙입니다.
"""
import sys
import math
import random
import array
import subprocess

# 최신 파이썬(3.14 이상)에는 원래 pygame 설치 파일이 없어서
# 같은 사용법의 pygame-ce(커뮤니티판)를 설치합니다. 코드는 그대로 import pygame
try:
    import pygame
except ImportError:
    print("pygame(pygame-ce)을 설치합니다. 잠시 기다려 주세요...")
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install",
                               "--only-binary=:all:", "pygame-ce"])
    except Exception:
        print("\n자동 설치에 실패했습니다.")
        print("명령 프롬프트에서 아래 명령을 실행한 뒤 다시 F5를 눌러 주세요:")
        print('  "%s" -m pip install pygame-ce' % sys.executable)
        input("\nEnter를 누르면 닫힙니다.")
        raise SystemExit
    import importlib
    import site
    importlib.invalidate_caches()
    # 방금 설치한 위치가 검색 경로에 없을 수 있어 추가
    for p in [site.getusersitepackages()] + list(getattr(site, "getsitepackages", lambda: [])()):
        if p not in sys.path:
            sys.path.append(p)
    try:
        import pygame
    except ImportError:
        print("\n설치는 끝났습니다. 이 파일을 한 번 더 실행해 주세요.")
        input("Enter를 누르면 닫힙니다.")
        raise SystemExit
    print("설치 완료! 게임을 시작합니다.")

# ───────────────────────── 화면 배치 ─────────────────────────
W, H = 1600, 900                           # 16:9 (전체화면 비율)
FPS = 60
FIELD = pygame.Rect(14, 78, 760, 400)      # 생태계 화면
FW, FH = FIELD.size
CARD_X, CARD_W, CARD_H = 786, 236, 94      # 종 카드
ENVP = pygame.Rect(1034, 78, 246, 400)     # 환경 상태 · 복원
EDIT = pygame.Rect(14, 490, 900, 400)      # DNA 편집실(아래)
SIDE = pygame.Rect(926, 490, 354, 400)     # 코돈 표 · 진행 버튼 · 기록
MEMO = pygame.Rect(1292, 78, 296, 812)     # 메모장(중·상) / 기록(하)
TUT = pygame.Rect(260, 90, 1080, 700)      # 튜토리얼 창

# ───────────────────────── 규칙 수치 ─────────────────────────
K = 100.0            # 종마다 최대 개체 수
R_GROW = 0.30        # 번식 속도
ROUNDS = 6           # 총 라운드
RUN_TIME = 20.0      # 진행 단계 시간(초)
RESTORE_COST = 6     # 환경 복원 비용
REVEAL_COST = 7      # 핵심 아미노산 공개 비용(중급)
CATCH_POINTS = 1     # 외래종 1마리 잡을 때 포인트
MAX_LV = 4           # 환경변화/형질 최대 단계

# 난이도별 설정 (리스트는 라운드 1~6 순서, x.5는 50% 확률로 하나 더)
DIFFS = {
    "easy": {"name": "하", "start": 10, "gain": 5,
             "env": [1, 1, 1, 1, 2, 2], "inv": [1, 2, 3, 4, 6, 8], "mut": [0, 1, 1, 2, 2, 2],
             "inv_speed": 40, "inv_dmg": 0.25, "mut_bias": (0.55, 0.15),
             "reveal": "all", "web": False, "win": 60, "excess": 0.06},
    "normal": {"name": "중", "start": 6, "gain": 4,
               "env": [1, 1, 2, 2, 2.5, 3], "inv": [2, 3, 5, 7, 9, 12], "mut": [0, 1, 1, 2, 2, 3],
               "inv_speed": 60, "inv_dmg": 0.40, "mut_bias": (0.30, 0.40),
               "reveal": "buy", "web": False, "win": 70, "excess": 0.10},
    "hard": {"name": "상", "start": 6, "gain": 4,
             "env": [1, 1, 2, 3, 3, 4], "inv": [3, 5, 7, 10, 12, 15], "mut": [0, 1, 2, 2, 3, 3],
             "inv_speed": 85, "inv_dmg": 0.55, "mut_bias": (0.15, 0.60),
             "reveal": "none", "web": True, "win": 80, "excess": 0.12},
}
PREY_OF = {1: 0, 2: 3}      # 먹이사슬(난이도 상): 수달→금개구리, 박새→명주나비
PRED_OF = {0: 1, 3: 2}

WHITE = (240, 244, 248)
GRAY = (150, 158, 170)
DIM = (110, 118, 130)
DARK = (18, 22, 30)
PANEL_BG = (28, 33, 44)
RED = (235, 90, 90)
YELLOW = (245, 205, 90)
GREEN = (110, 210, 130)
MUT_COL = (235, 120, 235)

BASES = "ATGC"              # 키보드 A T G C 또는 1 2 3 4
BASE_KEYS = {pygame.K_1: 0, pygame.K_2: 1, pygame.K_3: 2, pygame.K_4: 3,
             pygame.K_KP1: 0, pygame.K_KP2: 1, pygame.K_KP3: 2, pygame.K_KP4: 3,
             pygame.K_a: 0, pygame.K_t: 1, pygame.K_g: 2, pygame.K_c: 3}
BASE_COL = {"A": (96, 190, 110), "T": (225, 100, 100), "U": (225, 100, 100),
            "G": (235, 190, 80), "C": (100, 160, 235)}

# ───────────────────────── 코돈 표(표준 유전 암호) ─────────────────────────
_ORDER = "TCAG"
_AA = "FFLLSSSSYY**CC*WLLLLPPPPHHQQRRRRIIIMTTTTNNKKSSRRVVVVAAAADDEEGGGG"
CODON = {a + b + c: _AA[i * 16 + j * 4 + k]
         for i, a in enumerate(_ORDER)
         for j, b in enumerate(_ORDER)
         for k, c in enumerate(_ORDER)}
AA3 = {"F": "Phe", "L": "Leu", "S": "Ser", "Y": "Tyr", "*": "종결", "C": "Cys",
       "W": "Trp", "P": "Pro", "H": "His", "Q": "Gln", "R": "Arg", "I": "Ile",
       "M": "Met", "T": "Thr", "N": "Asn", "K": "Lys", "V": "Val", "A": "Ala",
       "D": "Asp", "E": "Glu", "G": "Gly"}

AA_KR = {"알라닌": "A", "아르지닌": "R", "아르기닌": "R", "아스파라진": "N", "아스파라긴": "N",
         "아스파르트산": "D", "아스파트산": "D", "시스테인": "C", "글루타민": "Q", "글루탐산": "E",
         "글리신": "G", "히스티딘": "H", "아이소류신": "I", "이소류신": "I", "류신": "L", "로이신": "L",
         "라이신": "K", "리신": "K", "메싸이오닌": "M", "메티오닌": "M", "페닐알라닌": "F",
         "프롤린": "P", "세린": "S", "트레오닌": "T", "트립토판": "W", "타이로신": "Y", "티로신": "Y",
         "발린": "V"}


def parse_aa(raw):
    """정답 입력 해석: Pro / pro / P / 프롤린 / CCA / CCU → 'P'. 모르면 None"""
    t = raw.strip().replace(" ", "")
    up = t.upper()
    if len(up) == 3 and set(up) <= set("ATGCU"):
        return CODON[up.replace("U", "T")]
    for k, v in AA3.items():
        if k != "*" and v.upper() == up:
            return k
    if len(up) == 1 and up in AA3 and up != "*":
        return up
    return AA_KR.get(t)


# 유전자 4개 = 환경변화 4개와 1:1 대응 (같은 번호끼리 짝)
GENES = [
    {"name": "내열성", "aa": "P", "aa_kr": "프롤린(Pro)", "col": (245, 150, 70), "codons": "CCT · CCC · CCA · CCG"},
    {"name": "이동성", "aa": "G", "aa_kr": "글리신(Gly)", "col": (170, 180, 195), "codons": "GGT · GGC · GGA · GGG"},
    {"name": "방어력", "aa": "Y", "aa_kr": "타이로신(Tyr)", "col": (190, 120, 230), "codons": "TAT · TAC"},
    {"name": "해독력", "aa": "C", "aa_kr": "시스테인(Cys)", "col": (120, 200, 190), "codons": "TGT · TGC"},
]
STRESS = [
    {"name": "기후 온난화", "col": (245, 140, 60), "fix": "숲 복원"},
    {"name": "서식지 단편화", "col": (150, 155, 165), "fix": "생태통로"},
    {"name": "외래종 유입", "col": (170, 90, 220), "fix": "외래종 제거"},
    {"name": "환경 오염", "col": (110, 130, 100), "fix": "오염 정화"},
]
SPECIES = [
    {"name": "금개구리", "col": (40, 150, 120), "init": [2, 1, 1, 0], "speed": 26},
    {"name": "수달", "col": (140, 95, 60), "init": [0, 2, 1, 1], "speed": 34},
    {"name": "박새", "col": (250, 215, 90), "init": [1, 0, 2, 1], "speed": 58},
    {"name": "명주나비", "col": (240, 130, 190), "init": [1, 1, 0, 2], "speed": 40},
]
ROADS = [((0, .5), (1, .5)), ((.5, 0), (.5, 1)), ((0, .1), (1, .9)), ((.8, 0), (.7, 1))]
TUT_PAGES = 6


def lerp(c1, c2, t):
    t = max(0.0, min(1.0, t))
    return tuple(int(a + (b - a) * t) for a, b in zip(c1, c2))


# ───────────────────────── 유전자 계산 ─────────────────────────
def to_mrna(dna):
    """전사: DNA의 T → mRNA의 U"""
    return dna.replace("T", "U")


def translate(seq):
    """번역: 염기 12개 → 아미노산 4개"""
    return [CODON["".join(seq[c * 3:c * 3 + 3])] for c in range(4)]


def gene_level(seq, aa):
    """형질 단계 = 핵심 아미노산 개수. 중간에 종결 코돈이 생기면 기능 상실(0)."""
    aas = translate(seq)
    if "*" in aas:
        return 0, True
    return aas.count(aa), False


def seq_score(seq, aa):
    lv, broken = gene_level(seq, aa)
    return -1 if broken else lv


def key_codons(aa):
    return [c for c, a in CODON.items() if a == aa]


def make_gene(aa, level):
    """원하는 단계의 유전자를 무작위로 생성 (쉬운 자리와 어려운 자리가 섞이게)"""
    keys = key_codons(aa)
    others = [c for c, a in CODON.items() if a not in (aa, "*")]

    def dist(c):
        return min(sum(x != y for x, y in zip(c, k)) for k in keys)

    while True:
        pos = random.sample(range(4), level)
        cods = [random.choice(keys) if i in pos else random.choice(others) for i in range(4)]
        rest = [dist(c) for i, c in enumerate(cods) if i not in pos]
        if min(rest) == 1 and max(rest) >= 2:
            return list("".join(cods))


# ───────────────────────── 글꼴(한글) ─────────────────────────
def find_korean_font():
    names = ["malgungothic", "applesdgothicneo", "applegothic", "nanumgothic",
             "nanumbarungothic", "notosanscjkkr", "notosanskr", "notosanscjk",
             "gulim", "dotum", "batang", "unbatang", "baekmukgulim"]
    for n in names:
        p = pygame.font.match_font(n)
        if p:
            return p
    for n in pygame.font.get_fonts():
        if any(k in n for k in ("cjk", "nanum", "malgun", "gulim", "hangul", "korean", "gothic")):
            p = pygame.font.match_font(n)
            if p:
                return p
    print("[주의] 한글 글꼴을 찾지 못했습니다. 글자가 깨지면 '나눔고딕'을 설치해 주세요.")
    return None


class Fonts:
    def __init__(self):
        self.path = find_korean_font()
        self.fonts = {}
        self.cache = {}

    def font(self, size, bold=False):
        f = self.fonts.get((size, bold))
        if f is None:
            f = pygame.font.Font(self.path, size)
            f.set_bold(bold)
            self.fonts[(size, bold)] = f
        return f

    def render(self, s, size, color, bold=False):
        key = (s, size, color, bold)
        img = self.cache.get(key)
        if img is None:
            img = self.font(size, bold).render(s, True, color)
            if len(self.cache) > 4000:
                self.cache.clear()
            self.cache[key] = img
        return img


FONTS = None


def text(surf, s, pos, size=16, color=WHITE, bold=False, anchor="topleft", maxw=None):
    s = str(s)
    if maxw:   # 너무 길면 뒤를 잘라 … 표시
        f = FONTS.font(size, bold)
        if f.size(s)[0] > maxw:
            while s and f.size(s + "…")[0] > maxw:
                s = s[:-1]
            s += "…"
    img = FONTS.render(s, size, color, bold)
    rect = img.get_rect(**{anchor: pos})
    surf.blit(img, rect)
    return rect


def wrap_lines(s, size, maxw):
    """글자 폭에 맞춰 줄바꿈"""
    f = FONTS.font(size)
    out = []
    for para in s.split("\n"):
        line = ""
        for ch in para:
            if f.size(line + ch)[0] > maxw and line:
                out.append(line)
                line = ""
            line += ch
        out.append(line)
    return out


def draw_cells(surf, x, y, letters, w=16, gap=1, dim=False, h=None):
    """염기 글자를 색칠한 칸으로 그리기"""
    h = h or w + 4
    for k, ch in enumerate(letters):
        r = pygame.Rect(x + k * (w + gap), y, w, h)
        pygame.draw.rect(surf, (44, 50, 62) if dim else BASE_COL[ch], r, border_radius=4)
        text(surf, ch, r.center, int(w * 0.8), DIM if dim else DARK, not dim, "center")


def button(surf, r, label, enabled=True, kind="normal", size=15):
    mouse = pygame.mouse.get_pos()
    base = {"normal": (58, 66, 84), "go": (60, 150, 90), "warn": (150, 110, 40)}[kind]
    if not enabled:
        base = (42, 48, 60)
    elif r.collidepoint(mouse):
        base = lerp(base, WHITE, 0.15)
    pygame.draw.rect(surf, base, r, border_radius=8)
    text(surf, label, r.center, size, WHITE if enabled else DIM, enabled, "center", r.w - 10)


# ───────────────────────── 효과음(직접 합성) ─────────────────────────
class Sfx:
    def __init__(self):
        self.ok = False
        self.muted = False
        self.s = {}
        try:
            pygame.mixer.init(22050, -16, 1, 512)
            self.rate, _, self.ch = pygame.mixer.get_init()
            self.ok = True
        except pygame.error:
            return
        self.s["click"] = self.make([(880, 0.035)], 0.20)
        self.s["type"] = self.make([(1040, 0.025)], 0.15)
        self.s["apply"] = self.make([(523, 0.07), (659, 0.07), (784, 0.12)], 0.25)
        self.s["bad"] = self.make([(160, 0.18)], 0.25, "square")
        self.s["event"] = self.make([(220, 0.12), (165, 0.12), (110, 0.25)], 0.30, "square")
        self.s["extinct"] = self.make([(330, 0.15), (262, 0.15), (196, 0.15), (131, 0.35)], 0.30)
        self.s["revive"] = self.make([(392, 0.08), (523, 0.08), (659, 0.16)], 0.25)
        self.s["win"] = self.make([(523, 0.12), (659, 0.12), (784, 0.12), (1047, 0.4)], 0.30)
        self.s["catch"] = self.make([(1200, 0.03), (1600, 0.05)], 0.22)
        self.s["mutate"] = self.make([(600, 0.06), (900, 0.06), (600, 0.06), (900, 0.06)], 0.22)
        self.s["go"] = self.make([(392, 0.06), (523, 0.10)], 0.22)

    def make(self, notes, vol, kind="sine"):
        buf = array.array("h")
        for f, d in notes:
            n = int(self.rate * d)
            for i in range(n):
                t = i / self.rate
                env = min(1.0, i / 150) * (1 - i / n)
                v = math.sin(2 * math.pi * f * t)
                if kind == "square":
                    v = 0.6 if v > 0 else -0.6
                val = int(v * env * vol * 32767)
                for _ in range(self.ch):
                    buf.append(val)
        return pygame.mixer.Sound(buffer=buf.tobytes())

    def play(self, name):
        if self.ok and not self.muted:
            self.s[name].play()


# ───────────────────────── 생물 그리기(도형) ─────────────────────────
def draw_creature(surf, kind, x, y, ang, t, sc=1.0):
    dx, dy = math.cos(ang), math.sin(ang)
    col = SPECIES[kind]["col"]
    if kind == 0:      # 금개구리: 동그란 몸 + 눈
        pygame.draw.circle(surf, (20, 60, 50), (x, y), 7 * sc)
        pygame.draw.circle(surf, col, (x, y), 6 * sc)
        pygame.draw.line(surf, (230, 200, 80), (x - dx * 4 * sc, y - dy * 4 * sc),
                         (x + dx * 4 * sc, y + dy * 4 * sc), max(1, int(2 * sc)))
        for s in (-1, 1):
            pygame.draw.circle(surf, WHITE, (x + dx * 4 * sc - dy * 3 * s * sc,
                                             y + dy * 4 * sc + dx * 3 * s * sc), 1.8 * sc)
    elif kind == 1:    # 수달: 길쭉한 몸 + 꼬리
        a = (x - dx * 7 * sc, y - dy * 7 * sc)
        b = (x + dx * 5 * sc, y + dy * 5 * sc)
        tail = (x - dx * 14 * sc, y - dy * 14 * sc)
        pygame.draw.line(surf, (60, 40, 25), tail, a, max(1, int(3 * sc)))
        pygame.draw.line(surf, (60, 40, 25), a, b, int(10 * sc))
        pygame.draw.line(surf, col, a, b, int(7 * sc))
        pygame.draw.circle(surf, (60, 40, 25), b, 5 * sc)
        pygame.draw.circle(surf, lerp(col, WHITE, 0.25), b, 4 * sc)
    elif kind == 2:    # 박새: 삼각형
        p1 = (x + dx * 9 * sc, y + dy * 9 * sc)
        p2 = (x - dx * 6 * sc - dy * 6 * sc, y - dy * 6 * sc + dx * 6 * sc)
        p3 = (x - dx * 6 * sc + dy * 6 * sc, y - dy * 6 * sc - dx * 6 * sc)
        pygame.draw.polygon(surf, col, (p1, p2, p3))
        pygame.draw.polygon(surf, (50, 50, 60), (p1, p2, p3), max(1, int(2 * sc)))
        pygame.draw.circle(surf, (40, 40, 50), (x + dx * 4 * sc, y + dy * 4 * sc), 2.5 * sc)
    else:              # 명주나비: 팔랑이는 날개 두 장
        flap = 0.5 + 0.5 * abs(math.sin(t * 9 + x * 0.1))
        for s in (-1, 1):
            c = (x - dy * 5 * s * flap * sc, y + dx * 5 * s * flap * sc)
            pygame.draw.circle(surf, (120, 50, 90), c, 5.5 * sc)
            pygame.draw.circle(surf, col, c, 4.5 * sc)
        pygame.draw.line(surf, (50, 30, 40), (x - dx * 5 * sc, y - dy * 5 * sc),
                         (x + dx * 5 * sc, y + dy * 5 * sc), max(1, int(2 * sc)))


def draw_invader(surf, x, y, t, sc=1.0):
    """외래종: 보라색 가시 모양 (클릭해서 잡기)"""
    pts = []
    for i in range(12):
        r = (13 if i % 2 == 0 else 6) * sc
        a = t * 1.5 + i * math.pi / 6
        pts.append((x + math.cos(a) * r, y + math.sin(a) * r))
    pygame.draw.polygon(surf, (150, 60, 200), pts)
    pygame.draw.polygon(surf, (60, 20, 90), pts, 2)
    pygame.draw.circle(surf, (255, 220, 255), (x, y), 3 * sc)


# ───────────────────────── 게임 본체 ─────────────────────────
class Game:
    def __init__(self):
        self.sfx = Sfx()
        self.t_anim = 0.0
        self.state = "title"        # title → tutorial → select → play → win/lose
        self.diff = "normal"
        self.tut_page = 0
        self.practice = list("AGG")
        self.pcur = 0
        self.reset()

    # ----- 초기화 -----
    def reset(self, diff=None):
        if diff:
            self.diff = diff
        self.cfg = DIFFS[self.diff]
        self.species = []
        for i, info in enumerate(SPECIES):
            dna = [make_gene(GENES[g]["aa"], info["init"][g]) for g in range(4)]
            self.species.append({"id": i, "n": K * 0.8, "trend": 0.0, "extinct": False,
                                 "dna": dna, "work": [g[:] for g in dna], "agents": []})
        self.stress = [0, 0, 0, 0]
        self.points = self.cfg["start"]
        self.revealed = [self.cfg["reveal"] == "all"] * 4
        self.round = 0
        self.phase = "prep"          # prep(준비) → run(진행) → result(결과)
        self.run_left = 0.0
        self.run_t = 0.0
        self.events = self.edits_used = self.restores = self.reveals = 0
        self.caught = self.spawned = self.muts = 0
        self.time = 0.0
        self.balance = 100.0
        self.sel = 0
        self.cursor = [0, 0]         # 키보드 편집 커서 (유전자, 염기 위치)
        self.paused = False
        self.overlay = None          # None / "help" / "graph"
        self.flash = 0.0
        self.flash_col = WHITE
        self.shake = 0.0
        self.banner = ("", WHITE, 0.0)
        self.logs = []
        self.invaders = []
        self.inv_queue = []
        self.mut_queue = []
        self.mut_marks = []          # [종, 유전자, 염기 위치, 남은 시간]
        self.particles = []
        self.round_info = None
        self.round_start = [0] * 4
        self.round_stat = {}
        self.hover_codon = None
        self.end_reason = ""
        self.hist = []               # 그래프 기록 (시간, 개체 수 4개)
        self.marks = []              # 그래프 표시 (시간, 종류, 값)
        self.rec_t = 0.0
        self.focus = None            # 글 입력 중인 곳: None / "memo" / ("ans", 유전자)
        self.memo = ""               # 자유 메모
        self.compose = ""            # 한글 조합 중인 글자
        self.ans = ["", "", "", ""]  # 정답 입력칸
        self.ans_flash = [0.0] * 4
        self.guessed = [False] * 4   # 정답 입력으로 맞힌 유전자
        self.ans_msg = ("", WHITE)
        self.set_focus(None)
        self.build_bg()
        self.sync_agents()
        self.record()

    def log(self, msg, col=WHITE):
        self.logs.append((msg, col))
        self.logs = self.logs[-40:]

    def record(self):
        self.hist.append((self.time, tuple(0 if sp["extinct"] else sp["n"] for sp in self.species)))

    # ----- 계산 -----
    def level(self, sp, g, work=False):
        return gene_level(sp["work" if work else "dna"][g], GENES[g]["aa"])

    def deficit(self, sp):
        """환경변화 단계보다 형질이 부족한 만큼의 합"""
        return sum(max(0, self.stress[g] - self.level(sp, g)[0]) for g in range(4))

    def excess_gene(self, sp, g, work=False):
        """과잉 적응: 지금 필요한 단계와 타고난 단계 중 큰 값보다 높은 만큼"""
        lv = self.level(sp, g, work)[0]
        return max(0, lv - max(self.stress[g], SPECIES[sp["id"]]["init"][g]))

    def excess(self, sp):
        return sum(self.excess_gene(sp, g) for g in range(4))

    def pending_cost(self):
        return sum(1 for sp in self.species for g in range(4) for i in range(12)
                   if sp["work"][g][i] != sp["dna"][g][i])

    def editing(self):
        return self.pending_cost() > 0

    def calc_balance(self):
        ns = [0 if sp["extinct"] else sp["n"] for sp in self.species]
        mx = max(ns)
        return 100.0 * min(ns) / mx if mx > 0 else 0.0

    def suggestion(self, sp, g):
        """난이도 하: 가장 싸게 고칠 수 있는 코돈 추천 → (코돈 위치, 지금 코돈, 목표 코돈)"""
        aa = GENES[g]["aa"]
        seq = sp["work"][g]
        lv, broken = gene_level(seq, aa)
        if not broken and lv >= self.stress[g]:
            return None
        best = None
        for c in range(4):
            cod = "".join(seq[c * 3:c * 3 + 3])
            a = CODON[cod]
            if a == aa:
                continue
            for k in key_codons(aa):
                d = sum(x != y for x, y in zip(cod, k))
                pri = (0 if a == "*" else 1, d)
                if best is None or pri < best[0]:
                    best = (pri, c, cod, k)
        return best[1:] if best else None

    # ----- 라운드 진행 -----
    def start_game(self, diff):
        self.reset(diff)
        self.state = "play"
        self.start_round()

    def start_round(self):
        """라운드 시작: 환경변화 발생 → 준비 단계"""
        self.round += 1
        v = self.cfg["env"][self.round - 1]
        n = int(v) + (1 if random.random() < v - int(v) else 0)
        cand = [i for i in range(4) if self.stress[i] < MAX_LV]
        random.shuffle(cand)
        kinds = cand[:n]
        while len(kinds) < n and any(self.stress[i] < MAX_LV for i in range(4)):
            kinds.append(random.choice([i for i in range(4) if self.stress[i] < MAX_LV]))
        self.marks.append((self.time, "round", self.round))
        names = []
        for i in kinds:
            if self.stress[i] >= MAX_LV:
                continue
            self.stress[i] += 1
            self.events += 1
            self.points += self.cfg["gain"]
            self.marks.append((self.time, "env", i))
            names.append("%s %d단계" % (STRESS[i]["name"], self.stress[i]))
        col = STRESS[kinds[0]]["col"] if kinds else WHITE
        msg = "라운드 %d · %s" % (self.round, ", ".join(names) if names else "환경변화 없음")
        self.banner = (msg, col, 4.0)
        self.log("라운드 %d: %s (포인트 +%d)" % (self.round, ", ".join(names), self.cfg["gain"] * len(names)), col)
        self.flash, self.flash_col, self.shake = 0.5, col, 0.3
        self.sfx.play("event")
        self.build_bg()
        self.invaders = []
        self.round_info = None
        self.phase = "prep"

    def start_run(self):
        """준비 → 진행 (20초)"""
        if self.editing():
            self.log("편집을 적용(Enter)하거나 취소(Delete)한 뒤 진행하세요.", RED)
            self.sfx.play("bad")
            return
        r = self.round - 1
        n_inv = self.cfg["inv"][r] + self.stress[2]
        self.inv_queue = sorted(random.uniform(0.5, RUN_TIME - 4) for _ in range(n_inv))
        self.mut_queue = sorted(random.uniform(3, RUN_TIME - 3) for _ in range(self.cfg["mut"][r]))
        self.round_start = [0 if sp["extinct"] else sp["n"] for sp in self.species]
        self.round_stat = {"caught": 0, "spawned": 0, "muts": []}
        self.phase = "run"
        self.run_left = RUN_TIME
        self.run_t = 0.0
        self.sfx.play("go")

    def end_run(self):
        escaped = len(self.invaders)
        self.invaders = []
        self.phase = "result"
        st = self.round_stat
        self.round_info = {"start": self.round_start,
                           "end": [0 if sp["extinct"] else sp["n"] for sp in self.species],
                           "ext": [sp["extinct"] for sp in self.species],
                           "caught": st["caught"], "spawned": st["spawned"],
                           "escaped": escaped, "muts": st["muts"]}
        parts = []
        for i, info in enumerate(SPECIES):
            if self.round_info["ext"][i]:
                parts.append("%s 멸종" % info["name"])
            else:
                parts.append("%s %+d" % (info["name"], round(self.round_info["end"][i]) - round(self.round_start[i])))
        self.log("R%d 결과: %s" % (self.round, ", ".join(parts)), WHITE)
        self.log("R%d 외래종 %d/%d 잡음 · 돌연변이 %d회" % (self.round, st["caught"], st["spawned"], len(st["muts"])), GRAY)
        self.record()

    def next_step(self):
        """Space / 진행 버튼"""
        if self.phase == "prep":
            self.start_run()
        elif self.phase == "result":
            if self.round >= ROUNDS:
                self.finish()
            else:
                self.start_round()

    def finish(self):
        self.balance = self.calc_balance()
        ext = sum(sp["extinct"] for sp in self.species)
        if ext == 0 and self.balance >= self.cfg["win"]:
            self.state = "win"
            self.sfx.play("win")
        else:
            self.state = "lose"
            if ext:
                self.end_reason = "6라운드를 버텼지만 %d종이 멸종한 상태입니다." % ext
            else:
                self.end_reason = "6라운드를 버텼지만 균형도 %d%%로 목표 %d%%에 못 미쳤습니다." % (
                    self.balance, self.cfg["win"])

    # ----- 환경 복원 · 핵심 공개 -----
    def restore(self, i):
        """환경 복원: 포인트를 써서 환경변화를 1단계 낮춤"""
        if self.stress[i] <= 0:
            return
        if self.points < RESTORE_COST:
            self.log("%s에는 포인트 %d가 필요합니다." % (STRESS[i]["fix"], RESTORE_COST), RED)
            self.sfx.play("bad")
            return
        self.points -= RESTORE_COST
        self.stress[i] -= 1
        self.restores += 1
        self.marks.append((self.time, "restore", i))
        self.flash, self.flash_col = 0.4, GREEN
        self.log("%s → %s %d단계 (포인트 -%d)" % (STRESS[i]["fix"], STRESS[i]["name"], self.stress[i],
                                                RESTORE_COST), GREEN)
        self.sfx.play("revive")
        self.build_bg()

    def reveal(self, g):
        """중급: 포인트로 유전자의 핵심 아미노산 공개"""
        if self.cfg["reveal"] != "buy" or self.revealed[g]:
            return
        if self.points < REVEAL_COST:
            self.log("핵심 공개에는 포인트 %d가 필요합니다." % REVEAL_COST, RED)
            self.sfx.play("bad")
            return
        self.points -= REVEAL_COST
        self.revealed[g] = True
        self.reveals += 1
        self.log("%s 유전자의 핵심은 %s입니다." % (GENES[g]["name"], GENES[g]["aa_kr"]), GENES[g]["col"])
        self.sfx.play("apply")

    # ----- 메모장 · 정답 입력 -----
    def set_focus(self, f):
        self.focus = f
        self.compose = ""
        try:
            if f:
                pygame.key.start_text_input()
                r = self.memo_rect() if f == "memo" else self.ans_rect(f[1])
                pygame.key.set_text_input_rect(r)
            else:
                pygame.key.stop_text_input()
        except pygame.error:
            pass

    def submit_answer(self, g):
        raw = self.ans[g].strip()
        if not raw or self.revealed[g]:
            return
        aa = parse_aa(raw)
        if aa is None:
            self.ans_msg = ("'%s'은(는) 알 수 없어요. 예: Pro · 프롤린 · CCA" % raw, YELLOW)
            self.sfx.play("bad")
            return
        if aa == "*":
            self.ans_msg = ("종결 코돈은 답이 될 수 없어요.", YELLOW)
            self.sfx.play("bad")
            return
        if self.points < 1:
            self.ans_msg = ("포인트가 0이라 제출할 수 없어요.", RED)
            self.sfx.play("bad")
            return
        gene = GENES[g]
        if aa == gene["aa"]:
            self.points += 1
            self.revealed[g] = True
            self.guessed[g] = True
            self.ans[g] = AA3[aa]
            self.ans_msg = ("정답! %s의 핵심은 %s (+1P)" % (gene["name"], AA3[aa]), GREEN)
            self.log("정답: %s 유전자의 핵심은 %s" % (gene["name"], gene["aa_kr"]), gene["col"])
            self.sfx.play("win")
            self.set_focus(None)
        else:
            self.points -= 1
            self.ans_flash[g] = 0.8
            if self.memo and not self.memo.endswith("\n"):
                self.memo += "\n"
            self.memo += "%s ≠ %s\n" % (gene["name"], AA3[aa])
            self.ans_msg = ("오답: %s의 핵심은 %s가 아니에요 (-1P)" % (gene["name"], AA3[aa]), RED)
            self.ans[g] = ""
            self.sfx.play("bad")

    def handle_typing(self, e):
        """메모장·정답칸에 글을 쓰는 동안의 입력. 처리했으면 True"""
        if e.type == pygame.TEXTINPUT:
            if self.focus == "memo":
                if len(self.memo) < 3000:
                    self.memo += e.text
            else:
                g = self.focus[1]
                if len(self.ans[g]) < 12:
                    self.ans[g] += e.text
            self.compose = ""
            return True
        if e.type == pygame.TEXTEDITING:
            self.compose = e.text
            return True
        if e.type != pygame.KEYDOWN:
            return False
        k = e.key
        if k == pygame.K_ESCAPE:
            self.set_focus(None)
        elif k == pygame.K_BACKSPACE:
            if not self.compose:
                if self.focus == "memo":
                    self.memo = self.memo[:-1]
                else:
                    g = self.focus[1]
                    self.ans[g] = self.ans[g][:-1]
        elif k in (pygame.K_RETURN, pygame.K_KP_ENTER):
            if self.focus == "memo":
                self.memo += "\n"
            else:
                self.submit_answer(self.focus[1])
        elif k in (pygame.K_TAB, pygame.K_DOWN, pygame.K_UP) and self.focus != "memo":
            step = -1 if (k == pygame.K_UP or (e.mod & pygame.KMOD_SHIFT)) else 1
            g = self.focus[1]
            for _ in range(4):
                g = (g + step) % 4
                if not self.revealed[g]:
                    self.set_focus(("ans", g))
                    break
        return True

    # ----- 외래종 · 돌연변이 -----
    def spawn_invader(self):
        alive = [sp["id"] for sp in self.species if not sp["extinct"]]
        if not alive:
            return
        side = random.randrange(4)
        x = [random.uniform(0, FW), random.uniform(0, FW), 4, FW - 4][side]
        y = [4, FH - 4, random.uniform(0, FH), random.uniform(0, FH)][side]
        a = math.atan2(FH / 2 - y, FW / 2 - x)
        self.invaders.append({"x": x, "y": y, "a": a, "t": random.choice(alive), "age": 0.0})
        self.spawned += 1
        self.round_stat["spawned"] += 1

    def catch(self, pos):
        """생태계 화면 클릭 → 가까운 외래종 잡기"""
        lx, ly = pos[0] - FIELD.x, pos[1] - FIELD.y
        best = None
        for inv in self.invaders:
            d = math.hypot(inv["x"] - lx, inv["y"] - ly)
            if d < 22 and (best is None or d < best[0]):
                best = (d, inv)
        if not best:
            return False
        inv = best[1]
        self.invaders.remove(inv)
        self.points += CATCH_POINTS
        self.caught += 1
        self.round_stat["caught"] += 1
        for _ in range(14):
            a = random.uniform(0, 6.28)
            v = random.uniform(40, 140)
            self.particles.append([inv["x"], inv["y"], math.cos(a) * v, math.sin(a) * v, 0.5,
                                   random.choice([(200, 120, 255), (255, 230, 255), YELLOW])])
        self.particles.append(["+%d" % CATCH_POINTS, inv["x"], inv["y"] - 10, 0.8])
        self.sfx.play("catch")
        return True

    def mutate(self):
        """돌연변이: 한 종의 염기 1개가 저절로 바뀜 (난이도에 따라 좋거나 나쁠 확률이 다름)"""
        alive = [sp for sp in self.species if not sp["extinct"]]
        if not alive:
            return
        sp = random.choice(alive)
        pools = {"good": [], "bad": [], "same": []}
        for g in range(4):
            aa = GENES[g]["aa"]
            old = seq_score(sp["dna"][g], aa)
            for i in range(12):
                for b in BASES:
                    if b == sp["dna"][g][i]:
                        continue
                    new = sp["dna"][g][:]
                    new[i] = b
                    d = seq_score(new, aa) - old
                    pools["good" if d > 0 else "bad" if d < 0 else "same"].append((g, i, b, d))
        pg, pb = self.cfg["mut_bias"]
        r = random.random()
        pool = pools["good"] if r < pg else (pools["bad"] if r < pg + pb else pools["same"])
        if not pool:
            pool = pools["good"] + pools["bad"] + pools["same"]
        g, i, b, d = random.choice(pool)
        c = i // 3
        old_cod = "".join(sp["dna"][g][c * 3:c * 3 + 3])
        before = self.level(sp, g)[0]
        old_b = sp["dna"][g][i]
        sp["dna"][g][i] = b
        if sp["work"][g][i] == old_b:
            sp["work"][g][i] = b
        new_cod = "".join(sp["dna"][g][c * 3:c * 3 + 3])
        after, broken = self.level(sp, g)
        name = SPECIES[sp["id"]]["name"]
        res = "기능 상실!" if broken else "%d→%d단계" % (before, after)
        col = GREEN if d > 0 else (RED if d < 0 else GRAY)
        self.banner = ("돌연변이! %s %s %s→%s (%s→%s) %s" % (
            name, GENES[g]["name"], old_cod, new_cod, AA3[CODON[old_cod]], AA3[CODON[new_cod]], res),
            MUT_COL, 3.5)
        self.log("돌연변이: %s %s %s→%s, %s" % (name, GENES[g]["name"], old_cod, new_cod, res), col)
        self.mut_marks.append([sp["id"], g, i, 6.0])
        for a in random.sample(sp["agents"], min(3, len(sp["agents"]))):
            a[3] = 6.0
        self.muts += 1
        self.round_stat["muts"].append(d)
        self.sfx.play("mutate")

    # ----- 편집 -----
    def set_base(self, g, i, b):
        self.species[self.sel]["work"][g][i] = b
        c = i // 3
        self.hover_codon = "".join(self.species[self.sel]["work"][g][c * 3:c * 3 + 3])

    def move_cursor(self, step):
        idx = self.cursor[0] * 12 + self.cursor[1] + step
        idx = max(0, min(47, idx))
        self.cursor = [idx // 12, idx % 12]

    def apply_edits(self):
        cost = self.pending_cost()
        if cost == 0:
            return
        if cost > self.points:
            self.log("포인트가 부족합니다. (필요 %d / 보유 %d)" % (cost, self.points), RED)
            self.sfx.play("bad")
            return
        if self.cfg["reveal"] == "all":   # 난이도 하: 종결 코돈이 있으면 적용을 막아 줌
            for sp in self.species:
                for g in range(4):
                    if sp["work"][g] != sp["dna"][g] and "*" in translate(sp["work"][g]):
                        self.log("%s %s 유전자에 종결 코돈이 있습니다." % (
                            SPECIES[sp["id"]]["name"], GENES[g]["name"]), RED)
                        self.sfx.play("bad")
                        return
        good = True
        for sp in self.species:
            name = SPECIES[sp["id"]]["name"]
            for g in range(4):
                if sp["work"][g] == sp["dna"][g]:
                    continue
                before, _ = self.level(sp, g)
                sp["dna"][g] = sp["work"][g][:]
                after, broken = self.level(sp, g)
                if broken:
                    self.log("%s %s: 종결 코돈 발생! 기능 상실" % (name, GENES[g]["name"]), RED)
                    good = False
                else:
                    col = GREEN if after > before else (GRAY if after == before else RED)
                    self.log("%s %s: %d단계 → %d단계" % (name, GENES[g]["name"], before, after), col)
                    good = good and after >= before
        self.points -= cost
        self.edits_used += cost
        self.sfx.play("apply" if good else "bad")

    def revert_edits(self):
        for sp in self.species:
            sp["work"] = [g[:] for g in sp["dna"]]

    # ----- 매 프레임 갱신 -----
    def update(self, dt):
        self.t_anim += dt
        self.flash = max(0.0, self.flash - dt)
        self.shake = max(0.0, self.shake - dt)
        self.banner = (self.banner[0], self.banner[1], max(0.0, self.banner[2] - dt))
        for m in self.mut_marks:
            m[3] -= dt
        self.mut_marks = [m for m in self.mut_marks if m[3] > 0]
        for p in self.particles:
            if isinstance(p[0], str):
                p[2] -= 30 * dt
                p[3] -= dt
            else:
                p[0] += p[2] * dt
                p[1] += p[3] * dt
                p[4] -= dt
        self.particles = [p for p in self.particles if (p[3] if isinstance(p[0], str) else p[4]) > 0]
        for sp in self.species:
            for a in sp["agents"]:
                a[3] = max(0.0, a[3] - dt)
        self.ans_flash = [max(0.0, f - dt) for f in self.ans_flash]
        if self.state != "play" or self.overlay or self.paused:
            if self.state in ("title", "tutorial", "select"):
                self.move_agents(dt)
            return
        self.move_agents(dt)
        if self.phase != "run" or self.editing():   # 준비·결과 단계, 편집 중에는 시간이 멈춤
            return
        self.time += dt
        self.run_t += dt
        self.run_left -= dt
        while self.inv_queue and self.inv_queue[0] <= self.run_t:
            self.inv_queue.pop(0)
            self.spawn_invader()
        while self.mut_queue and self.mut_queue[0] <= self.run_t:
            self.mut_queue.pop(0)
            self.mutate()
        self.move_invaders(dt)

        # 개체 수 변화: 번식(로지스틱) - 환경 부적응 - 외래종 공격 (- 먹이사슬)
        web = self.cfg["web"]
        alive_n = [0.0 if sp["extinct"] else sp["n"] for sp in self.species]
        inv_cnt = [0, 0, 0, 0]
        for inv in self.invaders:
            inv_cnt[inv["t"]] += 1
        for sp in self.species:
            i = sp["id"]
            name = SPECIES[i]["name"]
            d = self.deficit(sp)
            if sp["extinct"]:
                if d < 3:    # 형질을 고쳐 주면 보전센터 개체로 복원
                    sp["extinct"], sp["n"] = False, 6.0
                    self.log("%s 복원 성공! 다시 번식합니다." % name, GREEN)
                    self.sfx.play("revive")
                continue
            death = 0.05 * d + 0.025 * d * d
            ex = self.excess(sp)                      # 과잉 적응: 번식 느려지고 최대 개체 수 감소
            k_ex = self.cfg["excess"]
            grow = R_GROW * max(0.2, 1 - k_ex * ex)
            cap = K * max(0.3, 1 - k_ex * ex)
            if web:
                if i in PREY_OF:
                    cap *= 0.4 + 0.6 * alive_n[PREY_OF[i]] / K
                if i in PRED_OF:
                    death += 0.06 * alive_n[PRED_OF[i]] / K
            dn = sp["n"] * (grow * (1 - sp["n"] / cap) - death) - inv_cnt[i] * self.cfg["inv_dmg"]
            sp["n"] = max(0.0, sp["n"] + dn * dt)
            sp["trend"] = dn
            if sp["n"] < 2.0:
                sp["extinct"], sp["n"], sp["trend"] = True, 0.0, 0.0
                self.log("%s 멸종! DNA를 고치면 되살릴 수 있습니다." % name, RED)
                self.sfx.play("extinct")
                self.flash, self.flash_col = 0.5, RED
                for inv in self.invaders:
                    if inv["t"] == i:
                        alive = [s["id"] for s in self.species if not s["extinct"]]
                        if alive:
                            inv["t"] = random.choice(alive)

        self.sync_agents()
        self.rec_t += dt
        if self.rec_t >= 0.5:
            self.rec_t = 0.0
            self.record()
        self.balance = self.calc_balance()
        if sum(sp["extinct"] for sp in self.species) >= 2:
            self.state, self.end_reason = "lose", "두 종 이상이 멸종해 생물 다양성이 무너졌습니다."
            self.record()
            return
        if self.run_left <= 0:
            self.end_run()

    def sync_agents(self):
        for sp in self.species:
            target = 0 if sp["extinct"] else int(math.ceil(sp["n"] / 3))
            ag = sp["agents"]
            while len(ag) < target:
                ag.append([random.uniform(20, FW - 20), random.uniform(20, FH - 20), random.uniform(0, 6.28), 0.0])
            while len(ag) > target:
                ag.pop(random.randrange(len(ag)))

    def move_agents(self, dt):
        for sp in self.species:
            speed = SPECIES[sp["id"]]["speed"]
            for a in sp["agents"]:
                self._wander(a, speed, dt)

    def move_invaders(self, dt):
        """외래종은 노리는 종의 개체 쪽으로 다가감"""
        sp_by = {sp["id"]: sp for sp in self.species}
        for inv in self.invaders:
            inv["age"] += dt
            ag = sp_by[inv["t"]]["agents"]
            if ag:
                tgt = min(ag, key=lambda a: (a[0] - inv["x"]) ** 2 + (a[1] - inv["y"]) ** 2)
                want = math.atan2(tgt[1] - inv["y"], tgt[0] - inv["x"])
                diff = (want - inv["a"] + math.pi) % (2 * math.pi) - math.pi
                inv["a"] += max(-3 * dt, min(3 * dt, diff)) + random.uniform(-1.5, 1.5) * dt
            sp = self.cfg["inv_speed"]
            inv["x"] = max(10, min(FW - 10, inv["x"] + math.cos(inv["a"]) * sp * dt))
            inv["y"] = max(10, min(FH - 10, inv["y"] + math.sin(inv["a"]) * sp * dt))

    @staticmethod
    def _wander(a, speed, dt):
        a[2] += random.uniform(-2.5, 2.5) * dt
        a[0] += math.cos(a[2]) * speed * dt
        a[1] += math.sin(a[2]) * speed * dt
        if a[0] < 12 or a[0] > FW - 12:
            a[2] = math.pi - a[2]
            a[0] = max(12, min(FW - 12, a[0]))
        if a[1] < 12 or a[1] > FH - 12:
            a[2] = -a[2]
            a[1] = max(12, min(FH - 12, a[1]))

    # ----- 배경(환경변화에 따라 달라짐) -----
    def build_bg(self):
        heat, frag, _, pol = self.stress
        s = pygame.Surface(FIELD.size)
        grass = lerp((96, 166, 88), (196, 172, 96), heat / 4)        # 온난화: 메마른 색
        grass = lerp(grass, (112, 116, 104), pol / 4 * 0.6)          # 오염: 잿빛
        s.fill(grass)
        rng = random.Random(11)
        for _ in range(70):
            c = lerp(grass, (0, 0, 0) if rng.random() < 0.5 else WHITE, 0.07)
            pygame.draw.ellipse(s, c, (rng.randint(-40, FW - 20), rng.randint(-20, FH - 10),
                                       rng.randint(40, 120), rng.randint(20, 60)))
        k = 1 - 0.17 * heat                                           # 연못: 마르고 탁해짐
        pond = pygame.Rect(0, 0, int(200 * k), int(110 * k))
        pond.center = (int(FW * 0.76), int(FH * 0.28))
        pygame.draw.ellipse(s, lerp(grass, (90, 70, 40), 0.5), pond.inflate(16, 12))
        pygame.draw.ellipse(s, lerp((84, 160, 220), (92, 100, 66), pol / 4), pond)
        for i in range(14):                                           # 나무: 온난화로 시듦
            x, y, r = rng.randint(20, FW - 20), rng.randint(20, FH - 20), rng.randint(12, 20)
            col = (150, 115, 60) if i < heat * 3 else (40, 120, 62)
            pygame.draw.circle(s, lerp(grass, (0, 0, 0), 0.3), (x + 4, y + 5), r)
            pygame.draw.circle(s, col, (x, y), r)
            pygame.draw.circle(s, lerp(col, WHITE, 0.15), (x - r // 3, y - r // 3), r // 2)
        for _ in range(pol * 4):                                      # 오염 웅덩이
            x, y = rng.randint(30, FW - 80), rng.randint(30, FH - 40)
            pygame.draw.ellipse(s, (58, 48, 70), (x, y, rng.randint(40, 80), rng.randint(20, 36)))
            pygame.draw.ellipse(s, (120, 150, 80), (x + 8, y + 5, 16, 7))
        for (ax, ay), (bx, by) in ROADS[:frag]:                       # 도로: 서식지 단편화
            a, b = (ax * FW, ay * FH), (bx * FW, by * FH)
            pygame.draw.line(s, (52, 54, 60), a, b, 26)
            pygame.draw.line(s, (84, 86, 92), a, b, 20)
            length = math.hypot(b[0] - a[0], b[1] - a[1])
            ux, uy = (b[0] - a[0]) / length, (b[1] - a[1]) / length
            d = 0
            while d < length:
                pygame.draw.line(s, (235, 215, 110), (a[0] + ux * d, a[1] + uy * d),
                                 (a[0] + ux * (d + 14), a[1] + uy * (d + 14)), 2)
                d += 30
        ov = pygame.Surface(FIELD.size, pygame.SRCALPHA)
        if heat:
            ov.fill((255, 110, 30, 16 * heat))
            s.blit(ov, (0, 0))
        if pol:
            ov.fill((50, 50, 55, 16 * pol))
            s.blit(ov, (0, 0))
        self.bg = s

    # ----- 화면 위치 계산 -----
    @staticmethod
    def card_rect(i):
        return pygame.Rect(CARD_X, 78 + i * 102, CARD_W, CARD_H)

    @staticmethod
    def restore_rect(i):
        return pygame.Rect(ENVP.right - 116, ENVP.y + 40 + i * 89 + 22, 100, 44)

    @staticmethod
    def tab_rect(i):
        return pygame.Rect(EDIT.x + 10 + i * 112, EDIT.y + 8, 106, 34)

    @staticmethod
    def apply_rect():
        return pygame.Rect(EDIT.right - 352, EDIT.y + 8, 220, 34)

    @staticmethod
    def revert_rect():
        return pygame.Rect(EDIT.right - 124, EDIT.y + 8, 114, 34)

    @staticmethod
    def gene_y(g):
        return EDIT.y + 52 + g * 86

    @staticmethod
    def base_rect(g, i):
        x = EDIT.x + 176 + (i // 3 + 1) * 112 + (i % 3) * 34
        return pygame.Rect(x, Game.gene_y(g) + 4, 32, 38)

    @staticmethod
    def reveal_rect(g):
        return pygame.Rect(EDIT.x + 14, Game.gene_y(g) + 56, 140, 22)

    @staticmethod
    def phase_rect():
        return pygame.Rect(SIDE.x, SIDE.y + 262, SIDE.w, 54)

    @staticmethod
    def memo_rect():
        return pygame.Rect(MEMO.x + 10, MEMO.y + 40, MEMO.w - 20, 470)

    @staticmethod
    def ans_rect(g):
        return pygame.Rect(MEMO.x + 84, MEMO.y + 574 + g * 48, MEMO.w - 94, 38)

    @staticmethod
    def practice_rect(k):
        return pygame.Rect(TUT.x + 330 + k * 62, TUT.y + 190, 54, 64)

    @staticmethod
    def tut_btn(which):
        x = {"prev": TUT.x + 30, "skip": TUT.centerx - 90, "next": TUT.right - 210}[which]
        return pygame.Rect(x, TUT.bottom - 92, 180, 42)

    @staticmethod
    def diff_rect(k):
        return pygame.Rect(W // 2 - 510 + k * 350, 280, 320, 380)

    # ----- 튜토리얼 넘기기 -----
    def open_tutorial(self):
        self.tut_page = 0
        self.practice = list("AGG")
        self.pcur = 0

    def tut_close(self):
        if self.state == "tutorial":
            self.state = "select"
        else:
            self.overlay = None

    def tut_next(self):
        if self.tut_page >= TUT_PAGES - 1:
            self.tut_close()
        else:
            self.tut_page += 1
        self.sfx.play("click")

    def tut_prev(self):
        self.tut_page = max(0, self.tut_page - 1)
        self.sfx.play("click")

    def key_visible(self, g):
        return self.state == "play" and self.revealed[g]

    # ----- 입력 -----
    def handle(self, e):
        if self.state == "play" and self.focus and self.handle_typing(e):
            return True
        in_tut = self.state == "tutorial" or (self.state == "play" and self.overlay == "help")
        sel_keys = {pygame.K_1: 0, pygame.K_2: 1, pygame.K_3: 2, pygame.K_KP1: 0, pygame.K_KP2: 1, pygame.K_KP3: 2}
        if e.type == pygame.KEYDOWN:
            k = e.key
            if k == pygame.K_ESCAPE:
                if self.state == "play" and self.overlay:
                    self.overlay = None
                    return True
                return False
            if k == pygame.K_m:
                self.sfx.muted = not self.sfx.muted
            if self.state == "title":
                if k == pygame.K_SPACE:
                    self.state = "tutorial"
                    self.open_tutorial()
                    self.sfx.play("apply")
            elif in_tut:
                practice = self.tut_page == 3
                if practice and k in BASE_KEYS:
                    self.practice[self.pcur] = BASES[BASE_KEYS[k]]
                    self.pcur = min(2, self.pcur + 1)
                    self.sfx.play("apply" if CODON["".join(self.practice)] == "K" else "type")
                elif practice and k in (pygame.K_LEFT, pygame.K_RIGHT):
                    self.pcur = max(0, min(2, self.pcur + (1 if k == pygame.K_RIGHT else -1)))
                elif k in (pygame.K_RIGHT, pygame.K_SPACE, pygame.K_RETURN):
                    self.tut_next()
                elif k in (pygame.K_LEFT, pygame.K_BACKSPACE):
                    self.tut_prev()
                elif k in (pygame.K_s, pygame.K_h):
                    self.tut_close()
            elif self.state == "select":
                if k in sel_keys:
                    self.start_game(("easy", "normal", "hard")[sel_keys[k]])
            elif self.state in ("win", "lose"):
                if k == pygame.K_r:
                    self.start_game(self.diff)
                elif k == pygame.K_d:
                    self.state = "select"
                elif k == pygame.K_q:
                    return False
            elif self.overlay == "graph":
                if k in (pygame.K_v, pygame.K_SPACE):
                    self.overlay = None
            else:
                sp = self.species[self.sel]
                g, i = self.cursor
                if k in BASE_KEYS:                   # A T G C  또는  1 2 3 4
                    self.set_base(g, i, BASES[BASE_KEYS[k]])
                    self.move_cursor(1)
                    self.sfx.play("type")
                elif k == pygame.K_LEFT:
                    self.move_cursor(-1)
                elif k == pygame.K_RIGHT:
                    self.move_cursor(1)
                elif k == pygame.K_UP:
                    self.cursor[0] = max(0, g - 1)
                elif k == pygame.K_DOWN:
                    self.cursor[0] = min(3, g + 1)
                elif k == pygame.K_BACKSPACE:       # 한 칸 왼쪽으로 가며 원래대로
                    self.move_cursor(-1)
                    g, i = self.cursor
                    sp["work"][g][i] = sp["dna"][g][i]
                elif k == pygame.K_DELETE:
                    self.revert_edits()
                elif k == pygame.K_TAB:
                    step = -1 if (e.mod & pygame.KMOD_SHIFT) else 1
                    self.sel = (self.sel + step) % 4
                    self.sfx.play("click")
                elif k in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    self.apply_edits()
                elif k == pygame.K_SPACE:
                    self.next_step()
                elif k == pygame.K_p and self.phase == "run":
                    self.paused = not self.paused
                elif k == pygame.K_h:
                    self.overlay = "help"
                    self.open_tutorial()
                elif k == pygame.K_v:
                    self.overlay = "graph"
                elif k == pygame.K_n and self.cfg["reveal"] != "all":
                    self.set_focus("memo")
                if self.cursor != [g, i] or k in BASE_KEYS:
                    c = self.cursor[1] // 3
                    self.hover_codon = "".join(sp["work"][self.cursor[0]][c * 3:c * 3 + 3])
        elif e.type == pygame.MOUSEMOTION and self.state == "play" and not self.overlay:
            sp = self.species[self.sel]
            for g in range(4):
                for i in range(12):
                    if self.base_rect(g, i).collidepoint(e.pos):
                        c = i // 3
                        self.hover_codon = "".join(sp["work"][g][c * 3:c * 3 + 3])
        elif e.type == pygame.MOUSEBUTTONDOWN and e.button in (1, 3):
            direction = 1 if e.button == 1 else -1
            if in_tut:
                if self.tut_btn("next").collidepoint(e.pos):
                    self.tut_next()
                elif self.tut_btn("prev").collidepoint(e.pos) and self.tut_page > 0:
                    self.tut_prev()
                elif self.tut_btn("skip").collidepoint(e.pos):
                    self.tut_close()
                elif self.tut_page == 3:
                    for j in range(3):
                        if self.practice_rect(j).collidepoint(e.pos):
                            cur = BASES.index(self.practice[j])
                            self.practice[j] = BASES[(cur + direction) % 4]
                            self.pcur = j
                            self.sfx.play("apply" if CODON["".join(self.practice)] == "K" else "type")
            elif self.state == "select":
                for j, d in enumerate(("easy", "normal", "hard")):
                    if self.diff_rect(j).collidepoint(e.pos):
                        self.start_game(d)
            elif self.state == "play":
                if self.overlay == "graph":
                    self.overlay = None
                else:
                    self.click(e.pos, direction)
        return True

    def click(self, pos, direction):
        if self.cfg["reveal"] != "all":      # 메모장 · 정답칸 클릭
            if self.memo_rect().collidepoint(pos):
                self.set_focus("memo")
                return
            for g in range(4):
                if self.ans_rect(g).collidepoint(pos):
                    if not self.revealed[g]:
                        self.set_focus(("ans", g))
                    return
        if self.focus:
            self.set_focus(None)
        if FIELD.collidepoint(pos) and self.phase == "run" and not self.paused:
            if self.catch(pos):
                return
        for i in range(4):
            if self.card_rect(i).collidepoint(pos) or self.tab_rect(i).collidepoint(pos):
                self.sel = i
                self.sfx.play("click")
                return
            if self.restore_rect(i).collidepoint(pos):
                self.restore(i)
                return
            if self.cfg["reveal"] == "buy" and not self.revealed[i] and self.reveal_rect(i).collidepoint(pos):
                self.reveal(i)
                return
        sp = self.species[self.sel]
        for g in range(4):
            for i in range(12):
                if self.base_rect(g, i).collidepoint(pos):
                    self.cursor = [g, i]
                    cur = BASES.index(sp["work"][g][i])
                    self.set_base(g, i, BASES[(cur + direction) % 4])
                    self.sfx.play("type")
                    return
        if self.apply_rect().collidepoint(pos):
            self.apply_edits()
        elif self.revert_rect().collidepoint(pos):
            self.revert_edits()
            self.sfx.play("click")
        elif self.phase_rect().collidepoint(pos):
            self.next_step()

    # ----- 그리기 -----
    def draw(self, s):
        s.fill(DARK)
        self.draw_top(s)
        self.draw_field(s)
        self.draw_cards(s)
        self.draw_env(s)
        self.draw_editor(s)
        self.draw_side(s)
        self.draw_memo(s)
        if self.state == "title":
            self.draw_title(s)
        elif self.state == "tutorial" or (self.state == "play" and self.overlay == "help"):
            self.draw_tutorial(s)
        elif self.state == "select":
            self.draw_select(s)
        elif self.state == "play" and self.overlay == "graph":
            self.dim(s)
            self.draw_graph(s, pygame.Rect(200, 130, 1200, 600))
            text(s, "V · Space · 클릭으로 닫기", (W // 2, 750), 18, YELLOW, True, "midtop")
        elif self.state in ("win", "lose"):
            self.draw_end(s)

    @staticmethod
    def dim(s, alpha=215):
        ov = pygame.Surface((W, H), pygame.SRCALPHA)
        ov.fill((10, 14, 20, alpha))
        s.blit(ov, (0, 0))

    def draw_top(self, s):
        text(s, "에코 에디터", (20, 12), 24, WHITE, True)
        text(s, "DNA로 지키는 생태계", (22, 44), 13, GRAY)
        # 라운드 표시
        text(s, "라운드 %d / %d" % (max(1, self.round), ROUNDS), (230, 12), 18, WHITE, True)
        for r in range(ROUNDS):
            c = (244 + r * 22, 50)
            done = r < self.round - 1 or (r == self.round - 1 and self.phase == "result")
            now = r == self.round - 1 and not done
            pygame.draw.circle(s, GREEN if done else (YELLOW if now else (52, 60, 76)), c, 7)
        ph = {"prep": ("준비 단계", YELLOW), "run": ("진행 %d초" % math.ceil(max(0, self.run_left)), GREEN),
              "result": ("라운드 결과", WHITE)}[self.phase]
        if self.state == "play" or self.state in ("win", "lose"):
            text(s, ph[0], (390, 15), 15, ph[1], True)
        # 균형도 바
        bar = pygame.Rect(560, 24, 440, 22)
        pygame.draw.rect(s, (40, 46, 58), bar, border_radius=8)
        b = self.balance
        col = lerp(RED, YELLOW, b / 60) if b < 60 else lerp(YELLOW, GREEN, (b - 60) / 30)
        if b > 0:
            pygame.draw.rect(s, col, (bar.x, bar.y, int(bar.w * b / 100), bar.h), border_radius=8)
        mx = bar.x + int(bar.w * self.cfg["win"] / 100)
        pygame.draw.line(s, WHITE, (mx, bar.y - 4), (mx, bar.bottom + 4), 2)
        text(s, "균형도 %d%%" % b, bar.center, 15, DARK if b > 45 else WHITE, True, "center")
        text(s, "목표 %d%%" % self.cfg["win"], (mx, bar.y - 4), 11, GRAY, False, "midbottom")
        text(s, "가장 적은 종 ÷ 가장 많은 종 · 6라운드 끝에 목표 이상 + 멸종 0", (bar.centerx, 50), 12, GRAY,
             False, "midtop")
        # 포인트와 안내
        text(s, "편집 포인트", (1040, 10), 13, GRAY)
        text(s, str(self.points), (1040, 26), 30, YELLOW, True)
        text(s, "H 도움말 · V 그래프 · P 일시정지 · M 음소거%s · F11 전체화면" % (" (꺼짐)" if self.sfx.muted else ""),
             (W - 14, 14), 12, GRAY, False, "topright")
        text(s, "난이도 %s · 잡은 외래종 %d · 돌연변이 %d" % (self.cfg["name"], self.caught, self.muts),
             (W - 14, 36), 12, GRAY, False, "topright")

    def draw_field(self, s):
        ox = oy = 0
        if self.shake > 0:
            ox, oy = random.randint(-3, 3), random.randint(-3, 3)
        f = pygame.Surface(FIELD.size)
        f.blit(self.bg, (0, 0))
        t = self.t_anim
        if self.stress[0]:   # 온난화: 이글거리는 햇빛
            glow = pygame.Surface((240, 240), pygame.SRCALPHA)
            a = 22 * self.stress[0] + int(12 * math.sin(t * 3))
            pygame.draw.circle(glow, (255, 200, 80, max(0, a)), (120, 120), 120)
            pygame.draw.circle(glow, (255, 230, 150, max(0, a + 20)), (120, 120), 65)
            f.blit(glow, (-100, -100))
        for sp in self.species:
            for a in sp["agents"]:
                if a[3] > 0:   # 돌연변이 개체: 분홍 고리
                    pygame.draw.circle(f, MUT_COL, (a[0], a[1]), 12 + 2 * math.sin(t * 8), 2)
                draw_creature(f, sp["id"], a[0], a[1], a[2], t)
        for inv in self.invaders:
            draw_invader(f, inv["x"], inv["y"], t, 1.0 + 0.08 * math.sin(t * 10 + inv["age"]))
        for p in self.particles:
            if isinstance(p[0], str):
                text(f, p[0], (p[1], p[2]), 16, YELLOW, True, "center")
            else:
                pygame.draw.circle(f, p[5], (p[0], p[1]), max(1, 4 * p[4] / 0.5))
        if self.stress[3]:   # 오염: 떠다니는 스모그
            smog = pygame.Surface(FIELD.size, pygame.SRCALPHA)
            for i in range(self.stress[3] * 3):
                x = (i * 170 + t * 18 * (1 + i % 3)) % (FW + 180) - 90
                y = 40 + (i * 97) % (FH - 60)
                pygame.draw.ellipse(smog, (70, 70, 76, 55), (x, y, 170, 56))
            f.blit(smog, (0, 0))
        if self.flash > 0:
            fl = pygame.Surface(FIELD.size, pygame.SRCALPHA)
            fl.fill((*self.flash_col, int(110 * self.flash / 0.5)))
            f.blit(fl, (0, 0))
        s.blit(f, (FIELD.x + ox, FIELD.y + oy))
        pygame.draw.rect(s, (60, 70, 84), FIELD.inflate(4, 4), 2, border_radius=6)
        if self.banner[2] > 0:
            img_w = FONTS.font(18, True).size(self.banner[0])[0]
            r = pygame.Rect(0, 0, min(FW - 20, img_w + 40), 40)
            r.midtop = (FIELD.centerx, FIELD.y + 10)
            pygame.draw.rect(s, DARK, r, border_radius=10)
            pygame.draw.rect(s, self.banner[1], r, 3, border_radius=10)
            text(s, self.banner[0], r.center, 18, WHITE, True, "center", r.w - 20)
        if self.state != "play" or self.overlay:
            return
        if self.phase == "result":
            self.draw_result(s)
            return
        if self.paused:
            msg, col = "일시정지 (P로 계속)", YELLOW
        elif self.phase == "prep":
            msg, col = "준비 단계 · 시간 정지 — 편집·복원을 마치면 Space로 진행", YELLOW
        elif self.editing():
            msg, col = "DNA 편집 중 · 시간 정지 (Enter 적용 / Delete 취소)", YELLOW
        elif self.invaders:
            msg, col = "외래종을 클릭해서 잡으세요!  남은 시간 %d초" % math.ceil(self.run_left), (230, 170, 255)
        else:
            msg, col = "진행 중 · 남은 시간 %d초" % math.ceil(self.run_left), WHITE
        w = FONTS.font(15, True).size(msg)[0] + 30
        r = pygame.Rect(0, 0, w, 32)
        r.midbottom = (FIELD.centerx, FIELD.bottom - 10)
        pygame.draw.rect(s, DARK, r, border_radius=8)
        text(s, msg, r.center, 15, col, True, "center")

    def draw_result(self, s):
        info = self.round_info
        r = pygame.Rect(0, 0, 500, 270)
        r.center = FIELD.center
        pygame.draw.rect(s, (24, 28, 38), r, border_radius=12)
        pygame.draw.rect(s, (90, 100, 120), r, 2, border_radius=12)
        text(s, "라운드 %d 결과" % self.round, (r.x + 20, r.y + 14), 20, WHITE, True)
        for i, sp_info in enumerate(SPECIES):
            y = r.y + 54 + i * 30
            a, b = info["start"][i], info["end"][i]
            text(s, sp_info["name"], (r.x + 24, y), 16, sp_info["col"], True)
            text(s, "%d → %d마리" % (round(a), round(b)), (r.x + 130, y), 16, WHITE)
            if info["ext"][i]:
                text(s, "멸종", (r.x + 290, y), 16, RED, True)
            else:
                d = round(b) - round(a)
                text(s, "%+d" % d, (r.x + 290, y), 16, GREEN if d > 0 else (RED if d < 0 else GRAY), True)
        good = sum(1 for d in info["muts"] if d > 0)
        bad = sum(1 for d in info["muts"] if d < 0)
        text(s, "외래종 %d마리 중 %d마리 잡음" % (info["spawned"], info["caught"]), (r.x + 24, r.y + 180), 15,
             (210, 170, 255))
        text(s, "돌연변이 %d회 (이로움 %d · 해로움 %d)" % (len(info["muts"]), good, bad),
             (r.x + 24, r.y + 202), 15, MUT_COL)
        nxt = "Space: 최종 결과 보기" if self.round >= ROUNDS else "Space: 라운드 %d 시작" % (self.round + 1)
        text(s, nxt, (r.centerx, r.bottom - 14), 16, YELLOW, True, "midbottom")

    def draw_cards(self, s):
        marked = {m[0] for m in self.mut_marks}
        for i, sp in enumerate(self.species):
            r = self.card_rect(i)
            info = SPECIES[i]
            pygame.draw.rect(s, (34, 40, 52), r, border_radius=8)
            if i == self.sel:
                pygame.draw.rect(s, info["col"], r, 3, border_radius=8)
            pygame.draw.circle(s, (70, 110, 76), (r.x + 32, r.y + 34), 24)
            draw_creature(s, i, r.x + 32, r.y + 34, -0.5, self.t_anim, 1.8)
            text(s, info["name"], (r.x + 64, r.y + 8), 16, WHITE, True)
            n = int(round(sp["n"]))
            if sp["extinct"]:
                st, sc = "멸종", RED
            elif n < 20:
                st, sc = "멸종 위기", RED
            elif n < 50:
                st, sc = "감소", YELLOW
            else:
                st, sc = "안정", GREEN
            text(s, "%d마리" % n, (r.x + 64, r.y + 30), 15, WHITE)
            text(s, st, (r.right - 10, r.y + 10), 13, sc, True, "topright")
            d = self.deficit(sp)
            if d:
                text(s, "부족 %d단계" % d, (r.x + 140, r.y + 32), 12, RED if d >= 3 else YELLOW)
            ex = self.excess(sp)
            if ex:
                text(s, "과잉 %d단계 · 번식 -%d%%" % (ex, round(self.cfg["excess"] * ex * 100)),
                     (r.x + 64, r.y + 52), 12, (240, 170, 80))
            elif i in marked:
                text(s, "돌연변이 발생!", (r.x + 64, r.y + 52), 12, MUT_COL, True)
            elif self.cfg["web"]:
                lab = "먹이: %s" % SPECIES[PREY_OF[i]]["name"] if i in PREY_OF else \
                    "천적: %s" % SPECIES[PRED_OF[i]]["name"]
                text(s, lab, (r.x + 64, r.y + 52), 11, GRAY)
            cx, cy = r.right - 20, r.y + 58
            if sp["trend"] > 0.3 and self.phase == "run":
                pygame.draw.polygon(s, GREEN, ((cx, cy - 6), (cx - 6, cy + 5), (cx + 6, cy + 5)))
            elif sp["trend"] < -0.3 and self.phase == "run":
                pygame.draw.polygon(s, RED, ((cx, cy + 6), (cx - 6, cy - 5), (cx + 6, cy - 5)))
            bar = pygame.Rect(r.x + 10, r.bottom - 14, r.w - 46, 7)
            pygame.draw.rect(s, (20, 24, 32), bar, border_radius=4)
            if n > 0:
                pygame.draw.rect(s, info["col"], (bar.x, bar.y, int(bar.w * min(1, sp["n"] / K)), bar.h),
                                 border_radius=4)

    def draw_env(self, s):
        p = ENVP
        pygame.draw.rect(s, PANEL_BG, p, border_radius=10)
        text(s, "환경 상태 · 복원", (p.x + 12, p.y + 10), 16, WHITE, True)
        mouse = pygame.mouse.get_pos()
        for i, st in enumerate(STRESS):
            ry = p.y + 40 + i * 89
            row = pygame.Rect(p.x + 8, ry, p.w - 16, 82)
            lv = self.stress[i]
            pygame.draw.rect(s, lerp((34, 40, 52), st["col"], 0.12 if lv else 0.0), row, border_radius=8)
            pygame.draw.rect(s, st["col"] if lv else (52, 60, 76), row, 2, border_radius=8)
            text(s, st["name"], (row.x + 10, ry + 8), 15, WHITE, True)
            text(s, "→ %s" % GENES[i]["name"], (row.x + 10, ry + 30), 12, GENES[i]["col"])
            for k in range(MAX_LV):
                pr = pygame.Rect(row.x + 10 + k * 17, ry + 59, 14, 10)
                pygame.draw.rect(s, st["col"] if k < lv else (22, 26, 34), pr, border_radius=3)
            text(s, "%d단계" % lv, (row.x + 80, ry + 55), 12, WHITE if lv else DIM)
            rr = self.restore_rect(i)
            can = lv > 0 and self.points >= RESTORE_COST and self.state == "play"
            base = (60, 150, 90) if can else (42, 48, 60)
            if can and rr.collidepoint(mouse):
                base = lerp(base, WHITE, 0.15)
            pygame.draw.rect(s, base, rr, border_radius=8)
            text(s, st["fix"], (rr.centerx, rr.centery - 9), 13, WHITE if can else DIM, can, "center")
            text(s, "-%dP" % RESTORE_COST, (rr.centerx, rr.centery + 10), 12, WHITE if can else DIM, False, "center")

    def draw_editor(self, s):
        p = EDIT
        easy = self.cfg["reveal"] == "all"
        pygame.draw.rect(s, PANEL_BG, p, border_radius=10)
        for i in range(4):
            r = self.tab_rect(i)
            info = SPECIES[i]
            on = i == self.sel
            pygame.draw.rect(s, lerp((40, 46, 58), info["col"], 0.55 if on else 0.12), r, border_radius=6)
            if on:
                pygame.draw.rect(s, WHITE, r, 2, border_radius=6)
            col = RED if self.species[i]["extinct"] else WHITE
            text(s, info["name"], r.center, 15, col, on, "center")
        cost = self.pending_cost()
        button(s, self.apply_rect(), "편집 적용 (비용 %d) · Enter" % cost, 0 < cost <= self.points, "go", 14)
        button(s, self.revert_rect(), "전체 취소 · Del", cost > 0, "normal", 13)
        if cost > self.points:
            text(s, "포인트 부족!", (self.apply_rect().x - 8, EDIT.y + 17), 13, RED, True, "topright")

        sp = self.species[self.sel]
        pulse = 0.5 + 0.5 * math.sin(self.t_anim * 6)
        playing = self.state == "play" and not self.overlay
        for g, gene in enumerate(GENES):
            y = self.gene_y(g)
            vis = self.revealed[g]
            on_row = playing and self.cursor[0] == g
            row = pygame.Rect(p.x + 6, y - 4, p.w - 12, 82)
            if on_row:
                pygame.draw.rect(s, (36, 42, 56), row, border_radius=8)
            # 같은 유전자 줄임을 보여주는 테두리 (유전자 색)
            pygame.draw.rect(s, gene["col"] if on_row else lerp(PANEL_BG, gene["col"], 0.55), row,
                             3 if on_row else 1, border_radius=8)
            lv, broken = self.level(sp, g, work=easy)    # 하: 편집 결과를 바로 보여줌
            need = self.stress[g]
            sug = self.suggestion(sp, g) if easy else None
            text(s, "%s 유전자" % gene["name"], (p.x + 14, y), 16, gene["col"], True)
            if broken:
                text(s, "기능 상실", (p.x + 14, y + 21), 14, RED, True)
            else:
                text(s, "현재 %d" % lv, (p.x + 14, y + 21), 14, WHITE)
            text(s, "필요 %d" % need, (p.x + 76, y + 21), 14, RED if lv < need else GREEN, lv < need)
            exg = self.excess_gene(sp, g, work=easy)
            if exg:
                text(s, "과잉 +%d" % exg, (p.x + 14, y + 39), 12, (240, 170, 80))
            if sug:
                text(s, "추천 %s→%s" % (sug[1], sug[2]), (p.x + 14, y + 57), 13, YELLOW, True)
            elif vis:
                text(s, "핵심: %s" % AA3[gene["aa"]], (p.x + 14, y + 57), 13, gene["col"], True)
            elif self.cfg["reveal"] == "buy":
                button(s, self.reveal_rect(g), "핵심 공개 -%dP" % REVEAL_COST,
                       self.points >= REVEAL_COST, "warn", 12)
            else:
                text(s, "핵심: ??? (추리)", (p.x + 14, y + 57), 13, DIM)
            # 시작 · 종결 코돈(고정)
            for slot, cod, lab in ((0, "ATG", "시작"), (5, "TAA", "끝")):
                sx = p.x + 176 + slot * 112
                draw_cells(s, sx, y + 4, cod, 32, 2, dim=True, h=38)
                text(s, to_mrna(cod), (sx + 50, y + 46), 12, DIM, False, "midtop")
                text(s, lab, (sx + 50, y + 61), 12, DIM, False, "midtop")
            # 편집 가능한 염기 12개
            for i in range(12):
                r = self.base_rect(g, i)
                ch = sp["work"][g][i]
                pygame.draw.rect(s, BASE_COL[ch], r, border_radius=5)
                if ch != sp["dna"][g][i]:
                    pygame.draw.rect(s, WHITE, r.inflate(4, 4), 2, border_radius=6)
                for m in self.mut_marks:
                    if m[0] == self.sel and m[1] == g and m[2] == i:
                        pygame.draw.rect(s, lerp((90, 40, 90), MUT_COL, pulse), r.inflate(8, 8), 3, border_radius=8)
                text(s, ch, r.center, 21, DARK, True, "center")
                if playing and self.cursor == [g, i]:
                    pygame.draw.rect(s, lerp(WHITE, (120, 200, 255), pulse), r.inflate(8, 8), 3, border_radius=8)
                # 하: 바꿀 칸에 '?' 배지 (커서 테두리와 구분)
                if sug and i // 3 == sug[0] and sug[1][i % 3] != sug[2][i % 3] and ch == sp["dna"][g][i]:
                    bc = (r.right - 3, r.y + 2)
                    pygame.draw.circle(s, DARK, bc, 12)
                    pygame.draw.circle(s, lerp((200, 160, 40), YELLOW, pulse), bc, 10)
                    text(s, "?", bc, 15, DARK, True, "center")
            # 전사(mRNA) · 번역(아미노산)
            for c, a in enumerate(translate(sp["work"][g])):
                cx = p.x + 176 + (c + 1) * 112 + 50
                cod = "".join(sp["work"][g][c * 3:c * 3 + 3])
                text(s, to_mrna(cod), (cx, y + 46), 12, (170, 178, 190), False, "midtop")
                col = RED if a == "*" else (gene["col"] if vis and a == gene["aa"] else GRAY)
                text(s, AA3[a], (cx, y + 60), 13, col, col != GRAY, "midtop")

    def draw_side(self, s):
        p = SIDE
        pygame.draw.rect(s, PANEL_BG, p, border_radius=10)
        text(s, "코돈 표 (mRNA → 아미노산)", (p.x + 10, p.y + 6), 13, WHITE, True)
        text(s, "DNA의 T = mRNA의 U", (p.right - 10, p.y + 7), 12, GRAY, False, "topright")
        key_col = {GENES[g]["aa"]: GENES[g]["col"] for g in range(4) if self.key_visible(g)}
        for r_i, b1 in enumerate(_ORDER):
            for c_i, b2 in enumerate(_ORDER):
                cell = pygame.Rect(p.x + 4 + c_i * 87, p.y + 26 + r_i * 57, 86, 56)
                pygame.draw.rect(s, (36, 42, 54), cell, border_radius=4)
                for k, b3 in enumerate(_ORDER):
                    cod = b1 + b2 + b3
                    a = CODON[cod]
                    ly = cell.y + 1 + k * 13.5
                    if cod == self.hover_codon:
                        pygame.draw.rect(s, (90, 90, 50), (cell.x + 2, ly + 1, cell.w - 4, 13), border_radius=3)
                    col = RED if a == "*" else key_col.get(a, (190, 196, 206))
                    text(s, to_mrna(cod), (cell.x + 8, ly - 1), 12, WHITE if cod == self.hover_codon else GRAY)
                    text(s, AA3[a], (cell.x + 48, ly - 1), 12, col, a in key_col or a == "*")
        pr = self.phase_rect()
        if self.phase == "prep":
            button(s, pr, "라운드 %d 진행 ▶  (Space)" % self.round, self.state == "play", "go", 18)
        elif self.phase == "run":
            button(s, pr, "진행 중 · %d초" % math.ceil(max(0, self.run_left)), False, "go", 18)
        else:
            lab = "최종 결과 보기 ▶  (Space)" if self.round >= ROUNDS else "다음 라운드 ▶  (Space)"
            button(s, pr, lab, self.state == "play", "go", 18)
        for k, (msg, col) in enumerate(self.logs[-2:]):
            text(s, msg, (p.x + 10, pr.bottom + 6 + k * 18), 12, col, False, "topleft", p.w - 20)
        text(s, "←→↑↓ 칸 이동 · A T G C (또는 1 2 3 4) 입력", (p.x + 10, p.bottom - 22), 11, DIM, False,
             "bottomleft", p.w - 20)
        text(s, "Backspace 한 칸 취소 · Tab 종 바꾸기 · Enter 적용", (p.x + 10, p.bottom - 5), 11, DIM, False,
             "bottomleft", p.w - 20)

    def draw_memo(self, s):
        p = MEMO
        pygame.draw.rect(s, PANEL_BG, p, border_radius=10)
        if self.cfg["reveal"] == "all" or self.state not in ("play", "win", "lose"):
            # 하 난이도: 기록
            text(s, "기록", (p.x + 12, p.y + 10), 16, WHITE, True)
            text(s, "라운드 결과 · 사건", (p.right - 12, p.y + 14), 11, GRAY, False, "topright")
            lines = []
            for msg, col in self.logs:
                for ln in wrap_lines(msg, 13, p.w - 24):
                    lines.append((ln, col))
            maxn = (p.h - 50) // 19
            for k, (ln, col) in enumerate(lines[-maxn:]):
                text(s, ln, (p.x + 12, p.y + 40 + k * 19), 13, col)
            return
        typing = self.state == "play" and self.focus is not None
        blink = int(self.t_anim * 2) % 2 == 0
        text(s, "메모장", (p.x + 12, p.y + 10), 16, WHITE, True)
        text(s, "N: 쓰기 · ESC: 나가기", (p.right - 12, p.y + 14), 11, GRAY, False, "topright")
        mr = self.memo_rect()
        pygame.draw.rect(s, (36, 42, 54), mr, border_radius=8)
        pygame.draw.rect(s, (120, 200, 255) if self.focus == "memo" else (60, 70, 84), mr,
                         2 if self.focus == "memo" else 1, border_radius=8)
        body = self.memo + (self.compose if self.focus == "memo" else "")
        if not body and self.focus != "memo":
            text(s, "추리한 내용을 적어 두세요.", (mr.x + 10, mr.y + 10), 14, DIM)
            text(s, "(클릭하거나 N 키)", (mr.x + 10, mr.y + 32), 13, DIM)
        else:
            if self.focus == "memo" and blink:
                body += "|"
            lines = wrap_lines(body, 14, mr.w - 20)
            maxn = (mr.h - 16) // 20
            for k, ln in enumerate(lines[-maxn:]):
                col = (240, 150, 150) if "≠" in ln else WHITE
                text(s, ln, (mr.x + 10, mr.y + 8 + k * 20), 14, col)
        # 정답 입력
        y0 = p.y + 524
        text(s, "정답 입력", (p.x + 12, y0), 16, WHITE, True)
        text(s, "맞히면 +1P · 틀리면 -1P", (p.right - 12, y0 + 4), 11, GRAY, False, "topright")
        for g, gene in enumerate(GENES):
            r = self.ans_rect(g)
            text(s, "%s:" % gene["name"], (p.x + 12, r.centery), 15, gene["col"], True, "midleft")
            if self.revealed[g]:
                pygame.draw.rect(s, (30, 52, 40), r, border_radius=6)
                how = "정답" if self.guessed[g] else "공개"
                text(s, "%s  (%s)" % (AA3[gene["aa"]], how), (r.x + 10, r.centery), 15, GREEN, True, "midleft")
                continue
            on = self.focus == ("ans", g)
            pygame.draw.rect(s, (40, 46, 60), r, border_radius=6)
            if self.ans_flash[g] > 0:
                bc = RED
            else:
                bc = (120, 200, 255) if on else (70, 80, 96)
            pygame.draw.rect(s, bc, r, 2 if (on or self.ans_flash[g] > 0) else 1, border_radius=6)
            val = self.ans[g] + (self.compose if on else "")
            if on and blink:
                val += "|"
            if not val and not on:
                text(s, "예: Pro · 프롤린 · CCA", (r.x + 10, r.centery), 13, DIM, False, "midleft")
            else:
                text(s, val, (r.x + 10, r.centery), 15, WHITE, False, "midleft", r.w - 16)
        msg, col = self.ans_msg
        if msg:
            for k, ln in enumerate(wrap_lines(msg, 13, p.w - 24)[:2]):
                text(s, ln, (p.x + 12, p.y + 770 + k * 18), 13, col)
        elif not typing:
            text(s, "칸을 클릭하고 입력 → Enter", (p.x + 12, p.y + 770), 13, GRAY)

    # ----- 그래프 -----
    def draw_graph(self, s, r):
        pygame.draw.rect(s, PANEL_BG, r, border_radius=10)
        pygame.draw.rect(s, (60, 70, 84), r, 2, border_radius=10)
        text(s, "개체 수 변화 그래프", (r.x + 20, r.y + 12), 18, WHITE, True)
        for i, info in enumerate(SPECIES):
            lx = r.x + 240 + i * 120
            pygame.draw.line(s, info["col"], (lx, r.y + 24), (lx + 22, r.y + 24), 4)
            text(s, info["name"], (lx + 28, r.y + 15), 13, WHITE)
        text(s, "세로선: 라운드(흰색) · 복원(초록)", (r.right - 20, r.y + 15), 12, GRAY, False, "topright")
        c = pygame.Rect(r.x + 56, r.y + 56, r.w - 86, r.h - 100)
        tmax = max(RUN_TIME * ROUNDS, self.hist[-1][0] if self.hist else 0)
        for v in (0, 25, 50, 75, 100):
            yy = c.bottom - v / 100 * c.h
            pygame.draw.line(s, (48, 56, 70), (c.x, yy), (c.right, yy), 1)
            text(s, v, (c.x - 8, yy), 12, GRAY, False, "midright")
        text(s, "개체 수", (r.x + 12, c.y - 20), 11, GRAY)
        env_rows = {}
        for mt, kind, val in self.marks:
            xx = c.x + mt / tmax * c.w
            if kind == "round":
                pygame.draw.line(s, (200, 206, 216), (xx, c.y), (xx, c.bottom), 1)
                text(s, "R%d" % val, (xx + 3, c.bottom - 16), 12, WHITE, True)
            elif kind == "restore":
                pygame.draw.line(s, GREEN, (xx, c.y), (xx, c.bottom), 1)
            else:
                n = env_rows.get(mt, 0)
                env_rows[mt] = n + 1
                text(s, STRESS[val]["name"], (xx + 3, c.y + 2 + n * 13), 10, STRESS[val]["col"])
        if len(self.hist) > 1:
            for i, info in enumerate(SPECIES):
                pts = [(c.x + t / tmax * c.w, c.bottom - min(100, ns[i]) / 100 * c.h) for t, ns in self.hist]
                pygame.draw.lines(s, info["col"], False, pts, 3)
        pygame.draw.rect(s, (80, 90, 104), c, 1)

    # ----- 튜토리얼 -----
    def draw_tutorial(self, s):
        self.dim(s, 225)
        T = TUT
        pygame.draw.rect(s, PANEL_BG, T, border_radius=14)
        pygame.draw.rect(s, (70, 82, 98), T, 2, border_radius=14)
        pg = self.tut_page
        titles = ["환경변화와 형질", "DNA → mRNA → 아미노산", "형질 단계 세는 법",
                  "직접 해보기", "라운드 진행 방법", "포인트 · 승패 · 조작키"]
        text(s, "%02d" % (pg + 1), (T.x + 34, T.y + 22), 34, GREEN, True)
        text(s, titles[pg], (T.x + 96, T.y + 26), 28, WHITE, True)
        text(s, "튜토리얼 %d / %d" % (pg + 1, TUT_PAGES), (T.right - 30, T.y + 36), 14, GRAY, False, "topright")
        x, y = T.x + 40, T.y + 90

        if pg == 0:
            text(s, "사람이 일으킨 환경변화가 일어나면, 그에 맞는 형질이 부족한 종은 줄어듭니다.", (x, y), 18)
            text(s, "형질의 세기는 유전자 속 '핵심 아미노산'의 개수로 정해집니다.", (x, y + 30), 18)
            for i, st in enumerate(STRESS):
                gy = y + 76 + i * 66
                gene = GENES[i]
                pygame.draw.rect(s, (36, 42, 54), (x, gy, T.w - 80, 56), border_radius=8)
                pill = pygame.Rect(x + 12, gy + 10, 170, 36)
                pygame.draw.rect(s, lerp((34, 40, 52), st["col"], 0.4), pill, border_radius=8)
                pygame.draw.rect(s, st["col"], pill, 2, border_radius=8)
                text(s, st["name"], pill.center, 16, WHITE, True, "center")
                text(s, "→", (x + 200, gy + 16), 18, GRAY)
                text(s, "%s 유전자" % gene["name"], (x + 236, gy + 15), 18, gene["col"], True)
                if self.key_visible(i):
                    text(s, "핵심: %s" % gene["aa_kr"], (x + 390, gy + 16), 17, WHITE)
                    text(s, gene["codons"], (x + 600, gy + 16), 17, gene["col"], True)
                else:
                    text(s, "핵심: ???", (x + 390, gy + 16), 17, DIM)
            text(s, "핵심 아미노산 공개:  하 = 처음부터 공개 · 중 = 유전자마다 %d포인트로 공개 · 상 = 공개 안 됨(추리)"
                 % REVEAL_COST, (x, y + 348), 16, YELLOW)
            text(s, "예) 기후 온난화가 2단계라면 → 내열성도 2단계(핵심 아미노산 2개) 이상이어야 안전합니다.",
                 (x, y + 376), 16, WHITE)
        elif pg == 1:
            text(s, "유전 정보는 DNA → mRNA → 단백질(아미노산) 순서로 전달됩니다.", (x, y), 18)
            ex = ["ATG", "CCA", "GGT", "TAA"]
            ox = x + 250
            for row, lab, sub in ((0, "DNA", "유전자 원본"), (1, "mRNA", "전사: T → U"), (2, "아미노산", "번역: 3개씩 읽기")):
                ry = y + 70 + row * 78
                text(s, lab, (x + 40, ry + 4), 20, WHITE, True)
                text(s, sub, (x + 40, ry + 32), 13, GRAY)
                for c, cod in enumerate(ex):
                    cx = ox + c * 130
                    if row == 0:
                        draw_cells(s, cx, ry, cod, 30, 2)
                    elif row == 1:
                        draw_cells(s, cx, ry, to_mrna(cod), 30, 2)
                    else:
                        a = CODON[cod]
                        nm = {"M": "Met (시작)", "*": "종결"}.get(a, AA3[a])
                        box = pygame.Rect(cx, ry, 94, 34)
                        pygame.draw.rect(s, (52, 60, 76), box, border_radius=8)
                        text(s, nm, box.center, 16, RED if a == "*" else WHITE, True, "center")
                    if row < 2:
                        pygame.draw.polygon(s, GRAY, ((cx + 40, ry + 50), (cx + 54, ry + 50), (cx + 47, ry + 60)))
            text(s, "· 전사: DNA의 정보를 mRNA로 옮깁니다. 이때 T(티민) 자리에 U(유라실)이 들어갑니다.", (x, y + 318), 16)
            text(s, "· 번역: mRNA 염기 3개(코돈)가 아미노산 1개가 됩니다. 대응 관계는 오른쪽 아래 코돈 표에 있습니다.",
                 (x, y + 346), 16)
            text(s, "· 게임에서 DNA 염기를 바꾸면 mRNA와 아미노산 줄이 바로 따라 바뀝니다.", (x, y + 374), 16)
        elif pg == 2:
            text(s, "유전자 하나는 코돈 4개입니다. 그 안에 핵심 아미노산이 몇 개 있는지가 형질 단계입니다.", (x, y), 18)
            ex = ["ATG", "AAA", "CTG", "AAG", "GAT", "TAA"]
            text(s, "예시 유전자 (핵심이 Lys라고 가정한 연습용 예시)", (x + 40, y + 46), 17, YELLOW, True)
            for c, cod in enumerate(ex):
                cx = x + 40 + c * 124
                fixed = c in (0, 5)
                draw_cells(s, cx, y + 82, cod, 30, 2, dim=fixed)
                text(s, to_mrna(cod), (cx + 47, y + 122), 14, GRAY, False, "midtop")
                a = CODON[cod]
                nm = "시작" if c == 0 else ("끝" if c == 5 else AA3[a])
                col = YELLOW if a == "K" else GRAY
                text(s, nm, (cx + 47, y + 144), 18, col, a == "K", "midtop")
                if a == "K":
                    pygame.draw.rect(s, YELLOW, (cx - 6, y + 76, 106, 96), 2, border_radius=8)
            text(s, "Lys가 2개  →  2단계", (x + 40, y + 190), 22, YELLOW, True)
            text(s, "· 환경변화 단계 ≤ 형질 단계 → 안전. 부족할수록 개체 수가 빨리 줄어듭니다.", (x, y + 240), 17)
            text(s, "· 과잉 적응: 필요한 단계와 타고난 단계보다 더 올린 1단계마다 번식이 느려지고 최대 개체 수가 줄어요.",
                 (x, y + 372), 17, (240, 170, 80))
            text(s, "  (하 -6% · 중 -10% · 상 -12%)  무조건 최대로 올리기보다 딱 필요한 만큼이 좋아요.", (x, y + 400), 17,
                 (240, 170, 80))
            text(s, "· 종결 코돈(TAA · TAG · TGA)이 가운데 생기면 단백질이 끊겨 기능을 잃습니다(0단계).",
                 (x, y + 270), 17, RED)
            text(s, "· 추리 요령(중·상): 같은 유전자에서 단계가 높은 종일수록 많이 가진 아미노산이 핵심입니다.",
                 (x, y + 300), 17)
            text(s, "  편집을 적용하면 '현재 단계'가 바뀌니, 결과를 보고 규칙을 확인할 수도 있습니다.", (x, y + 328), 17)
        elif pg == 3:
            text(s, "목표: 아래 코돈을 Lys(라이신)으로 바꿔 보세요.  Lys = AAA · AAG", (x, y), 18)
            text(s, "클릭(A→T→G→C 순서)하거나, ←→로 칸을 고르고 A · T · G · C 키(또는 1 · 2 · 3 · 4)를 누르세요.",
                 (x, y + 28), 15, GRAY)
            cod = "".join(self.practice)
            for j in range(3):
                r = self.practice_rect(j)
                pygame.draw.rect(s, BASE_COL[self.practice[j]], r, border_radius=8)
                text(s, self.practice[j], r.center, 36, DARK, True, "center")
                if j == self.pcur:
                    pygame.draw.rect(s, WHITE, r.inflate(10, 10), 3, border_radius=10)
            text(s, "DNA", (T.x + 250, T.y + 208), 18, GRAY)
            text(s, "mRNA", (T.x + 250, T.y + 272), 18, GRAY)
            text(s, to_mrna(cod), (T.x + 330, T.y + 268), 26, WHITE, True)
            text(s, "아미노산", (T.x + 250, T.y + 316), 18, GRAY)
            a = CODON[cod]
            text(s, AA3[a], (T.x + 360, T.y + 312), 26, GREEN if a == "K" else (RED if a == "*" else WHITE), True)
            bx = T.x + 570
            if a == "K":
                text(s, "성공! Lys가 만들어졌습니다.", (bx, T.y + 200), 22, GREEN, True)
                text(s, "AGG에서 가운데 G만 A로 바꾸면", (bx, T.y + 240), 16)
                text(s, "AAG(Lys) → 1포인트로 1단계 상승", (bx, T.y + 264), 16)
            elif a == "*":
                text(s, "종결 코돈이 됐어요!", (bx, T.y + 200), 22, RED, True)
                text(s, "실제 게임에서는 유전자가 기능을 잃습니다.", (bx, T.y + 240), 16)
            else:
                text(s, "힌트", (bx, T.y + 200), 22, YELLOW, True)
                text(s, "Lys 코돈은 모두 AA로 시작합니다.", (bx, T.y + 240), 16)
                text(s, "지금 코돈과 한 글자만 다른 걸 찾아보세요.", (bx, T.y + 264), 16)
            text(s, "요령", (x, y + 280), 18, YELLOW, True)
            text(s, "· 핵심 코돈과 한 글자만 다른 코돈을 고치면 포인트를 가장 아낄 수 있습니다.", (x, y + 310), 16)
            text(s, "· 잘 살아남은 종의 유전자를 참고하는 것도 좋은 방법입니다.", (x, y + 338), 16)
            text(s, "· 종결 코돈(TAA · TAG · TGA)과 한 글자 차이인 코돈은 특히 조심하세요.", (x, y + 366), 16)
        elif pg == 4:
            steps = [
                (YELLOW, "① 라운드 시작", "환경변화가 일어나고 포인트를 얻습니다. 라운드가 갈수록 한 번에 여러 개가 일어납니다."),
                (YELLOW, "② 준비 단계", "시간이 멈춘 상태입니다. DNA를 편집하고 환경을 복원한 뒤 Space로 진행하세요."),
                (GREEN, "③ 진행 단계", "20초 동안 개체 수가 변합니다. 이때 외래종과 돌연변이가 나타납니다."),
                ((210, 170, 255), "   외래종", "보라색 가시 생물이 토착종을 공격합니다. 클릭해서 잡으면 1마리당 +%d포인트!" % CATCH_POINTS),
                (MUT_COL, "   돌연변이", "염기 하나가 저절로 바뀝니다(분홍 테두리). 좋을 수도, 나쁠 수도 있으니 확인하세요."),
                (WHITE, "④ 라운드 결과", "라운드 동안의 변화를 확인하고 다음 라운드로 넘어갑니다. 총 %d라운드." % ROUNDS),
                (GRAY, "난이도", "하: 외래종 적고 돌연변이는 대체로 이로움 · 상: 외래종 많고 빠르며 돌연변이는 대체로 해로움"),
            ]
            for i, (col, head, body) in enumerate(steps):
                ry = y + i * 54
                text(s, head, (x, ry), 18, col, True)
                text(s, body, (x + 150, ry + 1), 16, WHITE, False, "topleft", T.w - 230)
        else:
            rows = [
                (YELLOW, "편집 포인트", "바꾼 염기 1개 = 1포인트. 환경변화가 일어날 때와 외래종을 잡을 때 얻습니다."),
                (GREEN, "환경 복원", "오른쪽 위 초록 버튼. %d포인트로 환경변화를 1단계 낮춰 네 종 모두를 돕습니다." % RESTORE_COST),
                (WHITE, "균형도", "가장 적은 종 ÷ 가장 많은 종. 모든 종이 비슷하게 많아야 높아집니다."),
                (GREEN, "승리", "6라운드가 끝났을 때 멸종한 종이 없고 균형도가 목표 이상 (하 60% · 중 70% · 상 80%)"),
                (RED, "패배", "두 종 이상이 동시에 멸종하면 즉시 패배. 멸종한 종은 DNA를 고치면 되살릴 수 있습니다."),
                ((200, 170, 255), "메모장(중·상)", "오른쪽 칸에 추리를 적어 두세요(N 키). 아래 정답 칸에 핵심 아미노산을 입력하면"),
                (None, "", "맞힐 때 +1P · 틀릴 때 -1P. Pro · 프롤린 · CCA처럼 어떻게 써도 됩니다."),
                (GRAY, "편집 키", "←→↑↓ 칸 이동 · A T G C(또는 1 2 3 4) 입력 · Enter 적용 · Backspace 한 칸 취소 · Delete 전체 취소"),
                (GRAY, "그 밖의 키", "Tab 종 바꾸기 · Space 진행 · H 도움말 · V 그래프 · P 일시정지 · M 음소거 · F11 전체화면"),
            ]
            for i, (col, head, body) in enumerate(rows):
                ry = y + i * 50
                if head:
                    text(s, head, (x, ry), 18, col, True)
                text(s, body, (x + 150, ry + 1), 16, WHITE, False, "topleft", T.w - 230)
        text(s, "과학 안내: 코돈 해석(전사·번역)은 실제 표준 유전 암호입니다. 아미노산과 형질의 관계, 개체 수 변화는 학습용 가상 규칙입니다.",
             (T.centerx, T.bottom - 30), 13, YELLOW, False, "midtop")
        last = pg == TUT_PAGES - 1
        pre = self.state == "tutorial"
        labels = {"prev": "← 이전", "skip": "건너뛰기 (S)" if pre else "닫기 (H)",
                  "next": ("난이도 선택 →" if pre else "닫기") if last else "다음 → (Space)"}
        for which in ("prev", "skip", "next"):
            if which == "prev" and pg == 0:
                continue
            button(s, self.tut_btn(which), labels[which], True, "go" if which == "next" else "normal", 16)

    def draw_select(self, s):
        self.dim(s, 225)
        text(s, "난이도를 선택하세요", (W // 2, 150), 44, WHITE, True, "center")
        text(s, "카드를 클릭하거나 숫자 키 1 · 2 · 3", (W // 2, 206), 18, GRAY, False, "center")
        cards = [
            ("하", GREEN, "처음이라면 여기부터", [
                "핵심 아미노산 처음부터 공개",
                "고칠 염기를 노란 테두리로 추천",
                "종결 코돈 실수는 적용 전에 막아 줌",
                "환경변화 적게 · 외래종 적고 느림",
                "돌연변이는 대체로 이로움",
                "승리: 균형도 60% 이상"]),
            ("중", YELLOW, "기본 규칙", [
                "핵심은 %dP로 공개 또는 메모장 추리" % REVEAL_COST,
                "어느 염기를 바꿀지는 스스로",
                "후반엔 한 라운드에 환경변화 2~3개",
                "외래종 보통",
                "돌연변이는 좋을 수도 나쁠 수도",
                "승리: 균형도 70% 이상"]),
            ("상", RED, "먹이사슬 + 추리", [
                "핵심 공개 없음 · 메모장으로 추리",
                "수달→금개구리, 박새→명주나비",
                "후반엔 한 라운드에 환경변화 3~4개",
                "외래종 많고 빠름",
                "돌연변이는 대체로 해로움",
                "승리: 균형도 80% 이상"]),
        ]
        mouse = pygame.mouse.get_pos()
        for k, (name, col, sub, lines) in enumerate(cards):
            r = self.diff_rect(k)
            hot = r.collidepoint(mouse)
            pygame.draw.rect(s, lerp((30, 36, 48), col, 0.18 if hot else 0.06), r, border_radius=14)
            pygame.draw.rect(s, col, r, 4 if hot else 2, border_radius=14)
            text(s, name, (r.x + 28, r.y + 18), 56, col, True)
            text(s, "%d" % (k + 1), (r.right - 24, r.y + 20), 20, GRAY, True, "topright")
            text(s, sub, (r.x + 110, r.y + 46), 18, WHITE, True)
            for j, ln in enumerate(lines):
                text(s, "· " + ln, (r.x + 24, r.y + 118 + j * 36), 16, WHITE)
        text(s, "총 %d라운드 · 라운드마다 준비(시간 정지) → 진행(20초) → 결과" % ROUNDS,
             (W // 2, 710), 18, YELLOW, False, "center")

    def draw_title(self, s):
        self.dim(s)
        text(s, "에코 에디터", (W // 2, 220), 64, WHITE, True, "center")
        text(s, "DNA로 지키는 생태계", (W // 2, 285), 24, GREEN, False, "center")
        lines = [
            "6라운드 동안 기후 온난화 · 서식지 단편화 · 외래종 유입 · 환경 오염이 일어납니다.",
            "준비 단계에서 유전자를 편집하거나 환경을 복원하고,",
            "진행 단계에서는 외래종을 잡고 돌연변이에 대응해 네 종의 균형을 지키세요.",
        ]
        for i, ln in enumerate(lines):
            text(s, ln, (W // 2, 380 + i * 36), 19, WHITE, False, "center")
        text(s, "시작하면 튜토리얼 → 난이도 선택 순서로 진행됩니다.  (F11: 전체화면)", (W // 2, 510), 17, GRAY,
             False, "center")
        if int(self.t_anim * 2) % 2 == 0:
            text(s, "스페이스바를 눌러 시작", (W // 2, 620), 30, WHITE, True, "center")

    def draw_end(self, s):
        self.dim(s, 230)
        win = self.state == "win"
        text(s, "생태계 균형 달성!" if win else "보전 실패", (W // 2, 80), 48, GREEN if win else RED, True, "center")
        msg = "6라운드 동안 네 종이 모두 변화한 환경에 적응해 함께 살아남았습니다." if win else self.end_reason
        text(s, msg, (W // 2, 132), 20, WHITE, False, "center")
        alive = sum(not sp["extinct"] for sp in self.species)
        stats = ("난이도 %s · 라운드 %d/%d · 살아남은 종 %d/4 · 최종 균형도 %d%% · 편집한 염기 %d · 환경 복원 %d · "
                 "핵심 공개 %d · 외래종 %d/%d · 돌연변이 %d") % (
            self.cfg["name"], self.round, ROUNDS, alive, self.balance, self.edits_used, self.restores,
            self.reveals, self.caught, self.spawned, self.muts)
        text(s, stats, (W // 2, 170), 15, GRAY, False, "center")
        self.draw_graph(s, pygame.Rect(200, 200, 1200, 580))
        text(s, "R 다시 시작      D 난이도 선택      Q 종료", (W // 2, 830), 26, YELLOW, True, "center")


def main():
    global FONTS
    pygame.init()
    screen = pygame.display.set_mode((W, H), pygame.SCALED | pygame.RESIZABLE)
    pygame.display.set_caption("에코 에디터: DNA로 지키는 생태계")
    # 모니터보다 창이 크면 비율을 유지한 채 줄이기
    try:
        dw, dh = pygame.display.get_desktop_sizes()[0]
        scale = min(1.0, dw * 0.92 / W, dh * 0.85 / H)
        if scale < 1.0:
            win = pygame.Window.from_display_module()
            win.size = (int(W * scale), int(H * scale))
            win.position = pygame.WINDOWPOS_CENTERED
    except Exception:
        pass
    pygame.key.set_repeat(300, 60)
    try:
        pygame.key.stop_text_input()     # 메모장에 쓸 때만 글자 입력을 켬
    except pygame.error:
        pass
    FONTS = Fonts()
    game = Game()
    clock = pygame.time.Clock()
    running = True
    while running:
        dt = min(clock.tick(FPS) / 1000.0, 0.05)
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                running = False
            elif e.type == pygame.KEYDOWN and e.key == pygame.K_F11:
                pygame.display.toggle_fullscreen()
            elif not game.handle(e):
                running = False
        game.update(dt)
        game.draw(screen)
        pygame.display.flip()
    pygame.quit()   # IDLE에서도 깔끔하게 창이 닫히도록 sys.exit()는 쓰지 않음


if __name__ == "__main__":
    main()
