from threading import BoundedSemaphore

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from argon2.low_level import Type


class AuthenticationCapacityError(Exception):
    pass


class PasswordSecurity:
    def __init__(self):
        self._hasher = PasswordHasher(
            time_cost=2,
            memory_cost=19456,
            parallelism=1,
            hash_len=32,
            salt_len=16,
            type=Type.ID,
        )
        self._capacity = BoundedSemaphore(1)

    def hash(self, password: str) -> str:
        if not self._capacity.acquire(blocking=False):
            raise AuthenticationCapacityError()
        try:
            return self._hasher.hash(password)
        finally:
            self._capacity.release()

    def verify(self, encoded_hash: str, password: str) -> bool:
        if not self._capacity.acquire(blocking=False):
            raise AuthenticationCapacityError()
        try:
            return self._hasher.verify(encoded_hash, password)
        except VerifyMismatchError:
            return False
        finally:
            self._capacity.release()

    def needs_rehash(self, encoded_hash: str) -> bool:
        return self._hasher.check_needs_rehash(encoded_hash)
