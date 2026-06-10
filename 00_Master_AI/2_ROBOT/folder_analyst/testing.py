import os
import sys
import gc
import numpy as np
import pandas as pd
import subprocess
import json
import time
import pprint
from sqlalchemy import create_engine
import logging
from pathlib import Path

logger = logging.getLogger('ROBOT:analyst:testing')

def main(receive_list):

	current_dir = Path(os.environ['WAY_ZERO'])

	engine = create_engine(os.environ['WAY_TO_DB_ROBOT'])

	list_symbols = receive_list['list_symbols']
	list_numbers_multi = receive_list['list_numbers']
	mode_history = receive_list['mode_history']
	analisator = receive_list['analisator']
	use_mode = receive_list['use_mode']
	n_threads_max = int(use_mode[1])
	fees = receive_list['fees']
	spred = receive_list['spred']
	test_mode = receive_list['test_mode']

	work_table = []
	for symbol in list_symbols:
		list_numbers = list_numbers_multi[symbol]
		for numbers in list_numbers:
			work_table.append([numbers, symbol])

	plot_graph     = []
	plot_graph_names = []
	list_star_algo = []
	signals_list   = []
	names_algo     = []

	best_models = []
	count_pars = 0
	while True:

		if ( n_threads_max <= ( len(work_table) - count_pars ) ):
			n_threads = n_threads_max

		elif ( n_threads_max > ( len(work_table) - count_pars ) > 0 ):
			n_threads = len(work_table) - count_pars

		else:
			break

		subprocess_list = []
		for i in range( n_threads ):
			name_algo = work_table[count_pars][0]
			symbol = work_table[count_pars][1]

			count_pars += 1

			name = 'algo_' + name_algo + '_' + symbol
			names_algo.append( name )

			number_tread = i

			send_list = {
				'list_symbols' : list_symbols,
				'symbol' : symbol,
				'mode_history' : mode_history,
				'name' : name,
				'name_algo' : name_algo,
				'number_tread' : number_tread,
				'fees': fees,
				'spred' : spred,
				'analisator' : analisator,
				'use_mode' : use_mode,
				'test_mode': test_mode,
			}

			file_name = str(current_dir/'temp_files'/'send_data.json')

			with open(file_name, 'w') as file:
				json.dump(send_list, file)

			script_path = str(current_dir/'2_ROBOT'/'folder_analyst'/'sub_analyst.py')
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

			file_name = str(current_dir/'temp_files'/f'send_data_{i}.json')

			with open(file_name, 'r') as file:
				receive_list = json.load(file)

			name_algo = receive_list['name_algo']
			symbol = receive_list['symbol']
			signal_long = receive_list['signal_long']
			stop_loss = receive_list['stop_loss']
			take_profit = receive_list['take_profit']

			symbol = symbol.split('_')[0]

			signals_list.append(
				[
					symbol,
					signal_long,
					stop_loss,
					take_profit
				]
			)

	df_signals = pd.DataFrame(signals_list, columns=['symbol', 'signal_long', 'stop_loss', 'take_profit'])
	df_signals.to_sql('signals', engine, if_exists='replace', index=True)
