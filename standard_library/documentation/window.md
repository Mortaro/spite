# `Window`

A window on the screen. It gives you a place to draw and tells you what people do with mouse and keyboard. It doesn't draw anything
itself: that is the job of a graphics library, such as Vulkan.

```gdscript title=viewer/viewer.spite entry
uses console = Console()

var _width = 800
var _height = 600

func Viewer() {
    var window = Window("Viewer", _width, _height)
    window.show()
    while window.is_open {
        window.wait_for_events().each(answer)
    }
}

func answer(event: Window.Event) {
    if event.kind == 'key_pressed' {
        console.print("pressed", event.key)
    }
}
```

## Open and close

| Write | It does |
|---|---|
| `Window("Viewer", 800, 600)` | makes a window with that title. The inside is 800 wide and 600 high. You don't see it yet |
| `window.show()` | shows it |
| `window.minimize()` | puts it away into the task bar |
| `window.resize(1024, 768)` | changes the size of the inside |
| `window.close()` | closes it. That also happens when nothing holds the window any more |
| `window.title = "Level 2"` | changes the title |

| Write | You get |
|---|---|
| `window.is_open` | whether it is open |
| `window.width`, `window.height` | the size of the inside now. 0 once it is closed |
| `window.scale` | how much larger people want to see things: `1.5` on a screen set to 150 percent |

The cross in the corner doesn't close the window. It only tells you `'close_asked'`, so that you can ask whether to save first. You call
`close()`.

After `close()` nothing here does any harm: the functions just don't do anything.

## What happened

| Write | You get |
|---|---|
| `window.events()` | a list of what happened since you last asked. Never waits. For a game that draws all the time |
| `window.wait_for_events()` | the same, but it waits until there is something. For a program that only draws when something changes |

Call one of them often. If you don't, the system thinks that your program hangs.

## A game that turns with the mouse

| Write | It does |
|---|---|
| `window.lock_pointer()` | hides the pointer and keeps it in the window. From now on you get `'pointer_moved_by'`, also when the pointer would long be at the edge of the screen |
| `window.unlock_pointer()` | gives it back |
| `window.is_pointer_locked` | answers whether it is locked |

When people switch to another window, they get their pointer back, and it is locked again when they return.

## Draw into it

A graphics library needs the system's own numbers for the window. On Windows they are `native_window` and `native_instance`, on Linux
`native_display` and `native_surface`. Vulkan takes them in `vkCreateWin32SurfaceKHR` and `vkCreateWaylandSurfaceKHR`.

## On Linux

Windows need a Wayland desktop, which most Linux desktops are. Where there is none, `is_open` is `false` from the start: look at it before you go
on. On Windows a window that can't be made **stops the program**.

- On a screen with a `scale` of 2, `width` and `height` stay what they were. Draw twice as many pixels each way to be sharp. On Windows they
  already are the real pixels.
- `minimize()` is a request that the desktop may ignore.
- Not every desktop can lock the pointer. Then no `'pointer_moved_by'` comes.

## Keys and buttons

An [event](#windowevent) names the mouse button in `button`, a `Window.Button`: `'left'`, `'right'`, `'middle'`, `'back'` or `'forward'`.

It names the key in `key`, a `Window.Key`:

| Keys | Written |
|---|---|
| letters | `'letter_a'`, `'letter_b'`, `'letter_c'`, `'letter_d'`, `'letter_e'`, `'letter_f'`, `'letter_g'`, `'letter_h'`, `'letter_i'`, `'letter_j'`, `'letter_k'`, `'letter_l'`, `'letter_m'`, `'letter_n'`, `'letter_o'`, `'letter_p'`, `'letter_q'`, `'letter_r'`, `'letter_s'`, `'letter_t'`, `'letter_u'`, `'letter_v'`, `'letter_w'`, `'letter_x'`, `'letter_y'`, `'letter_z'` |
| digits above the letters | `'digit_0'`, `'digit_1'`, `'digit_2'`, `'digit_3'`, `'digit_4'`, `'digit_5'`, `'digit_6'`, `'digit_7'`, `'digit_8'`, `'digit_9'` |
| arrows | `'left'`, `'right'`, `'up'`, `'down'` |
| to hold | `'shift'`, `'control'`, `'alt'`, `'super'` (the Windows key) |
| to write | `'space'`, `'enter'`, `'tab'`, `'backspace'`, `'delete'`, `'insert'`, `'caps_lock'` |
| to move | `'home'`, `'end'`, `'page_up'`, `'page_down'` |
| at the top | `'escape'`, `'f1'`, `'f2'`, `'f3'`, `'f4'`, `'f5'`, `'f6'`, `'f7'`, `'f8'`, `'f9'`, `'f10'`, `'f11'`, `'f12'` |
| all others | `'other'` |

# `Window.Event`

One thing that happened. `kind` says what, and each kind fills in some of the other attributes.

| `kind` | What it means | Look at |
|---|---|---|
| `'close_asked'` | somebody wants to close the window | |
| `'resized'` | the inside has a new size | `width`, `height` |
| `'scale_changed'` | it is on a screen with another scale now | `scale` |
| `'focus_gained'`, `'focus_lost'` | the keyboard is yours now, or no longer | |
| `'key_pressed'`, `'key_released'` | a key went down or up | `key`, `scan_code`, `is_repeat` |
| `'text_typed'` | somebody wrote a letter | `text` |
| `'pointer_moved'` | the pointer is somewhere else | `x`, `y` |
| `'pointer_pressed'`, `'pointer_released'` | a mouse button went down or up | `button`, `x`, `y` |
| `'wheel_turned'` | somebody turned the wheel | `delta_x`, `delta_y` |
| `'pointer_moved_by'` | the mouse moved while the pointer is locked | `delta_x`, `delta_y` |

`x` and `y` start at the top left corner of the inside. A wheel gives `1.0` for each notch away from you.

Use `'key_pressed'` to steer and `'text_typed'` to write: a text needs the keyboard's language and may take several keys for one
letter. `is_repeat` is `true` when the key is only being held. `scan_code` is where on the keyboard the key is, as the system counts, and
Windows and Linux count differently.

`Window.Event('resized')` makes one yourself, for a test. What `kind` can be is a `Window.Event.Kind`.

```gdscript title=made_events/made_events.spite entry
uses console = Console()

func MadeEvents() {
    var typed = Window.Event('text_typed')
    typed.text = "é"
    var pressed = Window.Event('key_pressed')
    pressed.key = 'letter_a'
    pressed.is_repeat = true
    var turned = Window.Event('wheel_turned')
    turned.delta_y = 1.0
    [typed, pressed, turned].each(answer)
}

func answer(event: Window.Event) {
    if event.kind == 'text_typed' {
        console.print("wrote", event.text)
    } else if event.kind == 'key_pressed' {
        console.print("pressed", event.key, event.is_repeat)
    } else {
        console.print("turned the wheel by", event.delta_y)
    }
}
```
```output
wrote é
pressed letter_a true
turned the wheel by 1
```
