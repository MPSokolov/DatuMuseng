import unittest
from unittest.mock import Mock, call

from exhibition_shit import Devices, Event, ExhibitionController, Stage


class ExhibitionTest(unittest.TestCase):
    # Verify scene progression, interrupted playback, and overlapping amulet cues.
    def test_full_progression(self):
        devices = Mock(spec=Devices)
        audio, video, voices = {}, {}, {}

        # Capture audio callbacks so the test can deliver voice changes and playback completion.
        def start_audio(cue, speakers, finished):
            voices[cue], audio[cue] = speakers, finished

        devices.audio.side_effect = start_audio
        devices.video.side_effect = lambda cue, finished: video.update({cue: finished})
        show = ExhibitionController(devices)
        send = show.handle

        # Send a pickup followed by placement at the same branch's destination.
        def transfer(cue):
            send(Event.PICKED_UP, cue + ".source")
            send(Event.PLACED, cue + ".destination")

        # Report video completion first and audio completion second for this cue.
        def finish(cue):
            video[cue]()
            audio[cue]()

        # Scene 1 opens with audio and video. Calling audio["1"]() tells the
        # controller the audio has ended. The video is still playing.
        show.start()
        audio["1"]()
        devices.light.assert_not_called()
        video["1"]()  # Both have ended, so the source pedestal lights up.
        send(Event.SOUND_MATCHED, "1.sound")  # A sound before pickup is ignored.
        self.assertNotIn("2", audio)
        send(Event.PICKED_UP, "1.source")  # Lifting the object turns off its light.
        send(Event.SOUND_MATCHED, "1.sound")  # Now the sound match starts Scene 2.

        finish("2")  # Scene 2's opening ends and its source pedestal lights up.
        transfer("2")  # Pickup lights the destination. Placement opens Scene 3.
        devices.prompt.assert_called_with("3", True)

        # Both Scene 3 paths are available. This run visits left first.
        for side in ("left", "right"):
            cue = "3." + side
            transfer(cue)  # Moving this side's object starts its audio and video.
            finish(cue)  # Their completion lights this side's letter pedestal.
            letter = "4." + side
            send(Event.SIDE_DONE, letter)  # Ignore a completion signal before pickup.
            send(Event.PICKED_UP, letter + ".source")  # Activate this letter side.
            self.assertTrue(all(s.stage is Stage.LOCKED for s in show.five))
            send(Event.SIDE_DONE, letter)  # Stand-in for this side finishing Scene 4.

        # Both letters are done. All three Scene 5 source pedestals are ready.
        for station in show.five:
            self.assertIs(station.stage, Stage.READY)
        transfer("5.red")
        transfer("5.yellow")
        # Datu speaks in both recordings. Ending red unlocks Scene 6, but
        # yellow is still playing Datu's voice, so the amulet stays on.
        voices["5.red"]({"Datu"})
        voices["5.yellow"]({"Datu"})
        finish("5.red")
        self.assertEqual(devices.amulet.call_args_list, [call("Datu", True)])
        send(Event.PICKED_UP, "5.green.source")  # Green is still available.
        # Scene 6 pickup stops yellow and turns off green's destination light.
        # Placement then starts Scene 6's audio and video.
        self.assertIs(show.five[2].stage, Stage.CARRYING)
        devices.stop.assert_not_called()
        send(Event.PICKED_UP, "6.source")
        devices.stop.assert_called_once_with("5.yellow")
        devices.light.assert_any_call("5.green.destination", False)
        self.assertNotIn("6", audio)
        send(Event.PLACED, "6.destination")
        # Late callbacks from the stopped yellow clip must leave the amulet off.
        voices["5.yellow"]({"Datu"})
        finish("5.yellow")
        self.assertEqual(devices.amulet.call_args_list, [call("Datu", True), call("Datu", False)])
        audio["6"]()
        audio["6"]()  # A duplicate audio callback cannot stand in for the video.
        self.assertFalse(show.seven_unlocked)
        video["6"]()  # The second player has finished. Scene 7 can unlock.
        self.assertTrue(show.seven_unlocked)
