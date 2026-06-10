from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives import padding
from cryptography.fernet import Fernet
import sys
import os

def generate_key(master_key, salt):
	kdf = PBKDF2HMAC(
		algorithm=hashes.SHA256(),
		length=32,
		salt=salt,
		iterations=100000,
		backend=default_backend()
	)
	return kdf.derive(master_key.encode())

def encrypt(data, master_key):
	salt = os.urandom(16)
	key = generate_key(master_key, salt)
	iv = os.urandom(16)
	cipher = Cipher(algorithms.AES(key), modes.CBC(iv), backend=default_backend())
	encryptor = cipher.encryptor()
	padder = padding.PKCS7(128).padder()
	padded_data = padder.update(data.encode()) + padder.finalize()
	encrypted_data = encryptor.update(padded_data) + encryptor.finalize()
	return salt + iv + encrypted_data

def decrypt(encrypted_data, master_key):
	salt = encrypted_data[:16]
	iv = encrypted_data[16:32]
	key = generate_key(master_key, salt)
	cipher = Cipher(algorithms.AES(key), modes.CBC(iv), backend=default_backend())
	decryptor = cipher.decryptor()
	unpadder = padding.PKCS7(128).unpadder()
	decrypted_data = decryptor.update(encrypted_data[32:]) + decryptor.finalize()
	data = unpadder.update(decrypted_data) + unpadder.finalize()
	return data.decode()

def load_encryption_key(master_key, encrypted_secret_key):
	decrypted_key = decrypt(encrypted_secret_key.encode('latin1').decode('unicode_escape').encode('latin1'), master_key)
	return decrypted_key

def encrypt_data(data, master_key, encrypted_secret_key):
	fernet = Fernet(load_encryption_key(master_key, encrypted_secret_key))
	return fernet.encrypt(data.encode()).decode()

def decrypt_data(encrypted_data, master_key, encrypted_secret_key):
	fernet = Fernet(load_encryption_key(master_key, encrypted_secret_key))
	return fernet.decrypt(encrypted_data.encode()).decode()