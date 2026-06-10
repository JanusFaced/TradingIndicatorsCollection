import interface_analyst
import pandas as pd
import numpy as np
import cryptocompare
import make_logger
import logging

make_logger.make()
logger = logging.getLogger('DATA_ANALYST:main_analyst')

def sorted_cap(input_list_of_symbols):
	input_list_of_symbols = [f_symbol.split('_')[0] for f_symbol in input_list_of_symbols]
	capitals = cryptocompare.get_price(input_list_of_symbols, currency='USD', full=True)

	proto_table = []
	for crypto, data in capitals['RAW'].items():
		try:
			symbol = crypto
			capital = data['USD']['MKTCAP']
			proto_table.append([symbol, capital])
		except Exception as error_body:
			logger.error(error_body)

	table = sorted(proto_table, key=lambda x: x[1], reverse=True)
	df = pd.DataFrame(table, columns=['symbol', 'capital'])
	array_symbols = np.array(df['symbol'])
	output_list_of_symbols = list(array_symbols)
	output_list_of_symbols = [n_symbol + '_USDT' for n_symbol in output_list_of_symbols]

	return output_list_of_symbols

list_exchange = {
	"BINANCE": [
		"ADA_USDT",
		"AVAX_USDT",
		"BCH_USDT",
		"BNB_USDT",
		"BTC_USDT",
		"DOGE_USDT",
		"DOT_USDT",
		"ETH_USDT",
		"LINK_USDT",
		"LTC_USDT",
		"OP_USDT",
		"SHIB_USDT",
		"SOL_USDT",
		"TRX_USDT",
		"UNI_USDT",
		"XLM_USDT",
		"XRP_USDT"
	],
}

list_exchange = {name_exchange: sorted_cap(list_symbols) for name_exchange, list_symbols in list_exchange.items()}

list_numbers = [
	'STATIC_LR',
]

use_mode = 'TESTING 1'
time_frame = '1d-12h-6h'#-4h-2h-1h-30m-15m'
start_deposit = 100
shift_signal = 1
fees = 0.001
spred = '0.0001-1000.00'
test_mode = 'nodb' #debug/nodb
backtest_mode = 'YY' #YY/NY

send_list = {
	'list_exchange': list_exchange,
	'list_numbers': list_numbers,
	'use_mode': use_mode,
	'time_frame': time_frame,
	'start_deposit': start_deposit,
	'shift_signal': shift_signal,
	'test_mode': test_mode,
	'backtest_mode': backtest_mode,
	'fees': fees,
	'spred': spred
}

interface_analyst.start(send_list)
