import analyst
import squad_analyst
import testing
import logging

logger = logging.getLogger('DATA_ANALYST:interface_analyst')

def start(receive_list):
	list_exchange = receive_list['list_exchange']
	list_numbers = receive_list['list_numbers']
	use_mode = receive_list['use_mode']
	time_frame = receive_list['time_frame']
	start_deposit = receive_list['start_deposit']
	shift_signal = receive_list['shift_signal']
	test_mode = receive_list['test_mode']
	backtest_mode = receive_list['backtest_mode']
	fees = receive_list['fees']
	spred = receive_list['spred']

	list_symbols = []
	for key, value in list_exchange.items():
		for name_symbol in value:
			list_symbols.append(name_symbol + '_' + key)

	list_numbers = {name_symbol: list_numbers for name_symbol in list_symbols}

	use_mode = use_mode.split(' ')
	list_time_frame = time_frame.split('-')

	json_analisator = {
		'1d': '30 30 365',
		'12h': '60 60 730',
		'6h': '120 120 1460',
		'4h': '100 100 2190',
		'2h': '200 200 4380',
		'1h': '200 200 8760',
		'30m': '500 500 17520',
		'15m': '1000 1000 35040',
		'8m': '1875 1875 65700',
		'4m': '3750 3750 131400',
		'2m': '7500 7500 262800',
		'1m': '15000 15000 525600',
	}

	analisator = test_mode + ' ' + json_analisator[list_time_frame[-1]]
	mode_history = 'long-' + time_frame
	mode_history = mode_history.split('-')

	send_list = {
		'list_symbols_for_data_spliter': list_symbols,
		'list_symbols': list_symbols,
		'list_numbers': list_numbers,
		'start_deposit': start_deposit,
		'shift_signal': shift_signal,
		'fees': float(fees),
		'spred': [float(spred.split('-')[0]), float(spred.split('-')[1])],
		'test_mode': test_mode,
		'use_mode': use_mode,
		'mode_history': mode_history,
		'analisator': analisator,
		'backtest_mode': backtest_mode,
	}

	testing.main(send_list)