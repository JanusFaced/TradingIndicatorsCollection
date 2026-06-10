import pandas as pd
import numpy as np
import time
from sqlalchemy import create_engine
import os
import sys
import ccxt
from datetime import datetime, timedelta, timezone
import threading
import cryptocompare
import logging
import make_logger

make_logger.make()
logger = logging.getLogger('ROBOT:dms')

def get_tickers(exchange, exchange_name, key, engine):
	logger.info('Start thread for ' + key + '_' + exchange_name + ' !')

	base_timeframe = '15m'
	base_timeframe_pandas = '15min'
	now_datetime = datetime.utcnow()
	delta_datetime = timedelta(minutes=15)
	lenth_past_data = 30000

	initial_datetime = now_datetime - lenth_past_data*delta_datetime

	logger.info(key + '_' + exchange_name + ' -> Start datetime: ' + str(initial_datetime))

	list_of_data_frames = []
	while True:
		iso_string = initial_datetime.strftime('%Y-%m-%dT%H:%M:%SZ')
		since = exchange.parse8601(iso_string)
		limit = 1000
		symbol = key + '/USDT'

		good_get = False
		while (good_get == False):
			try:
				ohlcv = exchange.fetch_ohlcv(symbol, base_timeframe, since, limit)
				good_get = True

			except:
				logger.error('Error get ohlcv! Try again...')
				time.sleep(1)

		data_frame = pd.DataFrame(ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
		data_frame['datetime'] = data_frame['timestamp'].apply(lambda x: datetime.utcfromtimestamp(x / 1000))
		data_frame = data_frame[['datetime', 'open', 'high', 'low', 'close', 'volume']]

		initial_datetime = data_frame['datetime'][len(data_frame)-1]
		list_of_data_frames.append(data_frame)

		next_datetime = initial_datetime + delta_datetime

		if ( initial_datetime <= now_datetime < next_datetime ):
			work_status = True

		elif (initial_datetime > now_datetime):
			work_status = True

		else:
			work_status = False

		if work_status:
			logger.info(f'From table   : {initial_datetime}')
			logger.info(f'From start   : {now_datetime}')
			logger.info(f'Next datetime: {next_datetime}')
			break

	concat_df = pd.concat(list_of_data_frames, ignore_index=True)
	concat_df['datetime'] = pd.to_datetime(concat_df['datetime'])
	concat_df.set_index('datetime', inplace=True)
	concat_df = concat_df[~concat_df.index.duplicated(keep='first')]
	full_index = pd.date_range(start=concat_df.index.min(), end=concat_df.index.max(), freq=base_timeframe_pandas)
	final_data_frame = concat_df.reindex(full_index).ffill()

	logger.info('Make final_data_frame for (' + key + '_' + exchange_name + ')')

	timeframes      = ['15min', '30min', '1h', '2h', '4h', '6h', '12h', '1d']
	real_timeframes = ['15m'  , '30m'  , '1h', '2h', '4h', '6h', '12h', '1d']

	for index in range(len(timeframes)):
		timeframe = timeframes[index]
		real_timeframe = real_timeframes[index]

		if (timeframe != '15min' ):
			resampled_df = final_data_frame.resample(timeframe).agg({
				'open': 'first',
				'high': 'max',
				'low': 'min',
				'close': 'last',
				'volume': 'sum'
			})

		else:
			resampled_df = final_data_frame.copy()

		resampled_df = resampled_df.reset_index().rename(columns={'index': 'datetime'})
		resampled_df = resampled_df.iloc[-300:].reset_index(drop=True)
		resampled_df.set_index('datetime', inplace=True)

		data_base_name = key + '_' + exchange_name + '_' + real_timeframe

		successful_save = False
		while (successful_save == False):
			try:
				resampled_df.to_sql(data_base_name, engine, if_exists='replace', index=True)
				successful_save = True
				logger.info(data_base_name + ' save to database!')

			except:
				logger.warning('Error save to database for ' + data_base_name + ' !!! Try again...')
				time.sleep(1)

	logger.info(key + '_' + exchange_name + ' - pucked!')

def sorted_cap(input_list_of_symbols):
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
	return output_list_of_symbols

def main():

	start_dataminer_datetime = str(datetime.now())
	logger.info('Start dataminer! ' + start_dataminer_datetime)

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

	values_thread = 1

	engine = create_engine(os.environ['WAY_TO_DB_ROBOT'])

	for exchange_name, list_symbols in list_exchange.items():

		if (exchange_name == 'BINANCE'):
			exchange = ccxt.binance()

		elif (exchange_name == 'BYBIT'):
			exchange = ccxt.bybit()

		elif (exchange_name == 'KUCOIN'):
			exchange = ccxt.kucoin()

		elif (exchange_name == 'HTX'):
			exchange = ccxt.htx()

		Thread = []
		counter_values_thread = 0
		for key in list_symbols:
			if (counter_values_thread < values_thread):
				Thread.append(
					threading.Thread(
										target = get_tickers,
										args = (
													exchange,
													exchange_name,
													key,
													engine,
												)
									)
							)
				counter_values_thread += 1

			if (counter_values_thread == values_thread):
				for pro in range( len(Thread) ): Thread[pro].start()
				for pro in range( len(Thread) ): Thread[pro].join()
				Thread = []
				counter_values_thread = 0

		if (len(Thread) > 0):
			for pro in range( len(Thread) ): Thread[pro].start()
			for pro in range( len(Thread) ): Thread[pro].join()
			Thread = []
			counter_values_thread = 0

	end_dataminer_datetime = str(datetime.now())
	logger.info('End dataminer! ' + end_dataminer_datetime)
	logger.info('START: ' + start_dataminer_datetime)
	logger.info('END: ' + end_dataminer_datetime)

try:
	main()

except Exception as error_body:
	logger.critical('Critical error!!!', exc_info=True)
	sys.exit(1)
