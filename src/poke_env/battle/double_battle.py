from logging import Logger
from typing import Any, Dict, List, Optional, Union

from poke_env.battle.abstract_battle import AbstractBattle
from poke_env.battle.effect import Effect
from poke_env.battle.move import SPECIAL_MOVES, Move
from poke_env.battle.move_category import MoveCategory
from poke_env.battle.pokemon import Pokemon
from poke_env.battle.pokemon_type import PokemonType
from poke_env.battle.target import Target
from poke_env.player.battle_order import (
    DefaultBattleOrder,
    PassBattleOrder,
    SingleBattleOrder,
)


class DoubleBattle(AbstractBattle):
    POKEMON_1_POSITION = -1
    POKEMON_2_POSITION = -2
    OPPONENT_1_POSITION = 1
    OPPONENT_2_POSITION = 2
    EMPTY_TARGET_POSITION = 0

    def __init__(self, battle_tag: str, username: str, logger: Logger, gen:
        int, save_replays: Union[str, bool]=False):
        """Initialize a double battle."""
        super().__init__(battle_tag, username, logger, gen, save_replays)
        self._active_pokemons: List[Optional[Pokemon]] = [None, None]
        self._opponent_active_pokemons: List[Optional[Pokemon]] = [None, None]
        self._trapped: List[bool] = [False, False]
        self._maybe_trapped: List[bool] = [False, False]
        self._force_switch: List[bool] = [False, False]
        self._can_dynamax: List[bool] = [False, False]
        self._can_mega_evolve: List[bool] = [False, False]
        self._can_z_move: List[bool] = [False, False]
        self._can_tera: List[Union[bool, PokemonType]] = [False, False]
        self._grounded: List[bool] = [False, False]
        self._available_moves: List[List[Move]] = [[], []]
        self._available_switches: List[List[Pokemon]] = [[], []]
        self._valid_orders: List[List[SingleBattleOrder]] = [[], []]

    def clear_all_boosts(self):
        """Clear all boosts for both active pokemon."""
        for pokemon in self._active_pokemons:
            if pokemon:
                pokemon.boosts = {stat: 0 for stat in pokemon.boosts}
        for pokemon in self._opponent_active_pokemons:
            if pokemon:
                pokemon.boosts = {stat: 0 for stat in pokemon.boosts}

    def end_illusion(self, pokemon_name: str, details: str):
        """End illusion for a pokemon."""
        for pokemon in self._active_pokemons:
            if pokemon and pokemon.illusion:
                if pokemon_name in pokemon.illusion.species:
                    pokemon.illusion = None
                    break
        for pokemon in self._opponent_active_pokemons:
            if pokemon and pokemon.illusion:
                if pokemon_name in pokemon.illusion.species:
                    pokemon.illusion = None
                    break

    @staticmethod
    def _get_active_pokemon(active_pokemon: Dict[str, Pokemon], role: str
        ) ->List[Optional[Pokemon]]:
        """Get active pokemon based on role."""
        result = []
        for i in range(2):
            key = f"{role}{i + 1}"
            if key in active_pokemon:
                result.append(active_pokemon[key])
            else:
                result.append(None)
        return result

    def _get_target_mon(self, pokemon: str, target_type: str, target_str: (
        str | None)) ->(Pokemon | None):
        """Get target pokemon based on target type and string."""
        if target_type == "self":
            for p in self._active_pokemons:
                if p and p.species == pokemon:
                    return p
            return None
        
        if target_str is None:
            return None
            
        target_species = target_str.split(',')[0]
        
        # Check opponent pokemon
        for p in self._opponent_active_pokemons:
            if p and target_species in p.species:
                return p
        
        # Check ally pokemon
        for p in self._active_pokemons:
            if p and target_species in p.species and p.species != pokemon:
                return p
                
        return None

    def parse_request(self, request: Dict[str, Any], strict_battle_tracking:
        bool=False):
        """
        Update the object from a request.
        The player's pokemon are all updated, as well as available moves, switches and
        other related information (z move, mega evolution, forced switch...).

        :param request: Parsed JSON request object.
        :type request: dict
        """
        # Parse active pokemon
        if "active" in request:
            for i, active_data in enumerate(request["active"]):
                if i < len(self._active_pokemons) and self._active_pokemons[i]:
                    pokemon = self._active_pokemons[i]
                    
                    # Update moves
                    if "moves" in active_data:
                        self._available_moves[i] = [
                            Move(move_data["id"]) for move_data in active_data["moves"]
                        ]
                    
                    # Update can_mega_evolve
                    self._can_mega_evolve[i] = active_data.get("maybeCanMegaEvolve", False)
                    
                    # Update can_dynamax
                    self._can_dynamax[i] = active_data.get("maybeCanDynamax", 
                        active_data.get("canDynamax", False))
                    
                    # Update can_z_move
                    self._can_z_move[i] = active_data.get("maybeCanZMove", False)
                    
                    # Update can_tera
                    if "canTera" in active_data:
                        self._can_tera[i] = active_data["canTera"]
                    elif "maybeCanTera" in active_data:
                        self._can_tera[i] = active_data["maybeCanTera"]
                    else:
                        self._can_tera[i] = False
                    
                    # Update force_switch
                    self._force_switch[i] = active_data.get("forceSwitch", False)
                    
                    # Update trapped
                    self._trapped[i] = active_data.get("trapped", False)
                    self._maybe_trapped[i] = active_data.get("maybeTrapped", False)
                    
                    # Update grounded
                    self._grounded[i] = active_data.get("grounded", 
                        not active_data.get("isGrounded", True))
                    
                    # Update moves for each available move
                    for j, move_data in enumerate(active_data.get("moves", [])):
                        if j < len(self._available_moves[i]):
                            move = self._available_moves[i][j]
                            move._pp = move_data.get("pp", move._pp)
                            move._max_pp = move_data.get("maxpp", move._max_pp)
                            move._disabled = move_data.get("disabled", False)
                            move._dynamaxed = move_data.get("dynamaxed", False)

        # Parse team (pokemon)
        if "side" in request and "pokemon" in request["side"]:
            for i, pokemon_data in enumerate(request["side"]["pokemon"]):
                if i < len(self.team):
                    pokemon = self.team[i]
                    pokemon._parse_pokemon_data(pokemon_data)
                    
                    # Update available switches
                    if not pokemon.fainted:
                        self._available_switches[i] = [
                            p for p in self.team 
                            if not p.fainted and p != pokemon
                        ]

    def switch(self, pokemon_str: str, details: str, hp_status: str):
        """Switch pokemon."""
        # Parse pokemon name from switch message
        pokemon_name = pokemon_str.split(',')[0].strip()
        
        # Find the pokemon in team
        for i, pokemon in enumerate(self.team):
            if pokemon.species == pokemon_name:
                # Find an empty slot or replace an active pokemon
                for j in range(len(self._active_pokemons)):
                    if self._active_pokemons[j] is None or self._active_pokemons[j].fainted:
                        self._active_pokemons[j] = pokemon
                        break
                break
        
        # Update hp and status from hp_status
        if hp_status:
            hp_percent, status = self._parse_hp_status(hp_status)
            if pokemon in self._active_pokemons:
                pokemon._current_hp = hp_percent
                pokemon._status = status

    def _swap(self, pokemon_str: str, slot: str):
        """Swap pokemon positions."""
        pokemon_name = pokemon_str.split(',')[0].strip()
        
        # Find the pokemon to swap
        target_slot = int(slot) - 1  # Convert to 0-based index
        
        for i, pokemon in enumerate(self._active_pokemons):
            if pokemon and pokemon.species == pokemon_name:
                # Swap with target slot
                if 0 <= target_slot < len(self._active_pokemons):
                    self._active_pokemons[i], self._active_pokemons[target_slot] = \
                        self._active_pokemons[target_slot], self._active_pokemons[i]
                break

    def get_possible_showdown_targets(self, move: Move, pokemon: Pokemon,
        dynamax: bool=False) ->List[int]:
        """
        Given move of an ALLY Pokemon, returns a list of possible Pokemon Showdown
        targets for it. This is smart enough so that it figures whether the Pokemon
        is already dynamaxed.

        :param move: Move instance for which possible targets should be returned
        :type move: Move
        :param pokemon: The ally using the move.
        :type pokemon: Pokemon
        :param dynamax: whether given move also STARTS dynamax for its user
        :return: a list of integers indicating Pokemon Showdown targets:
            -1, -2, 1, 2 or self.EMPTY_TARGET_POSITION that indicates "no target"
        :rtype: List[int]
        """
        targets = []
        
        # Check if move needs a target
        if move.target in [Target.ALLY_SIDE, Target.ALLY_TEAM, Target.SELF]:
            return [self.EMPTY_TARGET_POSITION]
        
        # Check if move targets all opponents or all allies
        if move.target in [Target.ALL, Target.ALL_OPPONENTS]:
            targets = [self.OPPONENT_1_POSITION, self.OPPONENT_2_POSITION]
            if move.target == Target.ALL:
                # Also includes allies
                if pokemon == self._active_pokemons[0]:
                    targets.append(self.POKEMON_2_POSITION)
                else:
                    targets.append(self.POKEMON_1_POSITION)
            return targets
        
        # Check if move is a spread move
        is_spread = move.target in [
            Target.BOTH_OPPONENTS, 
            Target.ALL_OPPONENTS,
            Target.ADJACENT_ALLY,
            Target.ADJACENT_OPPONENT,
            Target.ADJACENT_OPPONENTS,
            Target.ADJACENT_FOE,
        ]
        
        # Check if pokemon is dynamaxed
        is_dynamaxed = pokemon.dynamaxed or dynamax
        
        if is_dynamaxed and move.category != MoveCategory.STATUS:
            # Dynamaxed pokemon can target all positions
            targets = [self.OPPONENT_1_POSITION, self.OPPONENT_2_POSITION]
            # Add ally if not self-targeting
            if move.target not in [Target.SELF]:
                for i, p in enumerate(self._active_pokemons):
                    if p and p != pokemon:
                        targets.append(self.POKEMON_1_POSITION if i == 0 else self.POKEMON_2_POSITION)
        elif is_spread:
            if move.target in [Target.BOTH_OPPONENTS, Target.ADJACENT_OPPONENTS, Target.ADJACENT_FOE]:
                targets = [self.OPPONENT_1_POSITION, self.OPPONENT_2_POSITION]
            elif move.target in [Target.ADJACENT_ALLY]:
                # Target ally
                for i, p in enumerate(self._active_pokemons):
                    if p and p != pokemon:
                        targets.append(self.POKEMON_1_POSITION if i == 0 else self.POKEMON_2_POSITION)
            elif move.target == Target.ADJACENT_OPPONENT:
                # Single adjacent opponent
                targets = [self.OPPONENT_1_POSITION, self.OPPONENT_2_POSITION]
        else:
            # Single target moves
            # Check opponent positions
            for i, p in enumerate(self._opponent_active_pokemons):
                if p and not p.fainted:
                    targets.append(self.OPPONENT_1_POSITION if i == 0 else self.OPPONENT_2_POSITION)
            
            # Check ally positions (if not self-targeting)
            if move.target not in [Target.SELF]:
                for i, p in enumerate(self._active_pokemons):
                    if p and p != pokemon and not p.fainted:
                        targets.append(self.POKEMON_1_POSITION if i == 0 else self.POKEMON_2_POSITION)
        
        return targets if targets else [self.EMPTY_TARGET_POSITION]

    def to_showdown_target(self, move: Move, target_mon: Optional[Pokemon]
        ) ->int:
        """Returns the correct Showdown target of the Pokemon to be targeted.
        It will return 0 if no target is needed or if the target_mon is not
        an active pokemon; this is meaningless in showdown

        :param move: the move to be used against the target_mon
        :type move: Move
        :param target_mon: the Pokemon that is to be targeted
        :type target_mon: as implemented in poke-env
        :return: The corresponding showdown target if needed, otherwise 0
        :rtype: int
        """
        if target_mon is None:
            return self.EMPTY_TARGET_POSITION
        
        # Check if move needs a target
        if move.target in [Target.ALLY_SIDE, Target.ALLY_TEAM, Target.SELF]:
            return self.EMPTY_TARGET_POSITION
        
        # Check if target is an active pokemon
        for i, p in enumerate(self._active_pokemons):
            if p and p == target_mon:
                return self.POKEMON_1_POSITION if i == 0 else self.POKEMON_2_POSITION
        
        for i, p in enumerate(self._opponent_active_pokemons):
            if p and p == target_mon:
                return self.OPPONENT_1_POSITION if i == 0 else self.OPPONENT_2_POSITION
        
        return self.EMPTY_TARGET_POSITION

    @property
    def active_pokemon(self) ->List[Optional[Pokemon]]:
        """
        :return: The active pokemon, always at least one is not None
        :rtype: List[Optional[Pokemon]]
        """
        return [p for p in self._active_pokemons if p is not None]

    @property
    def all_active_pokemons(self) ->List[Optional[Pokemon]]:
        """
        :return: A list containing all active pokemons and/or Nones.
        :rtype: List[Optional[Pokemon]]
        """
        return self._active_pokemons.copy()

    @property
    def available_moves(self) ->List[List[Move]]:
        """
        :return: A list of two lists of moves the player can use during the current
            move request for each Pokemon.
        :rtype: List[List[Move]]
        """
        return self._available_moves

    @property
    def available_switches(self) ->List[List[Pokemon]]:
        """
        :return: The list of two lists of switches the player can do during the
            current move request for each active pokemon
        :rtype: List[List[Pokemon]]
        """
        return self._available_switches

    @property
    def can_dynamax(self) ->List[bool]:
        """
        :return: Whether or not the current active pokemon can dynamax
        :rtype: List[bool]
        """
        return self._can_dynamax

    @property
    def can_mega_evolve(self) ->List[bool]:
        """
        :return: Whether or not either current active pokemon can mega evolve.
        :rtype: List[bool]
        """
        return self._can_mega_evolve

    @property
    def can_tera(self) ->List[Union[bool, PokemonType]]:
        """
        :return: Whether or not the current active pokemon can terastallize. If yes, will be a PokemonType.
        :rtype: List[Union[bool, PokemonType]]
        """
        return self._can_tera

    @property
    def can_z_move(self) ->List[bool]:
        """
        :return: Whether or not the current active pokemon can z-move.
        :rtype: List[bool]
        """
        return self._can_z_move

    @property
    def force_switch(self) ->List[bool]:
        """
        :return: A boolean indicating whether the active pokemon is forced
            to switch out.
        :rtype: List[bool]
        """
        return self._force_switch

    @property
    def grounded(self) ->List[bool]:
        """
        :return: A boolean indicating whether the active pokemon are grounded
        :rtype: List[bool]
        """
        return self._grounded

    @property
    def maybe_trapped(self) ->List[bool]:
        """
        :return: A boolean indicating whether either active pokemon is maybe trapped
            by the opponent.
        :rtype: List[bool]
        """
        return self._maybe_trapped

    @property
    def opponent_active_pokemon(self) ->List[Optional[Pokemon]]:
        """
        :return: The opponent active pokemon, always at least one is not None
        :rtype: List[Optional[Pokemon]]
        """
        return [p for p in self._opponent_active_pokemons if p is not None]

    @property
    def trapped(self) ->List[bool]:
        """
        :return: A boolean indicating whether either active pokemon is trapped by the
            opponent.
        :rtype: List[bool]
        """
        return self._trapped

    @trapped.setter
    def trapped(self, value: List[bool]):
        """TODO: Implement this function"""
        self._trapped = value

    @property
    def valid_orders(self) ->List[List[SingleBattleOrder]]:
        """TODO: Implement this function"""
        return self._valid_orders

    @property
    def reviving(self) ->bool:
        """
        :return: Whether or not any of the player's Pokemon is reviving.
        :rtype: bool
        """
        return any(p.reviving for p in self.team if p and hasattr(p, 'reviving'))
