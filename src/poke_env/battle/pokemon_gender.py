"""This module defines the PokemonGender class, which represents the gender of a
Pokemon.
"""

from __future__ import annotations

from enum import Enum, auto, unique

from poke_env.exceptions import ShowdownException


@unique
class PokemonGender(Enum):
    """Enumeration, represent a pokemon's gender."""

    FEMALE = auto()
    MALE = auto()
    NEUTRAL = auto()

    def __str__(self) -> str:
        return f"{self.name} (pokemon gender) object"

    @staticmethod
    @staticmethod
    def from_request_details(gender: str) ->PokemonGender:
        """Returns the PokemonGender object corresponding to the gender received in a
            message.

        :param gender: The received gender to convert.
        :type gender: str
        :return: The corresponding PokemonGenre object.
        :rtype: PokemonGenre
        """
        """TODO: Implement this function"""
        gender = gender.lower()
        if gender in ("m", "male"):
            return PokemonGender.MALE
        elif gender in ("f", "female"):
            return PokemonGender.FEMALE
        else:
            return PokemonGender.NEUTRAL
