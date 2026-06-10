from web3 import Web3
import time
import logging

logger = logging.getLogger('PAYM:set_blockchain')

def connect_to_chain(symbol, list_of_simbols):
	count_try = 0
	rpc_url = list_of_simbols[symbol][count_try]
	web3 = Web3(Web3.HTTPProvider(rpc_url))

	while True:
		if web3.is_connected():
			logger.info('Успешное подключение к ' + str(symbol) + ' сети через ноду ' + str(rpc_url))
			break
		
		else:
			logger.error('Не удалось подключиться к ' + str(symbol) + ' сети')
			count_try += 1
			if ( count_try >= len(list_of_simbols[symbol]) - 1):
				web3 = None
				break

	return web3

def get_balance_from_wallet_native(web3, wallet_address, symbol):
	balance_wei = web3.eth.get_balance(wallet_address)
	balance = web3.from_wei(balance_wei, 'ether')

	return balance

def get_balance_from_wallet_token(web3, token, wallet_address):
	contract_body = web3.eth.contract(address=web3.to_checksum_address(token), abi=MIN_ABI)
	balance = contract_body.functions.balanceOf(wallet_address).call()
	balance = balance/1e6

	return balance

def make_wallet(web3):
	account = web3.eth.account.create()
	new_public_key = account.address
	new_private_key = account._private_key.hex()

	return new_public_key, new_private_key

def get_gas(web3):
	current_gas_price = web3.eth.gas_price

	return current_gas_price

def main(mode, my_address, my_private_key):

	web3 = connect_to_chain(symbol, list_of_simbols)

	if ( web3 != None ):

		if (mode == 'make_wallet'):
			my_address, my_private_key = make_wallet(web3)

			send_list = {
				'my_address': my_address,
				'my_private_key': my_private_key,
			}

			return send_list

		elif (mode == 'get_balance'):
			balance_native = get_balance_from_wallet_native(web3, wallet_address=my_address, symbol=symbol)
			out_put_list = {'MATIC': balance_native}

			for key, value in contracts.items():
				balance_token = get_balance_from_wallet_token(web3, token=contracts[key], wallet_address=my_address)
				dop_list = {key: balance_token}
				out_put_list = {**out_put_list, **dop_list}

			return out_put_list

		elif (mode.split(' ')[0] == 'make_transaction'):

			try:
				amount_coins = web3.to_wei(float(mode.split(' ')[1]), 'ether')
				nonce = web3.eth.get_transaction_count(my_address)
				current_gas_price = web3.eth.gas_price
				
				tx = {
					'nonce': nonce,
					'to': main_address,
					'value': amount_coins,
					'gas': 30000,
					'gasPrice': current_gas_price,
					'chainId': web3.eth.chain_id,
				}

				signed_tx = web3.eth.account.sign_transaction(tx, my_private_key)
				tx_hash = web3.eth.send_raw_transaction(signed_tx.raw_transaction)
				logger.info(f'Хэш транзакции: {web3.to_hex(tx_hash)}')
				status = True

			except Exception as error_body:
				logger.error(error_body)
				status = False

			return status

		elif (mode == 'get_gas'):
			gas = get_gas(web3)

			return {'gas': gas}

main_address = '0x6c4f92C34b162d5768F6a6524058105Cf11DC2ef'

list_of_simbols = {
	'POLYGON': [
		'https://polygon-rpc.com',
		'https://polygon-bor-rpc.publicnode.com',
		'https://rpc-mainnet.matic.quiknode.pro',
		'https://1rpc.io/matic',
		'https://endpoints.omniatech.io/v1/matic/mainnet/public',
		'https://api.zan.top/polygon-mainnet',
		'https://polygon.drpc.org',
	]
}

contracts = {
	'USDT': '0xc2132D05D31c914a87C6611C10748AEb04B58e8F',
	'USDC': '0x3c499c542cEF5E3811e1192ce70d8cC03d5c3359',
	'BUSD': '0xdAb529f40E671A1D4bF91361c21bf9f0C9712ab7',
	'DAI': '0x8f3Cf7ad23Cd3CaDbD9735AFf958023239c6A063',
}

MIN_ABI = [
	{
		'constant': True,
		'inputs': [{'name': '_owner', 'type': 'address'}],
		'name': 'balanceOf',
		'outputs': [{'name': 'balance', 'type': 'uint256'}],
		'type': 'function',
	}
]

symbol = 'POLYGON'