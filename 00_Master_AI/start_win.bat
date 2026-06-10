@echo off
cd /d %~dp0

:loop
	set /p INPUT_MASTER_KEY="Enter master_key: "
	cls
	
	set WORK_HOST=localhost
	set OUTSIDE_PYTHON_PATH=C:\virtuals\outside_venv\scripts\python.exe
	set PYTHON_PATH=C:\virtuals\my_venv\scripts\python.exe

	echo Activate virtual space!
	call C:\virtuals\outside_venv\scripts\activate

	echo Start python!
	python main.py

goto loop