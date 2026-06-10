import pandas as pd
import time
import json
import os
import sys
import ccxt
import logging

logger = logging.getLogger('ROBOT:trader:api_connector')

def main(in_put_cell):
	def balance(exchange, symbol):
		balance = exchange.fetch_balance({'type': 'spot'})
		data_market = exchange.fetch_ticker(symbol + '/USDT')
		price = data_market['close']

		try:
			active = balance['free'][symbol]

			logger.info(f' < < active: {active}')
			logger.info(f' < < price: {price}')

			if not(type(active) in [type(1), type(1.1)]):
				active = 0

			logger.info(f' > > active: {active}')
			logger.info(f' > > price: {price}')

		except Exception as error_body:
			active = 0
			logger.error(f'Not fined symbols on balance! Error: {error_body}')

		send_list = {
			'active': active,
			'price': price
		}

		return send_list

	def buy(exchange, symbol):
		reseived_list = balance(exchange, symbol)
		active = reseived_list['active']
		price = reseived_list['price']
		amount = global_list['deposite']/price
		success = False
		count_try = 0
		max_count_try = 7

		logger.info('Start buy_loop!')
		while ( success == False ):
			try:
				order_id = exchange.create_order(symbol + '/USDT', 'market', 'buy', amount, price)
				order_id = order_id['id']
				global_list['deposite'] = amount*price
				global_list['position'] = str(order_id) + ' ' + str(price)
				success = True
				logger.info(' > Купили актива успешно!')

			except Exception as error_body:
				if ('Insufficient balance' in str(error_body)):
					amount = amount*(0.99)
					logger.error(f'Insufficient balance... : buy : amount = {amount}')

					if ((amount*price)/global_list['deposite'] < 0.05):
						global_list['balance_error'] = True
						break

				else:
					logger.error(error_body)
					count_try += 1
					if (count_try >= max_count_try):
						break

		if (success == False):
			logger.warning(' > Не получилось купить актив!')
			global_list['position'] = None

		return success

	def sell(exchange, symbol):
		reseived_list = balance(exchange, symbol)
		active = reseived_list['active']
		price = reseived_list['price']
		amount = active
		success = False
		count_try = 0
		max_count_try = 7

		logger.info('Start sell_loop!')
		while ( success == False ):
			try:
				order_id = exchange.create_order(symbol + '/USDT', 'market', 'sell', amount, price)
				order_id = order_id['id']
				global_list['change_deposite'] = (amount*price - global_list['deposite'])
				global_list['deposite'] = amount*price
				global_list['position'] = None
				success = True
				logger.info(' > Продали актива успешно!')

			except Exception as error_body:
				if ('Insufficient balance' in str(error_body)):
					amount = amount*(0.99)
					logger.error(f'Insufficient balance : sell : amount = {amount}')

					if ( (amount*price)/(active*price) < 0.05):
						global_list['balance_error'] = True
						break

				else:
					logger.error(error_body)
					count_try += 1
					if (count_try >= max_count_try):
						break

		if (success == False):
			logger.warning(' > Не получилось продать актив!')

		return success

	def open_position():
		if ( global_list['position_status'] == False ):
			logger.info(' > Открыть ордер на покупку!')
			buy_status = buy(exchange, symbol)
			logger.info(' > Открыли позицию успешно!')
		elif ( global_list['position_status'] == True ):
			logger.info(' > Мы уже в позиции!')
			buy_status = True

		if buy_status == False:
			logger.warning(' > Не получилось открыть позицию!')

		return buy_status

	def close_position():
		if ( global_list['position_status'] == True ):
			logger.info(' > Открыть ордер на продажу!')
			sell_status = sell(exchange, symbol)
			logger.info(' > Закрыли позицию успешно!')
		elif ( global_list['position_status'] == False ):
			logger.warning(' > Мы не в позиции!')
			sell_status = True

		if sell_status == False:
			logger.warning(' > Не получилось закрыть позицию!')

		return sell_status

	def check_status_of_active(exchange, symbol):
		success = False
		count_try = 0
		max_count_try = 7

		while ( success == False ):
			try:
				data_market = exchange.fetch_ticker(symbol + '/USDT')
				price = data_market['close']
				success = True

			except Exception as error_msg:
				error_msg_correct = str(error_msg).split(' ')
				error_msg_correct.pop(0)
				error_msg_correct = ' '.join(error_msg_correct)
				try:
					error_msg_correct = json.loads(error_msg_correct)
					return_msg = error_msg_correct['retMsg']
					logger.error(return_msg)
				except:
					logger.error(error_msg_correct)
				count_try += 1
				if (count_try >= max_count_try):
					break

		return success

	def check_status_of_orders():
		try:
			exchange = global_list['exchange']
			symbol = global_list['symbol']
			deposite = global_list['deposite']

			reseived_list = balance(exchange, symbol)

			active = reseived_list['active']
			price = reseived_list['price']

			logger.info(f' > check_status_of_orders < Position: {active*price}')
			logger.info(f' > check_status_of_orders < Deposite: {deposite}')

			if (active*price > deposite/2):
				position_status = True

			else:
				position_status = False

			logger.warning(' > check_status_of_orders < ' + str(position_status))

		except Exception as error_body:
			logger.critical('Critical error of check_status_of_orders!', exc_info=True)
			position_status = None

		send_list = {
			'position_status': position_status,
		}

		return send_list

	number_api = in_put_cell['number_tread']
	username = in_put_cell['work_list']['username']
	name_exchange = in_put_cell['work_list']['exchange']
	api_key_1 = in_put_cell['work_list']['api_key_1']
	api_key_2 = in_put_cell['work_list']['api_key_2']
	api_key_3 = in_put_cell['work_list']['api_key_3']
	symbol = in_put_cell['work_list']['symbol']
	signal = in_put_cell['work_list']['signal_long']
	stop_loss = in_put_cell['work_list']['stop_loss']
	take_profit = in_put_cell['work_list']['take_profit']
	position = in_put_cell['work_list']['position']
	deposite = in_put_cell['work_list']['deposite']
	id_stop = in_put_cell['work_list']['id_stop']
	id_take = in_put_cell['work_list']['id_take']
	stop_loss_old = in_put_cell['work_list']['stop_loss_old']
	take_profit_old = in_put_cell['work_list']['take_profit_old']
	portfolio_assembly_mode = in_put_cell['work_list']['portfolio_assembly_mode']

	if (name_exchange == 'BYBIT'):
		exchange = ccxt.bybit({
			'apiKey': api_key_1,
			'secret': api_key_2,
			'options': {
				'recvWindow': 30000,
				'adjustForTimeDifference': True,
			}
		})

	logger.info( ' > Start ' + username + ' ' + symbol)

	if signal != 'nan':
		status = check_status_of_active(exchange, symbol)
	else:
		status = False

	global_list = {
		'exchange': exchange,
		'symbol': symbol,
		'signal': signal,
		'stop_loss': stop_loss,
		'take_profit': take_profit,
		'position': position,
		'deposite': deposite,
		'id_stop': id_stop,
		'id_take': id_take,
		'stop_loss_old': stop_loss_old,
		'take_profit_old': take_profit_old,
		'portfolio_assembly_mode': portfolio_assembly_mode,
		'balance_error': False,
		'change_deposite': None,
	}

	if status:
		reseived_list = check_status_of_orders()

		global_list = {**global_list, **reseived_list}

		if ( signal == -1 ):
			logger.info(' > Команда КУПИТЬ!')
			try:
				report = open_position()
			except Exception as error_body:
				logger.critical(error_body)
				report = False

		elif ( signal ==  1 ):
			logger.info(' > Команда ПРОДАТЬ!')
			try:
				report = close_position()
			except Exception as error_body:
				logger.critical(error_body)
				report = False

		else:
			logger.info(' > Задач нет!')
			report = True

		logger.info( ' > ' + username + ': API №' + str( number_api ) + ' ( Отчёт о торговле: ' + str(report) + ' )' )

		if (
				(global_list['portfolio_assembly_mode'] == 1)
				and
				(report == True)
			):
			global_list['portfolio_assembly_mode'] = 2

		if (
				(global_list['portfolio_assembly_mode'] == 0)
				and
				(global_list['balance_error'] == True)
			):
			global_list['portfolio_assembly_mode'] = 1

	else:
		if signal == 'nan':
			logger.info('Сигналы для торговли не были получены для этого актива. Возможно биржа ограничила к нему доступ!')
		else:
			logger.warning(' > API №' + str( number_api ) + ' ( Актив не был найден на бирже! )')

	out_put_cell = {
		'number_api': number_api,
		'username': username,
		'name_exchange': name_exchange,
		'api_key_1': api_key_1,
		'api_key_2': api_key_2,
		'api_key_3': api_key_3,
		'symbol': symbol,
		'signal': signal,
		'stop_loss': stop_loss,
		'take_profit': take_profit,
		'position': global_list['position'],
		'deposite': global_list['deposite'],
		'id_stop': global_list['id_stop'],
		'id_take': global_list['id_take'],
		'stop_loss_old': global_list['stop_loss_old'],
		'take_profit_old': global_list['take_profit_old'],
		'portfolio_assembly_mode': global_list['portfolio_assembly_mode'],
		'change_deposite': global_list['change_deposite'],
	}

	return out_put_cell
