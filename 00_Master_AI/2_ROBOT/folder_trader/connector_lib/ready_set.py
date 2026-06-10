import pandas as pd
import time
import json
import os
import sys
import ccxt
import logging

logger = logging.getLogger('ROBOT:trader:ready_set')

def get_full_balance(username_df):
	def get_balance(index):

		username = username_df['username'].iloc[index]
		exchange = username_df['exchange'].iloc[index]
		api_key_1 = username_df['api_key_1'].iloc[index]
		api_key_2 = username_df['api_key_2'].iloc[index]
		api_key_3 = username_df['api_key_3'].iloc[index]

		logger.info(f'Get balance for {username}')

		if (exchange == 'BYBIT'):
			exchange = ccxt.bybit({
				'apiKey': api_key_1,
				'secret': api_key_2,
				'options': {
					'recvWindow': 30000,
					'adjustForTimeDifference': True,
				}
			})

			logger.info('Connect to Exchange!')


		successful = False
		count_try = 0
		while (successful == False):

			logger.info('Try to get balances!')

			try:
				balance = exchange.fetch_balance({'type': 'spot'})
				successful = True
				logger.info('Get balances!')

			except Exception as error_msg:
				error_msg_correct = str(error_msg).split(' ')
				error_msg_correct.pop(0)
				error_msg_correct = ' '.join(error_msg_correct)
				error_msg_correct = json.loads(error_msg_correct)
				return_msg = error_msg_correct['retMsg']
				return_msg = return_msg.split('.')

				if (return_msg[0] == 'invalid request, please check your server timestamp or recv_window param'):
					logger.warning('API ByBit сейчас перегружен (время ответа от сервера превысило 30 секунд)!!! Попытка №' + str(count_try))
					count_try += 1
				else:
					logger.error(return_msg[0])
					count_try += 1

				if (count_try >= 7):
					logger.error('Отмена запроса! Лимит попыток истёк!')
					break

		if (successful == True):
			logger.info('Summator balances!')

			sum_balance = []
			for key, value in balance['total'].items():

				if (key != 'USDT'):
					data_market = exchange.fetch_ticker(key + '/USDT')
					price = data_market['close']

				else:
					price = 1

				sum_balance.append(price*value)

			sum_balance = sum(sum_balance)

		else:
			sum_balance = None

		return sum_balance

	send_list_full_balance = {username_df['username'].iloc[index]: get_balance(index) for index in range(len(username_df))}

	return send_list_full_balance

