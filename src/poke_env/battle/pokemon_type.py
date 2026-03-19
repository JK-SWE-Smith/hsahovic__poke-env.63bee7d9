"""This module defines the PokemonType class, which represents a Pokemon type.
PokemonTypes are mainly associated with Pokemons and moves.
"""

from __future__ import annotations

from enum import Enum, auto, unique
from typing import Dict, Optional


@unique
class PokemonType(Enum):
    """A Pokemon type

    This enumeration represents pokemon types. Each type is an instance of this class,
    whose name corresponds to the upper case spelling of its english name (ie. FIRE).
    """
    BUG = auto()
    DARK = auto()
    DRAGON = auto()
    ELECTRIC = auto()
    FAIRY = auto()
    FIGHTING = auto()
    FIRE = auto()
    FLYING = auto()
    GHOST = auto()
    GRASS = auto()
    GROUND = auto()
    ICE = auto()
    NORMAL = auto()
    POISON = auto()
    PSYCHIC = auto()
    ROCK = auto()
    STEEL = auto()
    WATER = auto()
    THREE_QUESTION_MARKS = auto()
    STELLAR = auto()

    def __str__(self) -> str:
        """Return the human-readable name of the type."""
        if self.name == "THREE_QUESTION_MARKS":
            return "???"
        return self.name.title()

    def damage_multiplier(self, type_1: PokemonType, type_2: Optional[
        PokemonType] = None, *, type_chart: Dict[str, Dict[str, float]]) -> float:
        """Computes the damage multiplier from this type on a pokemon with types `type_1`
        and, optionally, `type_2`.

        :param type_1: The first type of the target.
        :type type_1: PokemonType
        :param type_2: The second type of the target. Defaults to None.
        :type type_2: PokemonType, optional
        :return: The damage multiplier from this type on a pokemon with types `type_1`
            and, optionally, `type_2`.
        :rtype: float
        """
        # Look up the multiplier for the first type
        multiplier = type_chart.get(self.name, {}).get(type_1.name, 1.0)
        
        # If there is a second type, multiply by its multiplier
        if type_2 is not None:
            multiplier *= type_chart.get(self.name, {}).get(type_2.name, 1.0)
        
        return multiplier

    @staticmethod
    def from_name(name: str) -> PokemonType:
        """Returns a pokemon type based on its name.

        :param name: The name of the pokemon type.
        :type name: str
        :return: The corresponding type object.
        :rtype: PokemonType
        """
        # Handle special case for "???"
        if name == "???":
            return PokemonType.THREE_QUESTION_MARKS
        
        # Try to find by enum name (case-insensitive)
        try:
            return PokemonType[name.upper()]
        except KeyError:
            pass
        
        # Try to find by human-readable name (case-insensitive)
        for member in PokemonType:
            if member.name == name.upper():
                return member
        
        raise ValueError(f"Invalid type name: {name}")
