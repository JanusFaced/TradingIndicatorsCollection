from datetime import datetime, timedelta, timezone
import pandas as pd
import numpy as np
import psutil
import gc
import os
import sys
import time
import random
from pathlib import Path
import subprocess
import hashlib
import logging
import make_logger
from dotenv import load_dotenv
from sqlalchemy import create_engine

current_file_path = Path(__file__).resolve()
current_dir = current_file_path.parent

os.environ['LEVEL_CONFIG'] = 'INFO'
os.environ['WAY_ZERO'] = str(current_dir)
os.environ['WAY_TO_CONFIG'] = str(current_dir/'config'/'config.env')
os.environ['WAY_TO_LOG_JOURNAL'] = str(current_dir/'logs'/'log_journal.log')
os.environ['WAY_TO_DB_UMS_EXP'] = 'sqlite:///' + str(current_dir/'databases'/'data_base_exp.db')
os.environ['WAY_TO_DB_UMS'] = 'sqlite:///' + str(current_dir/'databases'/'data_base_ums.db')
os.environ['WAY_TO_DB_PAYM'] = 'sqlite:///' + str(current_dir/'databases'/'data_base_paym.db')
os.environ['WAY_TO_DB_ROBOT'] = 'sqlite:///' + str(current_dir/'databases'/'data_base_robot.db')
os.environ['WAY_EXTRACT_FILES'] = str(current_dir/'extract_files')
os.environ['WAY_TESTS'] = str(current_dir/'tests')
os.environ['STATUS_MODE_PROCESSES'] = str(Path(os.environ['WAY_ZERO'])/'status_file.txt')
os.environ['REQUIREMENTS_FILE'] = str(Path(os.environ['WAY_ZERO'])/'requirements.txt')
os.environ['WAY_TO_OPENCL_CODE'] = str(current_dir/'0_EXP'/'open_cl_code')

load_dotenv(dotenv_path=os.environ['WAY_TO_CONFIG'])

make_logger.make()
logger = logging.getLogger('MAIN')

def terminate_process_and_children(proc_pid):
	try:
		process = psutil.Process(proc_pid)
		next_step = True
	except:
		logger.info(f'{proc_pid} is not fined!')
		next_step = False

	if next_step:
		for child_process in process.children(recursive=True):
			child_process.terminate()
		process.terminate()

with open(os.environ['STATUS_MODE_PROCESSES'], 'w') as file:
	file.write('START\nOFF\nOFF\n')

engine = create_engine(os.environ['WAY_TO_DB_ROBOT'])

try:
	data_frame_env_var = pd.read_sql('df_env_var', engine)
	data_frame_env_var.loc[data_frame_env_var['env_var_name'] == 'order_to_reoptimization', 'var_value'] = 'OFF'

except:
	data = {
		'env_var_name': ['order_to_reoptimization'],
		'var_value': ['OFF'],
	}
	data_frame_env_var = pd.DataFrame(data)

data_frame_env_var.to_sql('df_env_var', engine, if_exists='replace', index=False)

def hash_data(data):
	sha256_hash = hashlib.sha256()
	sha256_hash.update(data.encode('utf-8'))
	hash_value = sha256_hash.hexdigest()

	return hash_value
'''
if 'MASTER_KEY' not in os.environ:
	master_key = os.environ['INPUT_MASTER_KEY']
	hash_value_hot = hash_data(master_key)

	if (hash_value_hot == os.environ["MASTER_KEY_HASH"]):
		os.environ['MASTER_KEY'] = master_key
		del master_key
		del hash_value_hot
		gc.collect()
		password_status = True
		logger.info('Correct master-key!')

	else:
		password_status = False
		logger.info('Incorrect master-key! Try again!')
		sys.exit()
'''
password_status = True

if password_status:

	list_of_scripts_names = [
		str(Path(os.environ['WAY_ZERO'])/'0_EXP'/'main_analyst.py'),
		#str(Path(os.environ['WAY_ZERO'])/'1_UMS'/'main_start.py'),
		#str(Path(os.environ['WAY_ZERO'])/'2_ROBOT'/'loop_robot.py'),
		#str(Path(os.environ['WAY_ZERO'])/'5_PAYM'/'main_loop.py'),
	]

	while True:
		with open(os.environ['STATUS_MODE_PROCESSES'], 'r') as file:
			status = file.read().split('\n')

		current_datetime = datetime.now()

		if status[0] == 'ON':
			if (trigger_datetime < current_datetime):
				status[0] = 'RESTART'

			else:
				time.sleep(10)

		if (
				(status[0] in ['START', 'RESTART'])
				and
				(status[1] == 'OFF')
				and
				(status[2] == 'OFF')
			):

			if status[0] == 'RESTART':
				logger.info(' > STOP! < ')
				for main_process in subprocess_list:
					terminate_process_and_children(main_process.pid)
					main_process.wait()

			logger.info(' > START UPDATE! < ')
			'''
			update_process = subprocess.Popen(
				[
					os.environ['PYTHON_PATH'],
					'-m', 'pip', 'install', '--upgrade', '-r',
					os.environ['REQUIREMENTS_FILE']
				]
			)
			update_process.wait()
			'''
			logger.info(' > END UPDATE! < ')

			logger.info(' > Start! < ')
			subprocess_list = []
			for script_path in list_of_scripts_names:
				logger.info(script_path)
				subprocess_list.append(
					subprocess.Popen([os.environ['PYTHON_PATH'], script_path])
				)

			status[0] = 'ON'
			text = '\n'.join(status)
			with open(os.environ['STATUS_MODE_PROCESSES'], 'w') as file:
				file.write(text)

			current_datetime_shift = current_datetime + timedelta(days=int(os.environ['PERIOD_RESTART']))
			trigger_datetime = current_datetime_shift.replace(
				hour=random.randint(0, 23),
				minute=random.randint(0, 59),
				second=random.randint(0, 59)
			)

			logger.info(f' > Next trigger datetime is {trigger_datetime} < ')

		elif (
				(status[0] == 'OFF')
				and
				(status[1] == 'OFF')
				and
				(status[2] == 'OFF')
			):

			logger.info(' > Stop! < ')
			for main_process in subprocess_list:
				terminate_process_and_children(main_process.pid)
				main_process.wait()
			logger.info(' > EXIT! < ')
			break
