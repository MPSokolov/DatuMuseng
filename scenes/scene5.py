from router import Device, Monitor, Speaker
from .base import ParallelScene, _run_side


class Scene5(ParallelScene):

  @staticmethod
  def run_left():
    _run_side(
        Device.PEDESTAL_5L_SRC,
        Device.PEDESTAL_5L_DST,
        Monitor.L,
        Speaker.L,
        "/home/pi/media/scene5_left.mp4",
        "/home/pi/media/scene5_left.mp3",
    )

  @staticmethod
  def run_middle():
    _run_side(
        Device.PEDESTAL_5M_SRC,
        Device.PEDESTAL_5M_DST,
        Monitor.M,
        Speaker.M,
        "/home/pi/media/scene5_mid.mp4",
        "/home/pi/media/scene5_mid.mp3",
    )

  @staticmethod
  def run_right():
    _run_side(
        Device.PEDESTAL_5R_SRC,
        Device.PEDESTAL_5R_DST,
        Monitor.R,
        Speaker.R,
        "/home/pi/media/scene5_right.mp4",
        "/home/pi/media/scene5_right.mp3",
    )