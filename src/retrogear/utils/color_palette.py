class ColorPalette():
    BG_COLOR = (30, 30, 30)

    RED = (255,0,0)
    GREEN = (0,255,0)
    BLUE = (0,0,255)
    WHITE = (255,255,255)

    SKY = (135, 206, 235)

    GRASS_A = (0, 125, 0)
    GRASS_B = (0, 100, 0)

    ROAD_BRIGHT = (40, 70, 70)
    ROAD_DARK = (67, 87, 83)

    LANE_BORDER_A = (210, 210, 210)
    LANE_BORDER_B = (210, 0, 0)

    BLACK = (0, 0, 0)

    # window bars around the upscaled canvas
    WINDOW_BARS = (0, 0, 0)

    # hud
    # light added to the road under each car at night: the rim and the core of the pool
    NIGHT_POOL_RIM = (42, 42, 36)
    NIGHT_POOL_CORE = (84, 84, 72)

    HUD_SHADOW = (0, 0, 0)
    HUD_PANEL = (16, 16, 24)
    HUD_PANEL_BORDER = (255, 255, 255)
    HUD_PLAYER_DOT = (255, 64, 64)
    HUD_REC = (255, 64, 64)
    HUD_WARNING = (255, 236, 39)
    HUD_RIVAL_DOT = (176, 96, 255)
    HUD_OPPONENT_DOT = (255, 236, 39)

    # a car's color outside its sprite (minimap dots, results), by body color
    CAR_DOTS = {
        None: HUD_PLAYER_DOT,
        'blue': (64, 128, 255),
        'yellow': (255, 200, 40),
        'silver': (200, 200, 216),
        'purple': HUD_RIVAL_DOT,
    }

    # menus
    MENU_BAR = (90, 230, 69)
    MENU_BAR_EMPTY = (68, 68, 68)
    MENU_NIGHT = (150, 170, 255)

    # paper thrown over the winner of a cup
    CONFETTI = ((255, 236, 39), (255, 64, 64), (64, 128, 255), (90, 230, 69), (255, 255, 255), (190, 90, 230))

    # title: the sky from the top to the horizon, the sun from its top, the stars (bright, dim)
    # and the light of the sunset, multiplied over the race
    TITLE_SKY = ((20, 14, 44), (44, 22, 74), (86, 32, 94), (146, 46, 92), (206, 78, 76), (240, 130, 72), (252, 186, 104))
    TITLE_SUN = ((255, 244, 170), (255, 214, 82), (255, 150, 60), (255, 84, 84))
    TITLE_STARS = ((255, 255, 255), (140, 120, 170))
    TITLE_LIGHT = (214, 150, 158)
    # option plates (top edge, upper half, lower half), lit and not, in the colors of the logo
    TITLE_PLATE_HOT = ((255, 255, 255), (255, 236, 39), (240, 160, 48))
    TITLE_PLATE = ((116, 62, 104), (52, 28, 66), (36, 20, 50))
    TITLE_PLATE_TEXT = (226, 206, 226)

    # line between the two halves of the split screen
    SPLIT_LINE = (0, 0, 0)
