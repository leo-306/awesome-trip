"""
Portable column types that work on both MySQL (production) and SQLite (tests).
"""
from sqlalchemy import BigInteger, Integer

# SQLite does not support BigInteger autoincrement; use Integer variant for testing.
BigInt = BigInteger().with_variant(Integer, "sqlite")
