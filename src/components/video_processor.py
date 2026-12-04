import subprocess
from pathlib import Path
from components.frame import FramePresets

class VideoProcessor():
    def __init__(self):
        self.frame_presets = FramePresets()

    def photoboothEffect(self, abs_path:str):
        print(f"Setting photobooth effect to: {abs_path}")
        path = Path(abs_path)
        base = path.stem

        output_abs_path =  str(path.with_name(f"{base}_withEff.mp4"))
        command = ["ffmpeg", "-i", abs_path, "-filter:v", "setpts=0.5*PTS,fps=15", output_abs_path]
        return_code = subprocess.call(command)

        if return_code == 0:
            print("Setting photobooth effect success.")
            self.frame_presets.setCurrentVideo(output_abs_path)
        else:
            print("An error occured. Setting photobooth effect unsuccessful.")
            # if error, i should use some kind of centralized error informing widget.
            pass