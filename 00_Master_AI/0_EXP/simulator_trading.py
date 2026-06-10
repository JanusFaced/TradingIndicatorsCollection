from pathlib import Path
import matplotlib.pyplot as plt
import pandas as pd
import numpy as np
import logging
import sys
import os
import ta
import backtrader as bt

logger = logging.getLogger('DATA_ANALYST:simulator_trading')

def simulator_trading(data_frame, parametrs):

	class MyPandasData(bt.feeds.PandasData):
		lines = ('signal',)
		params = (('signal', 'long_signal'),)

	class MyStrategy(bt.Strategy):
		def __init__(self):
			self.signal = self.datas[0].lines.signal
			self.past_deel = 0
			self.cash_balance_body = []
			self.cash_balance_cold = []

		def next(self):
			if (self.signal[0] == -1) and (self.past_deel != -1):
				self.buy()
				self.past_deel = -1
			
			elif (self.signal[0] == 1) and (self.past_deel != 1):
				self.close()
				self.past_deel = 1
			
			full_depo = self.broker.getvalue()

			if full_depo < max_lot:
				self.cash_balance_body.append(full_depo)
				self.cash_balance_cold.append(0)

			else:
				cold_depo = full_depo - max_lot
				self.cash_balance_body.append(max_lot)
				self.cash_balance_cold.append(cold_depo)


	class CustomCashSizer(bt.Sizer):
		def _getsizing(self, comminfo, cash, data, isbuy):
			if isbuy:
				price = data.close[0]
				if cash >= min_lot:

					if cash < max_lot:
						size = cash/price
						return size

					else:
						size = max_lot/price
						return size

				else:
					return 0

			else:
				return self.broker.getposition(data).size

	class FractionalCommission(bt.CommInfoBase):
		params = (
			('stocklike', True),
			('commtype', bt.CommInfoBase.COMM_PERC),
		)

		def getsize(self, price, cash):
			return cash/price

	start_fiat = parametrs['start_deposit']
	shift_signal = parametrs['shift_signal']
	fees = parametrs['fees']
	spred = parametrs['spred']
	test_mode = parametrs['test_mode']
	min_lot = 10
	max_lot = start_fiat

	data_frame.set_index('datetime', inplace=True)
	data_frame['long_signal'] = data_frame['long_signal'].shift(shift_signal)

	data = MyPandasData(dataname=data_frame)
	cerebro = bt.Cerebro()
	cerebro.adddata(data)
	cerebro.addstrategy(MyStrategy)
	cerebro.addsizer(CustomCashSizer)
	cerebro.broker.set_cash(start_fiat)
	cerebro.broker.setcommission(
		commission=fees,
		leverage=1
	)
	cerebro.broker.addcommissioninfo(FractionalCommission())

	cerebro.addanalyzer(bt.analyzers.TradeAnalyzer, _name="trade_analysis")

	backtest_result = cerebro.run()[0]

	analyzer = backtest_result.analyzers.trade_analysis.get_analysis()
	cash_balance_body = backtest_result.cash_balance_body
	cash_balance_cold = backtest_result.cash_balance_cold
	trads = analyzer.total.total

	freq_trads = trads/len(data_frame)
	amount_stop_loss = 0
	amount_take_profit = 0

	if test_mode == 'debug':
		cerebro.plot()

	if (trads > 0):

		amount_profit_signal = analyzer.won.total
		amount_loss_signal = analyzer.lost.total

		average_profit_size = analyzer.won.pnl.average/start_fiat
		average_loss_size = analyzer.lost.pnl.average/start_fiat
		max_profit_size = analyzer.won.pnl.max/start_fiat
		max_loss_size = analyzer.lost.pnl.max/start_fiat

		average_len_trad = analyzer.len.average

		max_len_trad = analyzer.len.max
		min_len_trad = analyzer.len.min

		win_loss = amount_profit_signal/trads

		win_loss = int(round(100*win_loss, 0))
		freq_trads = int(freq_trads)
		average_len_trad = round(np.mean(average_len_trad),2)

		if (amount_take_profit + amount_profit_signal > 0):
			average_profit_size = round(100*average_profit_size, 2)
			max_profit_size = round(100*max_profit_size, 2)

		else:
			average_profit_size = np.nan
			max_profit_size = np.nan

		if (amount_stop_loss + amount_loss_signal > 0):
			average_loss_size = round(100*average_loss_size, 2)
			max_loss_size = round(100*max_loss_size, 2)

		else:
			average_loss_size = np.nan
			max_loss_size = np.nan

	else:
		win_loss = np.nan
		freq_trads = np.nan
		max_len_trad = np.nan
		average_len_trad = np.nan
		min_len_trad = np.nan
		vector_size_trads = np.nan
		average_profit_size = np.nan
		max_profit_size = np.nan
		average_loss_size = np.nan
		max_loss_size = np.nan
		amount_loss_signal = 0
		amount_profit_signal = 0

	send_list = {
		'win_loss': win_loss,
		'balance_body': cash_balance_body,
		'balance_cold': cash_balance_cold,
		'freq_trads': freq_trads,
		'average_len_trad': average_len_trad,
		'average_profit_size': average_profit_size,
		'max_profit_size': max_profit_size,
		'average_loss_size': average_loss_size,
		'max_loss_size': max_loss_size,
		'trads': trads,
		'max_len_trad': max_len_trad,
		'min_len_trad': min_len_trad,
		'amount_stop_loss': amount_stop_loss,
		'amount_take_profit': amount_take_profit,
		'amount_loss_signal': amount_loss_signal,
		'amount_profit_signal': amount_profit_signal,
	}

	return send_list