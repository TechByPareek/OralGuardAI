# Password hashing + login token demo.
import datetime
import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

ph = PasswordHasher()

password = "MySecret123"
hash1 = ph.hash(password)
hash2 = ph.hash(password)
print("hash 1:", hash1)
print("hash 2:", hash2)
print("Same password, different hashes?", hash1 != hash2)  # each hash has its own random salt
print("Right password verifies:", ph.verify(hash1, password))

try:
    ph.verify(hash1, "WrongPassword")
except VerifyMismatchError:
    print("Wrong password rejected")

secret = "demo-secret-only-for-this-script"
expires = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(minutes=5)
token = jwt.encode({"sub": "user123", "exp": expires}, secret, algorithm="HS256")
print("Token:", token)
print("Decoded with the right secret:", jwt.decode(token, secret, algorithms=["HS256"]))

try:
    jwt.decode(token, "a-different-secret", algorithms=["HS256"])
except jwt.InvalidSignatureError:
    print("Wrong secret rejected: nobody can forge a token without your JWT_SECRET")