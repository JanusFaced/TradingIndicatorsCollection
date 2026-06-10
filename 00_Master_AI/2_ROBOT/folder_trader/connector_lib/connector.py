import pandas as pd
import numpy as np
import os
import sys
import subprocess
import json
import time
from sqlalchemy import create_engine
import itertools
import logging
from pathlib import Path

logger = logging.getLogger('ROBOT:trader:connector')

def puck_json(proto_work_table):
	def fun_1(username, value_1):
		def fun_2(symbol, value_2):

			data_1 = {
				'username': username,
				'symbol': symbol,
				'exchange': exchange,
				'api_key_1': api_key_1,
				'api_key_2': api_key_2,
				'api_key_3': api_key_3,
			}

			out_json = {**data_1, **value_2}

			return out_json

		coins = value_1['coins']
		exchange = value_1['exchange']
		api_key_1 = value_1['api_key_1']
		api_key_2 = value_1['api_key_2']
		api_key_3 = value_1['api_key_3']
		out_put_data = [fun_2(symbol, value_2) for symbol, value_2 in coins.items()]

		return out_put_data

	proto_work_table = [fun_1(username, value_1) for username, value_1 in proto_work_table.items()]
	work_table = list(itertools.chain(*proto_work_table))

	return work_table

def main(proto_work_table):

	work_table = puck_json(proto_work_table)
	n_threads_max = 1
	count_pars = 0
	list_of_receive_list = []
	while True:
		if ( n_threads_max <= ( len(work_table) - count_pars ) ):
			n_threads = n_threads_max

		elif ( n_threads_max > ( len(work_table) - count_pars ) > 0 ):
			n_threads = len(work_table) - count_pars

		else:
			break

		subprocess_list = []
		for i in range( n_threads ):
			work_list = work_table[count_pars]
			count_pars += 1
			number_tread = i

			send_list = {
				'number_tread': number_tread,
				'work_list': work_list,
			}

			file_name = str(Path(os.environ['WAY_ZERO'])/'temp_files'/'send_data.json')

			with open(file_name, 'w') as file:
				json.dump(send_list, file)

			script_path = str(Path(os.environ['WAY_ZERO'])/'2_ROBOT'/'folder_trader'/'connector_lib'/'sub_connector.py')
			subprocess_list.append(
				subprocess.Popen([os.environ['PYTHON_PATH'], script_path])
			)

			while True:
				try:
					time.sleep(1)
					with open(file_name, 'r') as file:
						return_list = json.load(file)

					if ( return_list['number_tread'] == 'reseived' ):
						logger.info('Data for subprocess №' + str(number_tread) + ' reseived!')
						break

				except:
					logger.error('Error get json!')
					pass

		for i in range( len(subprocess_list) ):
			subprocess_list[i].wait()

			file_name = str(Path(os.environ['WAY_ZERO'])/'temp_files'/f'send_data_{i}.json')

			with open(file_name, 'r') as file:
				receive_list = json.load(file)
				list_of_receive_list.append(receive_list)

	return list_of_receive_list
