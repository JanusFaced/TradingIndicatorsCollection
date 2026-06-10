import pandas as pd
import numpy as np
import os
import sys
import json
from connector_lib import connector
from connector_lib import ready_set
import save_report
from sqlalchemy import create_engine
import api_puck
import pm_puck
import journal_manager
import logging
import make_logger

make_logger.make()
logger = logging.getLogger('ROBOT:trader:main_trader')

def data_inspector(json_of_balance):
	vector_of_balances = [value for key, value in json_of_balance.items()]

	if (None in vector_of_balances):
		approval = False

	else:
		approval = True

	return approval

def make_work_table(row, data_from_pm, udf):
	def fun_2(input_data, row):

		portfolio_assembly_mode = input_data['portfolio_assembly_mode']

		if (str(row['signal_long'].iloc[0]) == 'nan'):
			temp_signal = 'nan'
		else:
			temp_signal = int(row['signal_long'].iloc[0])

		temp_stop_loss = float(row['stop_loss'].iloc[0])
		temp_take_profit = float(row['take_profit'].iloc[0])

		if ( portfolio_assembly_mode == 0):
			output_data = {
				'position': input_data['position'],
				'deposite': input_data['deposite'],
				'id_stop': input_data['id_stop'],
				'id_take': input_data['id_take'],
				'stop_loss_old': input_data['stop_loss_old'],
				'take_profit_old': input_data['take_profit_old'],
				'portfolio_assembly_mode': portfolio_assembly_mode,
				'signal_long': temp_signal,
				'stop_loss': temp_stop_loss,
				'take_profit': temp_take_profit,
			}

		elif ( portfolio_assembly_mode == 1 ):
			output_data = {
				'position': input_data['position'],
				'deposite': input_data['deposite'],
				'id_stop': input_data['id_stop'],
				'id_take': input_data['id_take'],
				'stop_loss_old': input_data['stop_loss_old'],
				'take_profit_old': input_data['take_profit_old'],
				'portfolio_assembly_mode': portfolio_assembly_mode,
				'signal_long': 1,
				'stop_loss': 'nan',
				'take_profit': 'nan',
			}

		return output_data

	def fun_1(input_data, row_udf):

		data = {symbol: fun_2(value, row[row['symbol']==symbol]) for symbol, value in input_data.items()}

		output_data = {
			'coins': data,
			'exchange': str(row_udf['exchange'].iloc[0]),
			'api_key_1': str(row_udf['api_key_1'].iloc[0]),
			'api_key_2': str(row_udf['api_key_2'].iloc[0]),
			'api_key_3': str(row_udf['api_key_3'].iloc[0]),
		}

		return output_data

	logger.info(f'\n{row}')

	work_table = {username: fun_1(value, udf[udf['username'] == username]) for username, value in data_from_pm.items()}

	return work_table

def main():
	logger.info('Start')
	reseived_list = api_puck.get_api()
	users_data_frame = reseived_list[ 'users_data_frame' ]
	engine = create_engine(os.environ['WAY_TO_DB_ROBOT'])
	data_frame_signals = pd.read_sql('signals', engine)

	logger.info('Get signals!')
	balance_table = ready_set.get_full_balance(users_data_frame)
	logger.info('Get balances!')
	approval = data_inspector(balance_table)
	logger.info('Balance is approvaled')

	if (approval == True):
		data_from_pm = pm_puck.get_data_from_pm(users_data_frame['username'], balance_table, data_frame_signals)
		logger.info('Data from position manager get!')
		work_table = make_work_table(data_frame_signals, data_from_pm, users_data_frame)
		logger.info('Work table get!')
		reseived_list = connector.main(work_table)
		logger.info('Connector is worked!')
		pm_puck.post_data_to_pm(reseived_list)
		logger.info('Write data to position manager!')
		journal_manager.main(reseived_list)
		logger.info('Write data to journal!')
		save_report.main(balance_table)
		logger.info('Save report!')

	else:
		logger.warning('ByBit is not work...')

try:
	main()

except Exception as error_body:
	logger.critical('Critical error!!!', exc_info=True)
	sys.exit(1)
