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


class Scene1(Scene):

  @staticmethod
  def run():
    # 1. Audio and video plays on main speaker and main screen
    # audio_proc = PiRouter.play_audio(
    #     Speaker.M, "/home/pi/media/scene1.mp3", wait=False
    # )
    # PiRouter.play_video(Monitor.M, "/home/pi/media/scene1.mp4", wait=True)
    # audio_proc.wait()

    # 2. Light on for keso keso after audio/video ends
    DeviceRouter.send_command(Device.KESO_KESO, Command.LIGHT_ON)

    # 3. Wait for pickup, then light off
    DeviceRouter.wait_for_event(Device.KESO_KESO, Command.PICKED_UP)
    DeviceRouter.send_command(Device.KESO_KESO, Command.LIGHT_OFF)

    # 4. Wait for visitor to speak into microphone, then light on
    DeviceRouter.wait_for_event(Device.KESO_KESO, Command.MIC_TRIGGERED)
    DeviceRouter.send_command(Device.KESO_KESO, Command.LIGHT_ON)

    # 5. Wait for visitor to put keso keso back, then light off
    DeviceRouter.wait_for_event(Device.KESO_KESO, Command.PUT_DOWN)
    DeviceRouter.send_command(Device.KESO_KESO, Command.LIGHT_OFF)


class Scene2(Scene):

  @staticmethod
  def run():
    # 1. Audio and video plays on main speaker and main screen
    audio_proc = PiRouter.play_audio(
        Speaker.M, "C:\\Users\\stepan\\Downloads\\Scene1.mp4", wait=False
    )
    PiRouter.play_video(Monitor.M, "C:\\Users\\stepan\\Downloads\\Scene1.mp4", wait=True)
    audio_proc.wait()

    # 2. Light on for boat source pedestal
    DeviceRouter.send_command(Device.BOAT_SRC, Command.LIGHT_ON)

    # 3. Wait for pickup boat, then light off
    DeviceRouter.wait_for_event(Device.BOAT_SRC, Command.PICKED_UP)
    DeviceRouter.send_command(Device.BOAT_SRC, Command.LIGHT_OFF)

    # 4. Turn on destination light, wait for put down, then light off
    DeviceRouter.send_command(Device.BOAT_DST, Command.LIGHT_ON)
    DeviceRouter.wait_for_event(Device.BOAT_DST, Command.PUT_DOWN)
    DeviceRouter.send_command(Device.BOAT_DST, Command.LIGHT_OFF)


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


class Scene4(ParallelScene):

  @staticmethod
  def run_left():
    # Unlocks immediately when Scene 3 Left finishes:
    # Light up Left letter pedestal and wait for pickup
    DeviceRouter.send_command(Device.PEDESTAL_4L_SRC, Command.LIGHT_ON)
    DeviceRouter.wait_for_event(Device.PEDESTAL_4L_SRC, Command.PICKED_UP)
    DeviceRouter.send_command(Device.PEDESTAL_4L_SRC, Command.LIGHT_OFF)

  @staticmethod
  def run_right():
    # Unlocks immediately when Scene 3 Right finishes:
    # Light up Right letter pedestal and wait for pickup
    DeviceRouter.send_command(Device.PEDESTAL_4R_SRC, Command.LIGHT_ON)
    DeviceRouter.wait_for_event(Device.PEDESTAL_4R_SRC, Command.PICKED_UP)
    DeviceRouter.send_command(Device.PEDESTAL_4R_SRC, Command.LIGHT_OFF)

  @staticmethod
  def _mic_turn(mic_device: Device):
    """Lights up one mic sensor, waits for speech, then turns the light off."""
    DeviceRouter.send_command(mic_device, Command.LIGHT_ON)
    DeviceRouter.wait_for_event(mic_device, Command.MIC_TRIGGERED)
    DeviceRouter.send_command(mic_device, Command.LIGHT_OFF)

  @classmethod
  def run_dialogue(cls, exchanges: int = 1):
    """Runs after BOTH letters are picked up. Alternates L -> R turns."""
    for _ in range(exchanges):
      cls._mic_turn(Device.PEDESTAL_4L_DST)
      cls._mic_turn(Device.PEDESTAL_4R_DST)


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


class Scene6(Scene):

  @staticmethod
  def run():
    # 1. Audio and video plays on main speaker and main screen
    # audio_proc = PiRouter.play_audio(
    #     Speaker.M, "/home/pi/media/scene2.mp3", wait=False
    # )
    # PiRouter.play_video(Monitor.M, "/home/pi/media/scene2.mp4", wait=True)
    # audio_proc.wait()

    # 2. Light on for boat source pedestal
    DeviceRouter.send_command(Device.SCENE_6_SRC, Command.LIGHT_ON)

    # 3. Wait for pickup boat, then light off
    DeviceRouter.wait_for_event(Device.SCENE_6_SRC, Command.PICKED_UP)
    DeviceRouter.send_command(Device.SCENE_6_SRC, Command.LIGHT_OFF)

    # 4. Turn on destination light, wait for put down, then light off
    DeviceRouter.send_command(Device.SCENE_6_DST, Command.LIGHT_ON)
    DeviceRouter.wait_for_event(Device.SCENE_6_DST, Command.PUT_DOWN)
    DeviceRouter.send_command(Device.SCENE_6_DST, Command.LIGHT_OFF)



class Scene7(Scene):

  @staticmethod
  def run():
    # 1. Audio and video plays on main speaker and main screen
    # audio_proc = PiRouter.play_audio(
    #     Speaker.M, "/home/pi/media/scene2.mp3", wait=False
    # )
    # PiRouter.play_video(Monitor.M, "/home/pi/media/scene2.mp4", wait=True)
    # audio_proc.wait()

    # 2. Light on for boat source pedestal
    DeviceRouter.send_command(Device.SCENE_7_SRC, Command.LIGHT_ON)

    # 3. Wait for pickup boat, then light off
    DeviceRouter.wait_for_event(Device.SCENE_7_SRC, Command.PICKED_UP)
    DeviceRouter.send_command(Device.SCENE_7_SRC, Command.LIGHT_OFF)

    # 4. Turn on destination light, wait for put down, then light off
    DeviceRouter.send_command(Device.SCENE_7_DST, Command.LIGHT_ON)
    DeviceRouter.wait_for_event(Device.SCENE_7_DST, Command.PUT_DOWN)
    DeviceRouter.send_command(Device.SCENE_7_DST, Command.LIGHT_OFF)


def run_exhibit():
  # 1. Sequential opening scenes
  # Scene1.run()
  Scene2.run()

  # 2. Scene 3 -> Scene 4 letter pickup (each side unlocks independently, waits until BOTH letters are held)
  # Scene3.play_intro()
  ParallelScene.chain(Scene3, Scene4)

  # 3. Scene 4 synchronized mic reading (L -> R ping-pong)
  Scene4.run_dialogue(exchanges=1)  # Change exchanges=2 or 3 if they go back and forth multiple times

  # 4. Scene 5 (all three sides required)
  Scene5.run()

  # 5. Closing scenes
  Scene6.run()
  Scene7.run()

if __name__ == "__main__":
  DeviceRouter.start(broker_host="192.168.137.1")
  try:
    run_exhibit()
  finally:
    DeviceRouter.stop()
