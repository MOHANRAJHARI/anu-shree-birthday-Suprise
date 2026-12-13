"""Interactive, portrait birthday surprise made with Pygame.

Install dependencies with ``python -m pip install -r requirements.txt``,
keep ``anu_portrait.png`` beside this file, then run ``python make_a_wish.py``.
"""

import math
import random
import subprocess
import sys
from functools import lru_cache
from pathlib import Path

try:
    import pygame
except ModuleNotFoundError as exc:
    raise SystemExit(
        "Pygame is required. Install it with: python -m pip install -r requirements.txt"
    ) from exc

import numpy as np


WIDTH, HEIGHT = 800, 1200
FPS = 60
NAVY = (5, 8, 24)
GOLD = (238, 203, 125)
PALE_GOLD = (255, 232, 174)
CREAM = (250, 239, 211)
WHITE = (255, 249, 235)
BLUE = (22, 38, 77)
LOCK, INTRO, CAKE, CELEBRATION, GIFTS, SURPRISE = range(6)
LOCK_PIN = "0404"
PORTRAIT_PATH = Path(__file__).with_name("anu_portrait.png")
COUPLES_PATH = Path(__file__).with_name("birthday_couple.png")
EYE_ART_PATH = Path(__file__).with_name("Anu_Shree_Eyes_Pencil_Art.png")
GREETING_DURATION = 9.0
ARROW_SHOT_DURATION = 1.6
CAKE_OPEN_DURATION = 1.8
SURPRISE_IMAGE_SIZE = (WIDTH - 20, 900)
CONTINUE_BUTTON_RECT = pygame.Rect(220, 1070, 360, 78)
GIFT_CENTERS = ((190, 610), (400, 560), (610, 610))
GIFT_COLORS = ((196, 75, 110), (218, 128, 153), (170, 94, 132))
ARCHERY_TARGET = (400, 420)
ARCHERY_GRIP = (170, 835)
ARCHERY_MAX_PULL = 70
ARCHERY_FLIGHT_DURATION = 1.05
ARCHERY_DRAG_RECT = pygame.Rect(40, 710, 340, 270)

CUSTOM_MUSIC_FORMATS = (".mp3", ".wav", ".ogg", ".flac")


def generate_tone(frequency, duration_ms, sample_rate=22050, volume=0.3):
    """Generate a sine wave tone at the given frequency."""
    num_samples = int(sample_rate * duration_ms / 1000.0)
    frames = np.arange(num_samples, dtype=np.float32)
    waveform = np.sin(2.0 * np.pi * frequency * frames / sample_rate) * volume * 32767
    waveform = waveform.astype(np.int16)
    stereo = np.ascontiguousarray(np.array([waveform, waveform]).T)
    sound = pygame.sndarray.make_sound(stereo)
    return sound


def generate_celebration_sound():
    """Generate a cheerful ascending tone sequence."""
    sample_rate = 22050
    duration_total = int(sample_rate * 0.6)
    frames = np.arange(duration_total, dtype=np.float32)
    
    freqs = np.linspace(440, 880, duration_total, dtype=np.float32)
    envelope = np.linspace(1, 0, duration_total, dtype=np.float32)
    waveform = np.sin(2.0 * np.pi * freqs * frames / sample_rate) * envelope * 0.3 * 32767
    waveform = waveform.astype(np.int16)
    stereo = np.ascontiguousarray(np.array([waveform, waveform]).T)
    return pygame.sndarray.make_sound(stereo)


def generate_birthday_chime():
    """Generate a musical chime for birthday reveal."""
    sample_rate = 22050
    notes = [523.25, 523.25, 659.25, 523.25]  # C5, C5, E5, C5 (happy tune)
    
    all_frames = []
    for note in notes:
        duration_samples = int(sample_rate * 0.3)
        frames = np.arange(duration_samples, dtype=np.float32)
        waveform = np.sin(2.0 * np.pi * note * frames / sample_rate) * 0.25 * 32767
        
        envelope = np.linspace(1, 0, duration_samples, dtype=np.float32)
        waveform = waveform * envelope
        all_frames.extend(waveform.astype(np.int16))
    
    waveform = np.array(all_frames, dtype=np.int16)
    stereo = np.ascontiguousarray(np.array([waveform, waveform]).T)
    return pygame.sndarray.make_sound(stereo)


def play_custom_music(directory=None):
    """Play a custom track once, returning whether playback started."""
    directory = Path(directory) if directory is not None else Path(__file__).resolve().parent
    files = [path for path in directory.iterdir() if path.is_file()]
    named = {
        path.suffix.lower(): path for path in files
        if path.stem.lower() == "birthday_music" and path.suffix.lower() in CUSTOM_MUSIC_FORMATS
    }
    candidates = [named[ext] for ext in CUSTOM_MUSIC_FORMATS if ext in named]
    candidates.extend(sorted(
        (path for path in files if path.suffix.lower() == ".mp3" and path not in candidates),
        key=lambda path: path.name.casefold(),
    ))
    for path in candidates:
        try:
            pygame.mixer.music.load(str(path))
            pygame.mixer.music.play()
            print("Playing custom music:", path)
            return True
        except (pygame.error, OSError) as exc:
            print("Warning: Could not play custom music:", path, exc)
    return False


def speak_birthday_greeting():
    if sys.platform != "win32":
        return None
    try:
        return subprocess.Popen(
            ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command",
             "$voice = New-Object -ComObject SAPI.SpVoice; "
             "[void]$voice.Speak('Happy Birthday, Anu!')"],
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
    except OSError as exc:
        print("Warning: Could not speak birthday greeting:", exc)
        return None


def stop_birthday_greeting(process):
    if process is not None and process.poll() is None:
        process.terminate()


def make_background():
    background = pygame.Surface((WIDTH, HEIGHT))
    for y in range(HEIGHT):
        blend = y / HEIGHT
        color = (
            int(255 - 9 * blend),
            int(243 - 45 * blend),
            int(246 - 30 * blend),
        )
        pygame.draw.line(background, color, (0, y), (WIDTH, y))

    glow = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    for inset, alpha in ((0, 7), (75, 9), (150, 11), (225, 13)):
        pygame.draw.ellipse(
            glow,
            (255, 169, 190, alpha),
            (inset, 320 + inset // 2, WIDTH - inset * 2, 710 - inset),
        )
    background.blit(glow, (0, 0))
    return background


@lru_cache(maxsize=1)
def make_archery_background():
    background = pygame.Surface((WIDTH, HEIGHT))
    for y in range(HEIGHT):
        blend = y / HEIGHT
        color = (
            255,
            int(249 - 16 * blend),
            int(245 - 18 * blend),
        )
        pygame.draw.line(background, color, (0, y), (WIDTH, y))

    glow = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    for radius, alpha in ((230, 9), (175, 12), (125, 16), (82, 20)):
        pygame.draw.circle(glow, (255, 120, 157, alpha), ARCHERY_TARGET, radius)
    rng = random.Random(42)
    for _ in range(70):
        x = rng.randrange(WIDTH)
        y = rng.randrange(HEIGHT)
        size = rng.choice((1, 1, 2))
        color = rng.choice(((255, 208, 207, 42), (245, 188, 157, 36)))
        pygame.draw.circle(glow, color, (x, y), size)
    background.blit(glow, (0, 0))
    return background


def make_stars(count=125):
    return [
        (
            random.randrange(WIDTH),
            random.randrange(HEIGHT),
            random.choice((1, 1, 1, 2, 2, 3)),
            random.random() * math.tau,
            random.uniform(0.7, 2.0),
        )
        for _ in range(count)
    ]


def draw_stars(surface, stars, elapsed, brightness=1.0):
    for x, y, radius, phase, speed in stars:
        shimmer = 0.58 + 0.42 * math.sin(elapsed * speed + phase)
        value = min(255, int((65 + 165 * shimmer) * brightness))
        color = (value, int(value * 0.94), int(value * 0.78))
        pygame.draw.circle(surface, color, (x, y), radius)


def make_cake_glow():
    glow = pygame.Surface((600, 650), pygame.SRCALPHA)
    for inset, alpha in ((0, 4), (60, 6), (125, 8), (195, 10)):
        pygame.draw.ellipse(
            glow,
            (249, 204, 132, alpha),
            (inset, inset // 2, 600 - inset * 2, 650 - inset),
        )
    return glow


def make_flame_glow():
    glow = pygame.Surface((52, 70), pygame.SRCALPHA)
    pygame.draw.ellipse(glow, (255, 157, 48, 34), (2, 5, 48, 62))
    pygame.draw.ellipse(glow, (255, 194, 85, 68), (10, 4, 32, 48))
    return glow


def draw_text(surface, text, font, color, center, alpha=255):
    image = font.render(text, True, color)
    if alpha != 255:
        image.set_alpha(max(0, min(255, int(alpha))))
    surface.blit(image, image.get_rect(center=center))


def lock_buttons():
    labels = ("1", "2", "3", "4", "5", "6", "7", "8", "9", "DEL", "0", "OK")
    return [
        (label, pygame.Rect(208 + index % 3 * 132, 550 + index // 3 * 104, 120, 90))
        for index, label in enumerate(labels)
    ]


def handle_lock_input(pin, key):
    if key in "0123456789" and len(key) == 1:
        return (pin + key)[:len(LOCK_PIN)], False, False
    if key == "DEL":
        return pin[:-1], False, False
    if key == "OK":
        if pin == LOCK_PIN:
            return "", False, True
        return "", True, False
    return pin, False, False


def draw_number_lock(surface, fonts, pin, incorrect):
    draw_text(surface, "A LITTLE SURPRISE", fonts["title"], (142, 56, 83), (WIDTH // 2, 200))
    draw_filled_heart(surface, (WIDTH // 2, 295), 62, (221, 88, 123))
    draw_text(surface, "Enter the secret number", fonts["subtitle"], (127, 67, 83), (WIDTH // 2, 375))
    pygame.draw.rect(surface, (255, 242, 245), (210, 423, 380, 79), border_radius=18)
    pygame.draw.rect(surface, (204, 132, 153), (210, 423, 380, 79), 2, border_radius=18)
    display = "  ".join("*" if index < len(pin) else "_" for index in range(len(LOCK_PIN)))
    draw_text(surface, display, fonts["subtitle"], (139, 58, 84), (WIDTH // 2, 462))
    for label, rect in lock_buttons():
        pygame.draw.rect(surface, (255, 241, 245), rect, border_radius=16)
        pygame.draw.rect(surface, (211, 140, 159), rect, 2, border_radius=16)
        font = fonts["hint"] if label in ("DEL", "OK") else fonts["subtitle"]
        draw_text(surface, label, font, (126, 53, 78), rect.center)
    if incorrect:
        draw_text(surface, "Sorry, try again!", fonts["subtitle"], (165, 42, 69), (WIDTH // 2, 1010))
    else:
        draw_text(surface, "Type the number or use the keypad", fonts["hint"], (141, 81, 96), (WIDTH // 2, 1010))
    draw_text(surface, "ENTER to unlock  |  BACKSPACE to erase", fonts["hint"], (141, 81, 96), (WIDTH // 2, 1050))


def draw_rainbow_text(surface, text, font, center, alpha=255):
    image = font.render(text, True, WHITE)
    if image.get_width() > WIDTH - 40:
        image = pygame.transform.smoothscale(
            image,
            (WIDTH - 40, round(image.get_height() * (WIDTH - 40) / image.get_width())),
        )
    colors = np.array([
        (255, 82, 102), (255, 170, 72), (255, 230, 105),
        (112, 225, 146), (96, 188, 255), (190, 130, 255), (255, 124, 196),
    ])
    position = np.linspace(0, len(colors) - 1, image.get_width())
    lower = np.floor(position).astype(int)
    upper = np.minimum(lower + 1, len(colors) - 1)
    blend = (position - lower)[:, None]
    rainbow = (colors[lower] * (1 - blend) + colors[upper] * blend).astype(np.uint8)
    pixels = pygame.surfarray.pixels3d(image)
    pixels[:] = rainbow[:, None, :]
    del pixels
    image.set_alpha(max(0, min(255, int(alpha))))
    surface.blit(image, image.get_rect(center=center))


def load_tamil_font(size):
    path = pygame.font.match_font(["nirmalaui", "latha", "vijaya", "notosanstamil"])
    if path is None:
        raise RuntimeError("A Tamil font is required. Install Nirmala UI, Latha, Vijaya, or Noto Sans Tamil.")
    font = pygame.font.Font(path, size)
    font.set_script("Taml")
    return font


def draw_typewriter_message(surface, text, visible_characters, font, center, elapsed):
    visible = text[:max(0, min(len(text), visible_characters))]
    if not visible:
        return

    text_image = font.render(visible, True, WHITE)
    full_width = font.size(text)[0]
    left = center[0] - full_width // 2
    visible_center = (left + text_image.get_width() // 2, center[1])
    draw_rainbow_text(surface, visible, font, visible_center)

    if visible_characters < len(text) and math.sin(elapsed * 18) > -0.15:
        cursor_x = left + text_image.get_width() + 4
        pygame.draw.line(
            surface,
            (255, 91, 125),
            (cursor_x, center[1] - text_image.get_height() // 2),
            (cursor_x, center[1] + text_image.get_height() // 2),
            2,
        )


@lru_cache(maxsize=1)
def make_greeting_panel():
    panel = pygame.Surface((740, 500), pygame.SRCALPHA)
    pygame.draw.rect(panel, (40, 10, 29, 225), panel.get_rect(), border_radius=28)
    return panel


def draw_birthday_greeting(surface, fonts, scene_time, elapsed):
    headline = "HAPPY BIRTHDAY"
    name = "ANU!"
    type_speed = 4.6
    headline_characters = int(max(0, scene_time - 0.2) * type_speed)
    name_start = 3.35
    name_characters = int(max(0, scene_time - name_start) * type_speed)
    surface.blit(make_greeting_panel(), (30, 320))

    draw_typewriter_message(
        surface,
        headline,
        headline_characters,
        fonts["greeting"],
        (WIDTH // 2, 395),
        elapsed,
    )
    draw_typewriter_message(
        surface,
        name,
        name_characters,
        fonts["greeting"],
        (WIDTH // 2, 495),
        elapsed + 0.7,
    )

    if name_characters >= len(name):
        tamil_opacity = min(255, max(0, round((scene_time - 4.2) * 400)))
        draw_rainbow_text(
            surface,
            "இனிய பிறந்தநாள்",
            fonts["tamil"],
            (WIDTH // 2, 570),
            tamil_opacity,
        )
        draw_rainbow_text(
            surface,
            "வாழ்த்துக்கள்",
            fonts["tamil"],
            (WIDTH // 2, 630),
            tamil_opacity,
        )
        pulse = 1 + 0.08 * math.sin(elapsed * 4.5)
        draw_filled_heart(surface, (WIDTH // 2, 705), round(45 * pulse), (218, 53, 95))
        draw_text(surface, "You make my world brighter", fonts["subtitle"], CREAM, (WIDTH // 2, 775))


def load_portrait(size):
    if not PORTRAIT_PATH.is_file():
        raise FileNotFoundError(f"Portrait image not found: {PORTRAIT_PATH}")

    image = pygame.image.load(str(PORTRAIT_PATH)).convert()
    scale = max(size[0] / image.get_width(), size[1] / image.get_height())
    scaled_size = (
        math.ceil(image.get_width() * scale),
        math.ceil(image.get_height() * scale),
    )
    image = pygame.transform.smoothscale(image, scaled_size)
    crop = pygame.Rect(0, 0, *size)
    crop.center = image.get_rect().center
    return image.subsurface(crop).copy()


def load_portrait_display(size):
    """Fit the finished portrait image without cropping or adding text."""
    return load_display_image(PORTRAIT_PATH, size)


def load_display_image(path, size):
    if not path.is_file():
        raise FileNotFoundError(f"Image not found: {path}")
    image = pygame.image.load(str(path)).convert()
    scale = min(size[0] / image.get_width(), size[1] / image.get_height())
    scaled_size = (
        max(1, round(image.get_width() * scale)),
        max(1, round(image.get_height() * scale)),
    )
    image = pygame.transform.smoothscale(image, scaled_size)
    display = pygame.Surface(size)
    display.fill((0, 0, 0))
    display.blit(image, image.get_rect(center=display.get_rect().center))
    return display


def draw_heart(surface, center, size, color, width=2):
    points = []
    for step in range(81):
        t = step * math.tau / 80
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        points.append((center[0] + x * size / 32, center[1] - y * size / 32))
    pygame.draw.lines(surface, color, True, points, width)


def draw_filled_heart(surface, center, size, color):
    points = []
    for step in range(81):
        t = step * math.tau / 80
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        points.append((round(center[0] + x * size / 32), round(center[1] - y * size / 32)))
    pygame.draw.polygon(surface, color, points)
    pygame.draw.lines(surface, PALE_GOLD, True, points, 2)


@lru_cache(maxsize=2)
def romantic_heart(size):
    heart = pygame.Surface((size + 4, size + 4), pygame.SRCALPHA)
    draw_filled_heart(heart, heart.get_rect().center, size, (221, 88, 123))
    heart.set_alpha(100)
    return heart


def draw_romantic_hearts(surface, elapsed):
    for index in range(8):
        x = (35, 95, WIDTH - 95, WIDTH - 35)[index % 4]
        x += round(12 * math.sin(elapsed * 0.8 + index))
        y = round((index * 173 - elapsed * (18 + index % 3 * 4)) % (HEIGHT + 40)) - 20
        heart = romantic_heart(20 if index % 2 else 28)
        surface.blit(heart, heart.get_rect(center=(x, y)))


def bezier_points(start, control1, control2, end, steps=32):
    points = []
    for step in range(steps + 1):
        t = step / steps
        inverse = 1 - t
        x = inverse ** 3 * start[0] + 3 * inverse ** 2 * t * control1[0] + 3 * inverse * t ** 2 * control2[0] + t ** 3 * end[0]
        y = inverse ** 3 * start[1] + 3 * inverse ** 2 * t * control1[1] + 3 * inverse * t ** 2 * control2[1] + t ** 3 * end[1]
        points.append((round(x), round(y)))
    return points


def draw_arrow(surface, tip, angle, shaft_length=170):
    direction = (math.cos(angle), math.sin(angle))
    normal = (-direction[1], direction[0])

    def point(distance, side=0):
        return (
            round(tip[0] - direction[0] * distance + normal[0] * side),
            round(tip[1] - direction[1] * distance + normal[1] * side),
        )

    tail = point(shaft_length)
    head_base = point(18)
    pygame.draw.line(surface, (91, 45, 35), tail, head_base, 5)
    pygame.draw.line(surface, (224, 185, 133), tail, head_base, 2)
    pygame.draw.polygon(surface, (190, 48, 77), (tail, point(shaft_length - 30, -10), point(shaft_length - 37, 0)))
    pygame.draw.polygon(surface, (248, 205, 197), (tail, point(shaft_length - 30, 10), point(shaft_length - 37, 0)))
    pygame.draw.polygon(
        surface,
        (231, 220, 187),
        (tip, point(18, -7), point(18, 7)),
    )
    pygame.draw.line(surface, (255, 247, 218), point(18, -5), point(18, 5), 1)


def archery_direction():
    delta_x = ARCHERY_TARGET[0] - ARCHERY_GRIP[0]
    delta_y = ARCHERY_TARGET[1] - ARCHERY_GRIP[1]
    length = math.hypot(delta_x, delta_y)
    return delta_x / length, delta_y / length


def archery_pull_amount(position):
    direction = archery_direction()
    pull_axis = (-direction[0], -direction[1])
    delta = (position[0] - ARCHERY_GRIP[0], position[1] - ARCHERY_GRIP[1])
    projected = delta[0] * pull_axis[0] + delta[1] * pull_axis[1]
    return max(0.0, min(float(ARCHERY_MAX_PULL), projected))


def draw_glossy_heart(surface, center, size):
    draw_filled_heart(surface, (center[0], center[1] + 3), size + 8, (196, 42, 84))
    draw_filled_heart(surface, center, size, (238, 72, 120))
    draw_filled_heart(
        surface,
        (center[0], center[1] - size // 13),
        round(size * 0.76),
        (255, 127, 163),
    )
    pygame.draw.ellipse(
        surface,
        (255, 242, 243),
        (center[0] - size // 4, center[1] - size // 3, size // 5, max(6, size // 10)),
    )
    pygame.draw.ellipse(
        surface,
        (255, 255, 255),
        (center[0] - size // 5, center[1] - size // 3, max(4, size // 14), max(4, size // 18)),
    )


def draw_archery_impact(surface, center, impact_time, elapsed, heart_size):
    progress = min(1.0, max(0.0, impact_time / 0.55))
    pygame.draw.circle(surface, (255, 153, 183), center, round(24 + 130 * progress), 2)
    draw_glossy_heart(surface, center, max(22, round(heart_size * (1 - 0.68 * progress))))
    for index in range(12):
        angle = math.tau * index / 12 + elapsed * 0.2
        distance = 18 + 92 * progress
        x = round(center[0] + math.cos(angle) * distance)
        y = round(center[1] + math.sin(angle) * distance)
        color = ((255, 130, 165), (255, 213, 182), (246, 174, 193))[index % 3]
        pygame.draw.ellipse(surface, color, (x - 4, y - 7, 8, 14))


def draw_archery_intro(
    surface,
    elapsed,
    shooting,
    shot_time,
    fonts,
    pull=0.0,
    shot_pull=ARCHERY_MAX_PULL,
):
    surface.blit(make_archery_background(), (0, 0))
    draw_romantic_hearts(surface, elapsed)
    target = (ARCHERY_TARGET[0], ARCHERY_TARGET[1] + round(5 * math.sin(elapsed * 1.1)))
    direction = archery_direction()
    normal = (-direction[1], direction[0])

    def local_point(along, side):
        return (
            round(ARCHERY_GRIP[0] + direction[0] * along + normal[0] * side),
            round(ARCHERY_GRIP[1] + direction[1] * along + normal[1] * side),
        )

    if shooting:
        draw_back = max(0.0, shot_pull * math.exp(-19 * shot_time)
                        + 8 * math.sin(48 * shot_time) * math.exp(-19 * shot_time))
    else:
        draw_back = max(0.0, min(float(ARCHERY_MAX_PULL), pull))

    top = local_point(0, -104)
    bottom = local_point(0, 104)
    belly = local_point(68 - draw_back * 0.2, 0)
    upper_limb = bezier_points(
        top,
        local_point(18, -82),
        local_point(62 - draw_back * 0.2, -40),
        belly,
    )
    lower_limb = bezier_points(
        belly,
        local_point(62 - draw_back * 0.2, 40),
        local_point(18, 82),
        bottom,
    )
    bow_points = upper_limb + lower_limb[1:]
    pygame.draw.lines(surface, (101, 51, 56), False, bow_points, 13)
    pygame.draw.lines(surface, (174, 96, 73), False, bow_points, 8)
    pygame.draw.lines(
        surface,
        (229, 167, 130),
        False,
        [(round(x - normal[0] * 2), round(y - normal[1] * 2)) for x, y in bow_points],
        2,
    )

    grip_start = local_point(48, -22)
    grip_end = local_point(48, 22)
    pygame.draw.line(surface, (101, 43, 48), grip_start, grip_end, 15)
    pygame.draw.line(surface, (193, 103, 82), grip_start, grip_end, 9)
    for side in (-14, -7, 0, 7, 14):
        pygame.draw.line(
            surface,
            (238, 194, 151),
            local_point(42, side),
            local_point(54, side),
            2,
        )

    nock = local_point(-draw_back, 0)
    upper_string = bezier_points(
        top,
        local_point(0, -70),
        local_point(-draw_back * 0.8, -24),
        nock,
        18,
    )
    lower_string = bezier_points(
        nock,
        local_point(-draw_back * 0.8, 24),
        local_point(0, 70),
        bottom,
        18,
    )
    pygame.draw.lines(surface, (143, 102, 91), False, upper_string + lower_string[1:], 3)
    pygame.draw.lines(surface, (255, 239, 218), False, upper_string + lower_string[1:], 1)

    heart_size = round(126 * (1 + 0.025 * math.sin(elapsed * 2.4)))
    flight_progress = min(1.0, max(0.0, shot_time / ARCHERY_FLIGHT_DURATION)) if shooting else 0.0
    if shooting and flight_progress >= 1:
        draw_archery_impact(surface, target, shot_time - ARCHERY_FLIGHT_DURATION, elapsed, heart_size)
    else:
        draw_glossy_heart(surface, target, heart_size)

    if shooting and flight_progress < 1:
        start_tip = local_point(170 - shot_pull, 0)
        progress = 1 - (1 - flight_progress) ** 2
        arc = 12 * math.sin(math.pi * flight_progress)
        delta_x = target[0] - start_tip[0]
        delta_y = target[1] - start_tip[1]
        arrow_tip = (
            round(start_tip[0] + delta_x * progress + normal[0] * arc),
            round(start_tip[1] + delta_y * progress + normal[1] * arc),
        )
        arc_velocity = 12 * math.pi * math.cos(math.pi * flight_progress)
        arrow_angle = math.atan2(
            delta_y + normal[1] * arc_velocity,
            delta_x + normal[0] * arc_velocity,
        )
        draw_arrow(surface, arrow_tip, arrow_angle)
    elif not shooting:
        draw_arrow(surface, local_point(170 - draw_back, 0), math.atan2(direction[1], direction[0]))

    draw_text(
        surface,
        "Made with love, just for you",
        fonts["subtitle"],
        (169, 105, 111),
        (WIDTH // 2, 255),
    )
    draw_text(surface, "PULL & RELEASE", fonts["subtitle"], (151, 92, 96), (WIDTH // 2, 1030))
    instruction = "Watch the heart open..." if shooting else "Drag the arrow back, then release  |  ENTER to shoot"
    draw_text(surface, instruction, fonts["hint"], (175, 118, 119), (WIDTH // 2, 1072))


def draw_cake_gift_box(surface, opening):
    opening = min(1.0, max(0.0, opening))
    opening = opening * opening * (3 - 2 * opening)
    slide = int(540 * opening)
    left = [
        (100 - slide, 435), (400 - slide, 455),
        (400 - slide, 1030), (100 - slide, 1050),
    ]
    right = [
        (400 + slide, 455), (700 + slide, 435),
        (700 + slide, 1050), (400 + slide, 1030),
    ]
    for panel in (left, right):
        pygame.draw.polygon(surface, (19, 34, 73), panel)
        pygame.draw.lines(surface, GOLD, True, panel, 4)
        pygame.draw.line(surface, (42, 59, 96), panel[0], panel[2], 2)
    if opening < 0.55:
        bow_x = 400
        pygame.draw.ellipse(surface, PALE_GOLD, (bow_x - 68, 614, 62, 42), 5)
        pygame.draw.ellipse(surface, PALE_GOLD, (bow_x + 6, 614, 62, 42), 5)
        pygame.draw.circle(surface, GOLD, (bow_x, 635), 12)
        pygame.draw.line(surface, GOLD, (bow_x - 2, 647), (bow_x - 30, 714), 4)
        pygame.draw.line(surface, GOLD, (bow_x + 2, 647), (bow_x + 29, 714), 4)


def gift_click_areas():
    return [pygame.Rect(x - 86, y - 120, 172, 210) for x, y in GIFT_CENTERS]


def point_to_canvas(position, window_size):
    scaled_size, offset = fit_viewport(window_size)
    if not pygame.Rect(offset, scaled_size).collidepoint(position):
        return None
    scale = scaled_size[0] / WIDTH
    return (
        (position[0] - offset[0]) / scale,
        (position[1] - offset[1]) / scale,
    )


def draw_gift_menu(surface, fonts, elapsed):
    draw_text(surface, "SOMETHING SPECIAL FOR YOU", fonts["gift_heading"], (142, 56, 83), (WIDTH // 2, 330))
    draw_text(surface, "Choose a gift, wrapped with love", fonts["subtitle"], (127, 67, 83), (WIDTH // 2, 410))
    for index, ((x, center_y), color) in enumerate(zip(GIFT_CENTERS, GIFT_COLORS), 1):
        y = center_y + round(math.sin(elapsed * 1.7 + index * 1.3) * 6)
        shadow = tuple(max(0, channel - 35) for channel in color)
        ribbon = (255, 221, 193)
        pygame.draw.ellipse(surface, (226, 172, 186), (x - 74, center_y + 78, 148, 17))
        pygame.draw.rect(surface, shadow, (x - 70, y - 32, 140, 110), border_radius=8)
        pygame.draw.rect(surface, color, (x - 70, y - 38, 140, 110), border_radius=8)
        pygame.draw.rect(surface, ribbon, (x - 12, y - 38, 24, 110))
        pygame.draw.rect(surface, shadow, (x - 77, y - 58, 154, 30), border_radius=6)
        pygame.draw.rect(surface, color, (x - 77, y - 63, 154, 28), border_radius=6)
        pygame.draw.rect(surface, ribbon, (x - 12, y - 63, 24, 28))
        pygame.draw.ellipse(surface, ribbon, (x - 49, y - 100, 48, 36), 7)
        pygame.draw.ellipse(surface, ribbon, (x + 1, y - 100, 48, 36), 7)
        pygame.draw.circle(surface, ribbon, (x, y - 65), 10)
        draw_text(surface, str(index), fonts["gift_number"], (124, 52, 75), (x, y + 15))
        draw_text(surface, f"GIFT {index}", fonts["tiny"], (127, 67, 83), (x, center_y + 115))


def draw_surprise_page(surface, image, index, fonts):
    surface.fill((255, 239, 243))
    if image is not None:
        surface.blit(image, image.get_rect(center=(WIDTH // 2, 460)))
    else:
        draw_text(surface, "Surprise image not found", fonts["subtitle"], CREAM, (WIDTH // 2, 460))

    pygame.draw.rect(surface, (247, 215, 226), (0, 920, WIDTH, HEIGHT - 920))
    pygame.draw.line(surface, (202, 125, 147), (120, 920), (WIDTH - 120, 920), 2)
    messages = (
        "A COUPLE MORE SURPRISES TO GO!",
        "ONE MORE SURPRISE TO GO!",
        "YOUR FINAL SURPRISE!",
    )
    draw_text(surface, messages[index], fonts["subtitle"], (121, 57, 78), (WIDTH // 2, 1000))
    draw_text(surface, "With all my love", fonts["hint"], (121, 57, 78), (WIDTH // 2, 1040))
    pygame.draw.rect(surface, (206, 126, 148), CONTINUE_BUTTON_RECT, border_radius=18)
    pygame.draw.rect(surface, (255, 237, 241), CONTINUE_BUTTON_RECT.inflate(-5, -5), border_radius=15)
    button_label = "FINISH" if index == 2 else "CLICK CONTINUE"
    draw_text(surface, button_label, fonts["subtitle"], (121, 57, 78), CONTINUE_BUTTON_RECT.center)


def draw_rose(surface, center, radius):
    x, y = center
    pygame.draw.circle(surface, (64, 5, 22), center, radius)
    layers = (
        (9, 0.58, 0.66, (124, 9, 30), (203, 38, 51)),
        (8, 0.39, 0.55, (164, 13, 36), (236, 65, 68)),
        (7, 0.23, 0.42, (130, 8, 30), (221, 51, 61)),
    )
    for count, distance, petal_scale, color, highlight in layers:
        for index in range(count):
            angle = math.tau * (index / count + distance)
            petal_size = max(8, int(radius * petal_scale * 2))
            petal = pygame.Surface((petal_size, petal_size), pygame.SRCALPHA)
            bounds = (petal_size // 8, petal_size // 5, petal_size * 3 // 4, petal_size * 3 // 5)
            pygame.draw.ellipse(petal, color, bounds)
            pygame.draw.arc(petal, highlight, bounds, 0.15, 2.95, max(1, radius // 30))
            petal = pygame.transform.rotate(petal, -math.degrees(angle))
            location = (
                x + math.cos(angle) * radius * distance,
                y + math.sin(angle) * radius * distance,
            )
            surface.blit(petal, petal.get_rect(center=location))
    pygame.draw.circle(surface, (94, 4, 27), center, max(4, radius // 5))
    for index in range(3):
        size = radius * (0.25 - index * 0.05)
        pygame.draw.arc(
            surface, (229, 65, 74),
            (x - size, y - size, size * 2, size * 2),
            0.6 + index, 4.4 + index, max(1, radius // 28),
        )


def draw_flower_arrangement(surface):
    rng = random.Random(54)
    for _ in range(45):
        x = rng.randint(-30, 815)
        y = rng.randint(1050, 1230)
        length = rng.randint(28, 55)
        leaf = pygame.Surface((length * 2, length), pygame.SRCALPHA)
        pygame.draw.ellipse(leaf, rng.choice(((30, 70, 44), (40, 91, 51), (63, 107, 55))), leaf.get_rect())
        pygame.draw.line(leaf, (109, 132, 75), (5, length // 2), (length * 2 - 5, length // 2), 1)
        leaf = pygame.transform.rotate(leaf, rng.randint(-70, 70))
        surface.blit(leaf, leaf.get_rect(center=(x, y)))

    for center, radius in (
        ((-10, 1128), 63), ((83, 1078), 50), ((168, 1155), 64),
        ((273, 1084), 56), ((354, 1172), 63), ((460, 1106), 48),
        ((548, 1196), 53), ((652, 1106), 53), ((759, 1177), 64),
    ):
        draw_rose(surface, center, radius)

    for _ in range(95):
        x = rng.randint(0, WIDTH - 1)
        y = rng.randint(1010, 1195)
        radius = rng.choice((2, 2, 3, 4))
        pygame.draw.circle(surface, (254, 239, 211), (x, y), radius)
        pygame.draw.circle(surface, (226, 188, 117), (x, y), max(1, radius // 3))

    points = []
    for x in range(0, WIDTH + 1, 5):
        y = 1040 + int(22 * math.sin(x / 88) + 32 * x / WIDTH)
        points.append((x, y))
    pygame.draw.lines(surface, (164, 114, 55), False, points, 2)
    glow = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    for x in range(30, WIDTH, 63):
        y = 1040 + int(22 * math.sin(x / 88) + 32 * x / WIDTH)
        pygame.draw.circle(glow, (255, 190, 90, 30), (x, y), 16)
        pygame.draw.circle(glow, (255, 210, 111, 75), (x, y), 8)
    surface.blit(glow, (0, 0))
    for x in range(30, WIDTH, 63):
        y = 1040 + int(22 * math.sin(x / 88) + 32 * x / WIDTH)
        pygame.draw.circle(surface, (255, 237, 177), (x, y), 3)


def make_birthday_card():
    card = pygame.Surface((WIDTH, HEIGHT))
    for y in range(HEIGHT):
        if y < 520:
            t = y / 520
            color = (int(91 + 91 * t), int(51 + 46 * t), int(75 - 30 * t))
        else:
            t = (y - 520) / (HEIGHT - 520)
            color = (int(65 - 44 * t), int(52 - 35 * t), int(66 - 43 * t))
        pygame.draw.line(card, color, (0, y), (WIDTH, y))

    for y in range(110):
        t = y / 110
        pygame.draw.line(
            card,
            (int(107 + 125 * t), int(60 + 75 * t), int(90 - 25 * t)),
            (0, y),
            (WIDTH, y),
        )
    pygame.draw.circle(card, (255, 187, 94), (115, 77), 31)
    pygame.draw.circle(card, (255, 231, 167), (115, 77), 20)
    pygame.draw.rect(card, (94, 70, 77), (0, 94, WIDTH, 16))
    for y in (97, 103, 108):
        pygame.draw.line(card, (222, 157, 105), (76, y), (155, y), 1)

    photo = load_portrait((500, 950))
    card.blit(photo, (0, 110))
    shade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    for x in range(410, WIDTH):
        alpha = min(228, int((x - 410) * 228 / 100))
        pygame.draw.line(shade, (20, 15, 29, alpha), (x, 0), (x, HEIGHT))
    for y in range(910, HEIGHT):
        alpha = int(195 * (y - 910) / (HEIGHT - 910))
        pygame.draw.line(shade, (18, 12, 23, alpha), (0, y), (410, y))
    card.blit(shade, (0, 0))

    script = pygame.font.SysFont("segoescript", 58)
    birthday = pygame.font.SysFont("segoescript", 67, bold=True)
    name = pygame.font.SysFont("segoescript", 52)
    message = pygame.font.SysFont("georgia", 22)
    message_italic = pygame.font.SysFont("georgia", 22, italic=True)
    signature = pygame.font.SysFont("segoescript", 27)
    center_x = 628

    draw_text(card, "Happy", script, (88, 42, 34), (center_x + 2, 128))
    draw_text(card, "Happy", script, WHITE, (center_x, 126))
    draw_text(card, "Birthday", birthday, (128, 57, 14), (center_x + 3, 223))
    draw_text(card, "Birthday", birthday, PALE_GOLD, (center_x, 220))
    draw_text(card, "Anu", name, WHITE, (center_x, 313))
    pygame.draw.arc(card, GOLD, (505, 342, 245, 42), 0.18, 2.98, 3)
    draw_heart(card, (488, 91), 33, PALE_GOLD, 3)
    draw_heart(card, (755, 115), 31, PALE_GOLD, 3)
    draw_heart(card, (758, 332), 27, GOLD, 3)

    for text, y in (
        ("On your special day,", 440),
        ("I just want you to know...", 474),
        ("You are truly special", 545),
        ("and you deserve all the", 579),
        ("happiness in the world.", 613),
        ("May your days be filled", 682),
        ("with love, laughter", 716),
        ("and beautiful memories.", 750),
    ):
        draw_text(card, text, message, CREAM, (center_x, y))
    draw_heart(card, (628, 814), 34, PALE_GOLD, 3)
    pygame.draw.line(card, (191, 145, 83), (519, 814), (592, 814), 2)
    pygame.draw.line(card, (191, 145, 83), (664, 814), (737, 814), 2)
    draw_text(card, "Stay happy, always...", message_italic, CREAM, (center_x, 873))
    draw_text(card, "You are so special", signature, PALE_GOLD, (center_x, 933))

    draw_flower_arrangement(card)
    draw_heart(card, (448, 1064), 37, PALE_GOLD, 3)
    return card


def draw_cake(surface, elapsed, glow, flame_glow, lit=True):
    rise = min(1.0, max(0.0, elapsed / 2.0))
    offset = int(125 * (1.0 - rise) ** 3)
    top = 560 + offset

    surface.blit(glow, (100, top - 160))

    pygame.draw.ellipse(surface, (5, 6, 16), (164, top + 286, 472, 76))
    pygame.draw.ellipse(surface, (107, 80, 47), (127, top + 267, 546, 77))
    pygame.draw.ellipse(surface, (221, 185, 112), (143, top + 269, 514, 64))
    pygame.draw.ellipse(surface, (255, 236, 188), (165, top + 273, 470, 48))
    pygame.draw.ellipse(surface, (255, 250, 229), (183, top + 276, 434, 34))
    pygame.draw.arc(surface, (255, 255, 246), (157, top + 270, 486, 58), math.pi, math.tau, 3)

    lower_x, lower_y, lower_w = 205, top + 169, 390
    pygame.draw.rect(surface, (223, 208, 178), (lower_x, lower_y, lower_w, 132), border_radius=18)
    pygame.draw.rect(surface, (249, 241, 220), (lower_x + 8, lower_y + 5, lower_w - 16, 116), border_radius=16)
    pygame.draw.line(surface, (255, 252, 239), (lower_x + 16, lower_y + 20), (lower_x + 16, lower_y + 106), 4)
    pygame.draw.line(surface, (216, 196, 159), (lower_x + lower_w - 12, lower_y + 21), (lower_x + lower_w - 12, lower_y + 108), 3)
    pygame.draw.ellipse(surface, (255, 250, 230), (lower_x, lower_y - 29, lower_w, 60))
    pygame.draw.ellipse(surface, (246, 232, 201), (lower_x + 10, lower_y - 25, lower_w - 20, 45))

    for index in range(15):
        x = lower_x + 15 + index * 25
        drip = 13 + (index * 19 % 20)
        pygame.draw.ellipse(surface, (255, 250, 230), (x, lower_y - 10, 17, drip + 10))

    band_y = top + 244
    pygame.draw.rect(surface, (12, 27, 62), (lower_x, band_y, lower_w, 30))
    pygame.draw.line(surface, (235, 201, 127), (lower_x + 4, band_y + 2), (lower_x + lower_w - 4, band_y + 2), 2)
    pygame.draw.line(surface, (235, 201, 127), (lower_x + 4, band_y + 28), (lower_x + lower_w - 4, band_y + 28), 2)
    for index in range(21):
        x = lower_x + 14 + index * 18
        pygame.draw.circle(surface, PALE_GOLD, (x, band_y + 15), 2)

    upper_x, upper_y, upper_w = 270, top + 31, 260
    pygame.draw.rect(surface, (219, 204, 175), (upper_x, upper_y, upper_w, 154), border_radius=22)
    pygame.draw.rect(surface, (249, 240, 218), (upper_x + 8, upper_y + 4, upper_w - 16, 137), border_radius=20)
    pygame.draw.line(surface, (255, 253, 241), (upper_x + 17, upper_y + 24), (upper_x + 17, upper_y + 124), 3)
    pygame.draw.line(surface, (218, 198, 161), (upper_x + upper_w - 12, upper_y + 22), (upper_x + upper_w - 12, upper_y + 124), 2)
    pygame.draw.ellipse(surface, (255, 252, 236), (upper_x, top + 7, upper_w, 48))
    pygame.draw.ellipse(surface, (249, 238, 208), (upper_x + 10, top + 12, upper_w - 20, 32))
    for index in range(15):
        x = upper_x + 12 + index * 17
        y = top + 28 + (index % 2) * 4
        pygame.draw.circle(surface, (214, 180, 112), (x, y), 2)
        pygame.draw.circle(surface, (255, 250, 232), (x, upper_y + 76 + (index * 29 % 45)), 2)

    candle_colors = ((21, 39, 78), (230, 195, 119), (245, 232, 205))
    for index in range(9):
        center_x = 306 + index * 23
        candle_height = 63 + (index % 3) * 7
        candle_y = top + 20 - candle_height
        pygame.draw.rect(surface, candle_colors[index % 3], (center_x - 5, candle_y, 10, candle_height), border_radius=3)
        pygame.draw.line(surface, (255, 249, 223), (center_x - 2, candle_y + 6), (center_x - 2, top + 16), 1)

        if lit:
            flicker = 0.88 + 0.12 * math.sin(elapsed * 12 + index * 1.8)
            flame_y = candle_y - 29
            surface.blit(flame_glow, (center_x - 26, flame_y - 15))
            pygame.draw.polygon(
                surface,
                (255, 174, 56),
                (
                    (center_x, flame_y + 25),
                    (center_x - 9, flame_y + 10),
                    (center_x - 5, flame_y + 1),
                    (center_x, flame_y - 10),
                    (center_x + 7, flame_y + 3),
                    (center_x + 9, flame_y + 13),
                ),
            )
            pygame.draw.ellipse(
                surface,
                (255, 247, 211),
                (center_x - 3, flame_y + 7, 6, 14),
            )

    return top


def make_smoke():
    puffs = []
    for index in range(9):
        center_x = 306 + index * 23
        candle_height = 63 + (index % 3) * 7
        candle_y = 560 + 20 - candle_height
        for _ in range(5):
            puffs.append(
                [
                    center_x + random.uniform(-3, 3),
                    candle_y - 25 + random.uniform(-4, 4),
                    random.uniform(-11, 11),
                    random.uniform(-37, -19),
                    random.uniform(0.7, 1.5),
                    random.uniform(5, 10),
                ]
            )
    return puffs


def draw_smoke(surface, puffs, dt):
    remaining = []
    for x, y, vx, vy, life, radius in puffs:
        x += vx * dt
        y += vy * dt
        life -= dt
        radius += dt * 5
        if life > 0:
            shade = int(37 + 25 * min(1.0, life))
            color = (shade, shade, min(100, shade + 12))
            pygame.draw.circle(surface, color, (int(x), int(y)), max(1, int(radius)))
            remaining.append([x, y, vx, vy, life, radius])
    return remaining


def make_confetti():
    colors = (GOLD, PALE_GOLD, WHITE, (180, 194, 220), (207, 172, 119))
    return [
        [
            random.uniform(0, WIDTH),
            random.uniform(-HEIGHT, 0),
            random.uniform(-65, 65),
            random.uniform(80, 235),
            random.uniform(0, math.tau),
            random.uniform(-4.5, 4.5),
            random.choice(colors),
            random.randint(4, 9),
        ]
        for _ in range(190)
    ]


def make_fireworks():
    particles = []
    colors = (
        (255, 86, 159), (255, 200, 74), (83, 229, 153),
        (96, 167, 255), (208, 112, 255), (255, 245, 206),
    )
    for center_x in (random.randint(145, 300), random.randint(500, 655)):
        center_y = random.randint(155, 630)
        color = random.choice(colors)
        for index in range(180):
            angle = math.tau * index / 180 + random.uniform(-0.035, 0.035)
            speed = random.uniform(110, 270)
            life = random.uniform(1.5, 2.5)
            particles.append(
                [
                    float(center_x),
                    float(center_y),
                    math.cos(angle) * speed,
                    math.sin(angle) * speed,
                    life,
                    color if random.random() < 0.8 else random.choice(colors),
                ]
            )
    return particles


def make_firework_background():
    background = pygame.Surface((WIDTH, HEIGHT))
    for y in range(HEIGHT):
        blend = y / HEIGHT
        color = (
            int(47 + 22 * blend),
            int(15 + 13 * blend),
            int(33 + 21 * blend),
        )
        pygame.draw.line(background, color, (0, y), (WIDTH, y))
    rng = random.Random(72)
    for _ in range(100):
        x, y = rng.randrange(WIDTH), rng.randrange(HEIGHT - 160)
        pygame.draw.circle(background, (107, 54, 74), (x, y), rng.choice((1, 1, 2)))
    x = 0
    while x < WIDTH:
        width, height = rng.randint(55, 105), rng.randint(70, 180)
        top = HEIGHT - height
        pygame.draw.rect(background, (67, 29, 48), (x, top, width, height))
        for wx in range(x + 8, min(x + width - 5, WIDTH), 15):
            for wy in range(top + 10, HEIGHT - 5, 18):
                if rng.random() < 0.33:
                    pygame.draw.rect(background, (197, 117, 128), (wx, wy, 3, 4))
        x += width + 2
    return background


def draw_fireworks(surface, particles, dt, elapsed):
    glow = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    remaining = []
    for x, y, vx, vy, life, color in particles:
        x += vx * dt
        y += vy * dt
        vx *= 0.985 ** (dt * 60)
        vy += 95 * dt
        life -= dt
        if life <= 0:
            continue
        brightness = min(1.0, life / 0.7)
        flicker = 0.65 + 0.35 * abs(math.sin(elapsed * 15 + x * 0.13 + y * 0.07))
        intensity = brightness * flicker
        point = (int(x), int(y))
        tail = (int(x - vx * 0.075), int(y - vy * 0.075))
        pygame.draw.circle(glow, (*color, int(90 * intensity)), point, 5)
        pygame.draw.line(glow, (*color, int(100 * intensity)), tail, point, 5)
        pygame.draw.line(glow, (*color, int(220 * intensity)), tail, point, 2)
        pygame.draw.circle(glow, (255, 255, 235, int(240 * intensity)), point, 2)
        remaining.append([x, y, vx, vy, life, color])
    surface.blit(glow, (0, 0))
    return remaining


def fit_viewport(size):
    scale = min(size[0] / WIDTH, size[1] / HEIGHT)
    scaled = (max(1, int(WIDTH * scale)), max(1, int(HEIGHT * scale)))
    offset = ((size[0] - scaled[0]) // 2, (size[1] - scaled[1]) // 2)
    return scaled, offset


def load_eye_artwork():
    try:
        image = pygame.image.load(str(EYE_ART_PATH)).convert()
        scale = min(WIDTH / image.get_width(), HEIGHT / image.get_height())
        size = (max(1, round(image.get_width() * scale)),
                max(1, round(image.get_height() * scale)))
        return pygame.transform.smoothscale(image, size)
    except (FileNotFoundError, OSError, pygame.error) as exc:
        print("Warning: Could not load eye artwork:", exc)
        return None


def main():
    pygame.init()
    pygame.mixer.init(frequency=22050, size=-16, channels=2, buffer=512)
    
    pygame.display.set_caption("Make a Wish")
    screen_info = pygame.display.Info()
    scale = min(0.9, screen_info.current_w * 0.9 / WIDTH, screen_info.current_h * 0.86 / HEIGHT)
    window_size = (max(360, int(WIDTH * scale)), max(540, int(HEIGHT * scale)))
    window = pygame.display.set_mode(window_size, pygame.RESIZABLE)
    canvas = pygame.Surface((WIDTH, HEIGHT))
    background = make_background()
    firework_background = make_firework_background()
    stars = make_stars()
    cake_glow = make_cake_glow()
    flame_glow = make_flame_glow()
    surprise_images = [
        load_display_image(path, SURPRISE_IMAGE_SIZE)
        for path in (PORTRAIT_PATH, COUPLES_PATH, EYE_ART_PATH)
    ]
    clock = pygame.time.Clock()
    fonts = {
        "title": pygame.font.SysFont("georgia", 69, bold=True),
        "subtitle": pygame.font.SysFont("georgia", 30, italic=True),
        "hint": pygame.font.SysFont("georgia", 18, italic=True),
        "tiny": pygame.font.SysFont("georgia", 16),
        "gift_heading": pygame.font.SysFont("georgia", 43, bold=True),
        "gift_number": pygame.font.SysFont("georgia", 34, bold=True),
        "greeting": pygame.font.SysFont("consolas", 88, bold=True),
        "tamil": load_tamil_font(48),
    }

    celebration_sound = generate_celebration_sound()
    birthday_chime = generate_birthday_chime()
    custom_music = False

    scene = LOCK
    scene_time = 0.0
    lock_pin = ""
    lock_incorrect = False
    intro_shooting = False
    intro_dragging = False
    intro_pull = 0.0
    intro_shot_pull = ARCHERY_MAX_PULL
    elapsed = 0.0
    wish_charge = 0.0
    surprise_index = 0
    space_held = False
    fullscreen = False
    last_window_size = window_size
    smoke = []
    confetti = []
    fireworks = []
    running = True
    celebration_sound_played = False
    birthday_sound_played = False
    greeting_voice = None
    next_firework_time = 0.7

    while running:
        dt = min(clock.tick(FPS) / 1000.0, 0.05)
        elapsed += dt
        scene_time += dt
        pulse = (math.sin(elapsed * 2.1) + 1) / 2

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.VIDEORESIZE and not fullscreen:
                window = pygame.display.set_mode(event.size, pygame.RESIZABLE)
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_F11:
                    fullscreen = not fullscreen
                    if fullscreen:
                        last_window_size = window.get_size()
                        window = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
                    else:
                        window = pygame.display.set_mode(last_window_size, pygame.RESIZABLE)
                elif event.key == pygame.K_r:
                    pygame.mixer.music.stop()
                    stop_birthday_greeting(greeting_voice)
                    greeting_voice = None
                    scene, scene_time, wish_charge = LOCK, 0.0, 0.0
                    lock_pin = ""
                    lock_incorrect = False
                    surprise_index = 0
                    intro_shooting = False
                    intro_dragging = False
                    intro_pull = 0.0
                    intro_shot_pull = ARCHERY_MAX_PULL
                    space_held = False
                    smoke.clear()
                    confetti.clear()
                    fireworks.clear()
                    celebration_sound_played = False
                    birthday_sound_played = False
                elif scene == LOCK:
                    lock_key = None
                    if pygame.K_0 <= event.key <= pygame.K_9:
                        lock_key = str(event.key - pygame.K_0)
                    elif event.key == pygame.K_KP0:
                        lock_key = "0"
                    elif pygame.K_KP1 <= event.key <= pygame.K_KP9:
                        lock_key = str(event.key - pygame.K_KP1 + 1)
                    elif event.key == pygame.K_BACKSPACE:
                        lock_key = "DEL"
                    elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                        lock_key = "OK"
                    if lock_key is not None:
                        lock_pin, lock_incorrect, unlocked = handle_lock_input(lock_pin, lock_key)
                        if unlocked:
                            scene, scene_time = INTRO, 0.0
                elif scene == INTRO and event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    if not intro_shooting:
                        intro_shooting = True
                        intro_shot_pull = ARCHERY_MAX_PULL
                        intro_pull = 0.0
                        scene_time = 0.0
                    else:
                        scene, scene_time, wish_charge = CAKE, 0.0, 0.0
                        space_held = event.key == pygame.K_SPACE
                elif scene == CAKE and event.key == pygame.K_SPACE:
                    space_held = True
                elif scene == CELEBRATION and event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    if scene_time < GREETING_DURATION:
                        scene_time = GREETING_DURATION
                    else:
                        scene, scene_time = GIFTS, 0.0
                        smoke.clear()
                        confetti.clear()
                        fireworks.clear()
                elif scene == GIFTS and event.key in (pygame.K_1, pygame.K_2, pygame.K_3):
                    surprise_index = event.key - pygame.K_1
                    scene, scene_time = SURPRISE, 0.0
                elif scene == SURPRISE and event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    if surprise_index < len(surprise_images) - 1:
                        surprise_index += 1
                        scene_time = 0.0
                    else:
                        pygame.mixer.music.stop()
                        stop_birthday_greeting(greeting_voice)
                        greeting_voice = None
                        scene, scene_time, wish_charge = LOCK, 0.0, 0.0
                        lock_pin, lock_incorrect = "", False
                        surprise_index = 0
                        intro_shooting = False
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                position = point_to_canvas(event.pos, window.get_size())
                if position is None:
                    continue
                if scene == LOCK:
                    for label, rect in lock_buttons():
                        if rect.collidepoint(position):
                            lock_pin, lock_incorrect, unlocked = handle_lock_input(lock_pin, label)
                            if unlocked:
                                scene, scene_time = INTRO, 0.0
                            break
                elif scene == INTRO and not intro_shooting and ARCHERY_DRAG_RECT.collidepoint(position):
                    intro_dragging = True
                    intro_pull = 0.0
                elif scene == GIFTS:
                    for index, area in enumerate(gift_click_areas()):
                        if area.collidepoint(position):
                            surprise_index = index
                            scene, scene_time = SURPRISE, 0.0
                            break
                elif scene == SURPRISE and CONTINUE_BUTTON_RECT.collidepoint(position):
                    if surprise_index < len(surprise_images) - 1:
                        surprise_index += 1
                        scene_time = 0.0
                    else:
                        pygame.mixer.music.stop()
                        stop_birthday_greeting(greeting_voice)
                        greeting_voice = None
                        scene, scene_time, wish_charge = LOCK, 0.0, 0.0
                        lock_pin, lock_incorrect = "", False
                        surprise_index = 0
                        intro_shooting = False
            elif event.type == pygame.MOUSEMOTION and scene == INTRO and intro_dragging:
                position = point_to_canvas(event.pos, window.get_size())
                if position is not None:
                    intro_pull = archery_pull_amount(position)
            elif event.type == pygame.MOUSEBUTTONUP and event.button == 1 and intro_dragging:
                position = point_to_canvas(event.pos, window.get_size())
                if position is not None:
                    intro_pull = archery_pull_amount(position)
                if intro_pull >= 12:
                    intro_shot_pull = round(intro_pull)
                    intro_shooting = True
                    scene_time = 0.0
                intro_dragging = False
                intro_pull = 0.0
            elif event.type == pygame.KEYUP and event.key == pygame.K_SPACE:
                space_held = False

        if scene == INTRO and intro_shooting and scene_time >= ARROW_SHOT_DURATION:
            scene, scene_time, wish_charge = CAKE, 0.0, 0.0
            intro_shooting = False
            intro_dragging = False
            intro_pull = 0.0
            space_held = False
        elif scene == CAKE:
            if space_held:
                wish_charge = min(1.0, wish_charge + dt / 1.35)
            else:
                wish_charge = max(0.0, wish_charge - dt * 0.75)
            if wish_charge >= 1.0:
                scene, scene_time = CELEBRATION, 0.0
                space_held = False
                smoke = make_smoke()
                confetti = make_confetti()
                fireworks = make_fireworks()
                celebration_sound_played = False
                birthday_sound_played = False
                next_firework_time = 0.7
        elif scene == CELEBRATION and scene_time >= GREETING_DURATION:
            scene, scene_time = GIFTS, 0.0
            smoke.clear()
            confetti.clear()
            fireworks.clear()
        canvas.blit(background, (0, 0))
        draw_stars(canvas, stars, elapsed, 1.0 + wish_charge * 0.25)
        if scene in (LOCK, CAKE, GIFTS):
            draw_romantic_hearts(canvas, elapsed)

        if scene == LOCK:
            draw_number_lock(canvas, fonts, lock_pin, lock_incorrect)
        elif scene == INTRO:
            draw_archery_intro(
                canvas,
                elapsed,
                intro_shooting,
                scene_time,
                fonts,
                intro_pull,
                intro_shot_pull,
            )
        elif scene == CAKE:
            draw_cake(canvas, scene_time, cake_glow, flame_glow, lit=True)
            if scene_time < CAKE_OPEN_DURATION:
                draw_cake_gift_box(canvas, scene_time / CAKE_OPEN_DURATION)
            draw_text(
                canvas,
                "Press and hold SPACE to make your wish.",
                fonts["hint"],
                CREAM,
                (WIDTH // 2, 1010),
                190 + pulse * 60,
            )
            line_left, line_right, line_y = 300, 500, 1045
            pygame.draw.line(canvas, (107, 96, 79), (line_left, line_y), (line_right, line_y), 1)
            if wish_charge:
                charge_x = line_left + int((line_right - line_left) * wish_charge)
                pygame.draw.line(canvas, GOLD, (line_left, line_y), (charge_x, line_y), 3)
            draw_text(canvas, "R  restart       F  fullscreen       ESC  exit", fonts["tiny"], (139, 138, 148), (WIDTH // 2, 1150))
        elif scene == CELEBRATION:
            canvas.blit(firework_background, (0, 0))
            if scene_time >= next_firework_time:
                fireworks.extend(make_fireworks())
                next_firework_time += 0.7
            active_confetti = []
            for x, y, vx, vy, angle, spin, color, size in confetti:
                x += vx * dt + math.sin(angle) * 20 * dt
                y += vy * dt
                angle += spin * dt
                vy += 24 * dt
                if y < HEIGHT + 20:
                    rect = pygame.Rect(int(x), int(y), size, max(3, size // 2))
                    pygame.draw.rect(canvas, color, rect)
                    active_confetti.append([x, y, vx, vy, angle, spin, color, size])
            confetti = active_confetti
            fireworks = draw_fireworks(canvas, fireworks, dt, elapsed)
            draw_birthday_greeting(canvas, fonts, scene_time, elapsed)
            draw_text(canvas, "R  restart       F11  fullscreen       ESC  exit", fonts["tiny"], CREAM, (WIDTH // 2, 1170))

            if not celebration_sound_played:
                custom_music = play_custom_music()
                if not custom_music:
                    celebration_sound.play()
                greeting_voice = speak_birthday_greeting()
                celebration_sound_played = True
            
            if scene_time > 1.2 and not birthday_sound_played:
                if not custom_music:
                    birthday_chime.play()
                birthday_sound_played = True

        elif scene == GIFTS:
            draw_gift_menu(canvas, fonts, elapsed)
        elif scene == SURPRISE:
            draw_surprise_page(canvas, surprise_images[surprise_index], surprise_index, fonts)

        scaled_size, offset = fit_viewport(window.get_size())
        window.fill((0, 0, 0))
        window.blit(pygame.transform.smoothscale(canvas, scaled_size), offset)
        pygame.display.flip()

    stop_birthday_greeting(greeting_voice)
    pygame.quit()
    return 0


if __name__ == "__main__":
    sys.exit(main())
