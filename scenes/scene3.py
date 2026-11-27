from router import Speaker, PiRouter, Monitor, Device
from .base import ParallelScene, _run_side


class Scene3(ParallelScene):

  @staticmethod
  def play_intro():
    audio_proc = PiRouter.play_audio(
        Speaker.M, "/home/pi/media/scene3_main.mp3", wait=False
    )
    PiRouter.play_video(Monitor.M, "/home/pi/media/scene3_main.mp4", wait=True)
    audio_proc.wait()

  @staticmethod
  def run_left():
    _run_side(
        Device.PEDESTAL_3L_SRC,
        Device.PEDESTAL_3L_DST,
        Monitor.L,
        Speaker.L,
        "/home/pi/media/scene3_left.mp4",
        "/home/pi/media/scene3_left.mp3",
    )

  @staticmethod
  def run_right():
    _run_side(
        Device.PEDESTAL_3R_SRC,
        Device.PEDESTAL_3R_DST,
        Monitor.R,
        Speaker.R,
        "/home/pi/media/scene3_right.mp4",
        "/home/pi/media/scene3_right.mp3",
    )