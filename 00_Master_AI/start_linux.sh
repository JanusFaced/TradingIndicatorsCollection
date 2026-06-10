#!/bin/bash

while true; do

	read -p "Enter master_key: " password
	export INPUT_MASTER_KEY=$password

	clear

	export WORK_HOST="localhost"
	export OUTSIDE_PYTHON_PATH="/root/work_space/virtuals/outside_venv/bin/python"
	export PYTHON_PATH="/root/work_space/virtuals/my_venv/bin/python"

	source /root/work_space/virtuals/outside_venv/bin/activate

	SCRIPT_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
	nohup python3 "$SCRIPT_DIR/main.py"

done
