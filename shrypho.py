"shrypho"
"""WELCOME TO SHRYPHO, THE BREAKS COMPANION FOR THE DAY WORK- SHYPHO WILL REMIND YOU ABOUT TIME
- THE USER CAN: UTILIZE POMODORO CLOCK, BREAKS, BODY STRETCH REMINDER, WARTER BREAK, MEDICINE REMINDERS
AND A LIST OF TO DO TASK FOR THE DAY WHILE THE USER WORKS ON THE PC- SHRYPHO IS A COMPANION AND WILL
ATTEND THE USERS TIMER NEEDS"""

import pygame
import time
import ctypes
from ctypes import wintypes
import json
import math
import os


pygame.init()
big_font = pygame.font.Font(None, 120)

text_w, text_h = big_font.size("00:00")
TIMER_W = text_w + 40
CLOCK_H = text_h + 100                 # the small timer: status line, clock, Menu and Pause
PANEL_H = 130                          # extra room when the reminders drawer slides down
TIMER_H = CLOCK_H + PANEL_H + 40       # the whole window, with room for the drawer handle



TRANSPARENT = (255,0,255)
CARD = (255, 246, 224)     # shell cream
DARK = (13, 48, 78)        # deep navy
ORANGE = (243, 139, 18)
TAN = (230, 177, 104)
HOVER = (243, 166, 40)          # warm orange when the mouse is over a button
CORAL = (242, 108, 92)          # the music note
GRAY = (120, 120, 125)
BLUE = (11, 94, 168)
GREEN = (34, 139, 60)
WATER = [(126, 216, 208), (84, 192, 198), (48, 158, 184), (30, 122, 160), (20, 88, 130)]
SAND = (243, 217, 166)



title_font = pygame.font.Font(None, 56)
button_font = pygame.font.Font(None, 32)
small_font = pygame.font.Font(None, 26)

MENU_W, MENU_H = 320, 480

# Shrypho animation frames (for the button hover icons)
HERE = os.path.dirname(os.path.abspath(__file__))           # the folder this file is in

def load_frames(folder_name):
    """Load every picture in assets/<folder_name> into a list, in order."""
    folder = os.path.join(HERE, "assets", folder_name)
    frames = []
    for name in sorted(os.listdir(folder)):
        frames.append(pygame.image.load(os.path.join(folder, name)))
    return frames

chair_frames = load_frames("shrypho_frames")     # Shrypho spinning on the chair
coffee_frames = load_frames("coffee_frames")     # Shrypho with a steaming coffee
water_frames = load_frames("water_frames")       # falling water drop with a +1
medicine_frames = load_frames("medicine_frames") # pill with green sparkles
eat_frames = load_frames("eat_frames")           # Shrypho eating
todo_frames = load_frames("todo_frames")         # the to do list
background_frames = load_frames("background_frames")   # the ocean behind every screen


# The foods Shrypho can eat: (frames, frames per second)
FOODS = {
    "zucchini": (load_frames("zucchini_frames"), 6),
    "algae": (load_frames("algae_frames"), 8),
    "spinach": (load_frames("spinach_frames"), 6),
    "larvae": (load_frames("larvae_frames"), 3),
}
FOOD_ORDER = ["zucchini", "algae", "spinach", "larvae"]    # they take turns, one each round
FOOD_LABELS = {"zucchini": "ocean zucchini", "algae": "spirulina algae", "spinach": "spinach", "larvae": "larvae"}

# Which animation each action gets: (frames, frames per second)
ANIMATIONS = {
    "water": (water_frames, 25),
    "medicine": (medicine_frames, 4),
    "feed": (eat_frames, 5),
    "todo": (todo_frames, 7),
}
DEFAULT_ANIMATION = (chair_frames, 7)            # every other button gets the chair Shrypho
STRETCH_ANIMATION = (chair_frames, 7)            # stand-in: swap in your stretch GIF when it's ready

COMING_SOON = {
    "todo": ("To do list", "Shrypho will keep track", "of your tasks for the day."),
    "water": ("Water breaks", "Shrypho will remind you", "to drink water."),
    "stretch": ("Back stretch", "Shrypho will remind you", "to uncurl and stretch."),
    "medicine": ("Medicine timer", "Shrypho will remind you", "when it's medicine time."),
}

# Pomodoro settings
MINUTE = 60                      # TESTING TIP: change to 1 so every "minute" lasts 1 second
FOCUS_SECONDS = 25 * MINUTE
BREAK_SECONDS = 5 * MINUTE

# Back stretch reminder settings
STRETCH_EVERY = 30 * MINUTE      # a stretch after every 30 minutes of Pomodoro time
STRETCH_SECONDS = 1 * MINUTE     # how long each stretch lasts

# Water reminder settings
WATER_EVERY = 45 * MINUTE        # a water reminder after every 45 minutes of Pomodoro time

# Feed Shrypho settings
EAT_SECONDS = 4                  # how long Shrypho munches after each feeding
FOOD_SIZE = 64                   # how big each food is drawn
SIDE_W = 72                      # room for one column of food beside the timer
FOODS_PER_COLUMN = 4             # after 4 foods, start another column

# Music: the song that plays when the app opens
START_SONG = os.path.join(HERE, "assets", "music", "start.ogg")
music_ready = False              # becomes True if the song loads
music_on = False
if os.path.exists(START_SONG):   # no song yet? the app still opens, just without music
    try:
        pygame.mixer.music.load(START_SONG)
        pygame.mixer.music.set_volume(0.4)   # 0.0 is silent, 1.0 is full volume
        pygame.mixer.music.play(-1)          # -1 = repeat forever
        music_ready = True
        music_on = True
    except pygame.error as problem:
        print("Could not play the song:", problem)

# Alarm: rings when the 25 minutes of focus end and when the 5 minute break ends
ALARM_SOUND = os.path.join(HERE, "assets", "sounds", "alarm.ogg")
alarm = None                     # stays None if the sound is missing
alarm_ringing = False
if os.path.exists(ALARM_SOUND):
    try:
        alarm = pygame.mixer.Sound(ALARM_SOUND)
        alarm.set_volume(1.0)                # 0.0 is silent, 1.0 is full volume
    except pygame.error as problem:
        print("Could not load the alarm:", problem)


# Saving: food and meals are kept in a small file, so they're still there tomorrow
SAVE_FILE = os.path.join(HERE, "shrypho_save.json")

def load_progress():
    """Read (pantry, meals) from the save file. No file yet? Start at 0."""
    try:
        with open(SAVE_FILE) as file:
            data = json.load(file)
    except (OSError, ValueError):
        data = {}
    saved = data.get("pantry", {})
    pantry = {}
    for name in FOOD_ORDER:
        pantry[name] = saved.get(name, 0)
    return pantry, data.get("meals", 0)

def save_progress():
    """Write the food and meals to the save file."""
    with open(SAVE_FILE, "w") as file:
        json.dump({"pantry": pantry, "meals": meals}, file)


user32 = ctypes.windll.user32
# Tell Python the exact types Windows expects, so "-1" (always on top) is understood
user32.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int,
                                ctypes.c_int, ctypes.c_int, wintypes.UINT]

def stay_on_top(hwnd):
    """Keep Shrypho above other windows, without taking over your clicks or typing."""
    is_on_top = user32.GetWindowLongW(hwnd, -20) & 0x8
    if not is_on_top:
        user32.SetWindowPos(hwnd, -1, 0, 0, 0, 0, 0x0001 | 0x0002 | 0x0010)

def make_window(width, height):
    """Open the window/ can change size and apply the Windows tricks"""
    screen = pygame.display.set_mode((width,height), pygame.NOFRAME)
    pygame.display.set_caption("Shrypho")
    hwnd = pygame.display.get_wm_info()["window"]
    style = user32.GetWindowLongW(hwnd, -20)
    user32.SetWindowLongW(hwnd, -20, style |0x80000)
    user32.SetLayeredWindowAttributes(hwnd, 0xFF00FF, 0, 1)
    stay_on_top(hwnd)
    return screen, hwnd

def make_timer_window():
    """The timer card, plus see-through space on the right where the food appears."""
    columns = (cycles + FOODS_PER_COLUMN - 1) // FOODS_PER_COLUMN      # 1-4 cycles: 1 column, 5-8: 2...
    return make_window(TIMER_W + columns * SIDE_W, TIMER_H)

def pixel_box(surface, rect, color, step=4):
    """A box with stepped pixel-art corners, made of 3 overlapping rectangles."""
    x, y, w, h = rect
    pygame.draw.rect(surface, color, (x + 2 * step, y, w - 4 * step, h))           # tall middle
    pygame.draw.rect(surface, color, (x + step, y + step, w - 2 * step, h - 2 * step))
    pygame.draw.rect(surface, color, (x, y + 2 * step, w, h - 4 * step))           # wide middle


def draw_card(screen, width, height):
    """Invisible background + your ocean inside a navy pixel border."""
    screen.fill(TRANSPARENT)
    pixel_box(screen, (0, 0, width, height), DARK)              # the navy border

    # Pick the frame for right now (it switches once a second)
    frame = background_frames[int(time.time()) % len(background_frames)]
    # Grow it by a whole number, so the pixels stay sharp and square
    frame_w, frame_h = frame.get_size()
    grow = math.ceil(max(width / frame_w, height / frame_h))       # smallest whole number that fills the card
    picture = pygame.transform.scale(frame, (frame_w * grow, frame_h * grow))
    # Cut it to the shape inside the border, with the sand at the bottom
    sea = pygame.Surface((width, height), pygame.SRCALPHA)
    pixel_box(sea, (4, 4, width - 8, height - 8), (255, 255, 255, 255))
    sea.blit(picture, ((width - picture.get_width()) // 2, height - picture.get_height()), special_flags=pygame.BLEND_RGBA_MIN)
    screen.blit(sea, (0, 0))


def draw_text(screen, words, font, x, y, color=DARK):
    """Draw words with their CENTER at (x, y)."""
    image = font.render(words, False, color)
    screen.blit(image, image.get_rect(center=(x, y)))


def draw_animation(screen, animation, size, x, y, alpha=255):
    """Draw the current frame of an animation with its CENTER at (x, y).
    alpha is how solid it looks: 255 = normal, smaller = faded."""
    frames, speed = animation
    frame_number = int(time.time() * speed) % len(frames)
    picture = pygame.transform.scale(frames[frame_number], (size, size))
    picture.set_alpha(alpha)
    screen.blit(picture, picture.get_rect(center=(x, y)))


def draw_session_foods(screen):
    """Draw the food collected this session beside the timer, top to bottom."""
    for number, name in enumerate(session_foods):
        column = number // FOODS_PER_COLUMN
        row = number % FOODS_PER_COLUMN
        x = TIMER_W + column * SIDE_W + SIDE_W // 2
        y = 40 + row * 74
        draw_animation(screen, FOODS[name], FOOD_SIZE, x, y)


def draw_music_icon(screen, rect):
    """A little music note. Coral = on, gray with a line through it = off."""
    if music_on:
        color = CORAL
    else:
        color = GRAY
    x, y = rect.center
    pygame.draw.circle(screen, color, (x - 6, y + 8), 4)                        # left note
    pygame.draw.circle(screen, color, (x + 6, y + 6), 4)                        # right note
    pygame.draw.line(screen, color, (x - 3, y + 8), (x - 3, y - 8), 2)          # left stem
    pygame.draw.line(screen, color, (x + 9, y + 6), (x + 9, y - 10), 2)         # right stem
    pygame.draw.line(screen, color, (x - 3, y - 8), (x + 9, y - 10), 4)         # bar on top
    if not music_on:
        pygame.draw.line(screen, DARK, (x - 11, y - 11), (x + 11, y + 12), 3)   # crossed out


def draw_icon(screen, animation, size, x, y):
    """Like draw_animation, but trims the empty space around each picture first,
    so small things (like the falling drop) fill the icon. CENTER at (x, y)."""
    frames, speed = animation
    frame = frames[int(time.time() * speed) % len(frames)]
    box = frame.get_bounding_rect()                              # the part that isn't see-through
    if box.width == 0 or box.height == 0:                        # a blank frame: nothing to draw
        return
    frame = frame.subsurface(box)                                # cut off the see-through edges
    grow = size / max(frame.get_width(), frame.get_height())     # biggest that still fits
    w, h = round(frame.get_width() * grow), round(frame.get_height() * grow)
    picture = pygame.transform.scale(frame, (w, h))
    screen.blit(picture, picture.get_rect(center=(x, y)))


def draw_drawer_handle(screen, rect):
    """Show which reminders are on, plus an arrow that says which way the drawer will move."""
    icons = []
    if water_on:
        icons.append(ANIMATIONS["water"])
    if stretch_on:
        icons.append(STRETCH_ANIMATION)
    x = rect.x + 22
    if icons:
        for animation in icons:
            draw_icon(screen, animation, 26, x, rect.centery)
            x += 34
    else:
        draw_text(screen, "Reminders", small_font, rect.x + 54, rect.centery)
    # the arrow: points down when closed, up when open
    ax, ay = rect.right - 18, rect.centery
    if drawer_open:
        points = [(ax - 7, ay + 4), (ax + 7, ay + 4), (ax, ay - 4)]
    else:
        points = [(ax - 7, ay - 4), (ax + 7, ay - 4), (ax, ay + 4)]
    pygame.draw.polygon(screen, DARK, points)


def draw_button(screen, rect, label, action):
    mouse_is_over = rect.collidepoint(pygame.mouse.get_pos())
    if mouse_is_over:
        fill = HOVER
    else:
        fill = CARD
    pixel_box(screen, rect.move(0, 4), DARK)            # navy shadow underneath
    pixel_box(screen, rect, DARK)                       # navy border
    pixel_box(screen, rect.inflate(-6, -6), fill, 3)    # the inside

    if action == "music":                # this button has a picture instead of words
        draw_music_icon(screen, rect)
        return

    if action == "drawer":               # the handle: GIFs of the reminders that are on, and an arrow
        draw_drawer_handle(screen, rect)
        return

    if action in ("stretch_toggle", "water_toggle"):     # these buttons need two lines of words
        if action == "stretch_toggle":
            title, is_on, color = "1 minute back stretch", stretch_on, GREEN
        else:
            title, is_on, color = "Water break", water_on, BLUE
        if is_on:
            state = "ON"
        else:
            state = "OFF"
            color = GRAY
        draw_text(screen, title, small_font, rect.centerx, rect.centery - 10, color)
        draw_text(screen, f"reminder: {state}", small_font, rect.centerx, rect.centery + 11, color)
        return

    if action.startswith("feed_"):       # food buttons: a picture and how many you have
        name = action.removeprefix("feed_")
        if pantry[name] > 0:
            alpha, color = 255, GREEN
        else:
            alpha, color = 80, GRAY      # none left: faded
        draw_animation(screen, FOODS[name], rect.width - 10, rect.centerx, rect.y + 38, alpha)   # fits the button
        draw_text(screen, f"x{pantry[name]}", small_font, rect.centerx, rect.bottom - 13, color)
        return

    text_x = rect.centerx
    if mouse_is_over and rect.width >= 100:                      # tiny buttons (- and +) have no room
        animation = ANIMATIONS.get(action, DEFAULT_ANIMATION)     # no match? use the chair
        size = rect.height - 8                                    # small: fits inside the button
        draw_animation(screen, animation, size, rect.x + 6 + size // 2, rect.centery)   # left side
        text_x = rect.centerx + size // 2                         # slide the words right
    if len(label) == 1:                  # one-character labels like - and + get a bigger font
        font = title_font
    else:
        font = button_font
    draw_text(screen, label, font, text_x, rect.centery)


def get_buttons(current_screen):
    """The buttons on each screen, as (rectangle, label, action)."""
    buttons = []
    if current_screen == "menu":
        options = [
            ("Pomodoro timer", "pomodoro"),
            ("To do list", "todo"),
            ("Medicine timer", "medicine"),
            ("Feed Shrypho", "feed"),
        ]
        y = 120
        for label, action in options:
            buttons.append((pygame.Rect(30, y, MENU_W - 60, 54), label, action))
            y += 70
        buttons.append((pygame.Rect(30, MENU_H - 70, MENU_W - 60, 44), "Quit", "quit"))
        buttons.append((pygame.Rect(MENU_W - 54, 16, 38, 38), "", "music"))      # top right corner
    elif current_screen == "pomodoro_setup":
        buttons.append((pygame.Rect(30, 178, 64, 54), "-", "cycles_minus"))
        buttons.append((pygame.Rect(MENU_W - 94, 178, 64, 54), "+", "cycles_plus"))
        buttons.append((pygame.Rect(30, 320, MENU_W - 60, 54), "Start", "start_pomodoro"))
        buttons.append((pygame.Rect(30, MENU_H - 70, MENU_W - 60, 44), "Back to menu", "menu"))
    elif current_screen == "pomodoro":
        buttons.append((pygame.Rect(14, CLOCK_H - 46, 110, 34), "Menu", "menu"))
        if stretching:
            buttons.append((pygame.Rect(TIMER_W - 124, CLOCK_H - 46, 110, 34), "Skip", "skip_stretch"))
        elif water_showing:
            buttons.append((pygame.Rect(TIMER_W - 124, CLOCK_H - 46, 110, 34), "Done", "water_done"))
        else:
            if mode == "done":
                toggle_label = "Again"
            elif timer_on:
                toggle_label = "Pause"
            else:
                toggle_label = "Start"
            buttons.append((pygame.Rect(TIMER_W - 124, CLOCK_H - 46, 110, 34), toggle_label, "toggle"))
            if drawer > 0.5:                     # the drawer is (mostly) open: show the on/off buttons
                buttons.append((pygame.Rect(14, CLOCK_H + 2, TIMER_W - 28, 52), "", "stretch_toggle"))
                buttons.append((pygame.Rect(14, CLOCK_H + 64, TIMER_W - 28, 52), "", "water_toggle"))
            # the handle hangs off the bottom of the card, and moves down with the drawer
            buttons.append((pygame.Rect(TIMER_W // 2 - 64, card_h - 6, 128, 34), "", "drawer"))
    elif current_screen == "feed":
        gap = 8
        width = (MENU_W - 60 - gap * (len(FOOD_ORDER) - 1)) // len(FOOD_ORDER)   # share the row equally
        x = 30
        for name in FOOD_ORDER:
            buttons.append((pygame.Rect(x, 310, width, 92), "", "feed_" + name))
            x += width + gap
        buttons.append((pygame.Rect(30, MENU_H - 70, MENU_W - 60, 44), "Back to menu", "menu"))
    else:  # todo, medicine (and water, stretch)
        buttons.append((pygame.Rect(30, MENU_H - 70, MENU_W - 60, 44), "Back to menu", "menu"))
    return buttons


def ring_alarm():
    """Play the alarm, and pause the song so they don't play on top of each other."""
    global alarm_ringing
    if alarm is not None:
        alarm.stop()                                         # in case it's still ringing
        alarm.play()
        alarm_ringing = True
        if music_on:
            pygame.mixer.music.pause()


def get_session_seconds():
    """How much Pomodoro time has gone by since Start (pauses don't count)."""
    one_cycle = FOCUS_SECONDS + BREAK_SECONDS
    finished = (current_cycle - 1) * one_cycle               # all the cycles before this one
    if mode == "focus":
        return finished + FOCUS_SECONDS - seconds_left
    else:                                                    # break or done
        return finished + one_cycle - seconds_left


current_screen = "menu"
screen, hwnd = make_window(MENU_W, MENU_H)


running = True
clock = pygame.time.Clock()

# Pomodoro state (what's happening right now)
cycles = 4                 # how many cycles the user picked
current_cycle = 1          # which cycle we're on
mode = "focus"             # "focus", "break" or "done"
timer_on = False
seconds_left = FOCUS_SECONDS
end_time = 0

# Back stretch state
stretch_on = False         # is the reminder turned on?
stretching = False         # are we in the middle of a stretch?
stretch_end = 0            # when the current stretch finishes
next_stretch = STRETCH_EVERY    # the next stretch happens at this much Pomodoro time

# Water reminder state
water_on = False           # is the reminder turned on?
water_showing = False      # is the water drop on screen right now?
next_water = WATER_EVERY   # the next reminder happens at this much Pomodoro time

# Reminders drawer state
drawer_open = False        # did they open the drawer?
drawer = 0.0               # how far open it is right now: 0 = closed, 1 = open
card_h = CLOCK_H           # how tall the timer card is right now

# Feed Shrypho state
pantry, meals = load_progress()   # how many of each food we have, and how many meals were eaten
session_foods = []         # the food collected this session, shown beside the timer
food_message = ""          # for example "+1 spinach!"
food_message_until = 0     # show that message until this time
eat_until = 0              # Shrypho keeps munching until this time

while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            running = False
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            # Which button (if any) did the click land on?
            action = None
            for rect, label, button_action in get_buttons(current_screen):
                if rect.collidepoint(event.pos):
                    action = button_action

            if action is None:
                user32.ReleaseCapture()              # clicked empty space -> drag
                user32.SendMessageW(hwnd, 0xA1, 2, 0)
            elif action == "quit":
                running = False
            elif action == "menu":
                current_screen = "menu"
                screen, hwnd = make_window(MENU_W, MENU_H)
            elif action == "pomodoro":
                if timer_on or stretching:               # a session is running: go back to it
                    current_screen = "pomodoro"
                    screen, hwnd = make_timer_window()
                else:                                    # otherwise pick the cycles first
                    current_screen = "pomodoro_setup"
                    screen, hwnd = make_window(MENU_W, MENU_H)
            elif action == "cycles_minus":
                if cycles > 1:                           # at least 1 cycle
                    cycles -= 1
            elif action == "cycles_plus":
                if cycles < 12:                          # at most 12 cycles (6 hours!)
                    cycles += 1
            elif action == "start_pomodoro":
                current_cycle = 1
                mode = "focus"
                seconds_left = FOCUS_SECONDS
                end_time = time.time() + seconds_left
                timer_on = True
                next_stretch = STRETCH_EVERY
                next_water = WATER_EVERY
                water_showing = False
                session_foods = []
                current_screen = "pomodoro"
                screen, hwnd = make_timer_window()
            elif action == "toggle":
                if mode == "done":                       # finished everything: pick again
                    current_screen = "pomodoro_setup"
                    screen, hwnd = make_window(MENU_W, MENU_H)
                elif timer_on:
                    timer_on = False                     # pause
                else:
                    end_time = time.time() + seconds_left   # keep going
                    timer_on = True
            elif action == "drawer":
                drawer_open = not drawer_open            # slide down, or slide back up
            elif action == "stretch_toggle":
                stretch_on = not stretch_on              # on -> off, off -> on
            elif action == "skip_stretch":
                stretch_end = time.time()                # the stretch is over right now
            elif action == "water_toggle":
                water_on = not water_on
            elif action == "water_done":
                water_showing = False                    # they drank their water
            elif action == "music":
                if music_on:
                    pygame.mixer.music.pause()
                    music_on = False
                elif music_ready:                        # does nothing if there's no song
                    if not alarm_ringing:                # if it's ringing, the song waits its turn
                        pygame.mixer.music.unpause()
                    music_on = True
            elif action.startswith("feed_"):             # clicked one of the foods
                name = action.removeprefix("feed_")
                if pantry[name] > 0 and time.time() >= eat_until:    # have some, and not still eating
                    pantry[name] -= 1
                    meals += 1
                    save_progress()
                    eat_until = time.time() + EAT_SECONDS
                    if name in session_foods:            # it's eaten, so take it off the side too
                        session_foods.remove(name)
            else:                                    # todo, medicine, feed (and water, stretch)
                current_screen = action
                screen, hwnd = make_window(MENU_W, MENU_H)



    # 2. UPDATE: count down, and move to the next part of the cycle when time runs out
    if timer_on:
        seconds_left = end_time - time.time()
        if seconds_left <= 0:
            ring_alarm()                                 # focus or break just ended
            if mode == "focus":                          # focus over -> break
                mode = "break"
                seconds_left = BREAK_SECONDS
                end_time = time.time() + seconds_left
            else:                                        # break over -> a full cycle is finished!
                total_earned = sum(pantry.values()) + meals            # all the food ever earned
                name = FOOD_ORDER[total_earned % len(FOOD_ORDER)]      # whose turn is it?
                pantry[name] += 1                        # Shrypho's reward
                session_foods.append(name)
                save_progress()
                food_message = f"+1 {FOOD_LABELS[name]}!"
                food_message_until = time.time() + 5
                if current_cycle < cycles:               # more to do -> next cycle
                    current_cycle += 1
                    mode = "focus"
                    seconds_left = FOCUS_SECONDS
                    end_time = time.time() + seconds_left
                else:                                    # that was the last one -> all done
                    mode = "done"
                    seconds_left = 0
                    timer_on = False

        # Is it time for a back stretch?
        if get_session_seconds() >= next_stretch:
            next_stretch += STRETCH_EVERY
            if stretch_on:
                stretching = True
                stretch_end = time.time() + STRETCH_SECONDS
                timer_on = False                         # pause the Pomodoro clock
                current_screen = "pomodoro"              # show the stretch, even from another screen
                screen, hwnd = make_timer_window()

        # Is it time to drink water? (the clock keeps running for this one)
        if get_session_seconds() >= next_water:
            next_water += WATER_EVERY
            if water_on:
                water_showing = True                     # stays until they click Done
                current_screen = "pomodoro"
                screen, hwnd = make_timer_window()

    if stretching and time.time() >= stretch_end:        # stretch over -> the clock continues
        stretching = False
        if mode != "done":
            end_time = time.time() + seconds_left
            timer_on = True

    if alarm_ringing and alarm.get_num_channels() == 0:  # alarm finished -> the song comes back
        alarm_ringing = False
        if music_on:
            pygame.mixer.music.unpause()

    # Slide the drawer a little closer to where it should be. It opens by itself for a reminder.
    if drawer_open or stretching or water_showing:
        target = 1
    else:
        target = 0
    drawer += (target - drawer) * 0.25           # a quarter of the way each frame = smooth slide
    if abs(target - drawer) < 0.01:
        drawer = target
    card_h = CLOCK_H + round(PANEL_H * drawer)

    if current_screen == "menu":
        draw_card(screen, MENU_W, MENU_H)
        draw_text(screen, "Shrypho", title_font, MENU_W // 2, 50)
        draw_text(screen, "What do you need today?", small_font, MENU_W // 2, 88, DARK)

    elif current_screen == "pomodoro_setup":
        draw_card(screen, MENU_W, MENU_H)
        draw_text(screen, "Pomodoro", title_font, MENU_W // 2, 50)
        draw_text(screen, f"1 cycle = {round(FOCUS_SECONDS / MINUTE)} min focus", small_font, MENU_W // 2, 92, DARK)
        draw_text(screen, f"+ {round(BREAK_SECONDS / MINUTE)} min break", small_font, MENU_W // 2, 114, DARK)
        draw_text(screen, "How many cycles?", button_font, MENU_W // 2, 152)
        draw_text(screen, str(cycles), big_font, MENU_W // 2, 208)
        total_minutes = round(cycles * (FOCUS_SECONDS + BREAK_SECONDS) / MINUTE)
        draw_text(screen, f"Total: {total_minutes // 60}h {total_minutes % 60:02d}m", small_font, MENU_W // 2, 272, DARK)

    elif current_screen == "pomodoro":
        draw_card(screen, TIMER_W, card_h)
        shown_seconds = seconds_left
        if stretching:
            status = "Stretch your back!"
            color = GREEN
            shown_seconds = max(0, stretch_end - time.time())
            draw_text(screen, "Pomodoro is paused", small_font, TIMER_W // 2, CLOCK_H + 24, DARK)
            draw_animation(screen, STRETCH_ANIMATION, 80, TIMER_W // 2, CLOCK_H + 80)
        elif mode == "focus":
            status = f"Focus - cycle {current_cycle} of {cycles}"
            color = DARK
        elif mode == "break":
            status = f"Break - cycle {current_cycle} of {cycles}"
            color = BLUE
        else:
            status = "All done! Great job!"
            color = ORANGE
        if water_showing and not stretching:             # if both happen at once, stretch goes first
            status = "Time to drink water!"
            draw_animation(screen, ANIMATIONS["water"], 110, TIMER_W // 2, CLOCK_H + PANEL_H // 2)
        if time.time() < food_message_until:             # just finished a cycle
            status = food_message
        draw_text(screen, status, small_font, TIMER_W // 2, 24, color)

        minutes = int(shown_seconds) // 60
        seconds = int(shown_seconds) % 60
        label = f"{minutes:02d}:{seconds:02d}"
        draw_text(screen, label, big_font, TIMER_W // 2, 42 + text_h // 2, color)
        draw_session_foods(screen)

    elif current_screen == "feed":
        draw_card(screen, MENU_W, MENU_H)
        draw_text(screen, "Feed Shrypho", title_font, MENU_W // 2, 50)
        if time.time() < eat_until:                      # munching right now
            message = "Nom nom nom..."
            draw_animation(screen, ANIMATIONS["feed"], 192, MENU_W // 2, 210)
        else:                                            # sitting still: just the first picture
            if sum(pantry.values()) == 0:
                message = "Finish a cycle to earn food!"
            elif meals == 0:
                message = "Hungry! Pick a food below."
            else:
                message = "Yum! Pick a food below."
            draw_animation(screen, (eat_frames[:1], 1), 192, MENU_W // 2, 210)
        draw_text(screen, message, small_font, MENU_W // 2, 84, DARK)
        draw_text(screen, f"Meals: {meals}", small_font, MENU_W // 2, 105, DARK)

    else:  # todo, medicine (and water, stretch)
        draw_card(screen, MENU_W, MENU_H)
        title, line1, line2 = COMING_SOON[current_screen]
        draw_text(screen, title, title_font, MENU_W // 2, 60)
        draw_text(screen, line1, small_font, MENU_W // 2, 150)
        draw_text(screen, line2, small_font, MENU_W // 2, 178)
        draw_text(screen, "Coming soon!", button_font, MENU_W // 2, 250, ORANGE)
        if current_screen in ANIMATIONS:                 # big water drop or pill
            draw_animation(screen, ANIMATIONS[current_screen], 128, MENU_W // 2, 334)

    for rect, label, action in get_buttons(current_screen):
        if current_screen == "pomodoro" and action != "drawer":
            screen.set_clip(pygame.Rect(0, 0, TIMER_W, card_h - 4))     # hide what's below the card
        draw_button(screen, rect, label, action)
        screen.set_clip(None)

    stay_on_top(hwnd)                    # check every frame, in case Windows dropped it behind
    pygame.display.flip()
    clock.tick(30)

pygame.quit()
