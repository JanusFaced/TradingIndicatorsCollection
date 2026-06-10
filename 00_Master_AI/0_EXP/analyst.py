import os
import sys
import gc
import make_plot
import simulator_trading
import graph_analisator
import numpy as np
import pandas as pd
import subprocess
import json
import time
import logging
from pathlib import Path

logger = logging.getLogger('DATA_ANALYST:analyst')

def main(receive_list):

	list_symbols = receive_list['list_symbols']
	list_numbers_multi = receive_list['list_numbers']
	mode_history = receive_list['mode_history']
	analisator = receive_list['analisator']
	use_mode = receive_list['use_mode']
	n_threads_max = int(use_mode[1])
	start_deposit = receive_list['start_deposit']
	shift_signal = receive_list['shift_signal']
	fees = receive_list['fees']
	spred = receive_list['spred']
	test_mode = receive_list['test_mode']

	work_table = []
	for symbol in list_symbols:
		list_numbers = list_numbers_multi[symbol]
		for numbers in list_numbers:
			work_table.append([numbers, symbol])

	plot_graph_body = []
	plot_graph_cold = []
	plot_graph_names = []
	list_star_algo = []
	signals_list = []
	names_algo = []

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
				'start_deposit': start_deposit,
				'shift_signal': shift_signal,
				'fees': fees,
				'spred' : spred,
				'analisator' : analisator,
				'use_mode' : use_mode,
				'test_mode': test_mode,
			}

			file_name = str(Path(os.environ['WAY_ZERO'])/'temp_files'/'send_data.json')

			with open(file_name, 'w') as file:
				json.dump(send_list, file)

			script_path = str(Path(os.environ['WAY_ZERO'])/'0_EXP'/'sub_analyst.py')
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
					logger.info('Error get json!')
					pass

		for i in range( len(subprocess_list) ):
			subprocess_list[i].wait()

			file_name = str(Path(os.environ['WAY_ZERO'])/'temp_files'/f'send_data_{i}.json')

			with open(file_name, 'r') as file:
				receive_list = json.load(file)

			name_algo = receive_list['name_algo']
			symbol = receive_list['symbol']
			geom_mean_profit = receive_list['geom_mean_profit']
			max_drawdawn = receive_list['max_drawdawn']
			sharp_classic = receive_list['sharp_classic']
			winrate = receive_list['winrate']
			trads = receive_list['trads']
			stable_index = receive_list['stable_index']
			calmar = receive_list['calmar']
			max_time_reborn = receive_list['max_time_reborn']
			signal_long = receive_list['signal_long']
			stop_loss = receive_list['stop_loss']
			take_profit = receive_list['take_profit']
			balance_body = receive_list['balance_body']
			balance_cold = receive_list['balance_cold']
			picture_name = receive_list['picture_name']
			
			list_star_algo.append(
				[
					name_algo,
					symbol,
					geom_mean_profit,
					max_drawdawn,
					sharp_classic,
					winrate,
					trads,
					stable_index,
					calmar,
					max_time_reborn
				]
			)

			signals_list.append(
				[
					name_algo,
					symbol,
					signal_long,
					stop_loss,
					take_profit
				]
			)

			plot_graph_body.append( balance_body )
			plot_graph_cold.append( balance_cold )
			plot_graph_names.append( picture_name )

	send_list = {
		'list_star_algo': list_star_algo,
		'plot_graph_body': plot_graph_body,
		'plot_graph_cold': plot_graph_cold,
		'plot_graph_names': plot_graph_names,
		'names_algo': names_algo,
		'signals_list': signals_list,
		'analisator': analisator
	}

	return send_list