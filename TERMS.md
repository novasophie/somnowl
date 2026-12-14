# Somnowl - Terms of Use

Last updated: 14 December 2026

Please read these terms before you install or use Somnowl. By installing, running or
copying Somnowl you agree to them. If you do not agree, do not install or use it.

## 1. What Somnowl is

Somnowl is a free desktop pet for Windows. It runs a simplified computer model of sleep
pressure and caffeine, built as an educational project for the NeuroQuest 2026 student
hackathon. It is meant for learning and curiosity.

## 2. Not medical advice, not a medical device

- Somnowl is NOT a medical device and has not been tested, certified or approved by any
  health or regulatory authority.
- It does not measure anything about your body or brain. It only uses what you type in,
  together with average-adult numbers from published research.
- Its curves, moods, nudges and "sleep loss" estimates are rough illustrations of a
  model. They can be wrong for you.
- Do not use Somnowl to diagnose, treat or manage any health condition, including sleep
  disorders, or to decide how much caffeine is safe for you. If you have questions about
  your sleep, caffeine or your health, talk to a doctor or another qualified professional.
- Do not rely on Somnowl to decide whether you are alert enough to drive, operate
  machinery or do anything else where tiredness could hurt you or others.

## 3. Your data stays on your computer

- Somnowl has no accounts, no ads, no analytics and no telemetry. It does not send
  anything over the internet.
- What you log (drinks, sleep times, settings) is saved only on your PC, in
  `%LOCALAPPDATA%\Somnowl\log.json`.
- You can export your log yourself from inside the app. Where that file goes is up to you.
- To delete all of your data: uninstall Somnowl, then delete the folder
  `%LOCALAPPDATA%\Somnowl` (paste that path into the File Explorer address bar). The
  uninstaller leaves this folder in place on purpose, so that a reinstall keeps your log.

## 4. What Somnowl changes on your PC

- The installer puts the program in `%LOCALAPPDATA%\Programs\Somnowl` (only for your
  Windows user, no administrator rights needed) and adds a Start-menu shortcut and, if
  you choose, a desktop shortcut.
- "Start with Windows" (in the installer or in the app's settings) adds one value named
  `Somnowl` under `HKEY_CURRENT_USER\Software\Microsoft\Windows\CurrentVersion\Run`, so
  the owl opens when you sign in. Turning the option off, or uninstalling, removes it.
- Somnowl does not change any other system settings.

## 5. No warranty

Somnowl is provided "AS IS" and "AS AVAILABLE", without warranty of any kind, express or
implied, including (but not limited to) warranties of accuracy, fitness for a particular
purpose, merchantability and non-infringement. There is no promise that it will be
error-free, that it will keep working, or that it will be updated or supported.

## 6. Limitation of liability

To the fullest extent allowed by the law that applies to you, the author(s) of Somnowl
are not liable for any damage or loss of any kind (including health, sleep, lost data or
lost time) that comes from installing, using or not being able to use Somnowl, or from
relying on anything it shows. You use it at your own risk. Some places do not allow
certain warranties or liabilities to be excluded; in those places these terms apply only
as far as the law allows.

## 7. Who can use it

Somnowl is intended for general audiences. If you are under the age at which you can
agree to terms like these where you live, ask a parent or guardian to read them with you
before you install it.

## 8. Ownership and licence

Somnowl's own code, artwork and text are the work of the Somnowl author(s). Unless a
`LICENSE` file in the official repository (https://github.com/novasophie/somnowl) says
otherwise, all rights are reserved: you may download, install and use Somnowl for
personal and educational purposes, but these terms do not by themselves give you the
right to redistribute or sell it.

## 9. Third-party components

Somnowl includes open-source software, each under its own licence, which these terms do
not change:

- Qt for Python (PySide6) and the Qt libraries - GNU LGPL v3 (https://www.qt.io/licensing)
- Matplotlib - Matplotlib License (BSD-style)
- NumPy - BSD 3-Clause License
- Pillow - MIT-CMU (HPND) License
- Pixelify Sans font - SIL Open Font License 1.1 (see `somnowl/pet/fonts/OFL.txt`)
- The Windows build is packaged with PyInstaller (GPL with a bootloader exception) and
  the installer is made with Inno Setup.

## 10. Changes to these terms

These terms may be updated in a future version of Somnowl. The version shipped with, or
linked from, the release you install is the one that applies to it.

## 11. Contact

Questions or problems: open an issue at https://github.com/novasophie/somnowl/issues
