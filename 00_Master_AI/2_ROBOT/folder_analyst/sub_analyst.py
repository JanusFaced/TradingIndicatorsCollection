import numpy as np
import pandas as pd
import os
import sys
import gc
import algo_switcher
import json
import time
import logging
import make_logger
from pathlib import Path

make_logger.make()
logger = logging.getLogger('robot:analyst:sub_analyst')

def work(receive_list):

	list_symbols = receive_list['list_symbols']
	symbol = receive_list['symbol']
	mode_history = receive_list['mode_history']
	name = receive_list['name']
	name_algo = receive_list['name_algo']
	number_tread = receive_list['number_tread']
	analisator = receive_list['analisator']
	use_mode = receive_list['use_mode']
	fees = receive_list['fees']
	spred = receive_list['spred']
	test_mode = receive_list['test_mode']

	data_frame = algo_switcher.algorithm_trading(receive_list, name_algo)

	signal_long = data_frame['long_signal'].iloc[-2]

	if ( str( signal_long ) == 'nan' ):
		logger.error('signal == nan')
		signal_long = 'nan'
		logger.info(len(data_frame))
	else:
		signal_long = int(signal_long)
		logger.info(len(data_frame))

	send_list = {
		'name_algo' : name_algo,
		'symbol' : symbol,
		'signal_long' : signal_long,
		'stop_loss' : 'nan',
		'take_profit' : 'nan',
	}

	return send_list

def main():
	current_dir = Path(os.environ['WAY_ZERO'])

	file_name = str(current_dir/'temp_files'/'send_data.json')

	with open(file_name, 'r') as file:
		receive_list = json.load(file)

	return_msg_list = {'number_tread' : 'reseived'}

	while True:
		try:
			with open(file_name, 'w') as file:
				json.dump(return_msg_list, file)
			break
		except:
			logger.error('Error send json!')
			pass

	number_tread = receive_list['number_tread']

	logger.info('Start thread № ' + str(number_tread) + '!')

	output_list = work(receive_list)

	file_name = str(current_dir/'temp_files'/f'send_data_{number_tread}.json')

	with open(file_name, 'w') as file:
		json.dump(output_list, file)

	logger.info('End thread № ' + str(number_tread) + '!')

main()
