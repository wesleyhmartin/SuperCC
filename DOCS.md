# SuperCC guide

## Getting started

Launch SuperCC from the executable or an installed shortcut. If enabled,
Ctrl+Alt+C launches it. Type an expression on the Calculator tab and press Enter.
The result receives focus so you can read or copy it with Ctrl+C.

Use Alt+1 for Calculator, Alt+2 for Converter, Alt+3 for History and Alt+4
for Settings. Ctrl+L selects the calculator expression. Typing on the calculator or converter tab usually
returns focus to its input field. 
Shift+Backspace clears the active input. In Calculator, Up and Down recall
previous expressions from history. Down past the newest restores your draft.
The menu bar also provides page navigation, input clearing and tool commands.
F1 opens this guide. 

## Arithmetic

Use +, -, *, /, // and % for addition, subtraction, multiplication,
division, floor division and remainder. A postfix % means divide by 100.
Use ^ or ** for powers and parentheses to control grouping.

    12 + 3 * 4          = 24
    (12 + 3) * 4        = 60
    2^3                 = 8
    7 % 3               = 1
    25%                 = 0.25
    200 * 15%           = 30

Write multiplication explicitly with *. Decimal numbers and scientific
notation such as 1.5e3 are supported. Negative numbers use a leading -.
Calculations use real numbers. Floating-point results may have rounding
error, and very large or deeply nested expressions are limited.

## Money

The $ character is ignored during evaluation. If it appears anywhere in
the input, the result starts with $ and shows at least two decimal
places. Additional displayed precision is retained.

    $10 + $2.5          = $12.50
    $1 * 2.9%           = $0.029

## Variables and reusable expressions

Assign a name using =. The expression on the right is saved and evaluated
when the name is used. Names are case-sensitive. Constants, function names
and ans are reserved. Circular definitions are rejected.

    fee = 2.9% + 0.30
    1 + fee             = 1.329

You may save a formula before defining all its variables:

    total = price * quantity
    price = 12
    quantity = 3
    total               = 36

An unresolved name is reported if you try to calculate the formula before
assigning it. Saved formulas use the current values of their dependencies.

Press Enter to submit an assignment. Type = normally when assigning or
reassigning a name.

For a number reused only within one expression, put its name in square
brackets after it. A space is optional:

    1[base] - (base * 0.2) = 0.8
    1 [base] - (base * 0.2) = 0.8
    $25[price] - (price * 2.9% + $0.30) = $23.975

Each inline name can be defined once per expression. Inline names are
local to the calculation. Use an assignment if you want to save a name
between calculations. The ans name holds the most recent numeric result
in the current session.

A saved formula beginning with + or - can act as an adjacent adjustment.
For example, save this formula before defining base:

    iwouldget = -(base * 2.9% + 0.30)
    1[base] iwouldget   = 0.671

The second expression adds the signed adjustment to the named base.
Here it subtracts the fee. You can also write
`1 - (1 * 2.9% + 0.30)` explicitly.

You can also save an operator fragment for use after a number:

    rate = *5%
    100 rate            = 5
    100 * rate          = 5

Fragments can begin with * or /. Use a saved fragment after an operand.
For a percentage fee that includes a fixed amount, save the full formula
with an explicit input instead, or write the fee expression directly.

## Scientific functions

Type a function followed by its argument in parentheses. Select a function
in the list and press Space, or double-click it to insert it.

    sqrt(81)            = 9
    cbrt(27)            = 3
    sin(30)             = 0.5
    log(1000)           = 3
    ln(e)               = 1
    fact(5)             = 120
    abs(-7)             = 7
    floor(3.8)          = 3
    ceil(3.2)           = 4
    round(3.7)          = 4

Available functions include sqrt, cbrt, sin, cos, tan, asin, acos, atan,
ln, log (base 10), log2, exp, abs, fact, floor, ceil, round, sinh, cosh
and tanh. Constants are pi, e and tau. Trigonometric functions and their
inverses use degrees or radians according to Settings. Hyperbolic
functions do not use that setting. Factorial accepts integers from 0 to 500.

## Unit converter

Choose a category, enter a value, and select the From and To units.
Press Enter in the value field to convert. Tools > Swap units reverses the
units and recalculates. The value field accepts expressions and saved
variables. The result receives focus after conversion.
The To list excludes the currently selected From unit.

Examples to try

    Length       1 mile          to foot          = 5280
    Temperature  32 Fahrenheit   to Celsius       = 0
    Mass         1 pound         to kilogram      = 0.45359237
    Volume       1 US gallon     to liter         = 3.785411784
    Data         1 kibibyte      to byte          = 1024
    Speed        1 mile/hour     to kilometer/hour = 1.609344

Categories include Length, Area, Volume, Mass, Temperature, Time, Speed,
Energy, Power, Pressure, Data, Angle and Force. US and imperial gallons
are separate units. Decimal data units such as kB use powers of 1000,
while binary units such as KiB use powers of 1024. Temperature conversions
account for offsets and reject values below absolute zero. Currency
exchange rates are not included.

## History and settings

History lists recent calculations and conversions, newest first.
Select an entry and press Ctrl+C to copy it. Ctrl+C in a result field
copies the full result. Tools > Clear history removes all history after
confirmation. Select one or more saved variables in Calculator and press
Delete, or use Edit > Delete selected variables. Use Ctrl or Shift with
selection to choose multiple items. An empty list displays No variables.

Settings save automatically after a short pause. You can change the
trigonometry angle mode, displayed significant digits, text size and
maximum history length. Tools > Restore default settings resets these options.
Settings, variables and history are stored in
%LOCALAPPDATA%\SuperCC\state.json. On first use, SuperCC reads the older
CalcConvert state if no SuperCC state exists.

## Updates

SuperCC checks GitHub for a stable release at startup when Check for updates
at startup is enabled in Settings. Turn it off to stop automatic checks.
Help > Check for updates runs a check on demand.

When a newer release is available, SuperCC shows its notes. Choose Download
installer to download it in the app, or Later to dismiss the offer. The
progress dialog can cancel the download. After downloading, you can choose
whether to launch the installer. SuperCC closes if you launch it.

Downloads are saved under %LOCALAPPDATA%\SuperCC\Updates. Existing
installations and portable executables are never replaced by the app itself.

## Troubleshooting

If an expression is incomplete, check parentheses and function arguments.
An unknown variable must be assigned first or defined with [name].
Use * between ordinary numbers and variables. Division by zero and
functions outside their real-number domains produce an error message.
If a result looks rounded, increase displayed significant digits in
Settings. Display precision does not change the underlying calculation.
