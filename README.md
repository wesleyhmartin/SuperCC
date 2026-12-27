# SuperCC

A wxPython desktop calculator and unit converter for Windows.

See [the full guide and worked examples](DOCS.md), or press F1 in the app.
Settings save automatically as you change them.

## Launch

Download the portable executable or installer from the GitHub Releases page.
The portable executable runs without installing Python. The installer offers
optional shortcuts, including Ctrl+Alt+C. Windows shortcut hotkeys may take
a moment to register after sign-in.

To run from source, install Python 3.11 or newer and wxPython with
`python -m pip install -r requirements.txt`, then run `pythonw launch.pyw`.

## Build from source

On Windows, create a virtual environment with `python -m venv .venv`, then
install `requirements-build.txt` using `.venv\Scripts\python -m pip install -r requirements-build.txt`.
Run `./build.ps1` for the portable executable in `dist`. To also build the
installer, install Inno Setup 6 and run `./build.ps1 -Installer`.

## Calculator

Type an expression and press Enter. Examples include `(12 + 4)^2`,
`sin(30)`, `sqrt(81)`, `price = 19.95` and `price * 3`. Variables store
expressions, so `rate = 2.9% + 0.30` can be used in `1 + rate`. A variable
can refer to another variable. Circular references are rejected. The name `ans`
holds the most recent result in the current session. Variables persist across
sessions. Functions and constants are listed in F1 Help. Trigonometry uses
degrees by default. Change this in Settings.

The evaluator supports real numbers, arithmetic, postfix percentages, powers, logarithms,
trigonometry, factorials, rounding and assignments. It uses a restricted
expression parser with limits on expression size, exponent and integer size.
Floating-point conversions may have rounding error.

## Saved fragments

Use `1[base] - (base * 0.2)` to name a number within an expression.
The result is 0.8. Inline names are local to that expression. To keep
a variable across calculations, use an assignment such as `base = 1`.

An operator fragment can be saved as `rate = *5%`. Use `100 rate` or
`100 * rate` to calculate 5. A fragment beginning with `/` can also be
saved and used after a value.

## Converter

Choose a category, value and two units, then press Enter. Swap reverses the
units and recalculates. The value field also accepts expressions and saved
variables. Categories include length, area, volume, mass, temperature, time,
speed, energy, power, pressure, data, angle and force. US liquid and imperial
volume units are labeled separately. Currency exchange is not included.

## Keyboard and accessibility

- Alt+1 through Alt+4 switch between Calculator, Converter, History and Settings.
- Ctrl+L focuses and selects the calculator expression.
- Tab and Shift+Tab navigate controls. Space activates a focused button.
- Enter calculates on the Calculator and Converter tabs, then
  focuses the multiline result. Typing elsewhere on either tab focuses its
  input field. Space still activates focused controls.
- Press Ctrl+C in a result field to copy the full result. In History,
  Ctrl+C copies the selected entry.
- A dollar sign anywhere in an expression is ignored during calculation
  and prefixes the result with `$`. Dollar results show at least two
  decimal places and retain additional displayed precision.
- To assign a variable, type `name = expression` and press Enter.
  The equals sign is entered as ordinary text.
- Select a function and press Space, or double-click it to insert it.
- Shift+Backspace clears the input. Up and Down recall calculations.
- Select one or more saved variables and press Delete to remove them.
- Use the menu bar for navigation, swapping units, clearing history and
  restoring default settings.
- F1 opens help. Standard text selection and clipboard shortcuts work in fields.

The interface uses standard wx controls with descriptive labels and names.
Settings include text size, significant digits, angle mode and history limit.
Screen reader behavior depends on the installed reader and wxPython version.
Full Narrator or NVDA testing has not been performed.

Settings, variables and history are saved in
`%LOCALAPPDATA%\CalcConvert\state.json`. Clear history and variables from their
respective tabs. The app works offline.

## Verification

Run `python -m unittest -v` from this folder for the engine tests.

## References

- [NIST conversion factors](https://www.nist.gov/pml/special-publication-811/nist-guide-si-appendix-b-conversion-factors)
- [NIST temperature guidance](https://www.nist.gov/pml/owm/si-units-temperature)
- [Microsoft keyboard accessibility guidance](https://learn.microsoft.com/en-us/windows/apps/design/accessibility/keyboard-accessibility)
