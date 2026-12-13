"""
My Buildathon 2 project (Pygame)
TODO: change this line to your game's name

Run (terminal inside the project-pygame folder):
    python game.py

This boilerplate already works: a start screen, a player you move with the arrow keys,
and a game-over screen. Fill in the TODOs to turn it into YOUR game.

Game states:  "start"  ->  SPACE  ->  "playing"  ->  (your rule)  ->  "game_over"  ->  SPACE  ->  "playing"
"""
import pygame
import random
import math
import os
from array import array

# ==========================================
# INITIALIZATION
# ==========================================

pygame.mixer.pre_init(22050, -16, 1, 512)
pygame.init()

WIDTH, HEIGHT = 900, 650
FPS = 60

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("CATCH THE BALL - ULTIMATE EDITION")

clock = pygame.time.Clock()

# ==========================================
# COLOURS
# ==========================================

BG = (12, 17, 38)
WHITE = (255, 255, 255)
BLUE = (60, 160, 255)
CYAN = (40, 230, 230)
GOLD = (255, 210, 50)
RED = (255, 65, 80)
GREEN = (60, 230, 130)
PURPLE = (180, 100, 255)
DARK = (25, 35, 65)

# ==========================================
# FONTS
# ==========================================

font = pygame.font.SysFont("arial", 25, bold=True)
small_font = pygame.font.SysFont("arial", 18)
title_font = pygame.font.SysFont("arial", 65, bold=True)
big_font = pygame.font.SysFont("arial", 42, bold=True)

# ==========================================
# SOUND SYSTEM
# ==========================================

muted = False
audio_available = pygame.mixer.get_init() is not None

background_sound = None
win_sound = None
lose_sound = None
catch_sound = None
bonus_sound = None
shield_sound = None
background_channel = None


def create_tune(notes, duration=0.20):
    if not audio_available:
        return None

    samples = array("h")

    for frequency in notes:
        count = int(22050 * duration)

        for i in range(count):
            t = i / 22050

            envelope = min(1, i / 300) * min(
                1, (count - i) / 500
            )

            wave = math.sin(2 * math.pi * frequency * t)

            value = int(8500 * envelope * wave)

            samples.append(value)

    return pygame.mixer.Sound(buffer=samples.tobytes())


if audio_available:
    try:
        background_sound = create_tune(
            [262, 330, 392, 330, 294, 349, 440, 392],
            0.25
        )

        win_sound = create_tune(
            [523, 659, 784, 1047, 784, 1047],
            0.30
        )

        lose_sound = create_tune(
            [392, 330, 262, 196],
            0.40
        )

        catch_sound = create_tune(
            [600, 800],
            0.08
        )

        bonus_sound = create_tune(
            [523, 659, 784],
            0.12
        )

        shield_sound = create_tune(
            [440, 660, 880],
            0.12
        )

        background_channel = pygame.mixer.Channel(0)

    except pygame.error:
        audio_available = False


def play_effect(sound):
    if audio_available and not muted and sound:
        sound.play()


def start_music():
    if audio_available and not muted and background_sound:
        background_channel.stop()
        background_channel.play(background_sound, loops=-1)
        background_channel.set_volume(0.22)


def stop_music():
    if audio_available and background_channel:
        background_channel.stop()


def pause_music():
    if audio_available and background_channel:
        background_channel.pause()


def resume_music():
    if audio_available and background_channel:
        if not muted:
            background_channel.unpause()


# ==========================================
# HIGH SCORE
# ==========================================

HIGH_SCORE_FILE = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "highscore.txt"
)


def load_high_score():
    try:
        with open(HIGH_SCORE_FILE, "r") as f:
            return int(f.read().strip())
    except (OSError, ValueError):
        return 0


def save_high_score():
    try:
        with open(HIGH_SCORE_FILE, "w") as f:
            f.write(str(high_score))
    except OSError:
        pass


high_score = load_high_score()

# ==========================================
# DIFFICULTY
# ==========================================

DIFFICULTIES = {
    "EASY": {
        "speed": 0.8,
        "spawn": 85,
        "bomb": 0.02
    },

    "NORMAL": {
        "speed": 1.0,
        "spawn": 65,
        "bomb": 0.05
    },

    "HARD": {
        "speed": 1.25,
        "spawn": 48,
        "bomb": 0.09
    }
}

difficulty = "EASY"

# ==========================================
# BACKGROUND STARS
# ==========================================

stars = []

for _ in range(100):
    stars.append([
        random.randint(0, WIDTH),
        random.randint(0, HEIGHT),
        random.randint(1, 3)
    ])


def draw_background():
    screen.fill(BG)

    for star in stars:
        pygame.draw.circle(
            screen,
            (75, 100, 155),
            (int(star[0]), int(star[1])),
            star[2]
        )

        star[1] += 0.5

        if star[1] > HEIGHT:
            star[0] = random.randint(0, WIDTH)
            star[1] = 0


# ==========================================
# PARTICLE EFFECTS
# ==========================================

particles = []


def create_particles(x, y, color):
    for _ in range(15):
        particles.append([
            x,
            y,
            random.uniform(-3, 3),
            random.uniform(-4, 2),
            random.randint(3, 6),
            color
        ])


def update_particles():
    for p in particles[:]:
        p[0] += p[2]
        p[1] += p[3]
        p[3] += 0.08
        p[4] -= 0.12

        if p[4] <= 0:
            particles.remove(p)
        else:
            pygame.draw.circle(
                screen,
                p[5],
                (int(p[0]), int(p[1])),
                max(1, int(p[4]))
            )


# ==========================================
# DRAW TEXT
# ==========================================

def draw_text(text, font_type, color, x, y):
    image = font_type.render(str(text), True, color)
    rect = image.get_rect(center=(x, y))
    screen.blit(image, rect)


# ==========================================
# GAME VARIABLES
# ==========================================

def reset_game():
    global player, score, lives, level
    global objects, spawn_timer, particles
    global shield_timer, combo, combo_timer

    player = pygame.Rect(
        WIDTH // 2 - 45,
        HEIGHT - 85,
        90,
        30
    )

    score = 0
    lives = 5
    level = 1

    objects = []
    particles = []

    spawn_timer = 0
    shield_timer = 0
    combo = 0
    combo_timer = 0


# ==========================================
# CREATE OBJECTS
# ==========================================

def create_object():
    chance = random.random()

    bomb_chance = DIFFICULTIES[difficulty]["bomb"]

    if chance < bomb_chance:
        obj_type = "bomb"
        color = RED
        points = 0

    elif chance < bomb_chance + 0.08:
        obj_type = "shield"
        color = PURPLE
        points = 0

    elif chance < bomb_chance + 0.23:
        obj_type = "bonus"
        color = GREEN
        points = 30

    else:
        obj_type = "ball"
        color = GOLD
        points = 10

    radius = 17

    speed = random.uniform(2, 3)

    speed *= DIFFICULTIES[difficulty]["speed"]

    speed += min(level // 5, 1)

    objects.append({
        "x": random.randint(radius, WIDTH - radius),
        "y": -radius,
        "radius": radius,
        "speed": speed,
        "type": obj_type,
        "color": color,
        "points": points
    })


# ==========================================
# DRAW OBJECTS
# ==========================================

def draw_objects():
    for obj in objects:
        x = int(obj["x"])
        y = int(obj["y"])
        r = obj["radius"]

        pygame.draw.circle(
            screen,
            obj["color"],
            (x, y),
            r
        )

        pygame.draw.circle(
            screen,
            WHITE,
            (x - 5, y - 6),
            4
        )

        if obj["type"] == "bomb":
            pygame.draw.circle(
                screen,
                WHITE,
                (x, y),
                r,
                2
            )

            pygame.draw.line(
                screen,
                WHITE,
                (x - 6, y - 6),
                (x + 6, y + 6),
                3
            )


# ==========================================
# PLAYER
# ==========================================

def draw_player():
    color = PURPLE if shield_timer > 0 else CYAN

    pygame.draw.rect(
        screen,
        color,
        player,
        border_radius=12
    )

    pygame.draw.rect(
        screen,
        WHITE,
        player,
        2,
        border_radius=12
    )

    pygame.draw.circle(
        screen,
        WHITE,
        (player.centerx, player.top + 8),
        5
    )

    if shield_timer > 0:
        pygame.draw.circle(
            screen,
            PURPLE,
            player.center,
            55,
            3
        )


# ==========================================
# HUD
# ==========================================

def draw_hud():
    pygame.draw.rect(
        screen,
        DARK,
        (15, 15, WIDTH - 30, 55),
        border_radius=12
    )

    draw_text(
        f"SCORE: {score}",
        font,
        GOLD,
        110,
        42
    )

    draw_text(
        f"BEST: {high_score}",
        small_font,
        WHITE,
        340,
        42
    )

    draw_text(
        f"LIVES: {lives}",
        font,
        RED,
        555,
        42
    )

    draw_text(
        f"LEVEL: {level}",
        font,
        CYAN,
        755,
        42
    )


# ==========================================
# MENU SCREEN
# ==========================================

def draw_menu():
    draw_background()

    draw_text(
        "CATCH THE BALL",
        title_font,
        CYAN,
        WIDTH // 2,
        155
    )

    draw_text(
        "ULTIMATE EDITION",
        big_font,
        GOLD,
        WIDTH // 2,
        220
    )

    draw_text(
        "SELECT DIFFICULTY",
        font,
        WHITE,
        WIDTH // 2,
        290
    )

    draw_text(
        "1 - EASY     2 - NORMAL     3 - HARD",
        small_font,
        GREEN,
        WIDTH // 2,
        330
    )

    draw_text(
        f"CURRENT: {difficulty}",
        font,
        PURPLE,
        WIDTH // 2,
        375
    )

    draw_text(
        "PRESS SPACE TO START",
        font,
        GOLD,
        WIDTH // 2,
        435
    )

    draw_text(
        "ARROW KEYS / A-D TO MOVE",
        small_font,
        WHITE,
        WIDTH // 2,
        490
    )

    draw_text(
        "M - SOUND ON/OFF",
        small_font,
        CYAN,
        WIDTH // 2,
        530
    )

    draw_text(
        "BEST SCORE: " + str(high_score),
        small_font,
        WHITE,
        WIDTH // 2,
        575
    )


# ==========================================
# PAUSE SCREEN
# ==========================================

def draw_pause():
    draw_text(
        "GAME PAUSED",
        title_font,
        GOLD,
        WIDTH // 2,
        270
    )

    draw_text(
        "PRESS P TO RESUME",
        font,
        WHITE,
        WIDTH // 2,
        350
    )

    draw_text(
        "PRESS ESC TO EXIT",
        small_font,
        RED,
        WIDTH // 2,
        410
    )


# ==========================================
# GAME OVER SCREEN
# ==========================================

def draw_game_over():
    draw_text(
        "GAME OVER",
        title_font,
        RED,
        WIDTH // 2,
        220
    )

    draw_text(
        f"YOUR SCORE: {score}",
        big_font,
        GOLD,
        WIDTH // 2,
        310
    )

    draw_text(
        f"BEST SCORE: {high_score}",
        font,
        CYAN,
        WIDTH // 2,
        375
    )

    draw_text(
        "PRESS SPACE TO PLAY AGAIN",
        font,
        WHITE,
        WIDTH // 2,
        450
    )

    draw_text(
        "PRESS ESC TO EXIT",
        small_font,
        WHITE,
        WIDTH // 2,
        500
    )


# ==========================================
# VICTORY SCREEN
# ==========================================

def draw_winning_screen():
    draw_background()

    for _ in range(3):
        x = random.randint(0, WIDTH)
        y = random.randint(0, HEIGHT)

        pygame.draw.circle(
            screen,
            random.choice([GOLD, CYAN, PURPLE, GREEN]),
            (x, y),
            random.randint(2, 5)
        )

    draw_text(
        "YOU WIN!",
        title_font,
        GOLD,
        WIDTH // 2,
        210
    )

    draw_text(
        "CONGRATULATIONS!",
        big_font,
        GREEN,
        WIDTH // 2,
        290
    )

    draw_text(
        f"YOUR SCORE: {score}",
        font,
        WHITE,
        WIDTH // 2,
        365
    )

    draw_text(
        "PRESS SPACE TO PLAY AGAIN",
        font,
        CYAN,
        WIDTH // 2,
        445
    )

    draw_text(
        "PRESS ESC TO EXIT",
        small_font,
        WHITE,
        WIDTH // 2,
        500
    )


# ==========================================
# INITIAL STATE
# ==========================================

reset_game()

state = "menu"
running = True

# ==========================================
# MAIN GAME LOOP
# ==========================================

while running:

    clock.tick(FPS)

    # --------------------------------------
    # EVENTS
    # --------------------------------------

    for event in pygame.event.get():

        if event.type == pygame.QUIT:
            running = False

        if event.type == pygame.KEYDOWN:

            if event.key == pygame.K_ESCAPE:
                running = False

            # SOUND CONTROL
            if event.key == pygame.K_m:

                muted = not muted

                if audio_available:
                    if muted:
                        background_channel.set_volume(0)
                    elif state == "playing":
                        background_channel.set_volume(0.22)

            # MENU
            if state == "menu":

                if event.key == pygame.K_1:
                    difficulty = "EASY"

                elif event.key == pygame.K_2:
                    difficulty = "NORMAL"

                elif event.key == pygame.K_3:
                    difficulty = "HARD"

                elif event.key == pygame.K_SPACE:
                    reset_game()
                    state = "playing"
                    start_music()

            # PLAYING
            elif state == "playing":

                if event.key == pygame.K_p:
                    state = "paused"
                    pause_music()

            # PAUSED
            elif state == "paused":

                if event.key == pygame.K_p:
                    state = "playing"
                    resume_music()

            # RESTART
            elif state in ("game_over", "won"):

                if event.key == pygame.K_SPACE:
                    reset_game()
                    state = "playing"
                    start_music()

    # --------------------------------------
    # BACKGROUND
    # --------------------------------------

    draw_background()

    # ======================================
    # PLAYING STATE
    # ======================================

    if state == "playing":

        keys = pygame.key.get_pressed()

        # PLAYER MOVEMENT
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            player.x -= 7

        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            player.x += 7

        player.clamp_ip(screen.get_rect())

        # LEVEL
        level = 1 + score // 100

        # SPAWN OBJECTS
        spawn_timer += 1

        spawn_limit = max(
            45,
            DIFFICULTIES[difficulty]["spawn"] - level * 2
        )

        if spawn_timer >= spawn_limit:
            create_object()
            spawn_timer = 0

        # SHIELD TIMER
        if shield_timer > 0:
            shield_timer -= 1

        # COMBO TIMER
        if combo_timer > 0:
            combo_timer -= 1
        else:
            combo = 0

        # OBJECT MOVEMENT
        for obj in objects[:]:

            obj["y"] += obj["speed"]

            object_rect = pygame.Rect(
                obj["x"] - obj["radius"],
                obj["y"] - obj["radius"],
                obj["radius"] * 2,
                obj["radius"] * 2
            )

            # COLLISION
            if player.colliderect(object_rect):

                obj_type = obj["type"]

                if obj_type == "ball":

                    score += 10
                    combo += 1
                    combo_timer = 90

                    create_particles(
                        obj["x"], obj["y"], GOLD
                    )

                    play_effect(catch_sound)

                elif obj_type == "bonus":

                    score += 30

                    create_particles(
                        obj["x"], obj["y"], GREEN
                    )

                    play_effect(bonus_sound)

                elif obj_type == "shield":

                    shield_timer = FPS * 8

                    create_particles(
                        obj["x"], obj["y"], PURPLE
                    )

                    play_effect(shield_sound)

                elif obj_type == "bomb":

                    if shield_timer <= 0:
                        lives -= 1
                        create_particles(
                            obj["x"], obj["y"], RED
                        )
                    else:
                        score += 5

                objects.remove(obj)

            # MISSED OBJECTS
            elif obj["y"] - obj["radius"] > HEIGHT:

                # Missing balls never costs a life.
                objects.remove(obj)

        # COMBO BONUS
        if combo >= 5:
            score += 20
            combo = 0

        # HIGH SCORE
        if score > high_score:
            high_score = score
            save_high_score()

        # WIN CONDITION
        if score >= 300:

            state = "won"
            stop_music()
            play_effect(win_sound)

        # LOSE CONDITION
        elif lives <= 0:

            state = "game_over"
            stop_music()
            play_effect(lose_sound)

        # DRAW GAME
        draw_objects()
        draw_player()
        draw_hud()
        update_particles()

        if shield_timer > 0:
            draw_text(
                "SHIELD ACTIVE",
                small_font,
                PURPLE,
                WIDTH // 2,
                HEIGHT - 25
            )

        if combo > 1:
            draw_text(
                f"COMBO x{combo}",
                font,
                GOLD,
                WIDTH // 2,
                100
            )

    # ======================================
    # MENU
    # ======================================

    elif state == "menu":
        draw_menu()

    # ======================================
    # PAUSED
    # ======================================

    elif state == "paused":

        draw_objects()
        draw_player()
        draw_hud()
        update_particles()
        draw_pause()

    # ======================================
    # GAME OVER
    # ======================================

    elif state == "game_over":
        draw_game_over()

    # ======================================
    # WINNING
    # ======================================

    elif state == "won":
        draw_winning_screen()

    # ======================================
    # DISPLAY
    # ======================================

    pygame.display.flip()

# ==========================================
# EXIT
# ==========================================

stop_music()
pygame.quit()