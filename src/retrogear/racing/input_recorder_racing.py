import os

from datetime import datetime

from src.retrogear.utils.capture_tools import CaptureTools

from src.manager.locator_manager import LocatorManager

locator = LocatorManager()

# getting configuration manager
env = locator.get_locator('env')

# getting logging manager
logging = locator.get_locator('logging')

class InputRecorderRacing():
    """
        Records action changes and F12 captures with exact simulation step counts,
        as an input script that the capture driver can replay.
    """
    def __init__(self):
        self.active = False
        self.lines = []
        self.step_count = 0
        self.last_step = 0
        self.capture_count = 0
        self.last_path = None

    def start(self, held_actions: list, setup: list = ()):
        """
            Start recording; 'setup' holds the script lines that rebuild the race choices,
            and actions already held become 'hold' lines.
        """
        self.active = True
        self.step_count = 0
        self.last_step = 0
        self.capture_count = 0
        self.lines = [
            f"# recorded with F11 on {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            "# the race restarted when recording started; replay it with the capture driver",
        ]
        self.lines.extend(setup)
        for action in held_actions:
            self.lines.append(f"hold {action}")
        logging.info("input recording started")

    def tick(self):
        """
            Count one simulation step.
        """
        if self.active:
            self.step_count += 1

    def log_wait(self):
        if self.step_count > self.last_step:
            self.lines.append(f"wait_frames {self.step_count - self.last_step}")
            self.last_step = self.step_count

    def log_key(self, action: str, pressed: bool):
        if not self.active:
            return
        self.log_wait()
        self.lines.append(f"{'hold' if pressed else 'release'} {action}")

    def log_capture(self) -> str:
        """
            Log an F12 capture; returns its label.
        """
        self.capture_count += 1
        label = f"f12_{self.capture_count}"
        if self.active:
            self.log_wait()
            self.lines.append(f"capture {label}")
        return label

    def stop(self, directory: str):
        """
            Stop and write 'record_<date>_<time>.txt'. Returns the path, or None when refused.
        """
        if not self.active:
            return None

        self.log_wait()
        self.active = False

        if CaptureTools.is_inside_repo(directory):
            logging.info(f"recording not saved, folder is inside the repository: {directory}")
            return None

        os.makedirs(directory, exist_ok=True)

        stamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        path = os.path.join(directory, f"record_{stamp}.txt")
        index = 1
        while os.path.exists(path):
            index += 1
            path = os.path.join(directory, f"record_{stamp}_{index}.txt")

        with open(path, "w") as record_file:
            record_file.write("\n".join(self.lines) + "\n")

        self.last_path = path
        logging.info(f"input recording saved: {path} ({self.step_count} steps)")
        return path
