"""One exhibition run. Dispatch sensor and playback callbacks on the Pi event loop.

Station IDs (e.g. 3.left.source) and media IDs (e.g. 3.left) are logical names.
The device adapter maps them to sensors, assets, screens and speakers.
"""

from abc import ABC, abstractmethod
from collections.abc import Callable
from enum import Enum, auto
from typing import Protocol


class Event(Enum):
    PICKED_UP = auto()
    PLACED = auto()
    SOUND_MATCHED = auto()
    SIDE_DONE = auto()


class Devices(Protocol):
    # Set the light on the named physical station.
    def light(self, station: str, on: bool) -> None: ...
    # Show or hide the named screen prompt.
    def prompt(self, name: str, on: bool) -> None: ...
    # Play the audio, report the currently speaking characters as they change, and signal completion.
    def audio(self, cue: str, voices: Callable[[set[str]], None],
              finished: Callable[[], None]) -> None: ...
    # Play the video on its configured screen and signal completion.
    def video(self, cue: str, finished: Callable[[], None]) -> None: ...
    # Stop the audio and video associated with this cue.
    def stop(self, cue: str) -> None: ...
    # Set the room-wide response for all amulets representing this character.
    def amulet(self, character: str, on: bool) -> None: ...


class Media:
    """Combine recorded voice cues room-wide and join each audio/video pair."""

    # Track active recordings and outstanding playback completions for one exhibition run.
    def __init__(self, devices: Devices):
        self.devices = devices
        self.voices: dict[str, set[str]] = {}
        self.pending: dict[str, set[str]] = {}

    # Update a recording's speakers and notify amulets whose room-wide state changed.
    def _voices(self, cue: str, characters: set[str]) -> None:
        before = set().union(*self.voices.values())
        self.voices[cue] = set(characters)
        after = set().union(*self.voices.values())
        # A character's amulets stay on while any recording still has that voice.
        for character in before ^ after:
            self.devices.amulet(character, character in after)

    # Start both players and call finished once both have ended.
    def play(self, cue: str, finished: Callable[[], None]) -> None:
        # This set belongs to one playback. Its identity lets late callbacks from
        # a stopped clip be ignored even if the same cue is played again.
        pending = {"audio", "video"}
        self.pending[cue] = pending

        # Accept speaker updates only while this particular audio playback is active.
        def voices(characters: set[str]) -> None:
            if self.pending.get(cue) is pending and "audio" in pending:
                self._voices(cue, characters)

        # Record one player's completion and ignore duplicate or stale callbacks.
        def end(part: str) -> None:
            if self.pending.get(cue) is not pending or part not in pending:
                return
            if part == "audio":
                self._voices(cue, set())
            pending.remove(part)
            # The scene advances when the second of the two players finishes.
            if not pending:
                del self.pending[cue]
                finished()

        self.devices.audio(cue, voices, lambda: end("audio"))
        self.devices.video(cue, lambda: end("video"))

    # Invalidate this cue's callbacks, release its amulets, and stop its players.
    def stop(self, cue: str) -> None:
        if self.pending.pop(cue, None) is not None:
            self._voices(cue, set())
            self.devices.stop(cue)


class Stage(Enum):
    LOCKED = auto()
    OPENING = auto()
    READY = auto()
    CARRYING = auto()
    PLAYING = auto()
    DONE = auto()


class Scene(ABC):
    # Create a locked scene with a logical station name and a completion callback.
    def __init__(self, name: str, media: Media, finished: Callable[["Scene"], None]):
        self.name = name
        self.media = media
        self.devices = media.devices
        self.finished = finished
        self.stage = Stage.LOCKED

    # Invite pickup the first time this scene becomes available.
    def unlock(self) -> None:
        if self.stage is Stage.LOCKED:
            self.stage = Stage.READY
            self.light("source", True)

    # Resolve a local pedestal name, such as source, to this scene's station ID.
    def light(self, pedestal: str, on: bool) -> None:
        self.devices.light(f"{self.name}.{pedestal}", on)

    # Mark the scene done before notifying the controller of its completion.
    def complete(self) -> None:
        self.stage = Stage.DONE
        self.finished(self)

    # Handle a station event according to this scene's stage and source.
    @abstractmethod
    def interact(self, event: Event, source: str) -> None: ...


class PedestalScene(Scene):
    """Pick up at the lit source, then follow the scene's completion rule."""

    # Accept pickup at the ready source and route subsequent events to the carrying rule.
    def interact(self, event: Event, source: str) -> None:
        if (self.stage is Stage.READY and event is Event.PICKED_UP
                and source == f"{self.name}.source"):
            self.stage = Stage.CARRYING
            self.light("source", False)
            self.picked_up()
        elif self.stage is Stage.CARRYING:
            self.while_carrying(event, source)

    # Light the destination to guide the visitor carrying the object.
    def picked_up(self) -> None:
        self.light("destination", True)

    # Accept placement on the matching destination and run the placement action.
    def while_carrying(self, event: Event, source: str) -> None:
        if event is Event.PLACED and source == f"{self.name}.destination":
            self.light("destination", False)
            self.placed()

    # Play the station's audio and video and complete when both finish.
    def placed(self) -> None:
        self.stage = Stage.PLAYING
        self.media.play(self.name, self.complete)

    # Disable the station, extinguish its active pedestal light, and interrupt playback.
    def close(self) -> None:
        # A Scene 5 station can still be lit, mid-transfer, or playing at handoff.
        if self.stage is Stage.READY:
            self.light("source", False)
        elif self.stage is Stage.CARRYING:
            self.light("destination", False)
        self.stage = Stage.DONE
        self.media.stop(self.name)


class OpeningScene(PedestalScene):
    # Scenes 1 and 2 play their opening before inviting the visitor to pick up.
    # Begin the opening playback and schedule the pickup invitation after it finishes.
    def unlock(self) -> None:
        if self.stage is not Stage.LOCKED:
            return
        self.stage = Stage.OPENING
        self.media.play(self.name, self.invite)

    # Light the source pedestal and enable pickup after the opening.
    def invite(self) -> None:
        self.stage = Stage.READY
        self.light("source", True)

    # Complete the opening scene as soon as the object reaches its destination.
    def placed(self) -> None:
        self.complete()


class SoundScene(OpeningScene):
    # Leave the visitor holding the object for the sound interaction.
    def picked_up(self) -> None:
        # Scene 1 waits for the object's sound after pickup; there is no destination cue.
        pass

    # Complete Scene 1 when its sound sensor reports a match after pickup.
    def while_carrying(self, event: Event, source: str) -> None:
        if event is Event.SOUND_MATCHED and source == f"{self.name}.sound":
            self.complete()


class LetterSide(PedestalScene):
    # Leave this side active while its letter interaction runs.
    def picked_up(self) -> None:
        # Pickup activates this side. The letter interaction supplies SIDE_DONE later.
        pass

    # Complete this side when its own letter interaction reports completion.
    def while_carrying(self, event: Event, source: str) -> None:
        if event is Event.SIDE_DONE and source == self.name:
            self.complete()


class SceneSix(PedestalScene):
    # Bind the Scene 5 shutdown to pickup, while allowing Scene 6 to unlock earlier.
    def __init__(self, media: Media, finished: Callable[[Scene], None], close_five: Callable[[], None]):
        super().__init__("6", media, finished)
        self.close_five = close_five

    # Stop the other stations before inviting placement at the destination.
    def picked_up(self) -> None:
        self.close_five()
        super().picked_up()


class ExhibitionController:
    # Each station reports completion to the same switch below.
    def __init__(self, devices: Devices):
        self.devices = devices
        media = Media(devices)
        done = self.on_complete
        self.one = SoundScene("1", media, done)
        self.two = OpeningScene("2", media, done)
        self.three = {side: PedestalScene(f"3.{side}", media, done) for side in ("left", "right")}
        self.four = {side: LetterSide(f"4.{side}", media, done) for side in self.three}
        self.five = [PedestalScene(f"5.{color}", media, done) for color in ("red", "yellow", "green")]
        self.six = SceneSix(media, done, self.close_five)
        self.seven_unlocked = False
        self.stations = [self.one, self.two, *self.three.values(), *self.four.values(), *self.five, self.six]

    # Begin the exhibition with Scene 1's opening playback.
    def start(self) -> None:
        self.one.unlock()

    # Match the scene number and optional branch in a station ID such as "3.left".
    def on_complete(self, station: Scene) -> None:
        match station.name.split("."):
            case ["1"]:
                self.two.unlock()
            case ["2"]:
                self.devices.prompt("3", True)
                for branch in self.three.values():
                    branch.unlock()
            case ["3", side]:
                self.four[side].unlock()
            case ["4", _] if all(letter.stage is Stage.DONE for letter in self.four.values()):
                self.devices.prompt("3", False)
                for pedestal in self.five:
                    pedestal.unlock()
            case ["5", _]:
                self.six.unlock()
            case ["6"]:
                self.seven_unlocked = True

    # Each station accepts only events matching its own stage and sensor.
    def handle(self, event: Event, source: str) -> None:
        for station in self.stations:
            station.interact(event, source)

    # Interrupt all remaining Scene 5 interactions when Scene 6 starts.
    def close_five(self) -> None:
        for station in self.five:
            station.close()
