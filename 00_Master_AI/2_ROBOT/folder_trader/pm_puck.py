import pandas as pd
import numpy as np
import os
import sys
import save_report
from sqlalchemy import create_engine
from sqlalchemy import text
import logging

logger = logging.getLogger('ROBOT:trader:pm_puck')

def get_data_from_pm(username_df, balance_table, data_frame_signals):
	def get_p_m(username):
		def extractor(active):
			data = dfpm.loc[dfpm['active'] == active]

			position = str(data['position'].iloc[0]) if (data['position'].iloc[0] != None) else None
			deposite = float(data['deposite'].iloc[0]) if (data['deposite'].iloc[0] != None) else None
			id_stop = str(data['id_stop'].iloc[0]) if (data['id_stop'].iloc[0] != None) else None
			id_take = str(data['id_take'].iloc[0]) if (data['id_take'].iloc[0] != None) else None
			stop_loss_old = float(data['stop_loss_old'].iloc[0]) if (data['stop_loss_old'].iloc[0] != None) else None
			take_profit_old = float(data['take_profit_old'].iloc[0]) if (data['take_profit_old'].iloc[0] != None) else None
			portfolio_assembly_mode = int(data['portfolio_assembly_mode'].iloc[0])

			send_json_data = {
				'position': position,
				'deposite': deposite,
				'id_stop': id_stop,
				'id_take': id_take,
				'stop_loss_old': stop_loss_old,
				'take_profit_old': take_profit_old,
				'portfolio_assembly_mode': portfolio_assembly_mode,
			}

			return send_json_data

		def close_extractor(active):

			data = dfpm.loc[dfpm['active'] == active]

			position = str(data['position'].iloc[0]) if (data['position'].iloc[0] != None) else None
			deposite = float(data['deposite'].iloc[0]) if (data['deposite'].iloc[0] != None) else None
			id_stop = str(data['id_stop'].iloc[0]) if (data['id_stop'].iloc[0] != None) else None
			id_take = str(data['id_take'].iloc[0]) if (data['id_take'].iloc[0] != None) else None
			stop_loss_old = float(data['stop_loss_old'].iloc[0]) if (data['stop_loss_old'].iloc[0] != None) else None
			take_profit_old = float(data['take_profit_old'].iloc[0]) if (data['take_profit_old'].iloc[0] != None) else None
			portfolio_assembly_mode = 1

			send_json_data = {
				'position': position,
				'deposite': deposite,
				'id_stop': id_stop,
				'id_take': id_take,
				'stop_loss_old': stop_loss_old,
				'take_profit_old': take_profit_old,
				'portfolio_assembly_mode': portfolio_assembly_mode,
			}

			return send_json_data

		def new_extractor(active, base_min_balance):

			send_json_data = {
				'position': None,
				'deposite': base_min_balance,
				'id_stop': None,
				'id_take': None,
				'stop_loss_old': None,
				'take_profit_old': None,
				'portfolio_assembly_mode': 0,
			}

			return send_json_data

		web_balance = balance_table[username]

		if (web_balance > min_balance):
			table_name = 'position_manager_' + username
			data_get = False
			try:
				dfpm = pd.read_sql(table_name, engine)
				dfpm = dfpm.drop(columns=['index'])
				data_get = True

			except:
				data_get = False

			if data_get:
				vector_deposite = np.array(dfpm['deposite'])
				save_pm_balance = sum(vector_deposite)
				vector_active = np.array(dfpm['active'])
				data_for_user = {str(active): extractor(active) for active in vector_active}
				vector_portfolio_assembly_mode = [value_dfu['portfolio_assembly_mode'] for key_dfu, value_dfu in data_for_user.items()]
				sum_portfolio_assembly_mode = np.mean(vector_portfolio_assembly_mode)

				delta_balance = (web_balance - save_pm_balance)/save_pm_balance
				mean_pm_balance = np.mean(vector_deposite)
				delta_vector_deposite = (vector_deposite - mean_pm_balance)/mean_pm_balance
				max_delta_vector_deposite = np.max(delta_vector_deposite)
				min_delta_vector_deposite = np.min(delta_vector_deposite)

				if (
						( sum_portfolio_assembly_mode == 0 )
						and
						(
							(delta_balance < max_delta_l)
							or
							(delta_balance > max_delta_p)
							or
							(min_delta_vector_deposite < max_delta_l)
							or
							(max_delta_vector_deposite > max_delta_p)
							or
							(str(data_frame_env_var.loc[data_frame_env_var['env_var_name'] == 'order_to_reoptimization', 'var_value'].values[0]) == 'ON')
						)
					):
					data_for_user = {str(active): close_extractor(active) for active in vector_active}
					data_frame_env_var.loc[data_frame_env_var['env_var_name'] == 'order_to_reoptimization', 'var_value'] = 'OFF'
					logger.warning('Start process of reoptimization!')

				elif ( 0 < sum_portfolio_assembly_mode < 2):
					data_for_user = {str(active): close_extractor(active) for active in vector_active}

				elif (sum_portfolio_assembly_mode == 2):
					amount_symbols = int(web_balance/min_balance)

					if (amount_symbols > len(list_symbols)):
						base_min_balance = float(web_balance/amount_symbols)
					else:
						base_min_balance = float(min_balance)

					data_for_user = {list_symbols[i_symbol]: new_extractor(list_symbols[i_symbol], base_min_balance) for i_symbol in range(amount_symbols)}
					drop_table_query = text(f"DROP TABLE IF EXISTS {table_name}")
					with engine.connect() as connection:
						connection.execute(drop_table_query)

			else:
				amount_symbols = int(web_balance/min_balance)

				if (amount_symbols > len(list_symbols)):
					base_min_balance = web_balance/amount_symbols
				else:
					base_min_balance = min_balance

				data_for_user = {list_symbols[i_symbol]: new_extractor(list_symbols[i_symbol], base_min_balance) for i_symbol in range(amount_symbols)}
				drop_table_query = text(f"DROP TABLE IF EXISTS {table_name}")
				with engine.connect() as connection:
					connection.execute(drop_table_query)

		else:
			data_for_user = None

		return data_for_user

	list_symbols = list(np.array(data_frame_signals['symbol']))
	min_balance = 20
	max_delta_p = 1.00
	max_delta_l = -0.50
	list_usernames = list(np.array(username_df))

	data_frame_env_var = pd.read_sql('df_env_var', engine)
	work_table = {username: get_p_m(username) for username in list_usernames}
	data_frame_env_var.to_sql('df_env_var', engine, if_exists='replace', index=False)

	return work_table

def post_data_to_pm(list_of_receive_list):
	for i in range(len(list_of_receive_list)):
		try:
			number_api = list_of_receive_list[i]['number_api']
			username = list_of_receive_list[i]['username']
			name_exchange = list_of_receive_list[i]['name_exchange']
			api_key_1 = list_of_receive_list[i]['api_key_1']
			api_key_2 = list_of_receive_list[i]['api_key_2']
			api_key_3 = list_of_receive_list[i]['api_key_3']
			symbol = list_of_receive_list[i]['symbol']
			signal = list_of_receive_list[i]['signal']
			stop_loss = list_of_receive_list[i]['stop_loss']
			take_profit = list_of_receive_list[i]['take_profit']
			position = list_of_receive_list[i]['position']
			deposite = list_of_receive_list[i]['deposite']
			id_stop = list_of_receive_list[i]['id_stop']
			id_take = list_of_receive_list[i]['id_take']
			stop_loss_old = list_of_receive_list[i]['stop_loss_old']
			take_profit_old = list_of_receive_list[i]['take_profit_old']
			portfolio_assembly_mode = list_of_receive_list[i]['portfolio_assembly_mode']
			status_of_get_data = True

		except Exception as error_body:
			logger.critical(f'Dont get data from list_of_receive_list on index {i}! : error = {error_body}')
			status_of_get_data = False

		if status_of_get_data:
			data_get = False
			try:
				dfpm = pd.read_sql('position_manager_' + username, engine)
				dfpm = dfpm.drop(columns=['index'])
				data_get = True

			except:
				data_get = False

			if data_get:
				try:
					index = dfpm.loc[dfpm['active'] == symbol].index[0]
				except:
					index = None

				if (index != None):
					dfpm.at[index, 'position'] = position
					dfpm.at[index, 'deposite'] = deposite
					dfpm.at[index, 'id_stop'] = id_stop
					dfpm.at[index, 'id_take'] = id_take
					dfpm.at[index, 'stop_loss_old'] = stop_loss_old
					dfpm.at[index, 'take_profit_old'] = take_profit_old
					dfpm.at[index, 'portfolio_assembly_mode'] = portfolio_assembly_mode

				else:
					dfpm.loc[len(dfpm)] = [
						symbol,
						position,
						deposite,
						id_stop,
						id_take,
						stop_loss_old,
						take_profit_old,
						portfolio_assembly_mode
					]

			else:
				data = [[symbol, position, deposite, id_stop, id_take, stop_loss_old, take_profit_old, portfolio_assembly_mode]]

				dfpm = pd.DataFrame(
					data,
					columns=[
						'active',
						'position',
						'deposite',
						'id_stop',
						'id_take',
						'stop_loss_old',
						'take_profit_old',
						'portfolio_assembly_mode',
					]
				)

			dfpm.to_sql('position_manager_' + username, engine, if_exists='replace', index=True)

		else:
			logger.info(f'Skip status_of_get_data number {i}')

engine = create_engine(os.environ['WAY_TO_DB_ROBOT'])
