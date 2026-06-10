import numpy as np
import pandas as pd
import os
import sys
import gc
import simulator_trading
import graph_analisator
import algo_switcher
import json
import make_plot
import time
import make_logger
import logging
from pathlib import Path

make_logger.make()
logger = logging.getLogger('DATA_ANALYST:SUB_ANALYST')

def work(receive_list):

	list_symbols = receive_list['list_symbols']
	symbol = receive_list['symbol']
	mode_history = receive_list['mode_history']
	name = receive_list['name']
	name_algo = receive_list['name_algo']
	number_tread = receive_list['number_tread']
	analisator = receive_list['analisator']
	use_mode = receive_list['use_mode']
	start_deposit = receive_list['start_deposit']
	shift_signal = receive_list['shift_signal']
	fees = receive_list['fees']
	spred = receive_list['spred']
	test_mode = receive_list['test_mode']

	data_frame = algo_switcher.algorithm_trading(receive_list, name_algo)
	report = simulator_trading.simulator_trading(data_frame, receive_list)

	winrate = report['win_loss']
	balance_body = report['balance_body']
	balance_cold = report['balance_cold']
	trads = report['trads']
	freq_trads = report['freq_trads']
	max_len_trad = report['max_len_trad']
	average_len_trad = report['average_len_trad']
	min_len_trad = report['min_len_trad']
	average_profit_size = report['average_profit_size']
	max_profit_size = report['max_profit_size']
	average_loss_size = report['average_loss_size']
	max_loss_size = report['max_loss_size']
	amount_stop_loss = report['amount_stop_loss']
	amount_take_profit = report['amount_take_profit']
	amount_loss_signal = report['amount_loss_signal']
	amount_profit_signal = report['amount_profit_signal']

	lenth_year = int(analisator.split(' ')[-1])

	report_graph_analisator = graph_analisator.analisator(balance_body, balance_cold, trads, analisator, start_deposit)

	max_time_reborn = report_graph_analisator['max_time_reborn']
	geom_mean_profit = report_graph_analisator['geom_mean_profit']
	max_drawdawn = report_graph_analisator['max_drawdawn']
	sharp_classic = report_graph_analisator['sharp_classic']
	stable_index = report_graph_analisator['stable_index']
	calmar = report_graph_analisator['calmar']

	logger.info('\n' +
		'	> Name algorithm          : ' + str( name                ) + '\n' +
		'	> Max time drawdawn       : ' + str( max_time_reborn     ) + '\n' +
		'	> Year profit             : ' + str( geom_mean_profit    ) + ' %' + '\n' +
		'	> Max drawdawn            : ' + str( max_drawdawn        ) + ' %' + '\n' +
		'	> Sharp                   : ' + str( sharp_classic       ) + '\n' +
		'	> Winrate                 : ' + str( winrate             ) + ' %' + '\n' +
		'	> Trads                   : ' + str( trads               ) + '\n' +
		'	> Stable index            : ' + str( stable_index        ) + '\n' +
		'	> Calmar                  : ' + str( calmar              ) + '\n' +
		'	> Frequency trads         : ' + str(freq_trads           ) + '\n' +
		'	> Max lenth trad          : ' + str(max_len_trad         ) + '\n' +
		'	> Average lenth trad      : ' + str(average_len_trad     ) + '\n' +
		'	> Min lenth trad          : ' + str(min_len_trad         ) + '\n' +
		'	> PROFIT (average)        : ' + str(average_profit_size  ) + ' %' + '\n' +
		'	> PROFIT (max)            : ' + str(max_profit_size      ) + ' %' + '\n' +
		'	> LOSS (average)          : ' + str(average_loss_size    ) + ' %' + '\n' +
		'	> LOSS (max)              : ' + str(max_loss_size        ) + ' %' + '\n' +
		'	> Number of stop-loss     : ' + str(amount_stop_loss     ) + '\n' +
		'	> Number of take-profit   : ' + str(amount_take_profit   ) + '\n' +
		'	> Number of loss-signal   : ' + str(amount_loss_signal   ) + '\n' +
		'	> Number of profit-signal : ' + str(amount_profit_signal ) + '\n'
	)

	picture_name = name_algo + '_' + symbol

	try:
		make_plot.make_plot(
			[
				[np.array(balance_body) + np.array(balance_cold)]
			],
			'gray',
			[
				['black']
			],
			'save',
			None,
			[ 600, 250, 7, 5 ],
			picture_name
		)
	except Exception as error_body:
		logger.info(f'Error save picture! Error: {error_body}')

	signal_long = data_frame['long_signal'].iloc[len(data_frame)-2]
	
	if ( str( signal_long ) == 'nan' ):
		signal_long = 'nan'
	else:
		signal_long = int(signal_long)

	send_list = {
		'name_algo' : name_algo,
		'symbol' : symbol,
		'geom_mean_profit' : geom_mean_profit,
		'max_drawdawn' : max_drawdawn,
		'sharp_classic' : sharp_classic,
		'winrate' : winrate,
		'trads' : trads,
		'stable_index' : stable_index,
		'calmar' : calmar,
		'max_time_reborn' : max_time_reborn,
		'signal_long' : signal_long,
		'stop_loss' : 'nan',
		'take_profit' : 'nan',
		'balance_body': balance_body,
		'balance_cold': balance_cold,
		'picture_name' : picture_name,
	}

	return send_list

def main():

	file_name = str(Path(os.environ['WAY_ZERO'])/'temp_files'/'send_data.json')

	with open(file_name, 'r') as file:
		receive_list = json.load(file)

	return_msg_list = {'number_tread' : 'reseived'}

	while True:
		try:
			with open(file_name, 'w') as file:
				json.dump(return_msg_list, file)
			break
		except:
			logger.info('Error send json!')
			pass

	number_tread = receive_list['number_tread']

	logger.info('Start thread № ' + str(number_tread) + '!')

	output_list = work(receive_list)

	file_name = str(Path(os.environ['WAY_ZERO'])/'temp_files'/f'send_data_{number_tread}.json')

	with open(file_name, 'w') as file:
		json.dump(output_list, file)

	logger.info('End thread № ' + str(number_tread) + '!')

main()