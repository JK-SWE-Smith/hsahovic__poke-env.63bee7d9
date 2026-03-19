"""This module contains objects related to player configuration."""

from __future__ import annotations

import random
import string
from typing import Counter, NamedTuple, Optional

CONFIGURATION_FROM_PLAYER_COUNTER: Counter[str] = Counter()


class AccountConfiguration(NamedTuple):
    """Player configuration object. Represented with a tuple with two entries: username and
    password."""
    username: str
    password: Optional[str]

    @classmethod
    def generate(cls, key: str, rand: bool=False) ->AccountConfiguration:
        """
        Generates an AccountConfiguration instance using a provided key.
        The same key can be used multiple times to create multiple usernames.

        :param key: The base of the username. Will be truncated to be a maximum
            of 18 characters long.
        :param rand: If true, the unique identifier appended to the end will be a
            randomized 5-length alphanumeric string instead of an increment for every
            identical key.
        """
        # Truncate key to max 18 characters
        truncated_key = key[:18]
        
        if rand:
            # Generate random 5-character alphanumeric string
            unique_id = ''.join(random.choices(string.ascii_letters + string.digits, k=5))
        else:
            # Use incrementing counter for this key
            unique_id = str(CONFIGURATION_FROM_PLAYER_COUNTER[truncated_key])
            CONFIGURATION_FROM_PLAYER_COUNTER[truncated_key] += 1
        
        # Combine to form username
        username = truncated_key + unique_id
        
        return cls(username=username, password=None)
