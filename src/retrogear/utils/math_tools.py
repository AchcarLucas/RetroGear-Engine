class MathTools():
    # 2x2 thresholds of dithered(), and the share of a band's height spent on the change
    DITHER = ((0.125, 0.625), (0.875, 0.375))
    DITHER_SHARE = 0.5

    @staticmethod
    def lerp(start, end, t):
        return start + (end - start) * t
    
    @staticmethod
    def inverse_lerp(start, end, value):
        if end - start == 0:
            return 0
        return (value - start) / (end - start)
    
    @staticmethod
    def discrete_lerp_int(a: int, b: int, t_atual: int, t_max: int) -> int:
        return a + ((b - a) * t_atual + (t_max // 2)) // t_max
    
    def discrete_lerp_float(a: int, b: int, t: float) -> int:
        return round(a + t * (b - a))
    
    @staticmethod
    def clamp(value, min_value, max_value):
        return max(min_value, min(value, max_value))
    
    @staticmethod
    def smoothstep(start, end, t):
        t = MathTools.clamp((t - start) / (end - start), 0.0, 1.0)
        return t * t * (3 - 2 * t)
    
    @staticmethod
    def smootherstep(start, end, t):
        t = MathTools.clamp((t - start) / (end - start), 0.0, 1.0)
        return t * t * t * (t * (t * 6 - 15) + 10)
    
    @staticmethod
    def rectangular_wave(t: float, p: float, duty: float):
        """
            t     : time (float ou array)
            p     : period
            duty : duty cycle (0 a 1)
        """
        return (t % p) < (duty * p)

    @staticmethod
    def abs(value: float) -> float:
        return value if value >= 0 else -value
    
    @staticmethod
    def clamp(value: float, max_abs_value: float) -> float:
        if value > max_abs_value:
            return max_abs_value
        elif value < -max_abs_value:
            return -max_abs_value
        else:
            return value
        
    @staticmethod
    def normalize(value: float, min_value: float, max_value: float) -> float:
        if max_value - min_value == 0:
            return 0
        return (value - min_value) / (max_value - min_value)

    @staticmethod
    def floor(x):
        if x >= 0 or x == int(x):
            return int(x)
        return int(x) - 1
    
    def ceil(x):
        return -(-x // 1)
    
    @staticmethod
    def clamp_range(value: float, min_value: float, max_value: float) -> float:
        """
            Clamp a value to [min_value, max_value].
        """
        return max(min_value, min(value, max_value))

    @staticmethod
    def approach(value: float, target: float, step: float) -> float:
        """
            Move a value toward a target by at most 'step'.
        """
        if value < target:
            return min(value + step, target)
        return max(value - step, target)

    @staticmethod
    def sign(value: float) -> int:
        if value > 0:
            return 1
        if value < 0:
            return -1
        return 0

    @staticmethod
    def hash01(seed: int, value: int) -> float:
        """
            Stateless integer hash of (seed, value) into [0, 1). Same inputs, same result,
            so it can stand in for randomness inside a deterministic step.
        """
        h = (int(seed) * 374761393 + int(value) * 668265263 + 1442695041) & 0xFFFFFFFF
        h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
        h = h ^ (h >> 16)
        return h / 4294967296.0

    @staticmethod
    def dithered(colors: tuple, share: float, x: int, y: int) -> tuple:
        """
            Color of a pixel at this share (0 to 1) of a run of colors: flat bands, dithered into
            one another.
        """
        place = MathTools.clamp_range(share, 0.0, 1.0) * (len(colors) - 1)
        index = min(int(place), len(colors) - 2)
        blend = (place - index - 0.5) / MathTools.DITHER_SHARE + 0.5
        return colors[index + 1 if blend > MathTools.DITHER[y % 2][x % 2] else index]

    @staticmethod
    def window_max(values: list, window: int) -> list:
        """
            out[i] = max(values[i], ..., values[i + window]) on a loop (indexes wrap), in O(n).
        """
        count = len(values)
        if count == 0:
            return []
        window = max(0, min(window, count - 1))

        result = [0] * count
        indexes = []
        head = 0
        # walk the doubled list backwards so the window [i, i + window] is ready at i
        for position in range(count + window - 1, -1, -1):
            value = values[position % count]
            while len(indexes) > head and values[indexes[-1] % count] <= value:
                indexes.pop()
            indexes.append(position)
            while indexes[head] > position + window:
                head += 1
            if position < count:
                result[position] = values[indexes[head] % count]
        return result

    @staticmethod
    def wrap_delta(a: float, b: float, length: float) -> float:
        """
            Signed distance from a to b along a loop of this length, in [-length/2, length/2).
        """
        if length <= 0:
            return b - a
        return (b - a + length / 2) % length - length / 2

    @staticmethod
    def avarage_tuple(t_a: tuple, t_b: tuple):
        return tuple((a + b) * 0.5 for a, b in zip(t_a, t_b))
    
    def factor_tupla(t:tuple, factor:float):
        return tuple(a * factor for a in t)