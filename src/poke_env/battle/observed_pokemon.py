"""This module defines the ObservedPokemon class, which stores
what we have observed about a pokemon throughout a battle, offering
a more efficient serialization of a pokemon
"""

import sys
from collections import OrderedDict
from copy import copy
from dataclasses import dataclass, field
from typing import Dict, List, Mapping, Optional, Union

from poke_env.battle.effect import Effect
from poke_env.battle.move import Move, MoveSet
from poke_env.battle.pokemon import Pokemon
from poke_env.battle.pokemon_gender import PokemonGender
from poke_env.battle.pokemon_type import PokemonType
from poke_env.battle.status import Status


@dataclass
class ObservedPokemon:
    species: str
    level: int
    name: str

    ability: Optional[str] = None
    boosts: Dict[str, int] = field(
        default_factory=lambda: {
            "accuracy": 0,
            "atk": 0,
            "def": 0,
            "evasion": 0,
            "spa": 0,
            "spd": 0,
            "spe": 0,
        }
    )
    current_hp_fraction: float = 1.0
    effects: Dict[Effect, int] = field(default_factory=dict)
    is_dynamaxed: bool = False
    is_terastallized: bool = False
    item: Optional[str] = None
    gender: Optional[PokemonGender] = None
    moves: "OrderedDict[str, Move]" = field(default_factory=OrderedDict)
    tera_type: Optional[PokemonType] = None
    shiny: Optional[bool] = None
    stats: Optional[Mapping[str, Union[List[int], int, None]]] = None
    status: Optional[Status] = None

    def to_pokemon(self, gen=9) -> Pokemon:
        mon = Pokemon(gen=gen, species=self.species, name=self.name)
        mon._item = self.item
        mon._level = self.level
        mon._moves = MoveSet(self.moves)
        mon._ability = self.ability
        mon._terastallized_type = self.tera_type

        mon._stats = {}
        if self.stats:
            for stat in self.stats:
                if isinstance(self.stats[stat], int):
                    mon._stats[stat] = self.stats[stat]  # type: ignore

        mon._gender = self.gender
        mon._shiny = self.shiny
        return mon

    @staticmethod
    def initial_stats() -> Dict[str, List[int]]:
        return {
            "atk": [0, sys.maxsize],
            "def": [0, sys.maxsize],
            "spa": [0, sys.maxsize],
            "spd": [0, sys.maxsize],
            "spe": [0, sys.maxsize],
        }

    @staticmethod
    def from_pokemon(mon: Optional[Pokemon]):
        """TODO: Implement this function"""
        if mon is None:
            return None
    
        # Convert moves from MoveSet to OrderedDict
        moves = OrderedDict()
        if mon._moves:
            for move in mon._moves:
                moves[move] = mon._moves[move]
    
        return ObservedPokemon(
            species=mon._species,
            level=mon._level,
            name=mon._name,
            ability=mon._ability,
            boosts=mon._boosts,
            current_hp_fraction=mon._current_hp_fraction,
            effects=mon._effects,
            is_dynamaxed=mon._is_dynamaxed,
            is_terastallized=mon._is_terastallized,
            item=mon._item,
            gender=mon._gender,
            moves=moves,
            tera_type=mon._terastallized_type,
            shiny=mon._shiny,
            stats=mon._stats,
            status=mon._status,
        )
