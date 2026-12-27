import pygame

from src.retrogear.racing.car_spec_racing import CarSpecRacing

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

    # where the road steps to another width, the camera and the cars are drawn against a width
    # eased over this many slices (before a narrowing, after a widening), so a car off the
    # center slides instead of jumping sideways; the road edge itself still steps at once
    WIDTH_EASE = 24

    # -------------------------
    # player car (speed in subsegments per second, lane x: -1 left edge, +1 right edge)
    # -------------------------

    MAX_SPEED = 60.0
    TOP_SPEED_KMH = 240

    ACCELERATION = 16.0
    ACCELERATION_MIN_FACTOR = 0.2

    BRAKE_DECELERATION = 45.0
    COAST_DECELERATION = 6.0
    OFFROAD_DECELERATION = 30.0

    STEER_RATE = 1.9
    STEER_FULL_SPEED_RATIO = 0.25
    # push to the outside of a curve at top speed, per unit of curve; a curve sharper than
    # SHARP_CURVE pushes harder, by SHARP_CENTRIFUGAL per unit above it
    CENTRIFUGAL = 1.6
    SHARP_CURVE = 0.4
    SHARP_CENTRIFUGAL = 3.0

    # the car is drawn turning from this much steer until it falls under the second value
    # (the AI steers in analog, so one single value would make it flicker)
    TURN_STEER = (0.3, 0.12)

    # a car turning into a curve smokes its tires when the push of the curve takes this share of
    # the steering; when the curve ends before the turn, the last puffs take this many seconds to
    # fade (only drawn, the handling is the same)
    SKID_LOAD = 0.4
    SKID_HOLD = 0.33

    OFFROAD_LIMIT = 1.0
    OFFROAD_SPEED_FACTOR = 0.4
    X_LIMIT = 1.9

    # automatic gearbox: upper speed ratio of each gear (gear n = index n)
    GEAR_SPEED_RATIOS = (0.0, 0.18, 0.36, 0.55, 0.76, 1.0)
    RPM_MIN = 0.3

    NITRO_COUNT = 3
    NITRO_DURATION = 4.5
    NITRO_SPEED_FACTOR = 1.3
    NITRO_ACCEL_FACTOR = 2.0
    # speed above the top speed that a boost leaves behind is lost this slowly on the gas (about
    # 15 seconds for all of it); curves, traffic, the grass and the brakes take it sooner
    NITRO_DECAY = 1.2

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

    # the camera flies to the grid during the first INTRO_TIME seconds of the countdown, from
    # INTRO_DISTANCE slices behind each car
    INTRO_TIME = 1.2
    INTRO_DISTANCE = 150
    # after a finish the camera stays parked at the line this long before a lone player's results
    FINISH_HOLD = 4.0

    # from the race to the results: the race fades to black in ENDING_FADE seconds, then the others
    # finish behind the black screen, ENDING_SPEED race steps per step. After ENDING_LIMIT seconds
    # of race, the cars still running get an estimated time
    ENDING_FADE = 0.4
    ENDING_SPEED = 20
    ENDING_LIMIT = 40.0
    # what that estimate adds for a pit stop, apart from the refuelling: braking, both rolls and
    # getting back to speed (seconds)
    ENDING_PIT_TIME = 8.0

    # -------------------------
    # scenery
    # -------------------------

    # backdrop pixels scrolled per unit of curve per subsegment driven
    BACKDROP_SCROLL = 0.6
    # rows of the backdrop strip hidden under the farthest road row (keeps the hill tops in a view)
    BACKDROP_SINK = 12

    # two-color sky: flat bands, their height, and the rows between them and the horizon (the
    # backdrop hides the sky there)
    SKY_BANDS = 6
    SKY_BANDS_HEIGHT = 34
    SKY_BANDS_RISE = 16

    # night: the pool of light under a car, in pixels of the full-size car sprite
    NIGHT_POOL_SIZE = (208, 52)
    NIGHT_POOL_CORE = 0.7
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

    # a bot settles in one lane, its home, and picks another one only after this many seconds
    HOME_HOLD = (20.0, 45.0)
    # seconds it keeps the lane it has just taken before it may leave it by choice (a prop in the
    # way does not wait), and before it moves again while blocking
    LANE_SETTLE = 2.0
    BLOCK_SETTLE = 0.8
    # it goes back to its home lane only when no prop and no slower car is this near there (slices)
    HOME_LOOKAHEAD = 80
    # it overtakes a slower car this near (slices) when the next lane is this much faster
    # (subsegments per second), so two lanes blocked alike do not make it swing between them
    OVERTAKE_LOOKAHEAD = 40
    OVERTAKE_GAIN = 1.0
    # steering gain toward the lane center (steer per unit of x), and the steer spent on a lane
    # change that is in no hurry; under this many seconds from the car ahead it is in a hurry
    LANE_STEER_GAIN = 3.0
    LANE_CHANGE_STEER = 0.5
    HURRY_TIME = 1.2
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
    # the human within this many slices behind may be blocked (chance per encounter, and the
    # lanes a bot moves to stay in front of it)
    BLOCK_DISTANCE = 20
    BLOCK_CHANCE = 0.25
    RIVAL_BLOCK_CHANCE = 0.5
    BLOCK_MOVES = 2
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
    # selectable cars (the first one is the balanced car, also driven by the AI)
    # -------------------------

    CARS = (
        CarSpecRacing(name="EMBER"),
        CarSpecRacing(name="TIDE", color='blue', top_speed=1.02, acceleration=0.94, grip=0.88, fuel_use=1.12),
        CarSpecRacing(name="SOLAR", color='yellow', top_speed=0.985, acceleration=1.15, grip=1.12, fuel_use=1.04),
        CarSpecRacing(name="FROST", color='silver', top_speed=0.985, acceleration=1.00, grip=1.00, fuel_use=0.80),
    )

    # manual gearbox: acceleration inside the right gear, the least kept in a gear too high,
    # and the deceleration in a gear too low (subsegments per second squared)
    MANUAL_ACCELERATION = 1.12
    MANUAL_BOG_FACTOR = 0.25
    MANUAL_ENGINE_BRAKE = 25.0

    # -------------------------
    # championship
    # -------------------------

    # points of the first places of a race, the worst place that stays in the cup, and the worst
    # place in total points that goes on to the next one
    POINTS = (20, 15, 12, 10, 8, 6, 4, 3, 2, 1)
    RACE_QUALIFY = 5
    CUP_QUALIFY = 3
    # places a bot's form moves it up or down the grid from race to race
    CUP_FORM = 6

    # the bots of a cup
    DRIVER_NAMES = (
        'ECHO', 'FLINT', 'JUNO', 'ONYX', 'TALON', 'SABLE', 'ROOK', 'BRISK', 'CORSO',
        'MARLO', 'NIMBUS', 'ODESSA', 'PIXEL', 'RAVEN', 'VEX', 'ZEPHYR', 'DASH', 'KESTREL'
    )

    # -------------------------
    # pit stop: on a stretch of road with at least PIT_MIN_LANES lanes, a line of barrel stacks
    # runs along a lane line near the pit side; the PIT_LANES outer lanes behind it are the pit.
    # A human's car is taken in as soon as it is there: it brakes by itself (BRAKE_DECELERATION)
    # and moves to the outer lane; the AI does both on its own. Then the stop is seen from above:
    # every car rolls slowly into its box, is refuelled and rolls slowly out of it
    # (times in seconds, speeds in subsegments per second)
    # -------------------------

    PIT_MIN_LANES = 7
    PIT_LANES = 2
    # slices between two barrel stacks (a slow car can slip between them)
    PIT_BARREL_GAP = 5
    # slices before the pit where the road must already have its lanes, and where the AI
    # leaves the pit lane and the lane beside the barrels to the cars going in
    PIT_LEAD = 60
    # shortest pit a track may ask for (slices)
    PIT_MIN_LENGTH = 100
    # slices a car rolls to its box, and from it until its driver has it back, and how long each
    # takes: the slow part of the stop, the same for every car. It keeps one slow speed, and
    # brakes (or pulls away) over PIT_ROLL_EASE, a share of that time, next to the box
    PIT_ROLL_SLICES = 7.5
    PIT_ROLL_IN_TIME = 3.0
    PIT_ROLL_OUT_TIME = 2.6
    PIT_ROLL_EASE = 0.4
    # tank share filled per second, and the shortest service (a reflex press does not end it)
    PIT_FUEL_RATE = 0.16
    PIT_MIN_TIME = 1.0
    # a row of signs beside the pit lane (off the road), from this many slices before the pit
    # to its start
    PIT_SIGN_BEFORE = 240
    PIT_SIGN_EVERY = 10
    PIT_SIGN_X = 1.2
    # the HUD calls "PIT" this many slices before the pit when the tank, with this margin, does
    # not last until the end of the next lap's pit (or until the finish)
    PIT_CALL_DISTANCE = 240
    PIT_CALL_MARGIN = 1.1
    # AI: slices before the pit where a car that needs fuel heads for the pit lane,
    # and the margin on its fuel estimate
    PIT_APPROACH = 170
    PIT_FUEL_MARGIN = 1.06
    # AI: slices driven since the start or the last fill before it trusts its measured fuel use,
    # and the extra share it takes on top of its estimate (the use measured after a stop runs
    # higher: the standing start, the rival's nitros)
    PIT_AI_MEASURE = 1000
    PIT_FILL_MARGIN = 1.08
    # AI: where along the pit it stops (shares of its length, picked by the hash), how many slices
    # before that it moves from the inner pit lane to the outer one, its planned braking, the speed
    # it keeps until it is behind the barrels, and its braking margin there
    PIT_AI_STOP = (0.25, 0.75)
    PIT_AI_PULL_IN = 30
    PIT_AI_DECELERATION = 20.0
    PIT_AI_CREEP = 4.0
    PIT_AI_BRAKE_MARGIN = 1.0

    # -------------------------
    # sound (volumes from 0 to 1, times in seconds)
    # -------------------------

    # place of each sound in the mix (1.0 when it is not here), and sounds that share a file
    SOUND_LEVELS = {
        'engine': 0.48, 'gear': 0.6, 'nitro': 0.9, 'nitro_burn': 0.5, 'squeal': 0.5, 'brake': 0.6,
        'grass': 0.5, 'whoosh': 0.5, 'refuel': 0.7,
        'sea': 0.45, 'wind': 0.45, 'storm': 0.45, 'birds': 0.55, 'night': 0.6,
    }
    SOUND_ALIASES = {'volume_music': 'menu_move', 'volume_effects': 'menu_move'}
    # the slope of every volume change, so nothing clicks
    SOUND_SLOPE = 0.12
    # with two players, how far to its side each one is heard
    SOUND_PLAYER_PAN = 0.7
    # the same car does not repeat a hit, a bump or a place before this
    SOUND_REPEAT = 0.4

    # an engine sheet has this many loops, from the lowest rpm it can show to the highest; the last
    # ones are only for a speed above the top one
    ENGINE_STEPS = 24
    ENGINE_NITRO_STEPS = 3
    ENGINE_RPM_LOW = 0.2
    # now and then an engine drops one step for a moment (chance, and how long a moment is)
    ENGINE_WANDER = 0.3
    ENGINE_WANDER_TIME = 0.35
    # engine with the gas off, and how long a car is heard after the finish
    SOUND_COAST_VOLUME = 0.6
    SOUND_LEAVE_TIME = 2.5
    # a lone player hears the rival's engine from this many slices, at most this loud
    SOUND_RIVAL_DISTANCE = 50.0
    SOUND_RIVAL_VOLUME = 0.45

    # tires in a curve: loud at first, then down to this share after a while, so a long curve does
    # not cover the song
    SOUND_SQUEAL_VOLUME = 0.25
    SOUND_SQUEAL_TIME = 0.9

    # brakes are heard above this share of the top speed; a car going by, when it is this much
    # faster or slower (subsegments per second)
    SOUND_BRAKE_SPEED = 0.4
    SOUND_PASS_SPEED = 5.0
    SOUND_PASS_PAN = 0.7

    # songs: fade between two of them, and their volume under a GO or a jingle
    MUSIC_FADE = 0.5
    MUSIC_DIP = 0.55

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
        'gear_down': (pygame.K_q,),
        'gear_up': (pygame.K_e,),
    }

    # two players on one keyboard: the top half and the bottom half
    KEY_ACTIONS_P1 = {
        'accelerate': (pygame.K_w,),
        'brake': (pygame.K_s,),
        'left': (pygame.K_a,),
        'right': (pygame.K_d,),
        'nitro': (pygame.K_SPACE,),
        'restart': (pygame.K_RETURN,),
        'gear_down': (pygame.K_q,),
        'gear_up': (pygame.K_e,),
    }
    KEY_ACTIONS_P2 = {
        'accelerate': (pygame.K_UP,),
        'brake': (pygame.K_DOWN,),
        'left': (pygame.K_LEFT,),
        'right': (pygame.K_RIGHT,),
        'nitro': (pygame.K_RCTRL, pygame.K_m),
        'gear_down': (pygame.K_COMMA,),
        'gear_up': (pygame.K_PERIOD,),
    }

    # actions read once per press
    EDGE_ACTIONS = ('nitro', 'restart', 'gear_down', 'gear_up')

    # menus, and ESC / ENTER during a race
    KEY_ACTIONS_MENU = {
        'menu_up': (pygame.K_UP, pygame.K_w),
        'menu_down': (pygame.K_DOWN, pygame.K_s),
        'menu_left': (pygame.K_LEFT, pygame.K_a),
        'menu_right': (pygame.K_RIGHT, pygame.K_d),
        'menu_confirm': (pygame.K_RETURN, pygame.K_SPACE),
        'menu_back': (pygame.K_ESCAPE,),
    }

    # sound on and off, on any screen
    KEY_MUTE = pygame.K_F9

    # debug keys (DEBUG_MODE=true)
    KEY_RECORD = pygame.K_F11
    KEY_CAPTURE = pygame.K_F12
