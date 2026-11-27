from abc import ABC, abstractmethod
import threading
from router import Command, Device, DeviceRouter, Monitor, PiRouter, Speaker


class Scene(ABC):
  """Base class for standard single-track scenes."""

  @staticmethod
  @abstractmethod
  def run():
    ...


class ParallelScene(ABC):
  """Base class for scenes with independent Left/Middle/Right tracks."""

  @staticmethod
  @abstractmethod
  def run_left():
    ...

  @staticmethod
  @abstractmethod
  def run_right():
    ...

  @classmethod
  def run(cls):
    """Runs all implemented tracks in parallel and waits for all to finish."""
    tracks = [cls.run_left, cls.run_right]
    if hasattr(cls, "run_middle"):
      tracks.append(cls.run_middle)

    threads = [threading.Thread(target=track) for track in tracks]
    for t in threads:
      t.start()
    for t in threads:
      t.join()

  @staticmethod
  def chain(*scenes: type["ParallelScene"]):
    """Chains multiple ParallelScenes per side so L and R progress independently."""

    def left_track():
      for scene in scenes:
        scene.run_left()

    def right_track():
      for scene in scenes:
        scene.run_right()

    t_left = threading.Thread(target=left_track)
    t_right = threading.Thread(target=right_track)
    t_left.start()
    t_right.start()
    t_left.join()
    t_right.join()


def _run_side(
    src_pedestal: Device,
    dst_pedestal: Device,
    monitor: Monitor,
    speaker: Speaker,
    video_path: str,
    audio_path: str,
):
  # 1. Source pedestal lights up
  DeviceRouter.send_command(src_pedestal, Command.LIGHT_ON)

  # 2. Wait for pickup -> source light off, destination light on
  DeviceRouter.wait_for_event(src_pedestal, Command.PICKED_UP)
  DeviceRouter.send_command(src_pedestal, Command.LIGHT_OFF)
  DeviceRouter.send_command(dst_pedestal, Command.LIGHT_ON)

  # 3. Wait for put down -> destination light off
  DeviceRouter.wait_for_event(dst_pedestal, Command.PUT_DOWN)
  DeviceRouter.send_command(dst_pedestal, Command.LIGHT_OFF)

  # 4. Play side-specific audio and video simultaneously and wait for both
  audio_proc = PiRouter.play_audio(speaker, audio_path, wait=False)
  PiRouter.play_video(monitor, video_path, wait=True)
  audio_proc.wait()
