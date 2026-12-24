import pygame

from src.manager.locator_manager import LocatorManager

locator = LocatorManager()

# getting configuration manager
env = locator.get_locator('env')

# getting logging manager
logging = locator.get_locator('logging')

class SettingsRacing():
    DEPTH_FACTOR = 0.03

    DISTANCE_PER_LENGTH = 10

    CAMERA_HEIGHT = 105.0

    # screen row of the horizon on a flat road
    HORIZON_Y = env.RENDER_HEIGHT * 4 // 7

    ROAD_WIDTH_PERSPECTIVE = 0.42

    MAX_VISIBLE_SLICE_Z = env.RENDER_HEIGHT // 2

    LANE_BORDER_STRIBE_FACTOR = 2.0
    LANE_BORDER_WIDTH_FACTOR = 0.04

    LANE_TRACK_STRIBE_FACTOR = 6.0
    LANE_TRACK_WIDTH_FACTOR = 0.03

    # -------------------------
    # simulation
    # -------------------------

    # fixed simulation step (seconds), independent of the frame rate
    FIXED_STEP = 1.0 / 60.0
    MAX_STEPS_PER_FRAME = 5

    # -------------------------
    # car on screen and the world scale derived from it
    # -------------------------

    CAR_SPRITE_WIDTH = 128
    CAR_SPRITE_HEIGHT = 72
    # the car sprite is drawn at half size (64x36)
    CAR_SCREEN_SCALE = 0.5
    # pixels between the car bottom and the screen bottom
    CAR_BOTTOM_MARGIN = 4

    # perspective of the road row under the car
    CAR_PERSPECTIVE = (env.RENDER_HEIGHT - CAR_BOTTOM_MARGIN - HORIZON_Y) / CAMERA_HEIGHT
    # distance (in slices) between the camera and the car
    CAR_Z_OFFSET = (MAX_VISIBLE_SLICE_Z * DEPTH_FACTOR) / CAR_PERSPECTIVE - 0.1

    # sprite pixel -> world unit, so props match the car's pixel density at its depth
    PROP_WORLD_SCALE = CAR_SCREEN_SCALE / CAR_PERSPECTIVE

    # half width of the car and of the road (width factor 1.0) in world units
    CAR_HALF_WIDTH_WORLD = (CAR_SPRITE_WIDTH / 2) * PROP_WORLD_SCALE * 0.8
    ROAD_HALF_WIDTH_WORLD = env.RENDER_WIDTH * ROAD_WIDTH_PERSPECTIVE

    # -------------------------
    # player car (speed in subsegments per second, lane x: -1 left edge, +1 right edge)
    # -------------------------

    MAX_SPEED = 60.0
    TOP_SPEED_KMH = 240

    ACCELERATION = 16.0
    ACCELERATION_MIN_FACTOR = 0.2

    BRAKE_DECELERATION = 45.0
    COAST_DECELERATION = 6.0
    OVERSPEED_DECELERATION = 10.0
    OFFROAD_DECELERATION = 30.0

    STEER_RATE = 1.9
    STEER_FULL_SPEED_RATIO = 0.25
    CENTRIFUGAL = 1.6

    OFFROAD_LIMIT = 1.0
    OFFROAD_SPEED_FACTOR = 0.4
    X_LIMIT = 1.9

    # automatic gearbox: upper speed ratio of each gear (gear n = index n)
    GEAR_SPEED_RATIOS = (0.0, 0.18, 0.36, 0.55, 0.76, 1.0)
    RPM_MIN = 0.3

    NITRO_COUNT = 3
    NITRO_DURATION = 2.5
    NITRO_SPEED_FACTOR = 1.3
    NITRO_ACCEL_FACTOR = 2.0

    # fuel: tank = 1.0, rates per second
    FUEL_IDLE_RATE = 0.0014
    FUEL_THROTTLE_RATE = 0.0034
    NITRO_FUEL_FACTOR = 2.0
    FUEL_WARNING = 0.2

    # collisions with solid props
    HIT_SPEED_FACTOR = 0.3
    HIT_INVULNERABLE = 0.8
    HIT_PUSH = 0.15
    HIT_WIDTH_FACTOR = 0.7
    SPARK_DURATION = 0.3

    # -------------------------
    # race
    # -------------------------

    RACE_LAPS = 3
    COUNTDOWN_TIME = 3.0
    GO_TIME = 1.0
    START_BEHIND_LINE = 12
    OUT_OF_FUEL_SPEED = 0.5

    # -------------------------
    # scenery
    # -------------------------

    # backdrop pixels scrolled per unit of curve per subsegment driven
    BACKDROP_SCROLL = 0.6
    # gantry width relative to the road width
    GANTRY_SPAN = 1.2
    # props taller than this (pixels) are too close to the camera to draw
    MAX_PROP_HEIGHT = 448

    # turn warning: look-ahead window (subsegments) and minimum curve factor
    TURN_LOOKAHEAD = (40, 160)
    TURN_ARROW_CURVE = 0.45

    # sprite -> (scale, solid)
    PROP_TYPES = {
        'tree_model_1': (2.4, True),
        'grass_model_1': (1.4, False),
        'sign': (2.2, True),
        'sign_warning': (2.2, True),
        'cone': (1.8, True),
        'stone': (1.8, True),
        'cactus': (2.0, True),
    }

    # -------------------------
    # input
    # -------------------------

    KEY_ACTIONS = {
        'accelerate': (pygame.K_UP, pygame.K_w),
        'brake': (pygame.K_DOWN, pygame.K_s),
        'left': (pygame.K_LEFT, pygame.K_a),
        'right': (pygame.K_RIGHT, pygame.K_d),
        'nitro': (pygame.K_SPACE,),
        'restart': (pygame.K_RETURN,),
    }

    # debug keys (DEBUG_MODE=true)
    KEY_RECORD = pygame.K_F11
    KEY_CAPTURE = pygame.K_F12
