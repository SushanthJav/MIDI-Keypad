from adafruit_midi.control_change import ControlChange
import keypad
from kmk.extensions.media_keys import MediaKeys
from kmk.extensions.rgb import AnimationModes, RGB
from kmk.keys import KC
from kmk.kmk_keyboard import KMKKeyboard
from kmk.modules.encoder import EncoderHandler
from kmk.modules.midi import MidiKeys
from kmk.modules.potentiometer import PotentiometerHandler
from kmk.scanners import Scanner
from kmk.scanners.keypad import KeysScanner
from microcontroller import pin
import touchio

TOUCH_PINS = (
    pin.GPIO13,
    pin.GPIO12,
    pin.GPIO11,
    pin.GPIO10,
    pin.GPIO9,
    pin.GPIO8,
    pin.GPIO7,
)
SWITCH_PINS = (pin.GPIO4, pin.GPIO5, pin.GPIO6)

MOD_WHEEL_CC = 1
CHANNEL_VOLUME_CC = 7
MOD_SLIDER_PIN = pin.GPIO2
VOL_SLIDER_PIN = pin.GPIO1

ENCODER_A_PIN = pin.GPIO43  # TX
ENCODER_B_PIN = pin.GPIO44  # RX
ENCODER_SW_PIN = None

RGB_PIN = pin.GPIO3
RGB_COUNT = 3
RGB_BRIGHTNESS = 80


class CapacitivePadScanner(Scanner):
    """Polls capacitive touch pins and emits keypad events on state transitions.

    Avoid touching pads during boot so baseline calibration stays accurate.
    """

    def __init__(self, touch_pins):
        self._sensors = [touchio.TouchIn(p) for p in touch_pins]
        self._last_state = [False] * len(touch_pins)

    @property
    def key_count(self):
        return len(self._sensors)

    def scan_for_changes(self):
        for idx, sensor in enumerate(self._sensors):
            is_active = bool(sensor.value)
            if is_active != self._last_state[idx]:
                self._last_state[idx] = is_active
                return keypad.Event(self.offset + idx, is_active)
        return None


def make_cc_handler(midi_module, cc_number):
    """Return a potentiometer callback that transmits a MIDI Control Change."""

    def _on_move(pot_state):
        midi_module.send(ControlChange(cc_number, pot_state.position))

    return _on_move


def build_controller():
    device = KMKKeyboard()

    midi_out = MidiKeys()
    media_out = MediaKeys()
    rotary = EncoderHandler()
    faders = PotentiometerHandler()
    leds = RGB(
        pixel_pin=RGB_PIN,
        num_pixels=RGB_COUNT,
        val_default=RGB_BRIGHTNESS,
        animation_mode=AnimationModes.RAINBOW,
    )

    device.matrix = [
        CapacitivePadScanner(TOUCH_PINS),
        KeysScanner(SWITCH_PINS, value_when_pressed=False, pull=True),
    ]

    # Keys 0-6: C major scale (C4 to B4); Keys 7-9: kick, snare, closed hi-hat
    device.keymap = [
        [
            KC.MIDI_NOTE(60),
            KC.MIDI_NOTE(62),
            KC.MIDI_NOTE(64),
            KC.MIDI_NOTE(65),
            KC.MIDI_NOTE(67),
            KC.MIDI_NOTE(69),
            KC.MIDI_NOTE(71),
            KC.MIDI_NOTE(36),
            KC.MIDI_NOTE(38),
            KC.MIDI_NOTE(42),
        ]
    ]

    rotary.pins = ((ENCODER_A_PIN, ENCODER_B_PIN, ENCODER_SW_PIN),)
    rotary.map = [((KC.VOLD, KC.VOLU, KC.NO),)]

    faders.pins = (
        (MOD_SLIDER_PIN, make_cc_handler(midi_out, MOD_WHEEL_CC)),
        (VOL_SLIDER_PIN, make_cc_handler(midi_out, CHANNEL_VOLUME_CC)),
    )

    device.modules = [midi_out, rotary, faders]
    device.extensions = [media_out, leds]
    return device


if __name__ == "__main__":
    controller = build_controller()
    controller.go()
