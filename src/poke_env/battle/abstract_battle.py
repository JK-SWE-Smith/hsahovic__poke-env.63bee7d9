import re
from abc import ABC, abstractmethod
from logging import Logger
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

from poke_env.battle.effect import Effect
from poke_env.battle.field import Field
from poke_env.battle.move import Move
from poke_env.battle.observation import Observation
from poke_env.battle.observed_pokemon import ObservedPokemon
from poke_env.battle.pokemon import Pokemon
from poke_env.battle.pokemon_type import PokemonType
from poke_env.battle.side_condition import STACKABLE_CONDITIONS, SideCondition
from poke_env.battle.weather import Weather
from poke_env.data import GenData, to_id_str
from poke_env.data.replay_template import REPLAY_TEMPLATE


class AbstractBattle(ABC):
    MESSAGES_TO_IGNORE = {'-anim', '-block', '-burst', '-center',
        '-combine', '-crit', '-fail', '-fieldactivate', '-hint',
        '-hitcount', '-miss', '-notarget', '-nothing', '-ohko', '-resisted',
        '-supereffective', '-waiting', '-zbroken', 'J', 'L', 'askreg', 'c',
        'chat', 'crit', 'debug', 'deinit', 'gametype', 'html', 'immune',
        'inactiveoff', 'init', 'j', 'join', 'l', 'leave', 'n', 'name',
        'rated', 'resisted', 'sentchoice', 'split', 'supereffective',
        'teampreview', 'upkeep', 'uhtml', 'zbroken', ''}
    __slots__ = ('_anybody_inactive', '_available_moves',
        '_available_switches', '_battle_tag', '_can_dynamax',
        '_can_mega_evolve', '_can_tera', '_can_z_move', '_commanding',
        '_current_observation', '_dynamax_turn', '_fields', '_finished',
        '_force_switch', '_format', '_gen', 'in_team_preview',
        '_last_request', '_max_team_size', '_maybe_trapped',
        '_observations', '_opponent_dynamax_turn', '_opponent_rating',
        '_opponent_side_conditions', '_opponent_team',
        '_opponent_used_dynamax', '_opponent_used_mega_evolve',
        '_opponent_used_tera', '_opponent_used_z_move',
        '_opponent_username', '_player_role', '_player_username',
        '_players', '_rating', '_reconnected', '_replay_data', 'rules',
        '_reviving', '_save_replays', '_side_conditions', '_team_size',
        '_team', '_teampreview_team', '_teampreview_opponent_team',
        '_teampreview', '_trapped', '_turn', '_used_dynamax',
        '_used_mega_evolve', '_used_tera', '_used_z_move', '_wait',
        '_weather', '_won', 'logger')

    def __init__(self, battle_tag: str, username: str, logger: Logger,
        save_replays: Union[str, bool], gen: int):
        """TODO: Implement this function"""
        self._battle_tag = battle_tag
        self._player_username = username
        self.logger = logger
        self._save_replays = save_replays
        self._gen = gen
        
        self._anybody_inactive = False
        self._available_moves = []
        self._available_switches = []
        self._can_dynamax = False
        self._can_mega_evolve = False
        self._can_tera = False
        self._can_z_move = False
        self._commanding = False
        self._current_observation = None
        self._dynamax_turn = 0
        self._fields = {}
        self._finished = False
        self._force_switch = False
        self._format = None
        self.in_team_preview = False
        self._last_request = {}
        self._max_team_size = None
        self._maybe_trapped = False
        self._observations = {}
        self._opponent_dynamax_turn = 0
        self._opponent_rating = None
        self._opponent_side_conditions = {}
        self._opponent_team = {}
        self._opponent_used_dynamax = False
        self._opponent_used_mega_evolve = False
        self._opponent_used_tera = False
        self._opponent_used_z_move = False
        self._opponent_username = None
        self._player_role = None
        self._players = ('', '')
        self._rating = None
        self._reconnected = False
        self._replay_data = []
        self.rules = []
        self._reviving = False
        self._side_conditions = {}
        self._team_size = 0
        self._team = {}
        self._teampreview_team = []
        self._teampreview_opponent_team = []
        self._teampreview = False
        self._trapped = False
        self._turn = 0
        self._used_dynamax = False
        self._used_mega_evolve = False
        self._used_tera = False
        self._used_z_move = False
        self._wait = False
        self._weather = {}
        self._won = None

    def get_pokemon(self, identifier: str, force_self_team: bool=False,
        details: str='', request: Optional[Dict[str, Any]]=None) ->Pokemon:
        """Returns the Pokemon object corresponding to given identifier. Can force to
        return object from the player's team if force_self_team is True. If the Pokemon
        object does not exist, it will be created. Details can be given, which is
        necessary to initialize alternate forms (eg. alolan pokemons) properly.

        :param identifier: The identifier to use to retrieve the pokemon.
        :type identifier: str
        :param force_self_team: Wheter to force returning a Pokemon from the player's
            team. Defaults to False.
        :type force_self_team: bool
        :param details: Detailled information about the pokemon. Defaults to ''.
        :type details: str, defaults to ''
        :param request: Detailled information about the pokemon from a request.
            Defaults to None.
        :type request: Dict, optional, defaults to None
        :return: The corresponding pokemon object.
        :rtype: Pokemon
        :raises ValueError: If the team has too many pokemons, as determined by the
            teamsize component of battle initialisation.
        """
        """TODO: Implement this function"""
        pass

    @abstractmethod
    def clear_all_boosts(self):
        """TODO: Implement this function"""
        pass

    def _check_damage_message_for_item(self, split_message: List[str]):
        """TODO: Implement this function"""
        pass

    def _check_damage_message_for_ability(self, split_message: List[str]):
        """TODO: Implement this function"""
        pass

    def _check_heal_message_for_item(self, split_message: List[str]):
        """TODO: Implement this function"""
        pass

    def _check_heal_message_for_ability(self, split_message: List[str]):
        """TODO: Implement this function"""
        pass

    @abstractmethod
    def end_illusion(self, pokemon_name: str, details: str):
        """TODO: Implement this function"""
        pass

    def _end_illusion_on(self, illusionist: Optional[str], illusioned:
        Optional[Pokemon], details: str):
        """TODO: Implement this function"""
        pass

    def _field_end(self, field_str: str):
        """TODO: Implement this function"""
        pass

    def field_start(self, field_str: str):
        """TODO: Implement this function"""
        pass

    @staticmethod
    def _split_message_to_replay_event(split_message: List[str]) ->str:
        """TODO: Implement this function"""
        pass

    @staticmethod
    def _replay_event_type(replay_event: str) ->str:
        """TODO: Implement this function"""
        pass

    def _has_terminal_replay_result(self) ->bool:
        """TODO: Implement this function"""
        pass

    def _build_replay_events(self) ->List[str]:
        """TODO: Implement this function"""
        pass

    def _build_replay_log(self) ->str:
        """TODO: Implement this function"""
        pass

    def _build_replay_html(self) ->str:
        """TODO: Implement this function"""
        pass

    def save_replay(self, file_path: Union[str, Path]) ->Path:
        """
        Writes this battle replay to a file.

        :param file_path: Path where replay html should be written.
        :type file_path: str | pathlib.Path
        :return: The written replay path.
        :rtype: pathlib.Path
        """
        """TODO: Implement this function"""
        pass

    def _finish_battle(self):
        """TODO: Implement this function"""
        pass

    @abstractmethod
    def _get_target_mon(self, pokemon: str, target_type: str, target_str: (
        str | None)) ->(Pokemon | None):
        """TODO: Implement this function"""
        pass

    def is_grounded(self, mon: Pokemon):
        """TODO: Implement this function"""
        pass

    def parse_message(self, split_message: List[str]):
        """TODO: Implement this function"""
        pass

    @abstractmethod
    def parse_request(self, request: Dict[str, Any], strict_battle_tracking:
        bool=False):
        """TODO: Implement this function"""
        pass

    def _pressure_on(self, pokemon: str, move: str, target_str: Optional[str]
        ) ->bool:
        """TODO: Implement this function"""
        pass

    def _register_teampreview_pokemon(self, player: str, details: str):
        """TODO: Implement this function"""
        pass

    def side_end(self, side: str, condition_str: str):
        """TODO: Implement this function"""
        pass

    def _side_start(self, side: str, condition_str: str):
        """TODO: Implement this function"""
        pass

    def _swap(self, pokemon_str: str, slot: str):
        """TODO: Implement this function"""
        pass

    @abstractmethod
    def switch(self, pokemon_str: str, details: str, hp_status: str):
        """TODO: Implement this function"""
        pass

    def tied(self):
        """TODO: Implement this function"""
        pass

    def _update_team_from_request(self, side: Dict[str, Any],
        strict_battle_tracking: bool=False):
        """TODO: Implement this function"""
        pass

    def won_by(self, player_name: str):
        """TODO: Implement this function"""
        pass

    def end_turn(self, turn: int):
        """TODO: Implement this function"""
        pass

    @property
    @abstractmethod
    def active_pokemon(self) ->Any:
        """TODO: Implement this function"""
        pass

    @property
    @abstractmethod
    def all_active_pokemons(self) ->List[Optional[Pokemon]]:
        """TODO: Implement this function"""
        pass

    @property
    @abstractmethod
    def available_moves(self) ->Any:
        """TODO: Implement this function"""
        pass

    @property
    @abstractmethod
    def available_switches(self) ->Any:
        """TODO: Implement this function"""
        pass

    @property
    def battle_tag(self) ->str:
        """
        :return: The battle identifier.
        :rtype: str
        """
        """TODO: Implement this function"""
        pass

    @property
    @abstractmethod
    def can_dynamax(self) ->Any:
        """TODO: Implement this function"""
        pass

    @property
    @abstractmethod
    def can_mega_evolve(self) ->Any:
        """TODO: Implement this function"""
        pass

    @property
    @abstractmethod
    def can_tera(self) ->Any:
        """TODO: Implement this function"""
        pass

    @property
    @abstractmethod
    def can_z_move(self) ->Any:
        """TODO: Implement this function"""
        pass

    @property
    def commanding(self) ->bool:
        """
        :return: Whether commander is active with Dondozo and Tatsugiri on the field
        :rtype: bool
        """
        """TODO: Implement this function"""
        pass

    @property
    def current_observation(self) ->Observation:
        """
        :return: The current observation of the current turn in the Battle.
            Most useful for when a force_switch triggers in the middle of a
            turn, and our player has to return an action.
        :rtype: Observation
        """
        """TODO: Implement this function"""
        pass

    @property
    def dynamax_turns_left(self) ->Optional[int]:
        """
        :return: How many turns of dynamax are left. None if dynamax is not active
        :rtype: int, optional
        """
        """TODO: Implement this function"""
        pass

    @property
    def fields(self) ->Dict[Field, int]:
        """
        :return: A Dict mapping fields to the turn they have been activated.
        :rtype: Dict[Field, int]
        """
        """TODO: Implement this function"""
        pass

    @property
    def finished(self) ->bool:
        """
        :return: A boolean indicating whether the battle is finished.
        :rtype: Optional[bool]
        """
        """TODO: Implement this function"""
        pass

    @property
    @abstractmethod
    def force_switch(self) ->Any:
        """TODO: Implement this function"""
        pass

    @property
    def format(self) ->Optional[str]:
        """
        :return: The format of the battle, in accordance with Showdown protocol
        :rtype: Optional[str]
        """
        """TODO: Implement this function"""
        pass

    @property
    def gen(self) ->int:
        """
        :return: The generation of the battle; will be the parameter with which the
            the battle was initiated
        :rtype: int
        """
        """TODO: Implement this function"""
        pass

    @property
    @abstractmethod
    def grounded(self) ->Any:
        """TODO: Implement this function"""
        pass

    @property
    def last_request(self) ->Dict[str, Any]:
        """
        The last request received from the server. This allows players to track
            rqid and also maintain parallel battle copies for search/inference

        :return: The last request.
        :rtype: Dict[str, Any]
        """
        """TODO: Implement this function"""
        pass

    @property
    def lost(self) ->Optional[bool]:
        """
        :return: If the battle is finished, a boolean indicating whether the battle is
            lost. Otherwise None.
        :rtype: Optional[bool]
        """
        """TODO: Implement this function"""
        pass

    @property
    def max_team_size(self) ->Optional[int]:
        """
        :return: The maximum acceptable size of the team to return in teampreview, if
            applicable.
        :rtype: int, optional
        """
        """TODO: Implement this function"""
        pass

    @property
    @abstractmethod
    def maybe_trapped(self) ->Any:
        """TODO: Implement this function"""
        pass

    @property
    def observations(self) ->Dict[int, Observation]:
        """
        :return: Observations of the battle on a turn, where the key is the turn number.
            The Observation stores the battle state at the beginning of the turn,
            and all the events that transpired on that turn.
        :rtype: Dict[int, Observation]
        """
        """TODO: Implement this function"""
        pass

    @property
    @abstractmethod
    def opponent_active_pokemon(self) ->Any:
        """TODO: Implement this function"""
        pass

    @property
    def opponent_dynamax_turns_left(self) ->Optional[int]:
        """
        :return: How many turns of dynamax are left for the opponent's pokemon.
            None if dynamax is not active
        :rtype: int | None
        """
        """TODO: Implement this function"""
        pass

    @property
    def opponent_role(self) ->Optional[str]:
        """
        :return: Opponent's role in given battle. p1/p2
        :rtype: str, optional
        """
        """TODO: Implement this function"""
        pass

    @property
    def opponent_side_conditions(self) ->Dict[SideCondition, int]:
        """
        :return: The opponent's side conditions. Keys are SideCondition objects, values
            are:

            - the number of layers of the SideCondition if the side condition is
                stackable
            - the turn where the SideCondition was setup otherwise
        :rtype: Dict[SideCondition, int]
        """
        """TODO: Implement this function"""
        pass

    @property
    def opponent_team(self) ->Dict[str, Pokemon]:
        """
        During teampreview, keys are not definitive: please rely on values.

        :return: The opponent's team. Keys are identifiers, values are pokemon objects.
        :rtype: Dict[str, Pokemon]
        """
        """TODO: Implement this function"""
        pass

    @property
    def opponent_used_dynamax(self) ->bool:
        """
        :return: Whether or not opponent's current active pokemon can dynamax
        :rtype: bool
        """
        """TODO: Implement this function"""
        pass

    @property
    def opponent_used_mega_evolve(self) ->bool:
        """
        :return: Whether or not opponent's current active pokemon can mega-evolve
        :rtype: bool
        """
        """TODO: Implement this function"""
        pass

    @property
    def opponent_used_tera(self) ->bool:
        """
        :return: Whether or not opponent's current active pokemon can terastallize
        :rtype: bool
        """
        """TODO: Implement this function"""
        pass

    @property
    def opponent_used_z_move(self) ->bool:
        """
        :return: Whether or not opponent's current active pokemon can z-move
        :rtype: bool
        """
        """TODO: Implement this function"""
        pass

    @property
    def opponent_username(self) ->Optional[str]:
        """
        :return: The opponent's username, or None if unknown.
        :rtype: str, optional.
        """
        """TODO: Implement this function"""
        pass

    @opponent_username.setter
    def opponent_username(self, value: str):
        """TODO: Implement this function"""
        pass

    @property
    def player_role(self) ->Optional[str]:
        """
        :return: Player's role in given battle. p1/p2
        :rtype: str, optional
        """
        """TODO: Implement this function"""
        pass

    @player_role.setter
    def player_role(self, value: Optional[str]):
        """TODO: Implement this function"""
        pass

    @property
    def player_username(self) ->str:
        """
        :return: The player's username.
        :rtype: str
        """
        """TODO: Implement this function"""
        pass

    @player_username.setter
    def player_username(self, value: str):
        """TODO: Implement this function"""
        pass

    @property
    def players(self) ->Tuple[str, str]:
        """
        :return: The pair of players' usernames.
        :rtype: Tuple[str, str]
        """
        """TODO: Implement this function"""
        pass

    @players.setter
    def players(self, players: Tuple[str, str]):
        """Set the players' usernames.

        :param players: Tuple containing the player's username and the
            opponent's username.
        :type players: Tuple[str, str]
        """
        """TODO: Implement this function"""
        pass

    @property
    def rating(self) ->Optional[int]:
        """
        Player's rating after the end of the battle, if it was received.

        :return: The player's rating after the end of the battle.
        :rtype: int, optional
        """
        """TODO: Implement this function"""
        pass

    @property
    def opponent_rating(self) ->Optional[int]:
        """
        Opponent's rating after the end of the battle, if it was received.

        :return: The opponent's rating after the end of the battle.
        :rtype: int, optional
        """
        """TODO: Implement this function"""
        pass

    @property
    def side_conditions(self) ->Dict[SideCondition, int]:
        """
        :return: The player's side conditions. Keys are SideCondition objects, values
            are:

            - the number of layers of the side condition if the side condition is
                stackable
            - the turn where the SideCondition was setup otherwise
        :rtype: Dict[SideCondition, int]
        """
        """TODO: Implement this function"""
        pass

    @property
    def team(self) ->Dict[str, Pokemon]:
        """
        :return: The player's team. Keys are identifiers, values are pokemon objects.
        :rtype: Dict[str, Pokemon]
        """
        """TODO: Implement this function"""
        pass

    @team.setter
    def team(self, value: Dict[str, Pokemon]):
        """TODO: Implement this function"""
        pass

    @property
    def team_size(self) ->int:
        """
        :return: The number of Pokemon in the player's team.
        :rtype: int
        """
        """TODO: Implement this function"""
        pass

    @property
    def teampreview(self) ->bool:
        """
        :return: Wheter the battle is awaiting a teampreview order.
        :rtype: bool
        """
        """TODO: Implement this function"""
        pass

    @property
    def teampreview_team(self) ->List[Pokemon]:
        """
        :return: The player's team during teampreview.
        :rtype: List[Pokemon]
        """
        """TODO: Implement this function"""
        pass

    @teampreview_team.setter
    def teampreview_team(self, value: List[Pokemon]):
        """TODO: Implement this function"""
        pass

    @property
    def teampreview_opponent_team(self) ->List[Pokemon]:
        """
        :return: The opponent's team during teampreview.
        :rtype: List[Pokemon]
        """
        """TODO: Implement this function"""
        pass

    @property
    @abstractmethod
    def trapped(self) ->Any:
        """TODO: Implement this function"""
        pass

    @trapped.setter
    @abstractmethod
    def trapped(self, value: Any):
        """TODO: Implement this function"""
        pass

    @property
    def turn(self) ->int:
        """
        :return: The current battle turn.
        :rtype: int
        """
        """TODO: Implement this function"""
        pass

    @turn.setter
    def turn(self, turn: int):
        """Sets the current turn counter to given value.

        :param turn: Current turn value.
        :type turn: int
        """
        """TODO: Implement this function"""
        pass

    @property
    def used_dynamax(self) ->bool:
        """
        :return: Whether or not the current active pokemon can dynamax
        :rtype: bool
        """
        """TODO: Implement this function"""
        pass

    @property
    def used_mega_evolve(self) ->bool:
        """
        :return: Whether or not the current active pokemon can mega evolve.
        :rtype: bool
        """
        """TODO: Implement this function"""
        pass

    @property
    def used_tera(self) ->bool:
        """
        :return: Whether or not the current active pokemon can terastallize
        :rtype: bool
        """
        """TODO: Implement this function"""
        pass

    @property
    def used_z_move(self) ->bool:
        """
        :return: Whether or not the current active pokemon can z-move.
        :rtype: bool
        """
        """TODO: Implement this function"""
        pass

    @property
    @abstractmethod
    def valid_orders(self) ->Any:
        """TODO: Implement this function"""
        pass

    @property
    def weather(self) ->Dict[Weather, int]:
        """
        :return: A Dict mapping the battle's weather (if any) to its starting turn
        :rtype: Dict[Weather, int]
        """
        """TODO: Implement this function"""
        pass

    @property
    def won(self) ->Optional[bool]:
        """
        :return: If the battle is finished, a boolean indicating whether the battle is
            won. Otherwise None.
        :rtype: Optional[bool]
        """
        """TODO: Implement this function"""
        pass

    @property
    def reviving(self) ->bool:
        """TODO: Implement this function"""
        pass
