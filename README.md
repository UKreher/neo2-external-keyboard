![logo](https://raw.githubusercontent.com/Viatorus/neo2-external-keyboard/main/images/logo_banner.png)

# Neo2 external keyboard

Android application which supports the [Neo2-Layout](https://neo-layout.org/) when using a physical keyboard.

Special thanks to https://github.com/Trundle/ExternalNeo2Keyboard for the initial code base.


[<img src="https://fdroid.gitlab.io/artwork/badge/get-it-on.png"
     alt="Get it on F-Droid"
     height="80">](https://f-droid.org/packages/de.viatorus.neo2externalkeyboard/)

## How it works

The app provides a keyboard layout for physical keyboards (an Android key character map). It needs no input method of its own, so it works together with any on-screen keyboard, Gboard included. Android 7.0 or newer is required.

Select the layout in the system settings under the physical keyboard (the exact menu path depends on the device, e.g. *System → Keyboard → Physical keyboard*).

The layout assumes a German (ISO) keyboard: the keys `^`, `ß`, `´`, `ü`, `+`, `#` and `<` must be present.

### One selection per input method language

Current Android versions (here Android 16 and 17) remember the physical keyboard layout separately for every language of the active input method, and the settings list one entry per language. Select Neo2 for each of them; an entry without a selection falls back to the default layout of its language, QWERTZ for German.

Some input methods, AnySoftKeyboard for one, switch to languages the system has not enabled. Those languages get no entry, so the physical keyboard stays on QWERTZ. The system page for an input method's languages opens only from inside the input method, and AnySoftKeyboard does not link to it; adb opens it directly:

```
adb shell am start -a android.settings.INPUT_METHOD_SUBTYPE_SETTINGS --es input_method_id com.menny.android.anysoftkeyboard/.SoftKeyboard
```

There, switch off *System language*, switch on the languages listed below it, and select Neo2 for each new entry in the physical keyboard settings.

### AnySoftKeyboard's own Neo keyboards

AnySoftKeyboard's German language pack has Neo keyboards of its own: Neo2, Neo2 Simple, AdNW and KOY. While one of them is active, AnySoftKeyboard translates the letter keys and a few others of a hardware keyboard itself, ignoring Mod3, and so bypasses this layout. Version 1.13 can also crash on such a key if it has not shown its on-screen keyboard since it started; it then stays bound without handling input, and every key press waits 2.5 seconds for it until it is stopped. With a hardware keyboard, use one of its QWERTZ keyboards, which leave the keys alone.

## Layers

| Layer | Keys | Contents |
|---|---|---|
| 1 | – | lower case letters |
| 2 | Shift | upper case letters |
| 3 | Mod3 | special characters |
| 4 | Mod4 | navigation and number block |
| 5 | Shift + Mod3 | Greek |
| 6 | Mod3 + Mod4 | mathematical symbols |

| Neo key | Physical key | Android modifier |
|---|---|---|
| Mod3 | Caps Lock, `#` | Fn (`FUNCTION`) |
| Mod4 | `<`, AltGr | Alt right (`ALT_RIGHT`), see below |

* **Shift + Shift** toggles Caps Lock. While it is on, holding one Shift key gives a lower case letter.
* **Mod4 + Mod4** or **Shift + Mod3 + Tab** toggles the Mod4 lock (internally Scroll Lock). While it is on, holding one Mod4 key returns to layer 1. Not every system supports it, see the hardware notes.
* The navigation keys of layer 4 (arrows, Home, End, Page up/down, Backspace, Delete, Insert, Escape, Tab, Enter) are delivered as real keys, so Shift + Mod4 + arrow selects text.
* Dead keys produce combining accents. Android composes the common ones (e.g. `´` then `e` gives `é`) in apps that use the standard text input.

Not available on Android: Compose (Mod3 + Tab) and Undo/Redo on layer 4.

## Why Mod4 is Alt

Android has two modifiers that can serve as Mod4: Sym and Alt. Sym is unusable: on Android 16 and 17 (MagicOS 10 and 11) every press of a Sym key opens the input method picker, in every app tried.

Alt combinations are shortcuts for some input methods and apps; Gboard, for instance, opens its settings on Alt + I. The navigation keys of layer 4 are substituted before any input method sees them and lose the Alt state on the way, so Mod4 + `i`-key arrives as a plain arrow key. The characters of layers 4 and 6 keep the Alt state, and an input method or app with Alt shortcuts of its own may claim them. AnySoftKeyboard, for instance, switches to its next keyboard on Alt + Space, so Mod4 + Space types no `0` unless its setting *Alt + Space switches languages* is off.

## Hardware notes

### Honor MagicPad 4 Smart Keyboard (Android 17, MagicOS 11)

Esc and `^` share one key: alone it sends Back, together with Shift, AltGr or Fn it sends `^`, together with Mod3, `<` or Ctrl it sends Back again. The Neo key left of `1` is therefore reached as follows:

| Layer | Keys |
|---|---|
| 1 | Fn + Esc/^ |
| 2 | Shift + Esc/^ |
| 3 | Fn + Mod3 + Esc/^ |
| 4 | AltGr + Esc/^ |
| 5 | Fn + right Shift + Mod3 + Esc/^ |
| 6 | Fn + Mod3 + AltGr + Esc/^ |

With Mod3 held the key sends Back unless Fn is held too. With Fn, the left Shift key and `<` make it send nothing, so layer 5 needs the right Shift key and layer 6 needs AltGr.

The keyboard does not report every key combination. With AltGr and either Mod3 key held it drops the `K` key (Neo `r`), while `<` and Mod3 work with it. For layer 6, `<` is the safer Mod4 key everywhere except on Esc/^.

The Mod4 lock does nothing: the system never sets the Scroll Lock that Mod4 + Mod4 or Shift + Mod3 + Tab produce, only Caps Lock works. On MagicOS 10, Num Lock failed the same way.

The Caps Lock light lags one key event behind: after Shift + Shift turns Caps Lock on, it lights up only with the next key press.

## Development

The key character map in `app/src/main/res/raw/` is generated from the Neo2 definition in xkeyboard-config (`symbols/de`, section `neo_base`):

```
tools/gen_kcm.py [/usr/share/X11/xkb/symbols/de]
```

`tools/gen_kcm.py --table` prints the six layers of every key for review.
