$ProgramRoot = Split-Path -Parent $PSScriptRoot
py -3 (Join-Path $ProgramRoot "portapad.py") @args
