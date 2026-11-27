from router import DeviceRouter, Device, Command
from .base import ParallelScene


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