import interface_analyst
import pandas as pd
import numpy as np
import cryptocompare
import logging
import make_logger

make_logger.make()
logger = logging.getLogger('robot:analyst:main_analyst')

def sorted_cap(input_list_of_symbols):
	capitals = cryptocompare.get_price(input_list_of_symbols, currency='USD', full=True)

	proto_table = []
	for crypto, data in capitals['RAW'].items():
		try:
			symbol = crypto
			capital = data['USD']['MKTCAP']
			proto_table.append([symbol, capital])
		except Exception as error_body:
			logger.info(error_body)

	table = sorted(proto_table, key=lambda x: x[1], reverse=True)
	df = pd.DataFrame(table, columns=['symbol', 'capital'])
	array_symbols = np.array(df['symbol'])
	output_list_of_symbols = list(array_symbols)

	return output_list_of_symbols

def main():
	list_exchange = {
		'BINANCE': [
			'ADA',
			'AVAX',
			'BCH',
			'BNB',
			'BTC',
			'DOGE',
			'DOT',
			'ETH',
			'LINK',
			'LTC',
			'OP',
			'SHIB',
			'SOL',
			'TRX',
			'UNI',
			'XLM',
			'XRP',
		],
	}

	list_exchange['BINANCE'] = sorted_cap(list_exchange['BINANCE'])

	list_numbers = [
		'STATIC_LR',
	]

	use_mode = 'TESTING 1'
	time_frame = '1d-12h-6h-4h-2h-1h-30m-15m'
	fees = '0.001'
	spred = '0.0001-1000.00'
	test_mode = 'cumulative' #cumulative/reinvestment

	send_list = {
		'list_exchange': list_exchange,
		'list_numbers': list_numbers,
		'use_mode': use_mode,
		'time_frame': time_frame,
		'fees': fees,
		'spred': spred,
		'test_mode': test_mode,
	}

	interface_analyst.start(send_list)

try:
	main()

except Exception as error_body:
	logger.critical('Critical error!!!', exc_info=True)
	sys.exit(1)
