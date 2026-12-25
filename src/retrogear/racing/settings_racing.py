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

    # -------------------------
    # split screen: two views on the canvas, the player on top and the rival below
    # -------------------------

    VIEW_WIDTH = env.RENDER_WIDTH
    VIEW_HEIGHT = env.RENDER_HEIGHT // 2

    # screen row of the horizon on a flat road (inside a view)
    HORIZON_Y = VIEW_HEIGHT * 3 // 7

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

    # perspective of the road row under the car, kept from the phase 1 full-height view
    # (rows 128 to 220, camera height 105): the world scale and the physics stay the same
    CAR_PERSPECTIVE = 92 / 105
    # camera height that puts that road row just under the car in a view
    CAMERA_HEIGHT = (VIEW_HEIGHT - CAR_BOTTOM_MARGIN - HORIZON_Y) / CAR_PERSPECTIVE
    # hills scale with the camera height (105 in the phase 1 view)
    ELEVATION_SCALE = CAMERA_HEIGHT / 105.0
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

    # laps of a track file without 'laps'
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
    # rows of the backdrop strip hidden under the farthest road row (keeps the hill tops in a view)
    BACKDROP_SINK = 12
    # gantry width relative to the road width
    GANTRY_SPAN = 1.2
    # props taller than this (pixels) are too close to the camera to draw
    MAX_PROP_HEIGHT = 448

    # turn warning: look-ahead window (subsegments) and minimum curve factor
    TURN_LOOKAHEAD = (40, 160)
    TURN_ARROW_CURVE = 0.45

    # prop types (scale, solid) are listed in tracks/props.json

    # -------------------------
    # opponents (AI drivers on the same car model as the player)
    # -------------------------

    # cars per race, the player included: 18 bots, the rival and the player
    RACE_CARS = 20
    # slices between two grid rows (rows of two, the front row START_BEHIND_LINE back)
    GRID_ROW_GAP = 8

    # top speed caps (ratio of MAX_SPEED): bots from the back row to the front row, and the rival
    OPPONENT_SPEED_RANGE = (0.80, 0.93)
    RIVAL_SPEED = 0.96
    # rival only: more than this many slices behind the player, its cap grows by the bonus
    RIVAL_CATCHUP_GAP = 150
    RIVAL_CATCHUP_BONUS = 0.05
    # longest wait after GO before a bot accelerates (seconds)
    LAUNCH_DELAY_MAX = 0.5
    # target speed lost per unit of curve ahead, and the look-ahead for curves (slices)
    CURVE_EASE = 0.12
    CURVE_LOOKAHEAD = 30
    # steer a bot may spend to cancel the curve push (the rest is for changing lanes)
    STEER_MARGIN = 0.8
    # brake when this much above the target speed (subsegments per second)
    BRAKE_MARGIN = 4.0
    # cruise speed after the finish (ratio of MAX_SPEED)
    COOLDOWN_SPEED = 0.6

    # seconds a bot keeps its lane before it may weave to the next one
    LANE_HOLD = (2.0, 6.0)
    # steering gain toward the lane center (steer per unit of x)
    LANE_STEER_GAIN = 3.0
    # look-ahead for solid props on the road and for traffic (slices)
    OBSTACLE_LOOKAHEAD = 60
    TRAFFIC_LOOKAHEAD = 20
    # a prop this close in a bot's lane forces a move to a prop-free lane even if a car is there (slices)
    OBSTACLE_LATE = 40
    # slices added to a lane change when looking for props on the way
    LANE_CHANGE_MARGIN = 10
    # boxed in: close up to this gap behind the car ahead (slices), at most this much faster
    # than it per slice of extra gap (subsegments per second per slice), so a pass stays possible
    FOLLOW_GAP = 6.0
    FOLLOW_CLOSING = 1.5
    # a lane is clear when no car is this many slices behind or ahead in it (alongside check)
    LANE_CLEAR_BEHIND = 6
    LANE_CLEAR_AHEAD = 12
    # the human within this many slices behind may be blocked (chance per encounter)
    BLOCK_DISTANCE = 20
    BLOCK_CHANCE = 0.25
    RIVAL_BLOCK_CHANCE = 0.5
    # rival nitro: only with no curve this many slices ahead, above this speed ratio
    RIVAL_NITRO_LOOKAHEAD = 150
    RIVAL_NITRO_SPEED = 0.8

    # car-vs-car contact: length of a car (slices), speed kept by the car behind,
    # lateral push on a side contact, and the pause before the same car can bump again
    CAR_LENGTH = 3.0
    BUMP_SPEED_FACTOR = 0.75
    BUMP_PUSH = 0.12
    BUMP_COOLDOWN = 0.4

    # body colors (car_straight_<color>, car_brake_lights_<color>); the player stays red
    OPPONENT_COLORS = ('blue', 'yellow', 'silver')
    RIVAL_COLOR = 'purple'

    # cars nearer the camera than this (slices) are not drawn
    MIN_CAR_DEPTH = 0.6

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
