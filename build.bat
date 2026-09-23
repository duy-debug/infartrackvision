@echo off
REM ---- Build CamVibSub (không console) ----
pyinstaller ^
  main.py ^
  --name CamVibSub ^
  --noconfirm ^
  --clean ^
  --collect-all pypylon ^
  --collect-all PyQt6 ^
  --icon gui\icon.ico ^
  --add-data "gui;gui" ^
  --noconsole
pause
