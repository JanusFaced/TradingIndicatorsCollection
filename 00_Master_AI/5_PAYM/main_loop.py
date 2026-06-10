import os
import sys
import subprocess
import time
from datetime import datetime, timedelta, timezone
import make_logger
import logging
from pathlib import Path

def rewriter(module_status, index_of_status):
	with open(os.environ['STATUS_MODE_PROCESSES'], 'r') as file:
		status = file.read().split('\n')
	status[index_of_status] = module_status
	text = '\n'.join(status)
	with open(os.environ['STATUS_MODE_PROCESSES'], 'w') as file:
		file.write(text)

def start_script(name):
	script_path = str(Path(os.environ['WAY_ZERO'])/'5_PAYM'/'body'/f'{name}.py')
	process = subprocess.Popen([os.environ['PYTHON_PATH'], script_path])
	process.wait()
	work_report = [script_path, process.returncode]
	return work_report

list_of_trigger_time = [5, 20, 35, 50]

start = False

while True:
	with open(os.environ['STATUS_MODE_PROCESSES'], 'r') as file:
		status = file.read().split('\n')

	if (
			(start == True)
			and
			(status[1] == 'OFF')
		):
		make_logger.make()
		logger = logging.getLogger('PAYM:loop')

		rewriter(module_status='ON', index_of_status=2)
		now_datetime_1 = datetime.utcnow()

		return_code = 0

		if return_code == 0:
			logger.info('1 - Start paym cicle!')
			work_report = start_script('main')
			return_code = work_report[1]

		if return_code != 0:
			logger.error('!!! >> return_code != 0 << !!!')
			logger.warning(f'Error was in {work_report[0]}')

		logger.info('2 - Start sleep...')
		rewriter(module_status='OFF', index_of_status=2)

		while True:
			time.sleep(1)
			now = datetime.utcnow()
			if ( int(now.minute) in list_of_trigger_time):
				break

	else:
		time.sleep(1)
		now = datetime.utcnow()
		if ( int(now.minute) in list_of_trigger_time):
			start = True
